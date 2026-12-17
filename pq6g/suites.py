"""
Suites cryptographiques utilisées par les trois scénarios.

  * PQSuite      : ML-KEM (FIPS 203) + ML-DSA (FIPS 204)       -> scénarios B et C
  * ClassicSuite : ECDH P-256 + ECDSA P-256 (SHA-256)          -> scénario A

Les deux suites exposent EXACTEMENT la même interface :
    kem_keygen() -> (pk, sk)        # ECDH : paire éphémère
    kem_encaps(pk) -> (ct, ss)      # ECDH : ct = clé publique éphémère du répondeur
    kem_decaps(sk, ct) -> ss
    sig_keygen() -> (pk, sk)
    sign(sk, msg) -> sig
    verify(pk, msg, sig) -> bool

Le moteur ML-KEM / ML-DSA est choisi automatiquement (variable d'environnement PQ_BACKEND pour forcer) :
    "oqs"      : liboqs-python (référence Open Quantum Safe)
    "pqcrypto" : paquet pqcrypto >= 1.0 (roues précompilées, recommandé sous Windows)
    "purepy"   : kyber-py + dilithium-py (Python pur, lent, mais sans aucune compilation)
"""
from __future__ import annotations

import importlib
import os
from functools import lru_cache
from typing import Dict, Tuple

# ----------------------------------------------------------------------------------------------
#  Moteurs post-quantiques
# ----------------------------------------------------------------------------------------------


class _OQSBackend:
    name = "oqs"

    def __init__(self):
        import oqs  # type: ignore
        self.oqs = oqs

    def kem_keygen(self, alg):
        k = self.oqs.KeyEncapsulation(alg)
        pk = k.generate_keypair()
        sk = k.export_secret_key()
        k.free()
        return bytes(pk), bytes(sk)

    def kem_encaps(self, alg, pk):
        k = self.oqs.KeyEncapsulation(alg)
        ct, ss = k.encap_secret(pk)
        k.free()
        return bytes(ct), bytes(ss)

    def kem_decaps(self, alg, sk, ct):
        k = self.oqs.KeyEncapsulation(alg, secret_key=sk)
        ss = k.decap_secret(ct)
        k.free()
        return bytes(ss)

    def sig_keygen(self, alg):
        s = self.oqs.Signature(alg)
        pk = s.generate_keypair()
        sk = s.export_secret_key()
        s.free()
        return bytes(pk), bytes(sk)

    def sign(self, alg, sk, msg):
        s = self.oqs.Signature(alg, secret_key=sk)
        sig = s.sign(msg)
        s.free()
        return bytes(sig)

    def verify(self, alg, pk, msg, sig):
        s = self.oqs.Signature(alg)
        try:
            return bool(s.verify(msg, sig, pk))
        finally:
            s.free()


class _PQCryptoBackend:
    name = "pqcrypto"

    def __init__(self):
        import pqcrypto.kem  # noqa: F401
        import pqcrypto.sign  # noqa: F401
        self._kem: Dict[str, object] = {}
        self._sig: Dict[str, object] = {}

    @staticmethod
    def _mod(kind, alg):
        return importlib.import_module(f"pqcrypto.{kind}.{alg.lower().replace('-', '_')}")

    def _k(self, alg):
        if alg not in self._kem:
            self._kem[alg] = self._mod("kem", alg)
        return self._kem[alg]

    def _s(self, alg):
        if alg not in self._sig:
            self._sig[alg] = self._mod("sign", alg)
        return self._sig[alg]

    def kem_keygen(self, alg):
        pk, sk = self._k(alg).keygen()
        return bytes(pk), bytes(sk)

    def kem_encaps(self, alg, pk):
        ct, ss = self._k(alg).encaps(pk)
        return bytes(ct), bytes(ss)

    def kem_decaps(self, alg, sk, ct):
        return bytes(self._k(alg).decaps(sk, ct))

    def sig_keygen(self, alg):
        pk, sk = self._s(alg).keygen()
        return bytes(pk), bytes(sk)

    def sign(self, alg, sk, msg):
        return bytes(self._s(alg).sign(sk, msg))

    def verify(self, alg, pk, msg, sig):
        try:
            self._s(alg).verify(pk, msg, sig)  # renvoie None si OK, lève une exception sinon
            return True
        except Exception:
            return False


