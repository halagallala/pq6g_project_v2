#!/usr/bin/env python
"""
Lit results/*.csv, produit :
    results/tables.md                      tableaux (médiane des répétitions) + comparaisons A↔C et B↔C
    results/table_<expérience>.csv         tableaux au format CSV
    results/figs/*.png                     graphiques pour l'article

    python analyze.py
"""
from __future__ import annotations

import argparse
import csv
import os
import statistics
from collections import defaultdict
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

COL = {"A": "#4C78A8", "B": "#F58518", "C": "#54A24B"}
NAME = {"A": "A classique", "B": "B PQ sans edge", "C": "C PQ avec edge"}

# (colonne CSV, intitulé, unité, décimales)
METRICS = [
    ("alert_first_accept_p50_ms", "ALERTE : délai dépassement → acceptation par le registre (1re alerte), médiane", "ms", 2),
    ("alert_first_accept_p95_ms", "ALERTE : délai dépassement → registre (1re alerte), 95e percentile", "ms", 2),
    ("alert_first_accept_max_ms", "ALERTE : délai dépassement → registre (1re alerte), pire cas", "ms", 2),
    ("alert_first_commit_p50_ms", "ALERTE : délai dépassement → bloc scellé (1re alerte), médiane", "ms", 2),
    ("alert_accept_p95_ms", "ALERTE : délai vers le registre (toutes les alertes), 95e percentile", "ms", 2),
    ("alert_delivery", "ALERTE : part des alertes livrées à la blockchain (doit être 1)", "", 3),
    ("alerts", "Nombre d'alertes générées", "", 0),
    ("att_critical", "Attaques ciblées (sur alerte ou proche du seuil)", "", 0),
    ("att_critical_rejected", "… dont rejetées", "", 0),
    ("lat_accept_p50_ms", "Latence jusqu'à l'acceptation par le registre, médiane", "ms", 1),
    ("lat_accept_p95_ms", "Latence jusqu'à l'acceptation, 95e percentile", "ms", 1),
    ("lat_e2e_p50_ms", "Latence bout en bout jusqu'au bloc scellé, médiane", "ms", 1),
    ("lat_e2e_p95_ms", "Latence bout en bout jusqu'au bloc scellé, 95e percentile", "ms", 1),
    ("handshake_e2e_p50_ms", "Ouverture de session (bout en bout), médiane", "ms", 2),
    ("handshake_e2e_p95_ms", "Ouverture de session, 95e percentile", "ms", 2),
    ("handshakes", "Nombre de sessions ouvertes", "", 0),
    ("pc_sign_p50_ms", "Signature d'une transaction (mesurée sur ce PC), médiane", "ms", 3),
    ("edge_frame_p50_ms", "Traitement d'une trame par l'edge (déchiffrement + pré-vérification), médiane", "ms", 3),
    ("ledger_admit_p50_ms", "Vérification par le registre, médiane", "ms", 3),
    ("throughput_tps", "Débit de transactions validées", "tx/s", 2),
    ("edge_util", "Utilisation CPU de l'edge", "", 4),
    ("ledger_util", "Utilisation CPU du registre", "", 4),
    ("dev_cpu_ms_per_tx", "CPU appareil par transaction (mis à l'échelle)", "ms", 3),
    ("dev_footprint_B", "Objets crypto résidents dans l'appareil", "octets", 0),
    ("dev_transient_B", "Tampons crypto transitoires (KEM + signature)", "octets", 0),
    ("rss_delta_mb", "Mémoire du processus de simulation (pic RSS hors imports, PAS la RAM d'un MCU)", "Mo", 1),
    ("radio_up_B_per_tx", "Octets radio montants par transaction", "octets", 0),
    ("radio_down_B_per_tx", "Octets radio descendants par transaction", "octets", 0),
    ("radio_total_B_per_tx", "Octets radio totaux par transaction", "octets", 0),
    ("radio_packets_per_tx", "Paquets radio par transaction", "paquets", 2),
    ("retx_per_tx", "Retransmissions par transaction", "paquets", 3),
    ("edge_ledger_B_per_tx", "Octets edge→registre par transaction", "octets", 0),
    ("ledger_growth_B_per_tx", "Croissance du registre par transaction", "octets", 0),
    ("chain_audit_s", "Audit complet de la chaîne", "s", 3),
    ("early_reject_share", "Part des transactions invalides rejetées dès l'edge", "", 2),
    ("invalid_accept", "Transactions invalides ACCEPTÉES (doit être 0)", "", 0),
    ("valid_reject_rate", "Transactions valides rejetées à tort (doit être 0)", "", 4),
    ("energy_dev_mJ_per_tx", "Énergie appareil par transaction (MODÈLE)", "mJ", 3),
]
M = {m[0]: m for m in METRICS}
SHORT = {"alert_first_accept_p50_ms": "Alerte→registre p50", "alert_first_accept_p95_ms": "Alerte→registre p95",
         "alert_first_accept_max_ms": "Alerte→registre pire cas", "alert_first_commit_p50_ms": "Alerte→bloc p50",
         "alert_accept_p95_ms": "Alerte→registre p95 (toutes)", "alert_delivery": "Alertes livrées (part)",
         "alerts": "Alertes", "att_critical": "Attaques ciblées", "att_critical_rejected": "Attaques ciblées rejetées",
         "invalid_accept": "Invalides acceptées (doit être 0)", "early_reject_share": "Rejet précoce (part)"}


