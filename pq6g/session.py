"""
Ouverture de session authentifiée appareil <-> edge, puis canal AES-256-GCM.

Protocole (identique pour ML-KEM+ML-DSA et pour ECDH+ECDSA, via l'interface de suites.py) :

  1. Appareil -> Edge : HELLO  = (dev_id, nonce_d, eph_pk)                + signature ML-DSA de l'appareil
  2. Edge -> Appareil : REPLY  = (edge_id, nonce_e, ct)                   + signature ML-DSA de l'edge
        ct, ss = KEM.Encaps(eph_pk)            (ML-KEM : secret commun ; ECDH : clé éphémère de l'edge)
  3. Les deux côtés : HKDF-SHA256(ss, salt = nonce_d||nonce_e, info = H(transcript)) -> 2 clés AES-256
  4. Canal : AES-256-GCM, nonce = compteur, AAD = (identifiant de session, compteur)

Le KEM seul ne prouve PAS l'identité : c'est la signature qui authentifie chaque extrémité
et qui couvre tout le transcript (anti-impersonation, cf. [7] de l'article).
"""
from __future__ import annotations

import hashlib
import os
import struct
from dataclasses import dataclass
from typing import Optional, Tuple

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from .utils import pack, unpack

LABEL_HS1 = b"PQ6G-HS1"
LABEL_HS2 = b"PQ6G-HS2"
HKDF_INFO = b"pq6g/v1/session"
SID_LEN = 8
FRAME_OVERHEAD = SID_LEN + 4 + 16  # sid + compteur + tag GCM


class HandshakeError(Exception):
    pass


class ChannelError(Exception):
    pass


class Channel:
    """Canal AES-256-GCM unidirectionnel par clé (une clé par sens), avec anti-rejeu par compteur."""

    def __init__(self, sid: bytes, send_key: bytes, recv_key: bytes):
        self.sid = sid
        self._tx = AESGCM(send_key)
        self._rx = AESGCM(recv_key)
        self._send_seq = 0
        self._recv_seq = -1

    def seal(self, plaintext: bytes) -> bytes:
        seq = self._send_seq
        self._send_seq += 1
        hdr = self.sid + struct.pack(">I", seq)
        nonce = b"\x00" * 8 + struct.pack(">I", seq)
        return hdr + self._tx.encrypt(nonce, plaintext, hdr)

    def open(self, frame: bytes) -> bytes:
        if len(frame) < FRAME_OVERHEAD:
            raise ChannelError("trame trop courte")
        hdr, body = frame[:SID_LEN + 4], frame[SID_LEN + 4:]
        if hdr[:SID_LEN] != self.sid:
            raise ChannelError("mauvais identifiant de session")
        (seq,) = struct.unpack(">I", hdr[SID_LEN:])
        if seq <= self._recv_seq:
            raise ChannelError("rejeu / désordre détecté (compteur)")
        nonce = b"\x00" * 8 + struct.pack(">I", seq)
        try:
            pt = self._rx.decrypt(nonce, body, hdr)
        except InvalidTag as e:
            raise ChannelError("authentification AES-GCM échouée") from e
        self._recv_seq = seq
        return pt


def _derive(ss: bytes, nonce_d: bytes, nonce_e: bytes, transcript: bytes) -> Tuple[bytes, bytes, bytes]:
    th = hashlib.sha256(transcript).digest()
    okm = HKDF(algorithm=hashes.SHA256(), length=64, salt=nonce_d + nonce_e,
               info=HKDF_INFO + th).derive(ss)
    return th[:SID_LEN], okm[:32], okm[32:]   # sid, clé appareil->edge, clé edge->appareil


# ----------------------------------------------------------------------------------------------
#  Côté appareil
# ----------------------------------------------------------------------------------------------
@dataclass
class ClientState:
    eph_sk: bytes
    body1: bytes
    nonce_d: bytes


def client_hello(suite, dev_id: bytes, sig_sk: bytes) -> Tuple[bytes, ClientState]:
    eph_pk, eph_sk = suite.kem_keygen()
    nonce_d = os.urandom(16)
    body1 = pack(dev_id, nonce_d, eph_pk)
    sig = suite.sign(sig_sk, LABEL_HS1 + body1)
    wire1 = pack(dev_id, nonce_d, eph_pk, sig)
    return wire1, ClientState(eph_sk, body1, nonce_d)


def client_finish(suite, st: ClientState, wire2: bytes, edge_id: bytes, edge_sig_pk: bytes) -> Channel:
    try:
        r_id, nonce_e, ct, sig2 = unpack(wire2, 4)
    except ValueError as e:
        raise HandshakeError("réponse mal formée") from e
    if r_id != edge_id:
        raise HandshakeError("identité de l'edge inattendue")
    body2 = pack(r_id, nonce_e, ct)
    if not suite.verify(edge_sig_pk, LABEL_HS2 + st.body1 + body2, sig2):
        raise HandshakeError("signature de l'edge invalide")
    ss = suite.kem_decaps(st.eph_sk, ct)
    sid, k_up, k_down = _derive(ss, st.nonce_d, nonce_e, st.body1 + body2)
    return Channel(sid, send_key=k_up, recv_key=k_down)


# ----------------------------------------------------------------------------------------------
#  Côté edge
# ----------------------------------------------------------------------------------------------
def peek_dev_id(wire1: bytes) -> bytes:
    try:
        return unpack(wire1, 4)[0]
    except ValueError as e:
        raise HandshakeError("HELLO mal formé") from e


def server_respond(suite, edge_id: bytes, edge_sig_sk: bytes, wire1: bytes,
                   device_sig_pk: Optional[bytes]) -> Tuple[bytes, Channel, bytes]:
    try:
        dev_id, nonce_d, eph_pk, sig1 = unpack(wire1, 4)
    except ValueError as e:
        raise HandshakeError("HELLO mal formé") from e
    if device_sig_pk is None:
        raise HandshakeError("appareil non enregistré")
    body1 = pack(dev_id, nonce_d, eph_pk)
    if not suite.verify(device_sig_pk, LABEL_HS1 + body1, sig1):
        raise HandshakeError("signature de l'appareil invalide")
    ct, ss = suite.kem_encaps(eph_pk)
    nonce_e = os.urandom(16)
    body2 = pack(edge_id, nonce_e, ct)
    sig2 = suite.sign(edge_sig_sk, LABEL_HS2 + body1 + body2)
    wire2 = pack(edge_id, nonce_e, ct, sig2)
    sid, k_up, k_down = _derive(ss, nonce_d, nonce_e, body1 + body2)
    return wire2, Channel(sid, send_key=k_down, recv_key=k_up), dev_id