class _PurePyBackend:
    name = "purepy"

    def __init__(self):
        from kyber_py import ml_kem  # type: ignore
        from dilithium_py import ml_dsa  # type: ignore
        self.kem = {"ML-KEM-512": ml_kem.ML_KEM_512, "ML-KEM-768": ml_kem.ML_KEM_768,
                    "ML-KEM-1024": ml_kem.ML_KEM_1024}
        self.sig = {"ML-DSA-44": ml_dsa.ML_DSA_44, "ML-DSA-65": ml_dsa.ML_DSA_65,
                    "ML-DSA-87": ml_dsa.ML_DSA_87}

    def kem_keygen(self, alg):
        ek, dk = self.kem[alg].keygen()
        return bytes(ek), bytes(dk)

    def kem_encaps(self, alg, pk):
        ss, ct = self.kem[alg].encaps(pk)  # attention : (clé, chiffré)
        return bytes(ct), bytes(ss)

    def kem_decaps(self, alg, sk, ct):
        return bytes(self.kem[alg].decaps(sk, ct))

    def sig_keygen(self, alg):
        pk, sk = self.sig[alg].keygen()
        return bytes(pk), bytes(sk)

    def sign(self, alg, sk, msg):
        return bytes(self.sig[alg].sign(sk, msg))

    def verify(self, alg, pk, msg, sig):
        try:
            return bool(self.sig[alg].verify(pk, msg, sig))
        except Exception:
            return False


_BACKEND_CACHE: Dict[str, object] = {}


def _oqs_ready() -> bool:
    """liboqs est-elle DÉJÀ installée ? (on évite que `import oqs` ne lance une compilation de 10 min en mode auto)"""
    import importlib.util
    import ctypes.util
    if importlib.util.find_spec("oqs") is None:
        return False
    home = os.path.expanduser("~")
    return bool(ctypes.util.find_library("oqs") or os.environ.get("OQS_INSTALL_PATH")
                or os.path.isdir(os.path.join(home, "_oqs")) or os.path.isdir(os.path.join(home, ".oqs")))


def get_pq_backend(prefer: str = "auto"):
    prefer = (os.environ.get("PQ_BACKEND") or prefer or "auto").lower()
    if prefer in _BACKEND_CACHE:
        return _BACKEND_CACHE[prefer]
    if prefer == "auto":
        order = (["oqs"] if _oqs_ready() else []) + ["pqcrypto", "purepy"]
    else:
        order = [prefer]
    classes = {"oqs": _OQSBackend, "pqcrypto": _PQCryptoBackend, "purepy": _PurePyBackend}
    errors = []
    for n in order:
        try:
            b = classes[n]()
            # test de fumée : garantit que le moteur fonctionne vraiment
            pk, sk = b.sig_keygen("ML-DSA-44")
            assert b.verify("ML-DSA-44", pk, b"x", b.sign("ML-DSA-44", sk, b"x"))
            _BACKEND_CACHE[prefer] = b
            return b
        except Exception as e:  # noqa: BLE001
            errors.append(f"{n}: {type(e).__name__}: {e}")
    raise RuntimeError("Aucun moteur ML-KEM/ML-DSA disponible. Installez au moins un : "
                       "pip install pqcrypto   (ou)   pip install kyber-py dilithium-py\n" + "\n".join(errors))


SLOW_BACKEND_WARNING = (
    "ATTENTION : le moteur '{n}' n'est pas optimisé (signature ML-DSA ~100x plus lente que liboqs). "
    "Les comparaisons A/B/C restent cohérentes entre elles, mais les valeurs absolues du scénario B/C "
    "ne sont pas représentatives. Pour les chiffres de l'article, installez liboqs (voir README, étape 5).")


# ----------------------------------------------------------------------------------------------
#  Suites
# ----------------------------------------------------------------------------------------------


