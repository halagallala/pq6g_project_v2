# Résultats PQ-6G (généré par analyze.py)

## Résultats principaux (médiane de 5 répétitions ; 40 appareils, réseau `6g_sim`, facteur appareil ×1)

| Métrique | A classique | B PQ sans edge | C PQ avec edge |
|---|---:|---:|---:|
| ALERTE : délai dépassement → acceptation par le registre (1re alerte), médiane (ms) | 1.77 | 25.64 | 8.85 |
| ALERTE : délai dépassement → registre (1re alerte), 95e percentile (ms) | 2.78 | 30.88 | 9.56 |
| ALERTE : délai dépassement → registre (1re alerte), pire cas (ms) | 2.79 | 35.32 | 11.30 |
| ALERTE : délai dépassement → bloc scellé (1re alerte), médiane (ms) | 1.91 | 31.95 | 15.29 |
| ALERTE : délai vers le registre (toutes les alertes), 95e percentile (ms) | 2.78 | 31.65 | 9.61 |
| ALERTE : part des alertes livrées à la blockchain (doit être 1) | 1.000 | 1.000 | 1.000 |
| Nombre d'alertes générées | 172 | 172 | 172 |
| Attaques ciblées (sur alerte ou proche du seuil) | 83 | 83 | 83 |
| … dont rejetées | 83 | 83 | 83 |
| Latence jusqu'à l'acceptation par le registre, médiane (ms) | 21.7 | 24.6 | 28.1 |
| Latence jusqu'à l'acceptation, 95e percentile (ms) | 21.7 | 30.7 | 29.2 |
| Latence bout en bout jusqu'au bloc scellé, médiane (ms) | 128.4 | 146.9 | 141.4 |
| Latence bout en bout jusqu'au bloc scellé, 95e percentile (ms) | 271.9 | 281.2 | 284.6 |
| Ouverture de session (bout en bout), médiane (ms) | 3.58 | 16.50 | 16.54 |
| Ouverture de session, 95e percentile (ms) | 3.63 | 21.12 | 21.11 |
| Nombre de sessions ouvertes | 40 | 2 401 | 40 |
| Signature d'une transaction (mesurée sur ce PC), médiane (ms) | 0.032 | 6.122 | 6.115 |
| Traitement d'une trame par l'edge (déchiffrement + pré-vérification), médiane (ms) | 0.077 | 0.013 | 0.133 |
| Vérification par le registre, médiane (ms) | 0.067 | 0.135 | 0.119 |
| Débit de transactions validées (tx/s) | 19.99 | 19.98 | 19.98 |
| Utilisation CPU de l'edge | 0.0017 | 0.1289 | 0.0051 |
| Utilisation CPU du registre | 0.0019 | 0.0313 | 0.0295 |
| CPU appareil par transaction (mis à l'échelle) (ms) | 0.043 | 12.674 | 6.278 |
| Objets crypto résidents dans l'appareil (octets) | 226 | 5 248 | 5 248 |
| Tampons crypto transitoires (KEM + signature) (octets) | 258 | 7 124 | 7 124 |
| Mémoire du processus de simulation (pic RSS hors imports, PAS la RAM d'un MCU) (Mo) | 5.9 | 21.2 | 13.6 |
| Octets radio montants par transaction (octets) | 228 | 6 461 | 2 743 |
| Octets radio descendants par transaction (octets) | 3 | 3 686 | 61 |
| Octets radio totaux par transaction (octets) | 231 | 10 148 | 2 804 |
| Paquets radio par transaction (paquets) | 1.04 | 9.01 | 3.10 |
| Retransmissions par transaction (paquets) | 0.002 | 0.009 | 0.005 |
| Octets edge→registre par transaction (octets) | 203 | 4 199 | 2 580 |
| Croissance du registre par transaction (octets) | 187 | 3 073 | 3 048 |
| Audit complet de la chaîne (s) | 0.198 | 0.362 | 0.357 |
| Part des transactions invalides rejetées dès l'edge | 1.00 | 0.00 | 1.00 |
| Transactions invalides ACCEPTÉES (doit être 0) | 0 | 0 | 0 |
| Transactions valides rejetées à tort (doit être 0) | 0.0000 | 0.0000 | 0.0000 |
| Énergie appareil par transaction (MODÈLE) (mJ) | 0.119 | 5.419 | 2.015 |

## Comparaisons (variation relative des médianes)

**A → C : coût de la migration post-quantique, avec la même aide de l'edge.**  **B → C : apport réel de l'edge** (négatif = amélioration pour les coûts).

| Métrique | A | C | A→C | B | C | B→C |
|---|---:|---:|---:|---:|---:|---:|
| ALERTE : délai dépassement → acceptation par le registre (1re alerte), médiane | 1.77 | 8.85 | +400.0 % | 25.64 | 8.85 | -65.5 % |
| ALERTE : délai dépassement → registre (1re alerte), 95e percentile | 2.78 | 9.56 | +243.9 % | 30.88 | 9.56 | -69.0 % |
| ALERTE : délai dépassement → bloc scellé (1re alerte), médiane | 1.91 | 15.29 | +699.8 % | 31.95 | 15.29 | -52.1 % |
| Latence jusqu'à l'acceptation par le registre, médiane | 21.7 | 28.1 | +29.5 % | 24.6 | 28.1 | +14.2 % |
| Latence jusqu'à l'acceptation, 95e percentile | 21.7 | 29.2 | +34.3 % | 30.7 | 29.2 | -4.9 % |
| Latence bout en bout jusqu'au bloc scellé, médiane | 128.4 | 141.4 | +10.2 % | 146.9 | 141.4 | -3.7 % |
| Ouverture de session (bout en bout), médiane | 3.58 | 16.54 | +362.0 % | 16.50 | 16.54 | +0.3 % |
| Débit de transactions validées | 19.99 | 19.98 | -0.0 % | 19.98 | 19.98 | -0.0 % |
| CPU appareil par transaction (mis à l'échelle) | 0.043 | 6.278 | +14558.4 % | 12.674 | 6.278 | -50.5 % |
| Octets radio totaux par transaction | 231 | 2 804 | +1113.7 % | 10 148 | 2 804 | -72.4 % |
| Paquets radio par transaction | 1.04 | 3.10 | +199.8 % | 9.01 | 3.10 | -65.5 % |
| Octets edge→registre par transaction | 203 | 2 580 | +1170.4 % | 4 199 | 2 580 | -38.6 % |
| Croissance du registre par transaction | 187 | 3 048 | +1528.9 % | 3 073 | 3 048 | -0.8 % |
| Énergie appareil par transaction (MODÈLE) | 0.119 | 2.015 | +1594.2 % | 5.419 | 2.015 | -62.8 % |
| Audit complet de la chaîne | 0.198 | 0.357 | +80.8 % | 0.362 | 0.357 | -1.4 % |

## Différence de sécurité

| Propriété | A | B | C |
|---|---|---|---|
| Algorithme de signature | ECDSA P-256 | ML-DSA-44 (FIPS 204) | ML-DSA-44 (FIPS 204) |
| Échange de clés | ECDH P-256 | ML-KEM-768 (FIPS 203) | ML-KEM-768 (FIPS 203) |
| Chiffrement des données | AES-256-GCM | AES-256-GCM | AES-256-GCM |
| Résiste à un ordinateur quantique (Shor) | NON | OUI | OUI |
| « Harvest-now, decrypt-later » sur la session | EXPOSÉ | protégé | protégé |
| Falsification de signature d'appareil | possible après casse d'ECDSA | calculatoirement infaisable | calculatoirement infaisable |
| Rejet précoce des transactions invalides | oui (edge) | non (registre seul) | oui (edge) |
| Vérification indépendante par la blockchain | oui | oui | oui |


## Montée en charge (rate_scale = multiplicateur de fréquence d'émission)

| label | rate_scale | Débit de transactions validées (tx/s) | Latence jusqu'à l'acceptation p95 (ms) | Utilisation CPU de l'edge | Utilisation CPU du registre | Transactions valides rejetées à tort (doit être 0) |
|---|---|---|---|---|---|---|
| A | 1.0 | 20.10 | 25.3 | 0.0029 | 0.0022 | 0.0000 |
| A | 10.0 | 200.15 | 21.7 | 0.0188 | 0.0188 | 0.0000 |
| A | 50.0 | 980.40 | 13.1 | 0.0799 | 0.0719 | 0.0000 |
| A | 200.0 | 3 947.46 | 4.6 | 0.3189 | 0.2932 | 0.0000 |
| A | 1000.0 | 7 758.73 | 122.3 | 0.6364 | 0.5997 | 0.0000 |
| B | 1.0 | 20.04 | 30.5 | 0.1293 | 0.0413 | 0.0000 |
| B | 10.0 | 152.35 | 3 007.1 | 0.9866 | 0.2026 | 0.0000 |
| B | 50.0 | 151.82 | 21 382.4 | 0.9939 | 0.0482 | 0.0000 |
| B | 200.0 | 154.27 | 23 693.0 | 0.9982 | 0.0469 | 0.0000 |
| B | 1000.0 | 155.80 | 24 369.0 | 0.9966 | 0.0466 | 0.0000 |
| C | 1.0 | 20.08 | 44.8 | 0.0293 | 0.0404 | 0.0000 |
| C | 10.0 | 199.43 | 29.2 | 0.0565 | 0.2586 | 0.0000 |
| C | 50.0 | 933.92 | 110.6 | 0.1959 | 0.2553 | 0.0000 |
| C | 200.0 | 3 118.20 | 381.2 | 0.6386 | 0.7899 | 0.0000 |
| C | 1000.0 | 3 121.79 | 1 047.7 | 0.6622 | 0.7912 | 0.0000 |

## Profils réseau

| label | net | Latence jusqu'à l'acceptation par le registre p50 (ms) | Paquets radio par transaction (paquets) | Retransmissions par transaction (paquets) | Ouverture de session (bout en bout) p50 (ms) |
|---|---|---|---|---|---|
| A | 5g_iot | 30.9 | 1.28 | 0.010 | 21.88 |
| A | 6g_sim | 21.7 | 1.27 | 0.003 | 3.58 |
| A | lora_like | 475.9 | 1.32 | 0.057 | 867.15 |
| A | nb_iot | 130.3 | 1.29 | 0.023 | 217.03 |
| B | 5g_iot | 58.9 | 9.10 | 0.100 | 39.85 |
| B | 6g_sim | 24.6 | 9.02 | 0.017 | 16.46 |
| B | lora_like | 83 051.6 | 51.66 | 2.663 | 15 856.93 |
| B | nb_iot | 1 614.3 | 9.19 | 0.190 | 1 168.78 |
| C | 5g_iot | 39.0 | 3.84 | 0.043 | 39.91 |
| C | 6g_sim | 28.1 | 3.81 | 0.010 | 16.45 |
| C | lora_like | 34 449.5 | 18.77 | 0.970 | 15 830.90 |
| C | nb_iot | 463.5 | 3.88 | 0.077 | 1 168.87 |

## Pertes de paquets

| label | loss | Latence jusqu'à l'acceptation par le registre p50 (ms) | Latence jusqu'à l'acceptation p95 (ms) | Retransmissions par transaction (paquets) |
|---|---|---|---|---|
| A | 0.0 | 21.7 | 21.7 | 0.000 |
| A | 0.01 | 21.7 | 21.8 | 0.010 |
| A | 0.03 | 21.7 | 22.7 | 0.033 |
| A | 0.05 | 21.7 | 22.7 | 0.052 |
| A | 0.1 | 21.7 | 26.7 | 0.114 |
| B | 0.0 | 24.5 | 30.5 | 0.000 |
| B | 0.01 | 24.6 | 31.5 | 0.094 |
| B | 0.03 | 24.8 | 34.6 | 0.282 |
| B | 0.05 | 26.7 | 35.6 | 0.476 |
| B | 0.1 | 29.6 | 39.9 | 1.013 |
| C | 0.0 | 28.1 | 28.8 | 0.000 |
| C | 0.01 | 28.1 | 29.4 | 0.033 |
| C | 0.03 | 28.1 | 33.2 | 0.099 |
| C | 0.05 | 28.1 | 33.2 | 0.163 |
| C | 0.1 | 28.1 | 33.5 | 0.345 |

## Nombre d'appareils

| label | n | Latence jusqu'à l'acceptation par le registre p50 (ms) | Latence jusqu'à l'acceptation p95 (ms) | Débit de transactions validées (tx/s) | Utilisation CPU de l'edge | Utilisation CPU du registre |
|---|---|---|---|---|---|---|
| A | 10.0 | 21.7 | 22.7 | 5.02 | 0.0005 | 0.0006 |
| A | 40.0 | 21.7 | 21.8 | 19.99 | 0.0018 | 0.0020 |
| A | 100.0 | 20.4 | 21.7 | 49.96 | 0.0045 | 0.0043 |
| A | 200.0 | 15.5 | 21.7 | 99.94 | 0.0090 | 0.0082 |
| B | 10.0 | 24.6 | 26.9 | 5.02 | 0.0323 | 0.0162 |
| B | 40.0 | 24.5 | 30.5 | 19.96 | 0.1285 | 0.0308 |
| B | 100.0 | 25.8 | 37.6 | 49.98 | 0.3196 | 0.0477 |
| B | 200.0 | 33.8 | 59.8 | 99.83 | 0.6396 | 0.0762 |
| C | 10.0 | 28.2 | 30.0 | 5.02 | 0.0019 | 0.0162 |
| C | 40.0 | 28.1 | 29.4 | 19.96 | 0.0071 | 0.0298 |
| C | 100.0 | 27.7 | 29.3 | 49.95 | 0.0177 | 0.0454 |
| C | 200.0 | 22.5 | 29.1 | 99.74 | 0.0351 | 0.0711 |

## Profils d'appareil (hypothèses de ralentissement, à calibrer)

| label | profile | Latence jusqu'à l'acceptation par le registre p50 (ms) | CPU appareil par transaction (mis à l'échelle) (ms) | Énergie appareil par transaction (MODÈLE) (mJ) |
|---|---|---|---|---|
| A | mcu_like | 23.9 | 2.628 | 0.377 |
| A | pc | 21.7 | 0.044 | 0.119 |
| A | rpi_like | 22.0 | 0.345 | 0.149 |
| B | mcu_like | 767.5 | 757.778 | 79.930 |
| B | pc | 24.5 | 12.620 | 5.414 |
| B | rpi_like | 112.7 | 101.056 | 14.259 |
| C | mcu_like | 388.8 | 375.882 | 38.974 |
| C | pc | 28.1 | 6.266 | 2.013 |
| C | rpi_like | 71.0 | 50.211 | 6.408 |

## Ablation : apport isolé de chaque mécanisme de l'edge

| label | Latence jusqu'à l'acceptation par le registre p50 (ms) | Octets radio totaux par transaction (octets) | Octets edge→registre par transaction (octets) | Nombre de sessions ouvertes | Rejet précoce (part) | CPU appareil par transaction (mis à l'échelle) (ms) |
|---|---|---|---|---|---|---|
| B | 24.5 | 10 148 | 4 199 | 2 401 | 0.00 | 12.600 |
| B+cache | 23.6 | 10 148 | 2 736 | 2 401 | 0.00 | 12.659 |
| B+lots | 44.5 | 10 148 | 4 178 | 2 401 | 0.00 | 12.685 |
| B+prévérif | 25.6 | 10 148 | 5 628 | 2 401 | 1.00 | 12.609 |
| B+session | 8.0 | 2 804 | 2 736 | 40 | 0.00 | 6.261 |
| C | 28.1 | 2 804 | 2 580 | 40 | 1.00 | 6.298 |
| C-cache | 29.1 | 2 804 | 4 148 | 40 | 1.00 | 6.280 |
| C-lots | 8.1 | 2 804 | 2 596 | 40 | 1.00 | 6.259 |
| C-prévérif | 28.0 | 2 804 | 2 715 | 40 | 0.00 | 6.277 |
| C-session | 43.5 | 10 148 | 2 580 | 2 401 | 1.00 | 12.609 |

## Niveaux de sécurité ML-KEM / ML-DSA (scénario C)

| label | Octets radio totaux par transaction (octets) | Croissance du registre par transaction (octets) | Latence jusqu'à l'acceptation par le registre p50 (ms) | Signature d'une transaction (mesurée sur ce PC) p50 (ms) |
|---|---|---|---|---|
| ML-KEM-1024/ML-DSA-44 | 2 820 | 3 046 | 28.1 | 6.109 |
| ML-KEM-1024/ML-DSA-65 | 3 740 | 4 128 | 30.6 | 8.357 |
| ML-KEM-1024/ML-DSA-87 | 5 154 | 5 723 | 34.1 | 11.553 |
| ML-KEM-512/ML-DSA-44 | 2 792 | 3 046 | 28.1 | 6.115 |
| ML-KEM-512/ML-DSA-65 | 3 714 | 4 128 | 30.6 | 8.368 |
| ML-KEM-512/ML-DSA-87 | 5 126 | 5 723 | 34.1 | 11.572 |
| ML-KEM-768/ML-DSA-44 | 2 804 | 3 046 | 28.1 | 6.112 |
| ML-KEM-768/ML-DSA-65 | 3 725 | 4 130 | 30.6 | 8.363 |
| ML-KEM-768/ML-DSA-87 | 5 138 | 5 723 | 34.1 | 11.565 |

## Délai de l'ALERTE (dépassement de la limite) selon le réseau

| label | net | Alerte→registre p50 | Alerte→registre p95 | Alerte→registre pire cas | Alerte→bloc p50 | Alertes livrées (part) | Alertes |
|---|---|---|---|---|---|---|---|
| A | 5g_iot | 10.93 | 21.08 | 21.10 | 11.05 | 1.000 | 119 |
| A | 6g_sim | 1.77 | 2.76 | 2.78 | 1.90 | 1.000 | 119 |
| A | nb_iot | 110.08 | 219.92 | 219.96 | 110.20 | 1.000 | 119 |
| B | 5g_iot | 67.85 | 73.14 | 92.42 | 74.09 | 1.000 | 119 |
| B | 6g_sim | 24.80 | 26.48 | 28.50 | 31.14 | 1.000 | 119 |
| B | nb_iot | 2 048.34 | 2 485.25 | 2 972.68 | 2 054.66 | 1.000 | 119 |
| C | 5g_iot | 19.38 | 31.37 | 52.60 | 25.85 | 1.000 | 119 |
| C | 6g_sim | 8.44 | 9.47 | 9.78 | 14.72 | 1.000 | 119 |
| C | nb_iot | 443.80 | 880.04 | 1 276.83 | 450.06 | 1.000 | 119 |

## Attaques ciblées d'intensité croissante (masquer une alerte, fausse alarme, rejeu)

| label | attack_p | Attaques ciblées | Attaques ciblées rejetées | Invalides acceptées (doit être 0) | Alertes livrées (part) | Alerte→registre p50 | Rejet précoce (part) |
|---|---|---|---|---|---|---|---|
| A | 0.0 | 0 | 0 | 0 | 1.000 | 1.70 | 0.00 |
| A | 0.25 | 43 | 43 | 0 | 1.000 | 1.71 | 1.00 |
| A | 0.5 | 86 | 86 | 0 | 1.000 | 1.78 | 1.00 |
| A | 0.75 | 144 | 144 | 0 | 1.000 | 2.71 | 1.00 |
| A | 1.0 | 198 | 198 | 0 | 1.000 | 2.72 | 1.00 |
| B | 0.0 | 0 | 0 | 0 | 1.000 | 24.55 | 0.00 |
| B | 0.25 | 43 | 43 | 0 | 1.000 | 24.63 | 0.00 |
| B | 0.5 | 86 | 86 | 0 | 1.000 | 25.60 | 0.00 |
| B | 0.75 | 144 | 144 | 0 | 1.000 | 25.64 | 0.00 |
| B | 1.0 | 198 | 198 | 0 | 1.000 | 25.72 | 0.00 |
| C | 0.0 | 0 | 0 | 0 | 1.000 | 8.13 | 0.00 |
| C | 0.25 | 43 | 43 | 0 | 1.000 | 8.22 | 1.00 |
| C | 0.5 | 86 | 86 | 0 | 1.000 | 8.85 | 1.00 |
| C | 0.75 | 144 | 144 | 0 | 1.000 | 9.33 | 1.00 |
| C | 1.0 | 198 | 198 | 0 | 1.000 | 9.32 | 1.00 |
