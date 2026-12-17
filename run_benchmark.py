#!/usr/bin/env python
"""
Lance les expériences A / B / C et enregistre les résultats dans results/*.csv.

Exemples :
    python run_benchmark.py --experiment main --repeats 5
    python run_benchmark.py --experiment all --quick
    python run_benchmark.py --experiment network --device-profile mcu_like

Expériences :
    main      A, B, C sur la charge de référence (tableau principal de l'article)
    load      montée en charge (débit validé vs charge offerte)
    network   profils réseau 6g_sim / 5g_iot / nb_iot / lora_like
    loss      taux de perte de paquets 0 .. 10 %
    devices   nombre d'appareils
    devprof   puissance de l'appareil (pc / rpi_like / mcu_like)
    ablation  apport isolé de chaque mécanisme de l'edge (objectif 4 : « isoler l'apport de l'edge »)
    alert     délai de l'ALERTE (dépassement de température) selon le réseau
    attack    intensité des attaques ciblées (masquer une alerte, fausse alarme, rejeu)
    kem_sig   niveaux de sécurité ML-KEM-512/768/1024 x ML-DSA-44/65/87 (scénario C)
    all       toutes les expériences
"""
from __future__ import annotations

import argparse
import csv
import multiprocessing as mp
import os
import statistics
import sys
import time
from dataclasses import replace
from typing import Dict, List

from pq6g.config import (DEVICE_PROFILES, NETWORKS, RunConfig, SCENARIOS, ScenarioConfig, WorkloadConfig)
from pq6g.simulator import run_once


def _isolated(cfg: RunConfig) -> dict:
    """Chaque exécution dans un processus neuf : mémoire propre et mesures non polluées."""
    ctx = mp.get_context("spawn")
    with ctx.Pool(1, maxtasksperchild=1) as p:
        return p.apply(run_once, (cfg,))


def execute(name: str, cfgs: List[tuple], repeats: int, out_dir: str, isolate: bool):
    """cfgs : liste de (étiquettes dict, RunConfig). Écrit results/<name>.csv."""
    rows = []
    total = len(cfgs) * repeats
    k = 0
    for labels, cfg in cfgs:
        for rep in range(repeats):
            k += 1
            c = replace(cfg, seed=cfg.seed + rep)
            t0 = time.time()
            r = _isolated(c) if isolate else run_once(c)
            r.update({"experiment": name, "repeat": rep, **labels})
            rows.append(r)
            print(f"[{name}] {k}/{total} {labels} rep={rep}  e2e p50={r['lat_e2e_p50_ms']:.1f} ms  "
                  f"tps={r['throughput_tps']:.1f}  B/tx={r['radio_total_B_per_tx']:.0f}  "
                  f"invalid_accept={r['invalid_accept']}  ({time.time() - t0:.1f}s)", flush=True)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{name}.csv")
    fields = list(dict.fromkeys(f for r in rows for f in r))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"  -> {path} ({len(rows)} lignes)")


def base_cfg(a) -> RunConfig:
    wl = WorkloadConfig(n_devices=a.devices, duration_s=a.duration, invalid_rate=a.invalid_rate,
                        attack_p_alert=a.attack_alert, attack_p_near=a.attack_near, t_limit=a.limit)
    return RunConfig(SCENARIOS["C"], wl, network=a.network, device_factor=DEVICE_PROFILES[a.device_profile],
                     kem_alg=a.kem, sig_alg=a.sig, backend=a.backend, seed=a.seed)


def exp_main(a, base):
    return [({"label": k}, base.with_scenario(SCENARIOS[k])) for k in "ABC"]


def exp_load(a, base):
    out = []
    for scale in ([1, 20, 200] if a.quick else [1, 10, 50, 200, 1000]):
        wl = replace(base.workload, rate_scale=scale, duration_s=10.0, max_tx=2000 if a.quick else 4000,
                     excursion_mean_interval_s=4.0)     # dépassements fréquents : on veut des alertes sous charge
        for k in "ABC":
            out.append(({"label": k, "rate_scale": scale}, replace(base, workload=wl).with_scenario(SCENARIOS[k])))
    return out


def exp_network(a, base):
    out = []
    for net in NETWORKS:
        wl = replace(base.workload, duration_s=60.0, max_tx=150 if a.quick else 300, excursion_mean_interval_s=15.0)
        for k in "ABC":
            out.append(({"label": k, "net": net}, replace(base, network=net, workload=wl).with_scenario(SCENARIOS[k])))
    return out


def exp_loss(a, base):
    out = []
    for p in ([0.0, 0.05] if a.quick else [0.0, 0.01, 0.03, 0.05, 0.10]):
        link = replace(NETWORKS[a.network if a.network in NETWORKS else "6g_sim"], loss=p, name=f"loss{p}")
        for k in "ABC":
            out.append(({"label": k, "loss": p}, replace(base, network=link).with_scenario(SCENARIOS[k])))
    return out


def exp_devices(a, base):
    out = []
    for n in ([10, 50] if a.quick else [10, 40, 100, 200]):
        wl = replace(base.workload, n_devices=n, duration_s=min(base.workload.duration_s, 60.0))
        for k in "ABC":
            out.append(({"label": k, "n": n}, replace(base, workload=wl).with_scenario(SCENARIOS[k])))
    return out


def exp_devprof(a, base):
    out = []
    for prof, f in DEVICE_PROFILES.items():
        for k in "ABC":
            out.append(({"label": k, "profile": prof}, replace(base, device_factor=f).with_scenario(SCENARIOS[k])))
    return out