def head(m):
    """Intitulé court d'une colonne : partie avant la virgule + statistique (p50 / p95 / …) pour lever l'ambiguïté."""
    if m in SHORT:
        return SHORT[m]
    base, _, stat = M[m][1].partition(",")
    stat = stat.strip()
    stat = {"médiane": "p50", "95e percentile": "p95"}.get(stat, stat)
    return f"{base} {stat}" if stat else base


def load(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    rows = []
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            for k, v in list(r.items()):
                try:
                    r[k] = float(v)
                except (TypeError, ValueError):
                    pass
            rows.append(r)
    return rows


def med(rows, key):
    v = [r[key] for r in rows if isinstance(r.get(key), float)]
    return statistics.median(v) if v else float("nan")


def iqr(rows, key):
    v = sorted(r[key] for r in rows if isinstance(r.get(key), float))
    if len(v) < 4:
        return (v[-1] - v[0]) if v else float("nan")
    q = statistics.quantiles(v, n=4)
    return q[2] - q[0]


def group(rows, *keys):
    g = defaultdict(list)
    for r in rows:
        g[tuple(r[k] for k in keys)].append(r)
    return g


def fmt(x, d):
    return "—" if x != x else f"{x:,.{d}f}".replace(",", " ")


def pct(new, old):
    return float("nan") if old == 0 or old != old or new != new else (new - old) / old * 100


# ------------------------------------------------------------------------------------------------ tableaux
def table_main(rows, out_md, out_dir):
    g = group(rows, "label")
    labels = [k for k in "ABC" if (k,) in g]
    if not labels:
        return
    reps = len(g[(labels[0],)])
    out_md.append(f"## Résultats principaux (médiane de {reps} répétitions ; {int(rows[0]['n_devices'])} appareils, "
                  f"réseau `{rows[0]['network']}`, facteur appareil ×{rows[0]['device_factor']:g})\n")
    out_md.append("| Métrique | " + " | ".join(NAME[k] for k in labels) + " |")
    out_md.append("|---|" + "---:|" * len(labels))
    csv_rows = [["metrique", "unite"] + [f"{k}_mediane" for k in labels] + [f"{k}_iqr" for k in labels]]
    for key, title, unit, d in METRICS:
        meds = [med(g[(k,)], key) for k in labels]
        out_md.append(f"| {title} ({unit}) |" if unit else f"| {title} |")
        out_md[-1] += " " + " | ".join(fmt(m, d) for m in meds) + " |"
        csv_rows.append([title, unit] + meds + [iqr(g[(k,)], key) for k in labels])
    with open(os.path.join(out_dir, "table_main.csv"), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(csv_rows)

    # comparaisons
    if all(k in labels for k in "ABC"):
        keys = ["alert_first_accept_p50_ms", "alert_first_accept_p95_ms", "alert_first_commit_p50_ms", "lat_accept_p50_ms", "lat_accept_p95_ms", "lat_e2e_p50_ms", "handshake_e2e_p50_ms", "throughput_tps",
                "dev_cpu_ms_per_tx", "radio_total_B_per_tx", "radio_packets_per_tx", "edge_ledger_B_per_tx",
                "ledger_growth_B_per_tx", "energy_dev_mJ_per_tx", "chain_audit_s"]
        a, b, c = (g[(k,)] for k in "ABC")
        out_md.append("\n## Comparaisons (variation relative des médianes)\n")
        out_md.append("**A → C : coût de la migration post-quantique, avec la même aide de l'edge.**  "
                      "**B → C : apport réel de l'edge** (négatif = amélioration pour les coûts).\n")
        out_md.append("| Métrique | A | C | A→C | B | C | B→C |")
        out_md.append("|---|---:|---:|---:|---:|---:|---:|")
        for key in keys:
            _, title, unit, d = M[key]
            ma, mb, mc = med(a, key), med(b, key), med(c, key)
            out_md.append(f"| {title} | {fmt(ma, d)} | {fmt(mc, d)} | {pct(mc, ma):+.1f} % | "
                          f"{fmt(mb, d)} | {fmt(mc, d)} | {pct(mc, mb):+.1f} % |")
        out_md.append("")
        sec = [("Algorithme de signature", "ECDSA P-256", "ML-DSA-44 (FIPS 204)", "ML-DSA-44 (FIPS 204)"),
               ("Échange de clés", "ECDH P-256", "ML-KEM-768 (FIPS 203)", "ML-KEM-768 (FIPS 203)"),
               ("Chiffrement des données", "AES-256-GCM", "AES-256-GCM", "AES-256-GCM"),
               ("Résiste à un ordinateur quantique (Shor)", "NON", "OUI", "OUI"),
               ("« Harvest-now, decrypt-later » sur la session", "EXPOSÉ", "protégé", "protégé"),
               ("Falsification de signature d'appareil", "possible après casse d'ECDSA", "calculatoirement infaisable", "calculatoirement infaisable"),
               ("Rejet précoce des transactions invalides", "oui (edge)", "non (registre seul)", "oui (edge)"),
               ("Vérification indépendante par la blockchain", "oui", "oui", "oui")]
        out_md.append("## Différence de sécurité\n")
        out_md.append("| Propriété | A | B | C |\n|---|---|---|---|")
        for r in sec:
            out_md.append("| " + " | ".join(r) + " |")
        out_md.append("")


def table_generic(name, rows, keys_group, metrics, title, out_md, out_dir):
    if not rows:
        return
    g = group(rows, *keys_group)
    out_md.append(f"\n## {title}\n")
    hdr = list(keys_group) + [head(m) + (f" ({M[m][2]})" if M[m][2] and m not in SHORT else "") for m in metrics]
    out_md.append("| " + " | ".join(hdr) + " |")
    out_md.append("|" + "---|" * len(hdr))
    csv_rows = [hdr]
    # tri numérique pour les nombres (1, 10, 50, 200, 1000), alphabétique pour le texte (A, B, C, 6g_sim…)
    for k in sorted(g, key=lambda t: tuple((0, x) if isinstance(x, float) else (1, str(x)) for x in t)):
        vals = [med(g[k], m) for m in metrics]
        out_md.append("| " + " | ".join(str(x) for x in k) + " | " + " | ".join(fmt(v, M[m][3]) for v, m in zip(vals, metrics)) + " |")
        csv_rows.append(list(k) + vals)
    with open(os.path.join(out_dir, f"table_{name}.csv"), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(csv_rows)


# ------------------------------------------------------------------------------------------------ figures
def savefig(fig, figs, name):
    fig.tight_layout()
    fig.savefig(os.path.join(figs, name), dpi=160)
    plt.close(fig)


def fig_main(rows, figs):
    g = group(rows, "label")
    labels = [k for k in "ABC" if (k,) in g]
    if not labels:
        return
    panels = [("alert_first_accept_p50_ms", "ALERTE → registre (médiane, ms)"),
              ("alert_first_commit_p50_ms", "ALERTE → bloc scellé (médiane, ms)"),
              ("radio_total_B_per_tx", "Octets radio / transaction"),
              ("ledger_growth_B_per_tx", "Croissance du registre (octets/tx)"),
              ("dev_cpu_ms_per_tx", "CPU appareil / transaction (ms)"),
              ("energy_dev_mJ_per_tx", "Énergie appareil / tx (mJ, modèle)")]
    fig, axs = plt.subplots(2, 3, figsize=(13, 7))
    for ax, (key, ttl) in zip(axs.flat, panels):
        vals = [med(g[(k,)], key) for k in labels]
        err = [iqr(g[(k,)], key) / 2 for k in labels]
        ax.bar(labels, vals, color=[COL[k] for k in labels], yerr=err, capsize=4)
        for i, v in enumerate(vals):
            ax.text(i, v, f"{v:,.1f}".replace(",", " "), ha="center", va="bottom", fontsize=8)
        ax.set_title(ttl, fontsize=10)
        ax.grid(axis="y", alpha=.3)
    fig.suptitle("Scénarios A (classique), B (PQ sans edge), C (PQ avec edge)")
    savefig(fig, figs, "fig_main.png")


def fig_lines(rows, xkey, xlabel, panels, figs, name, logx=False, logy=False):
    if not rows:
        return
    g = group(rows, "label", xkey)
    fig, axs = plt.subplots(1, len(panels), figsize=(5.2 * len(panels), 4))
    axs = [axs] if len(panels) == 1 else axs
    xs = sorted({k[1] for k in g})
    for ax, (key, ttl) in zip(axs, panels):
        for k in "ABC":
            ys = [med(g[(k, x)], key) if (k, x) in g else float("nan") for x in xs]
            ax.plot(xs, ys, "o-", color=COL[k], label=NAME[k])
        ax.set_xlabel(xlabel); ax.set_title(ttl, fontsize=10); ax.grid(alpha=.3)
        if logx: ax.set_xscale("log")
        if logy: ax.set_yscale("log")
        ax.legend(fontsize=8)
    savefig(fig, figs, name)


def fig_network(rows, figs):
    if not rows:
        return
    g = group(rows, "label", "net")
    nets = [n for n in ("6g_sim", "5g_iot", "nb_iot", "lora_like") if any(k[1] == n for k in g)]
    fig, axs = plt.subplots(1, 2, figsize=(11, 4))
    for ax, (key, ttl) in zip(axs, [("lat_accept_p50_ms", "Latence jusqu'au registre (médiane, ms, log)"),
                                     ("radio_packets_per_tx", "Paquets radio par transaction")]):
        w = 0.27
        for i, k in enumerate("ABC"):
            ax.bar([j + (i - 1) * w for j in range(len(nets))], [med(g[(k, n)], key) for n in nets], w,
                   color=COL[k], label=NAME[k])
        ax.set_xticks(range(len(nets))); ax.set_xticklabels(nets)
        ax.set_yscale("log"); ax.set_title(ttl, fontsize=10); ax.grid(axis="y", alpha=.3); ax.legend(fontsize=8)
    savefig(fig, figs, "fig_network.png")


def fig_alert(rows, figs):
    if not rows:
        return
    g = group(rows, "label", "net")
    nets = [n for n in ("6g_sim", "5g_iot", "nb_iot") if any(k[1] == n for k in g)]
    fig, axs = plt.subplots(1, 2, figsize=(11, 4))
    for ax, (key, ttl) in zip(axs, [("alert_first_accept_p50_ms", "ALERTE → registre, médiane (ms, log)"),
                                     ("alert_first_accept_p95_ms", "ALERTE → registre, 95e percentile (ms, log)")]):
        w = 0.27
        for i, k in enumerate("ABC"):
            ax.bar([j + (i - 1) * w for j in range(len(nets))], [med(g[(k, n)], key) for n in nets], w,
                   color=COL[k], label=NAME[k])
        ax.set_xticks(range(len(nets))); ax.set_xticklabels(nets)
        ax.set_yscale("log"); ax.set_title(ttl, fontsize=10); ax.grid(axis="y", alpha=.3); ax.legend(fontsize=8)
    savefig(fig, figs, "fig_alert.png")


def fig_devprof(rows, figs):
    if not rows:
        return
    g = group(rows, "label", "profile")
    profs = [p for p in ("pc", "rpi_like", "mcu_like") if any(k[1] == p for k in g)]
    fig, axs = plt.subplots(1, 2, figsize=(11, 4))
    for ax, (key, ttl) in zip(axs, [("lat_accept_p50_ms", "Latence jusqu'au registre (médiane, ms)"),
                                     ("energy_dev_mJ_per_tx", "Énergie appareil / tx (mJ, modèle)")]):
        w = 0.27
        for i, k in enumerate("ABC"):
            ax.bar([j + (i - 1) * w for j in range(len(profs))], [med(g[(k, p)], key) for p in profs], w,
                   color=COL[k], label=NAME[k])
        ax.set_xticks(range(len(profs))); ax.set_xticklabels(profs); ax.set_yscale("log")
        ax.set_title(ttl, fontsize=10); ax.grid(axis="y", alpha=.3); ax.legend(fontsize=8)
    savefig(fig, figs, "fig_device_profile.png")


def fig_ablation(rows, figs):
    if not rows:
        return
    g = group(rows, "label")
    order = [k for k in ("B", "B+prévérif", "B+session", "B+cache", "B+lots", "C-prévérif", "C-session", "C-cache",
                         "C-lots", "C") if (k,) in g]
    panels = [("alert_first_accept_p50_ms", "ALERTE → registre (ms)"), ("lat_accept_p50_ms", "Mesure normale → registre (ms)"),
              ("radio_total_B_per_tx", "Octets radio / tx"),
              ("edge_ledger_B_per_tx", "Octets edge→registre / tx"), ("early_reject_share", "Rejet précoce (part)")]
    fig, axs = plt.subplots(1, 5, figsize=(22, 4.6))
    for ax, (key, ttl) in zip(axs, panels):
        vals = [med(g[(k,)], key) for k in order]
        ax.barh(order, vals, color=["#F58518" if k.startswith("B") else "#54A24B" for k in order])
        ax.invert_yaxis(); ax.set_title(ttl, fontsize=10); ax.grid(axis="x", alpha=.3)
    fig.suptitle("Ablation : orange = B + un seul mécanisme ; vert = C moins un seul mécanisme")
    savefig(fig, figs, "fig_ablation.png")


def fig_kemsig(rows, figs):
    if not rows:
        return
    g = group(rows, "label")
    labs = sorted(k[0] for k in g)
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.6))
    for ax, (key, ttl) in zip(axs, [("radio_total_B_per_tx", "Octets radio / tx (scénario C)"),
                                     ("lat_accept_p50_ms", "Latence jusqu'au registre (ms)")]):
        ax.barh(labs, [med(g[(k,)], key) for k in labs], color="#54A24B")
        ax.invert_yaxis(); ax.set_title(ttl, fontsize=10); ax.grid(axis="x", alpha=.3)
    savefig(fig, figs, "fig_kem_sig.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="results")
    a = ap.parse_args()
    figs = os.path.join(a.dir, "figs")
    os.makedirs(figs, exist_ok=True)
    R = {n: load(os.path.join(a.dir, f"{n}.csv")) for n in
         ("main", "load", "network", "loss", "devices", "devprof", "ablation", "alert", "attack", "kem_sig")}
    md: List[str] = ["# Résultats PQ-6G (généré par analyze.py)\n"]
    if R["main"]:
        table_main(R["main"], md, a.dir); fig_main(R["main"], figs)
    table_generic("load", R["load"], ("label", "rate_scale"),
                  ["throughput_tps", "lat_accept_p95_ms", "edge_util", "ledger_util", "valid_reject_rate"],
                  "Montée en charge (rate_scale = multiplicateur de fréquence d'émission)", md, a.dir)
    fig_lines(R["load"], "rate_scale", "multiplicateur de charge",
              [("throughput_tps", "Débit validé (tx/s)"), ("lat_accept_p95_ms", "Latence p95 jusqu'au registre (ms)")],
              figs, "fig_load.png", logx=True, logy=True)
    table_generic("network", R["network"], ("label", "net"),
                  ["lat_accept_p50_ms", "radio_packets_per_tx", "retx_per_tx", "handshake_e2e_p50_ms"],
                  "Profils réseau", md, a.dir)
    fig_network(R["network"], figs)
    table_generic("loss", R["loss"], ("label", "loss"), ["lat_accept_p50_ms", "lat_accept_p95_ms", "retx_per_tx"],
                  "Pertes de paquets", md, a.dir)
    fig_lines(R["loss"], "loss", "probabilité de perte par paquet",
              [("lat_accept_p95_ms", "Latence p95 (ms)"), ("retx_per_tx", "Retransmissions / tx")], figs, "fig_loss.png")
    table_generic("devices", R["devices"], ("label", "n"), ["lat_accept_p50_ms", "lat_accept_p95_ms", "throughput_tps",
                                                           "edge_util", "ledger_util"],
                  "Nombre d'appareils", md, a.dir)
    fig_lines(R["devices"], "n", "nombre d'appareils",
              [("lat_accept_p95_ms", "Latence p95 (ms)"), ("edge_util", "Utilisation CPU edge")], figs, "fig_devices.png")
    table_generic("devprof", R["devprof"], ("label", "profile"),
                  ["lat_accept_p50_ms", "dev_cpu_ms_per_tx", "energy_dev_mJ_per_tx"],
                  "Profils d'appareil (hypothèses de ralentissement, à calibrer)", md, a.dir)
    fig_devprof(R["devprof"], figs)
    table_generic("ablation", R["ablation"], ("label",),
                  ["lat_accept_p50_ms", "radio_total_B_per_tx", "edge_ledger_B_per_tx", "handshakes",
                   "early_reject_share", "dev_cpu_ms_per_tx"],
                  "Ablation : apport isolé de chaque mécanisme de l'edge", md, a.dir)
    fig_ablation(R["ablation"], figs)
    table_generic("kem_sig", R["kem_sig"], ("label",),
                  ["radio_total_B_per_tx", "ledger_growth_B_per_tx", "lat_accept_p50_ms", "pc_sign_p50_ms"],
                  "Niveaux de sécurité ML-KEM / ML-DSA (scénario C)", md, a.dir)
    table_generic("alert", R["alert"], ("label", "net"),
                  ["alert_first_accept_p50_ms", "alert_first_accept_p95_ms", "alert_first_accept_max_ms",
                   "alert_first_commit_p50_ms", "alert_delivery", "alerts"],
                  "Délai de l'ALERTE (dépassement de la limite) selon le réseau", md, a.dir)
    fig_alert(R["alert"], figs)
    table_generic("attack", R["attack"], ("label", "attack_p"),
                  ["att_critical", "att_critical_rejected", "invalid_accept", "alert_delivery",
                   "alert_first_accept_p50_ms", "early_reject_share"],
                  "Attaques ciblées d'intensité croissante (masquer une alerte, fausse alarme, rejeu)", md, a.dir)
    fig_lines(R["attack"], "attack_p", "probabilité d'attaque sur alerte / proche du seuil",
              [("alert_first_accept_p50_ms", "ALERTE → registre, médiane (ms)"),
               ("att_critical_rejected", "Attaques critiques rejetées")], figs, "fig_attack.png")
    fig_kemsig(R["kem_sig"], figs)
    path = os.path.join(a.dir, "tables.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))
    print(f"\n-> {path}\n-> {figs}/*.png")


if __name__ == "__main__":
    main()
