"""
Scénario applicatif UNIQUE : usine stockant des matières sensibles / inflammables.

Chaque appareil est un capteur (ESP32 « virtuel ») de température et d'humidité d'une zone de stockage.
  * Fonctionnement normal : la température fluctue autour d'une valeur de base, bien sous la limite.
  * Excursion : de temps en temps la température monte (rampe), DÉPASSE la limite pendant quelques secondes,
    puis redescend. Pendant le dépassement le capteur envoie une transaction « alert » PRIORITAIRE.
  * Chaque événement porte un niveau de risque, utilisé pour cibler les attaques :
        'alert'  : T > limite          (dépassement réel : l'attaquant veut le MASQUER)
        'near'   : limite - marge <= T <= limite (proche du seuil : l'attaquant veut provoquer une FAUSSE alarme)
        'normal' : le reste
Les valeurs sont générées par un modèle aléatoire (graine fixe) : ce sont des données synthétiques, pas des mesures.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Dict, List

from .config import WorkloadConfig

KIND = "factory_sensor"


@dataclass
class Event:
    t: float                  # instant de génération (s, temps simulé)
    kind: str                 # 'telemetry' | 'alert'
    payload: Dict[str, Any]   # {"T": température °C, "H": humidité %, "al": 1 si dépassement}
    priority: bool            # True pour une alerte
    risk: str                 # 'alert' | 'near' | 'normal'
    first_alert: bool = False  # première alerte d'un dépassement = instant de détection


def device_events(w: WorkloadConfig, rng: random.Random) -> List[Event]:
    """Événements d'UN capteur sur toute la durée simulée."""
    period = w.period_s / w.rate_scale
    # --- planification des excursions (dépassements), sans chevauchement
    episodes = []                                     # (début_rampe, début_dépassement, fin_dépassement, fin_retour)
    t = rng.expovariate(1.0 / w.excursion_mean_interval_s)
    while t < w.duration_s:
        ramp_start = t
        cross = ramp_start + w.ramp_s
        over_end = cross + w.excursion_duration_s
        back_end = over_end + w.ramp_s
        episodes.append((ramp_start, cross, over_end, back_end))
        t = back_end + rng.expovariate(1.0 / w.excursion_mean_interval_s)
    base = w.t_base + rng.uniform(-1.5, 1.5)
    hum = rng.uniform(40.0, 60.0)
    events: List[Event] = []
    t = rng.uniform(0, period)                        # phase aléatoire : évite la synchronisation artificielle
    prev_alert = False
    while t < w.duration_s:
        T = base + rng.gauss(0, 0.25)
        for (rs, cr, oe, be) in episodes:
            if rs <= t < cr:                          # montée vers la limite
                T = base + (w.t_limit - base + 0.5) * (t - rs) / (cr - rs) + rng.gauss(0, 0.1)
            elif cr <= t < oe:                        # dépassement
                T = w.t_limit + 1.0 + rng.uniform(0, 3.0)
            elif oe <= t < be:                        # retour à la normale
                T = base + (w.t_limit + 1.0 - base) * (1 - (t - oe) / (be - oe))
        T = round(T, 1)
        hum = min(95.0, max(10.0, hum + rng.uniform(-0.8, 0.8)))
        over = T > w.t_limit
        if over:
            risk = "alert"
        elif T >= w.t_limit - w.near_margin:
            risk = "near"
        else:
            risk = "normal"
        events.append(Event(t, "alert" if over else "telemetry",
                            {"T": T, "H": round(hum, 1), "al": int(over)},
                            over, risk, first_alert=over and not prev_alert))
        prev_alert = over
        t += period * rng.uniform(0.95, 1.05)
    return events
