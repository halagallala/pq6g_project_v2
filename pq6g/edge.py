"""
Passerelle edge : termine le canal sécurisé, PRÉ-VÉRIFIE les signatures, met en cache les clés publiques,
regroupe les transactions et les relaie au registre. Elle ne possède AUCUNE clé de signature d'appareil
et ne peut donc jamais signer à la place d'un appareil.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Optional, Tuple

from . import session
from .blockchain import R_BADSIG, R_MALFORMED, R_REPLAY, R_UNKNOWN, TX_LABEL, parse_tx
from .utils import unpack


@dataclass
class FrameResult:
    ok: bool
    tx: bytes = b""
    sig: bytes = b""
    reason: str = ""
    dev_id: str = ""


class Edge:
    def __init__(self, suite, edge_id: str = "edge-0", preverify: bool = True, pk_cache: bool = True,
                 registry_lookup: Optional[Callable[[str], Optional[bytes]]] = None):
        self.suite = suite
        self.id = edge_id.encode()
        self.pk, self._sk = suite.sig_keygen()      # identité de l'edge (distincte de celles des appareils)
        self.preverify = preverify
        self.use_cache = pk_cache
        self.registry_lookup = registry_lookup      # interrogation du registre (clé publique d'un appareil)
        self.cache: Dict[str, bytes] = {}
        self.last_nonce: Dict[str, int] = {}
        self.sessions: Dict[bytes, Tuple[session.Channel, str]] = {}
        self.stats = {"handshakes": 0, "frames": 0, "early_rejects": 0, "cache_hits": 0, "cache_misses": 0}

    # --- clés publiques des appareils ------------------------------------------------------------------
    def lookup_pk(self, dev_id: str) -> Tuple[Optional[bytes], bool]:
        """Renvoie (clé, hit_cache). hit=False signifie qu'il faut interroger le registre (coût réseau)."""
        if self.use_cache and dev_id in self.cache:
            self.stats["cache_hits"] += 1
            return self.cache[dev_id], True
        self.stats["cache_misses"] += 1
        pk = self.registry_lookup(dev_id) if self.registry_lookup else None
        if pk is not None and self.use_cache:
            self.cache[dev_id] = pk
        return pk, False

    # --- session ---------------------------------------------------------------------------------------
    def handshake(self, wire1: bytes, device_pk: Optional[bytes]) -> bytes:
        wire2, ch, dev_id = session.server_respond(self.suite, self.id, self._sk, wire1, device_pk)
        self.sessions[ch.sid] = (ch, dev_id.decode())
        self.stats["handshakes"] += 1
        return wire2

    def session_device(self, frame: bytes) -> Optional[str]:
        ent = self.sessions.get(frame[:session.SID_LEN])
        return ent[1] if ent else None

    # --- trames de transaction -------------------------------------------------------------------------
    def handle_frame(self, frame: bytes, device_pk: Optional[bytes]) -> FrameResult:
        self.stats["frames"] += 1
        ent = self.sessions.get(frame[:session.SID_LEN])
        if ent is None:
            return FrameResult(False, reason="no_session")
        ch, dev_id = ent
        try:
            pt = ch.open(frame)
            tx, sig = unpack(pt, 2)
        except (session.ChannelError, ValueError):
            return FrameResult(False, reason="channel_error", dev_id=dev_id)
        if not self.preverify:                     # mode B : simple relais, aucune vérification
            return FrameResult(True, tx, sig, dev_id=dev_id)
        o = parse_tx(tx)
        if o is None:
            return self._reject(R_MALFORMED, dev_id)
        if o["d"] != dev_id:                       # l'appareil ne peut parler que pour lui-même
            return self._reject(R_UNKNOWN, dev_id)
        if device_pk is None:
            return self._reject(R_UNKNOWN, dev_id)
        if o["n"] <= self.last_nonce.get(dev_id, -1):
            return self._reject(R_REPLAY, dev_id)
        if not self.suite.verify(device_pk, TX_LABEL + tx, sig):
            return self._reject(R_BADSIG, dev_id)
        self.last_nonce[dev_id] = o["n"]
        return FrameResult(True, tx, sig, dev_id=dev_id)

    def _reject(self, why: str, dev_id: str) -> FrameResult:
        self.stats["early_rejects"] += 1
        return FrameResult(False, reason=why, dev_id=dev_id)