def exp_ablation(a, base):
    """Part de B (aucune aide) et active UN mécanisme à la fois ; part de C et en retire UN à la fois."""
    B, C = SCENARIOS["B"], SCENARIOS["C"]
    reuse, batch = C.session_reuse, C.batch_size
    var: Dict[str, ScenarioConfig] = {
        "B": B,
        "B+prévérif": replace(B, key="B+pv", edge_preverify=True),
        "B+session": replace(B, key="B+ss", session_reuse=reuse),
        "B+cache": replace(B, key="B+ca", pk_cache=True),
        "B+lots": replace(B, key="B+lo", batch_size=batch, priority_flush=True),
        "C": C,
        "C-prévérif": replace(C, key="C-pv", edge_preverify=False),
        "C-session": replace(C, key="C-ss", session_reuse=1),
        "C-cache": replace(C, key="C-ca", pk_cache=False),
        "C-lots": replace(C, key="C-lo", batch_size=1),
    }
    return [({"label": k}, base.with_scenario(v)) for k, v in var.items()]


def exp_kemsig(a, base):
    out = []
    for kem in ("ML-KEM-512", "ML-KEM-768", "ML-KEM-1024"):
        for sig in ("ML-DSA-44", "ML-DSA-65", "ML-DSA-87"):
            out.append(({"label": f"{kem}/{sig}", "kem": kem, "sig": sig},
                        replace(base, kem_alg=kem, sig_alg=sig).with_scenario(SCENARIOS["C"])))
    return out


def exp_alert(a, base):
    """Délai de l'alerte (dépassement de la limite) jusqu'au registre, pour chaque réseau et chaque scénario."""
    out = []
    wl = replace(base.workload, n_devices=min(base.workload.n_devices, 20), duration_s=60.0,
                 excursion_mean_interval_s=20.0)
    for net in ("6g_sim", "5g_iot", "nb_iot"):
        for k in "ABC":
            out.append(({"label": k, "net": net}, replace(base, network=net, workload=wl).with_scenario(SCENARIOS[k])))
    return out


def exp_attack(a, base):
    """Intensité croissante des attaques ciblées (masquer une alerte, fausse alarme, rejeu) : toutes doivent être rejetées."""
    out = []
    for p in ([0.0, 0.5, 1.0] if a.quick else [0.0, 0.25, 0.5, 0.75, 1.0]):
        wl = replace(base.workload, attack_p_alert=p, attack_p_near=p, invalid_rate=min(p, 0.2))
        for k in "ABC":
            out.append(({"label": k, "attack_p": p}, replace(base, workload=wl).with_scenario(SCENARIOS[k])))
    return out


EXPERIMENTS = {"main": exp_main, "load": exp_load, "network": exp_network, "loss": exp_loss,
               "devices": exp_devices, "devprof": exp_devprof, "ablation": exp_ablation, "alert": exp_alert,
               "attack": exp_attack, "kem_sig": exp_kemsig}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--experiment", default="main", choices=list(EXPERIMENTS) + ["all"])
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--devices", type=int, default=40, help="nombre d'appareils simulés")
    ap.add_argument("--duration", type=float, default=120.0, help="durée SIMULÉE en secondes")
    ap.add_argument("--network", default="6g_sim", choices=list(NETWORKS))
    ap.add_argument("--device-profile", default="pc", choices=list(DEVICE_PROFILES))
    ap.add_argument("--kem", default="ML-KEM-768", choices=["ML-KEM-512", "ML-KEM-768", "ML-KEM-1024"])
    ap.add_argument("--sig", default="ML-DSA-44", choices=["ML-DSA-44", "ML-DSA-65", "ML-DSA-87"])
    ap.add_argument("--backend", default="auto", choices=["auto", "pqcrypto", "oqs", "purepy"])
    ap.add_argument("--invalid-rate", type=float, default=0.02, help="proba d'attaque de fond sur une mesure normale")
    ap.add_argument("--attack-alert", type=float, default=0.5, help="proba d'attaque sur une ALERTE (masquer / rejeu)")
    ap.add_argument("--attack-near", type=float, default=0.3, help="proba d'attaque PROCHE DU SEUIL (fausse alarme)")
    ap.add_argument("--limit", type=float, default=35.0, help="limite de température (°C) : au-dessus = alerte")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="results")
    ap.add_argument("--quick", action="store_true", help="version réduite (3 répétitions, charge réduite)")
    ap.add_argument("--no-isolate", action="store_true", help="pas de processus séparé par exécution (plus rapide)")
    a = ap.parse_args()
    if a.quick:
        a.repeats, a.duration = min(a.repeats, 3), min(a.duration, 40.0)
    from pq6g.suites import SLOW_BACKEND_WARNING, get_pq_backend
    be = get_pq_backend(a.backend)
    print(f"Moteur ML-KEM/ML-DSA : {be.name}")
    if be.name != "oqs":
        print(SLOW_BACKEND_WARNING.format(n=be.name))
    base = base_cfg(a)
    names = list(EXPERIMENTS) if a.experiment == "all" else [a.experiment]
    for n in names:
        execute(n, EXPERIMENTS[n](a, base), a.repeats, a.out, not a.no_isolate)
    print("\nTerminé. Étape suivante :  python analyze.py")


if __name__ == "__main__":
    mp.freeze_support()
    main()
