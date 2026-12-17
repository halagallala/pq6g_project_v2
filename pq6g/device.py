"""Appareil IoT : garde SA clé privée de signature et signe lui-même chaque transaction."""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from . import session
from .blockchain import TX_LABEL, encode_tx
from .utils import pack


class Device:
    def __init__(self, dev_id: str, kind: str, suite, edge_id: bytes, edge_pk: bytes):
        self.id = dev_id
        self.kind = kind                      # type d'objet (ici : factory_sensor)
        self.suite = suite
        self.edge_id = edge_id
        self.edge_pk = edge_pk                # clé de l'edge, préinstallée (épinglée) lors du provisionnement
        self.pk, self._sk = suite.sig_keygen()  # la clé privée ne quitte JAMAIS l'appareil
        self.nonce = 0
        self.channel: Optional[session.Channel] = None
        self.tx_in_session = 0
        self._hs: Optional[session.ClientState] = None
        self.last_normal: Optional[Tuple[bytes, bytes]] = None  # dernière transaction NORMALE légitime (sert à simuler un rejeu)

    # --- session -------------------------------------------------------------------------------------
    def start_handshake(self) -> bytes:
        wire1, self._hs = session.client_hello(self.suite, self.id.encode(), self._sk)
        return wire1

    def finish_handshake(self, wire2: bytes) -> None:
        self.channel = session.client_finish(self.suite, self._hs, wire2, self.edge_id, self.edge_pk)
        self._hs = None
        self.tx_in_session = 0

    # --- transaction ---------------------------------------------------------------------------------
    def build_tx(self, kind: str, payload: Dict[str, Any], ts_ms: int) -> bytes:
        self.nonce += 1
        return encode_tx(self.id, kind, self.nonce, payload, ts_ms)

    def sign_tx(self, tx: bytes) -> bytes:
        return self.suite.sign(self._sk, TX_LABEL + tx)

    def seal_tx(self, tx: bytes, sig: bytes) -> bytes:
        """Chiffre (AES-256-GCM) la transaction signée dans la session ouverte avec l'edge."""
        self.tx_in_session += 1
        return self.channel.seal(pack(tx, sig))

    def seal_raw(self, tx: bytes, sig: bytes) -> bytes:
        """Chiffre une trame SANS compter de transaction légitime (utilisé pour injecter une attaque dans la simulation)."""
        return self.channel.seal(pack(tx, sig))

    def footprint_bytes(self) -> int:
        """Taille des objets cryptographiques résidents dans l'appareil (clé privée+publique, clé edge, 2 clés AES)."""
        s = self.suite.sizes
        return s["sig_sk"] + s["sig_pk"] + len(self.edge_pk) + 64
