"""
Journal détaillé d'une simulation « usine » : UNE ligne par transaction (légitime ou falsifiée).

Pour chaque événement on voit : le capteur, T (°C), H (%), le niveau de risque (alert / near / normal),
le type (telemetry / alert / forged), l'attaque injectée (si c'est une transaction falsifiée),
la signature (8 premiers octets en hexa), le résultat (committed = écrit dans le registre, rejected_edge, rejected_ledger), la raison du rejet,
et les délais (génération -> edge -> registre -> bloc scellé).

Usage (dans ~/pq6g_project, venv activé) :
    python trace_run.py                       # scénarios A, B, C, 6g_sim, 6 capteurs, 40 s
    python trace_run.py --scenario C --network nb_iot --duration 60 --devices 10
Sorties : results/trace_A.csv, trace_B.csv, trace_C.csv + un résumé affiché à l'écran.
"""
import argparse
import csv
import os

from pq6g.config import DEVICE_PROFILES, SCENARIOS, RunConfig, WorkloadConfig
from pq6g.simulator import Simulation

COLS = ["id", "dev", "t_gen_s", "tkind", "T", "H", "risk", "attack", "sig", "status", "reason",
        "t_edge_ms", "t_accept_ms", "t_commit_ms", "block"]


def one(label, a):
    wl = WorkloadConfig(n_devices=a.devices, duration_s=a.duration, t_limit=a.limit,
                        attack_p_alert=a.attack_alert, attack_p_near=a.attack_near,
                        invalid_rate=a.invalid_rate, excursion_mean_interval_s=a.excursion_interval)
    cfg = RunConfig(SCENARIOS[label], wl, network=a.network, device_factor=DEVICE_PROFILES[a.device_profile],
                    backend=a.backend, seed=a.seed)
    sim = Simulation(cfg)
    summ = sim.run()
    ms = lambda r, k: round((r[k] - r["t_gen"]) * 1e3, 3) if k in r else ""   # noqa: E731
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, f"trace_{label}.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in sim.records:
            w.writerow({"id": r["id"], "dev": r["dev"], "t_gen_s": round(r["t_gen"], 3), "tkind": r["tkind"],
                        "T": r.get("T"), "H": r.get("H"), "risk": r["risk"], "attack": r["inj"] or "",
                        "sig": r.get("sig", ""),
                        "status": r["status"], "reason": r["reason"], "t_edge_ms": ms(r, "t_edge"),
                        "t_accept_ms": ms(r, "t_accept"), "t_commit_ms": ms(r, "t_commit"),
                        "block": r.get("block", "")})
    R = sim.records
    legit = [r for r in R if r["inj"] is None]
    forged = [r for r in R if r["inj"] is not None]
    print(f"\n=== Scénario {label} : {SCENARIOS[label].label} ===")
    print(f"  transactions légitimes : {len(legit)} (dont alertes : {sum(r['tkind'] == 'alert' for r in legit)})"
          f" -> écrites au registre : {sum(r['status'] == 'committed' for r in legit)}")
    print(f"  transactions falsifiées : {len(forged)} -> rejetées : "
          f"{sum(r['status'].startswith('rejected') for r in forged)}   ACCEPTÉES (doit être 0) : "
          f"{sum(r['status'] in ('accepted', 'committed') for r in forged)}")
    for lab in sorted({r['inj'] for r in forged}):
        sub = [r for r in forged if r["inj"] == lab]
        why = sorted({r["reason"] for r in sub})
        print(f"    - {lab:14s}: {len(sub):3d} tentatives, rejetées {sum(r['status'].startswith('rejected') for r in sub):3d}"
              f"  (raisons : {', '.join(why)})")
    print(f"  chaîne de blocs valide : {summ['chain_valid']}  ({summ.get('chain_msg', '')})")
    print(f"  délai alerte -> registre (1re alerte, médiane) : {summ['alert_first_commit_p50_ms']:.2f} ms")
    print(f"  fichier détaillé : {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", default="ABC", help="A, B, C ou plusieurs (ex. ABC)")
    ap.add_argument("--network", default="6g_sim")
    ap.add_argument("--devices", type=int, default=6)
    ap.add_argument("--duration", type=float, default=40.0)
    ap.add_argument("--limit", type=float, default=35.0)
    ap.add_argument("--attack-alert", type=float, default=0.5)
    ap.add_argument("--attack-near", type=float, default=0.3)
    ap.add_argument("--invalid-rate", type=float, default=0.02)
    ap.add_argument("--excursion-interval", type=float, default=15.0)
    ap.add_argument("--device-profile", default="pc", choices=list(DEVICE_PROFILES))
    ap.add_argument("--backend", default="auto")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    for lab in a.scenario.upper():
        one(lab, a)


if __name__ == "__main__":
    main()
