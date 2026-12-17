#!/usr/bin/env python
"""
Micro-benchmark des primitives (sur CE PC) : génération de clé, signature, vérification, encapsulation,
décapsulation, avec tailles. Utile pour (1) le tableau « primitives » de l'article, (2) calibrer le facteur
d'émulation d'un ESP32/Raspberry Pi :  facteur = temps_mesuré_sur_la_carte / temps_mesuré_ici.

    python bench_primitives.py --n 300
    python bench_primitives.py --backend oqs --n 1000 --csv results/primitives.csv
"""
import argparse
import csv
import statistics
import time

from pq6g.suites import SLOW_BACKEND_WARNING, get_suite


def timeit(fn, n):
    ts = []
    for _ in range(n):
        t = time.perf_counter()
        fn()
        ts.append(time.perf_counter() - t)
    ts.sort()
    return statistics.median(ts) * 1e3, ts[int(0.95 * (len(ts) - 1))] * 1e3


def bench(suite, n):
    rows = []
    msg = b"x" * 120
    pk, sk = suite.sig_keygen()
    sig = suite.sign(sk, msg)
    kpk, ksk = suite.kem_keygen()
    ct, _ = suite.kem_encaps(kpk)
    ops = [("sig_keygen", lambda: suite.sig_keygen(), ""),
           ("sign", lambda: suite.sign(sk, msg), f"{len(sig)} o"),
           ("verify", lambda: suite.verify(pk, msg, sig), f"pk {len(pk)} o"),
           ("kem_keygen", lambda: suite.kem_keygen(), f"pk {len(kpk)} o"),
           ("kem_encaps", lambda: suite.kem_encaps(kpk), f"ct {len(ct)} o"),
           ("kem_decaps", lambda: suite.kem_decaps(ksk, ct), "")]
    for name, fn, note in ops:
        p50, p95 = timeit(fn, n)
        rows.append([suite.name, name, p50, p95, note])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--backend", default="auto")
    ap.add_argument("--csv", default="")
    ap.add_argument("--kem", default="ML-KEM-768")
    ap.add_argument("--sig", default="ML-DSA-44")
    a = ap.parse_args()
    rows = []
    for kind in ("classic", "pq"):
        s = get_suite(kind, a.kem, a.sig, a.backend)
        if kind == "pq" and "[oqs]" not in s.name:
            print(SLOW_BACKEND_WARNING.format(n=s.b.name))
        rows += bench(s, a.n)
    print(f"{'suite':44s} {'opération':12s} {'p50 ms':>9s} {'p95 ms':>9s}  taille")
    for r in rows:
        print(f"{r[0]:44s} {r[1]:12s} {r[2]:9.4f} {r[3]:9.4f}  {r[4]}")
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["suite", "operation", "p50_ms", "p95_ms", "taille"])
            w.writerows(rows)
        print("->", a.csv)


if __name__ == "__main__":
    main()
