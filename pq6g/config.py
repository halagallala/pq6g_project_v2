"""Paramètres des scénarios A/B/C, des réseaux simulés (6G…), des appareils et du modèle d'énergie."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Dict, Optional


# ----------------------------------------------------------------------------------------------- réseau
@dataclass(frozen=True)
class LinkProfile:
    name: str
    latency_s: float      # délai de propagation unidirectionnel
    bw_bps: float         # débit
    loss: float           # probabilité de perte PAR PAQUET
    mtu: int              # taille maximale d'un paquet (en-têtes compris)
    header: int = 48      # IPv6 (40) + UDP (8)


NETWORKS: Dict[str, LinkProfile] = {
    # liaison radio appareil <-> edge (valeurs d'HYPOTHÈSE, modifiables)
    "6g_sim":   LinkProfile("6g_sim",   0.001, 100e6, 0.001, 1280),
    "5g_iot":   LinkProfile("5g_iot",   0.010, 10e6,  0.01,  1280),
    "nb_iot":   LinkProfile("nb_iot",   0.080, 60e3,  0.02,  1280),
    "lora_like": LinkProfile("lora_like", 0.100, 5e3, 0.05,  255),
}
WIRED = LinkProfile("wired_edge_ledger", 0.0005, 1e9, 0.0, 1500)   # edge <-> registre (filaire, fiable)

# ------------------------------------------------------------------------------------------------ appareils
# Facteur multiplicatif appliqué au temps CPU MESURÉ sur votre PC pour imiter un appareil plus lent.
# ATTENTION : ce sont des hypothèses à calibrer avec des mesures réelles (ESP32 / Raspberry Pi), pas des mesures.
DEVICE_PROFILES: Dict[str, float] = {"pc": 1.0, "rpi_like": 8.0, "mcu_like": 60.0}


@dataclass(frozen=True)
class EnergyModel:
    """Modèle d'énergie simple. VALEURS PAR DÉFAUT = HYPOTHÈSES à remplacer par des mesures (wattmètre USB)."""
    p_cpu_w: float = 0.10             # puissance active du CPU de l'appareil (W)
    e_tx_j_per_byte: float = 0.5e-6   # énergie radio émission (J/octet)
    e_rx_j_per_byte: float = 0.25e-6  # énergie radio réception (J/octet)


# ------------------------------------------------------------------------------------------------ scénarios
@dataclass(frozen=True)
class ScenarioConfig:
    key: str
    label: str
    suite_kind: str                 # 'classic' (ECDSA/ECDH) ou 'pq' (ML-DSA/ML-KEM)
    edge_preverify: bool            # l'edge pré-vérifie la signature (rejet précoce)
    session_reuse: int              # nb max de transactions par session (1 = nouvelle session à chaque fois)
    pk_cache: bool                  # l'edge met en cache les clés publiques des appareils
    batch_size: int                 # taille des lots edge -> registre (1 = relais immédiat)
    batch_timeout_s: float = 0.02
    priority_flush: bool = True     # les transactions critiques (alarmes) vident le lot immédiatement


SCENARIOS: Dict[str, ScenarioConfig] = {
    "A": ScenarioConfig("A", "A : classique ECDSA/ECDH + edge", "classic", True, 100, True, 10),
    "B": ScenarioConfig("B", "B : post-quantique SANS aide de l'edge (relais)", "pq", False, 1, False, 1,
                        priority_flush=False),
    "C": ScenarioConfig("C", "C : post-quantique AVEC aide de l'edge", "pq", True, 100, True, 10),
}


@dataclass
class WorkloadConfig:
    """Usine : n capteurs température/humidité qui surveillent des matières sensibles (limite de température)."""
    n_devices: int = 40
    duration_s: float = 120.0                 # durée SIMULÉE (pas le temps réel d'exécution)
    rate_scale: float = 1.0                   # multiplie la fréquence de mesure de tous les capteurs
    period_s: float = 2.0                     # période de mesure normale d'un capteur
    t_base: float = 22.0                      # température de base (°C)
    t_limit: float = 35.0                     # LIMITE : au-dessus, alerte prioritaire
    near_margin: float = 2.0                  # marge « proche du seuil » (°C) ; zone ciblée par les attaques
    excursion_mean_interval_s: float = 120.0  # intervalle moyen entre deux dépassements d'un même capteur
    excursion_duration_s: float = 10.0        # durée d'un dépassement
    ramp_s: float = 6.0                       # durée de montée / descente de la température
    # --- attaques injectées (une transaction falsifiée est glissée JUSTE AVANT la transaction légitime) ---
    attack_p_alert: float = 0.5               # proba d'attaque sur une alerte  : masquer le dépassement / rejouer une valeur normale
    attack_p_near: float = 0.3                # proba d'attaque proche du seuil : fausse alarme
    invalid_rate: float = 0.02                # proba d'attaque de fond sur une mesure normale
    max_tx: Optional[int] = None


@dataclass
class RunConfig:
    scenario: ScenarioConfig
    workload: WorkloadConfig = field(default_factory=WorkloadConfig)
    network: object = "6g_sim"                 # nom d'un profil de NETWORKS ou un objet LinkProfile
    device_factor: float = 1.0
    kem_alg: str = "ML-KEM-768"
    sig_alg: str = "ML-DSA-44"
    backend: str = "auto"
    block_size: int = 50
    block_timeout_s: float = 0.25
    alert_fast_seal: bool = True              # le registre scelle aussitôt un bloc quand une alerte est admise (tous scénarios)
    validators: int = 1                       # >1 : validateurs supplémentaires (revérification parallèle du bloc)
    energy: EnergyModel = field(default_factory=EnergyModel)
    seed: int = 1

    def with_scenario(self, sc: ScenarioConfig) -> "RunConfig":
        return replace(self, scenario=sc)