class PQSuite:
    """ML-KEM + ML-DSA (FIPS 203 / FIPS 204)."""
    kind = "pq"

    def __init__(self, kem_alg: str = "ML-KEM-768", sig_alg: str = "ML-DSA-44", backend: str = "auto"):
        self.kem_alg, self.sig_alg = kem_alg, sig_alg
        self.b = get_pq_backend(backend)
        self.name = f"{kem_alg}+{sig_alg} [{self.b.name}]"
        self.sizes = self._measure_sizes()

    def _measure_sizes(self) -> Dict[str, int]:
        kpk, ksk = self.kem_keygen()
        ct, ss = self.kem_encaps(kpk)
        spk, ssk = self.sig_keygen()
        sig = self.sign(ssk, b"size-probe")
        return {"kem_pk": len(kpk), "kem_sk": len(ksk), "kem_ct": len(ct), "kem_ss": len(ss),
                "sig_pk": len(spk), "sig_sk": len(ssk), "sig": len(sig)}

    def kem_keygen(self) -> Tuple[bytes, bytes]:
        return self.b.kem_keygen(self.kem_alg)

    def kem_encaps(self, pk: bytes) -> Tuple[bytes, bytes]:
        return self.b.kem_encaps(self.kem_alg, pk)

    def kem_decaps(self, sk: bytes, ct: bytes) -> bytes:
        return self.b.kem_decaps(self.kem_alg, sk, ct)

    def sig_keygen(self) -> Tuple[bytes, bytes]:
        return self.b.sig_keygen(self.sig_alg)

    def sign(self, sk: bytes, msg: bytes) -> bytes:
        return self.b.sign(self.sig_alg, sk, msg)

    def verify(self, pk: bytes, msg: bytes, sig: bytes) -> bool:
        return self.b.verify(self.sig_alg, pk, msg, sig)


class ClassicSuite:
    """ECDH P-256 (éphémère) + ECDSA P-256 / SHA-256, signature encodée en r||s (64 octets)."""
    kind = "classic"
    name = "ECDH-P256+ECDSA-P256"

    def __init__(self):
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric.utils import (decode_dss_signature,
                                                                     encode_dss_signature)
        self.ec, self.hashes, self.ser = ec, hashes, serialization
        self._dec, self._enc = decode_dss_signature, encode_dss_signature
        self.curve = ec.SECP256R1()
        self.sizes = self._measure_sizes()

    # -- aides (avec cache de chargement des clés pour ne pas pénaliser la référence classique) --
    @lru_cache(maxsize=4096)
    def _priv(self, sk: bytes):
        return self.ec.derive_private_key(int.from_bytes(sk, "big"), self.curve)

    @lru_cache(maxsize=4096)
    def _pub(self, pk: bytes):
        return self.ec.EllipticCurvePublicKey.from_encoded_point(self.curve, pk)

    def _gen(self) -> Tuple[bytes, bytes]:
        p = self.ec.generate_private_key(self.curve)
        pk = p.public_key().public_bytes(self.ser.Encoding.X962, self.ser.PublicFormat.UncompressedPoint)
        sk = p.private_numbers().private_value.to_bytes(32, "big")
        return pk, sk

    def _measure_sizes(self):
        kpk, ksk = self._gen()
        ct, ss = self.kem_encaps(kpk)
        spk, ssk = self._gen()
        sig = self.sign(ssk, b"size-probe")
        return {"kem_pk": len(kpk), "kem_sk": len(ksk), "kem_ct": len(ct), "kem_ss": len(ss),
                "sig_pk": len(spk), "sig_sk": len(ssk), "sig": len(sig)}

    # -- interface "KEM" construite sur ECDH --
    def kem_keygen(self):
        return self._gen()

    def kem_encaps(self, pk: bytes):
        ct, my_sk = self._gen()          # ct = clé publique éphémère du répondeur
        ss = self._priv(my_sk).exchange(self.ec.ECDH(), self._pub(pk))
        return ct, ss

    def kem_decaps(self, sk: bytes, ct: bytes):
        return self._priv(sk).exchange(self.ec.ECDH(), self._pub(ct))

    # -- signatures --
    def sig_keygen(self):
        return self._gen()

    def sign(self, sk: bytes, msg: bytes) -> bytes:
        der = self._priv(sk).sign(msg, self.ec.ECDSA(self.hashes.SHA256()))
        r, s = self._dec(der)
        return r.to_bytes(32, "big") + s.to_bytes(32, "big")

    def verify(self, pk: bytes, msg: bytes, sig: bytes) -> bool:
        try:
            if len(sig) != 64:
                return False
            der = self._enc(int.from_bytes(sig[:32], "big"), int.from_bytes(sig[32:], "big"))
            self._pub(pk).verify(der, msg, self.ec.ECDSA(self.hashes.SHA256()))
            return True
        except Exception:
            return False


def get_suite(kind: str, kem_alg: str = "ML-KEM-768", sig_alg: str = "ML-DSA-44", backend: str = "auto"):
    if kind == "classic":
        return ClassicSuite()
    if kind == "pq":
        return PQSuite(kem_alg, sig_alg, backend)
    raise ValueError(kind)
