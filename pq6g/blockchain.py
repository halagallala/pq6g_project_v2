"""
Blockchain permissionnée minimale mais complète, avec VÉRIFICATION INDÉPENDANTE.

Le registre :
  1. revérifie lui-même la signature de CHAQUE transaction (ML-DSA ou ECDSA selon la suite) ;
  2. contrôle la validité de la chaîne (hachage chaîné, racine de Merkle, hauteur, signature du bloc) ;
  3. rejette toute transaction invalide, avec un motif explicite.

Il ne fait JAMAIS confiance à l'edge : même si l'edge est compromis ou contourné, une transaction
sans signature valide de l'appareil enregistré est refusée.

Format de transaction (octets signés, JSON canonique) :
    {"d": id_appareil, "k": type, "n": nonce croissant, "p": charge utile, "t": horodatage_ms}
Message réellement signé : b"PQ6G-TX1" || tx_bytes   (séparation de domaine)
"""
from __future__ import annotations

import hashlib
import json
import struct
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .utils import pack

TX_LABEL = b"PQ6G-TX1"
BLK_LABEL = b"PQ6G-BLK1"

# motifs de rejet
R_MALFORMED = "malformed"
R_UNKNOWN = "unknown_device"
R_REPLAY = "replay_nonce"
R_BADSIG = "bad_signature"
R_DUP_REG = "already_registered"


def sha(b: bytes) -> bytes:
    return hashlib.sha256(b).digest()


def encode_tx(dev_id: str, kind: str, nonce: int, payload: Dict[str, Any], ts_ms: int) -> bytes:
    return json.dumps({"d": dev_id, "k": kind, "n": nonce, "p": payload, "t": ts_ms},
                      sort_keys=True, separators=(",", ":")).encode()


def parse_tx(tx: bytes) -> Optional[Dict[str, Any]]:
    try:
        o = json.loads(tx.decode())
        if (isinstance(o, dict) and isinstance(o.get("d"), str) and isinstance(o.get("k"), str)
                and isinstance(o.get("n"), int) and isinstance(o.get("t"), int) and "p" in o):
            return o
    except Exception:
        pass
    return None


def merkle_root(leaves: List[bytes]) -> bytes:
    if not leaves:
        return b"\x00" * 32
    level = [sha(x) for x in leaves]
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [sha(level[i] + level[i + 1]) for i in range(0, len(level), 2)]
    return level[0]


@dataclass
class Block:
    height: int
    prev_hash: bytes
    root: bytes
    ts_ms: int
    proposer: bytes
    txs: List[Tuple[bytes, bytes]]          # (tx_bytes, signature)
    sig: bytes = b""

    def header(self) -> bytes:
        return pack(struct.pack(">Q", self.height), self.prev_hash, self.root,
                    struct.pack(">Q", self.ts_ms), self.proposer)

    def hash(self) -> bytes:
        return sha(self.header())

    def size_bytes(self) -> int:
        return len(self.header()) + len(self.sig) + 4 + sum(len(t) + len(s) + 8 for t, s in self.txs)


