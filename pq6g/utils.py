"""Outils communs : encodage binaire, percentiles, chronométrage."""
from __future__ import annotations
import struct
import time
from typing import Iterable, List, Sequence


def pack(*fields: bytes) -> bytes:
    """Encode une liste de champs : chacun préfixé par sa longueur (2 octets, big-endian)."""
    out = bytearray()
    for f in fields:
        if len(f) > 0xFFFF:
            raise ValueError("champ trop grand")
        out += struct.pack(">H", len(f)) + f
    return bytes(out)


def unpack(buf: bytes, n: int) -> List[bytes]:
    """Décode exactement n champs produits par pack(). Lève ValueError si le format est invalide."""
    fields, pos = [], 0
    for _ in range(n):
        if pos + 2 > len(buf):
            raise ValueError("message tronqué")
        (ln,) = struct.unpack_from(">H", buf, pos)
        pos += 2
        if pos + ln > len(buf):
            raise ValueError("message tronqué")
        fields.append(bytes(buf[pos:pos + ln]))
        pos += ln
    if pos != len(buf):
        raise ValueError("octets en trop")
    return fields


def percentile(values: Sequence[float], q: float) -> float:
    """Percentile q (0..100) par interpolation linéaire ; 0.0 si la liste est vide."""
    if not values:
        return 0.0
    s = sorted(values)
    if len(s) == 1:
        return float(s[0])
    k = (len(s) - 1) * q / 100.0
    lo = int(k)
    hi = min(lo + 1, len(s) - 1)
    return float(s[lo] + (s[hi] - s[lo]) * (k - lo))


def mean(values: Iterable[float]) -> float:
    v = list(values)
    return sum(v) / len(v) if v else 0.0


class Timer:
    """Chronomètre haute résolution : `with Timer() as t: ...; t.dt` (secondes)."""
    __slots__ = ("t0", "dt")

    def __enter__(self):
        self.t0 = time.perf_counter()
        return self

    def __exit__(self, *exc):
        self.dt = time.perf_counter() - self.t0
        return False