class Ledger:
    """Noeud unique faisant autorité (extensible à plusieurs validateurs : voir simulator.py)."""

    def __init__(self, suite, block_size: int = 50, node_id: str = "ledger-0"):
        self.suite = suite
        self.block_size = block_size
        self.node_id = node_id.encode()
        self.admin_pk, self._admin_sk = suite.sig_keygen()      # autorité : enregistre les appareils, signe les blocs
        self.registry: Dict[str, bytes] = {}                    # id appareil -> clé publique (ML-DSA / ECDSA)
        self.last_nonce: Dict[str, int] = {}
        self.mempool: List[Tuple[bytes, bytes, Any]] = []
        self.chain: List[Block] = []
        self.rejected: Dict[str, int] = {}
        self._append(self._make_block(0, b"\x00" * 32, [], 0))  # bloc genèse

    # ------------------------------------------------------------------ enregistrement (permissionné)
    def register_device(self, dev_id: str, pk: bytes, ts_ms: int = 0) -> None:
        """L'administrateur enregistre l'appareil par une transaction 'reg' signée, inscrite dans la chaîne."""
        tx = encode_tx(dev_id, "reg", 0, {"pk": pk.hex()}, ts_ms)
        sig = self.suite.sign(self._admin_sk, TX_LABEL + tx)
        ok, why = self.admit(tx, sig)
        if not ok:
            raise ValueError(f"enregistrement refusé : {why}")

    def get_pk(self, dev_id: str) -> Optional[bytes]:
        return self.registry.get(dev_id)

    # ------------------------------------------------------------------ règles de validité d'une transaction
    def _check(self, tx: bytes, sig: bytes, registry: Dict[str, bytes], last_nonce: Dict[str, int]
               ) -> Tuple[bool, str, Optional[dict]]:
        o = parse_tx(tx)
        if o is None:
            return False, R_MALFORMED, None
        dev = o["d"]
        if o["k"] == "reg":                                   # enregistrement : signé par l'admin uniquement
            if dev in registry:
                return False, R_DUP_REG, o
            ok = self.suite.verify(self.admin_pk, TX_LABEL + tx, sig)
            return (True, "", o) if ok else (False, R_BADSIG, o)
        pk = registry.get(dev)
        if pk is None:
            return False, R_UNKNOWN, o
        if o["n"] <= last_nonce.get(dev, -1):                 # anti-rejeu (contrôle peu coûteux d'abord)
            return False, R_REPLAY, o
        if not self.suite.verify(pk, TX_LABEL + tx, sig):     # vérification cryptographique INDÉPENDANTE
            return False, R_BADSIG, o
        return True, "", o

    def admit(self, tx: bytes, sig: bytes, meta: Any = None) -> Tuple[bool, str]:
        """Vérifie une transaction et, si elle est valide, la place dans le mempool."""
        ok, why, o = self._check(tx, sig, self.registry, self.last_nonce)
        if not ok:
            self.rejected[why] = self.rejected.get(why, 0) + 1
            return False, why
        if o["k"] == "reg":
            self.registry[o["d"]] = bytes.fromhex(o["p"]["pk"])
        else:
            self.last_nonce[o["d"]] = o["n"]
        self.mempool.append((tx, sig, meta))
        return True, ""

    # ------------------------------------------------------------------ blocs
    def _make_block(self, height: int, prev: bytes, txs: List[Tuple[bytes, bytes]], ts_ms: int) -> Block:
        root = merkle_root([t + s for t, s in txs])
        b = Block(height, prev, root, ts_ms, self.node_id, txs)
        b.sig = self.suite.sign(self._admin_sk, BLK_LABEL + b.header())
        return b

    def _append(self, b: Block) -> None:
        if self.chain:
            prev = self.chain[-1]
            if b.height != prev.height + 1 or b.prev_hash != prev.hash():
                raise ValueError("bloc non chaîné")
        if b.root != merkle_root([t + s for t, s in b.txs]):
            raise ValueError("racine de Merkle invalide")
        if not self.suite.verify(self.admin_pk, BLK_LABEL + b.header(), b.sig):
            raise ValueError("signature de bloc invalide")
        self.chain.append(b)

    def seal(self, ts_ms: int = 0, limit: Optional[int] = None) -> Tuple[Optional[Block], List[Any]]:
        """Scelle un bloc avec au plus `limit` transactions du mempool. Renvoie (bloc, métadonnées)."""
        if not self.mempool:
            return None, []
        n = min(limit or self.block_size, len(self.mempool))
        batch, self.mempool = self.mempool[:n], self.mempool[n:]
        txs = [(t, s) for t, s, _ in batch]
        b = self._make_block(len(self.chain), self.chain[-1].hash(), txs, ts_ms)
        self._append(b)
        return b, [m for _, _, m in batch]

    def revalidate_block(self, blk: Block) -> bool:
        """Revérification autonome d'UN bloc par un validateur supplémentaire (signature du bloc + chaque transaction)."""
        if blk.root != merkle_root([t + s for t, s in blk.txs]):
            return False
        if not self.suite.verify(self.admin_pk, BLK_LABEL + blk.header(), blk.sig):
            return False
        for tx, sig in blk.txs:
            o = parse_tx(tx)
            if o is None:
                return False
            pk = self.admin_pk if o["k"] == "reg" else self.registry.get(o["d"])
            if pk is None or not self.suite.verify(pk, TX_LABEL + tx, sig):
                return False
        return True

    # ------------------------------------------------------------------ audit complet de la chaîne
    def validate_chain(self, full: bool = True) -> Tuple[bool, str]:
        """
        Recontrôle toute la chaîne depuis la genèse : liens de hachage, hauteurs, Merkle, signature de
        chaque bloc et (si full) re-vérification de CHAQUE signature de transaction en rejouant l'état.
        """
        registry: Dict[str, bytes] = {}
        last_nonce: Dict[str, int] = {}
        prev: Optional[Block] = None
        for blk in self.chain:
            if prev is None:
                if blk.height != 0 or blk.prev_hash != b"\x00" * 32:
                    return False, "genèse invalide"
            else:
                if blk.height != prev.height + 1:
                    return False, f"hauteur incohérente au bloc {blk.height}"
                if blk.prev_hash != prev.hash():
                    return False, f"lien de hachage rompu au bloc {blk.height}"
            if blk.root != merkle_root([t + s for t, s in blk.txs]):
                return False, f"racine de Merkle invalide au bloc {blk.height}"
            if not self.suite.verify(self.admin_pk, BLK_LABEL + blk.header(), blk.sig):
                return False, f"signature du bloc {blk.height} invalide"
            if full:
                for tx, sig in blk.txs:
                    ok, why, o = self._check(tx, sig, registry, last_nonce)
                    if not ok:
                        return False, f"transaction invalide dans le bloc {blk.height} ({why})"
                    if o["k"] == "reg":
                        registry[o["d"]] = bytes.fromhex(o["p"]["pk"])
                    else:
                        last_nonce[o["d"]] = o["n"]
            prev = blk
        return True, "chaîne valide"

    # ------------------------------------------------------------------ statistiques
    def chain_bytes(self) -> int:
        return sum(b.size_bytes() for b in self.chain)

    def tx_count(self, include_reg: bool = False) -> int:
        n = 0
        for b in self.chain:
            for tx, _ in b.txs:
                o = parse_tx(tx)
                if o and (include_reg or o["k"] != "reg"):
                    n += 1
        return n
