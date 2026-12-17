# Résultats PQ-6G (généré par analyze.py)

## Résultats principaux (médiane de 3 répétitions ; 40 appareils, réseau `6g_sim`, facteur appareil ×1)

| Métrique | A classique | B PQ sans edge | C PQ avec edge |
|---|---:|---:|---:|
| ALERTE : délai dépassement → acceptation par le registre (1re alerte), médiane (ms) | 1.75 | 5.85 | 1.90 |
| ALERTE : délai dépassement → registre (1re alerte), 95e percentile (ms) | 2.73 | 6.97 | 3.11 |
| ALERTE : délai dépassement → registre (1re alerte), pire cas (ms) | 2.76 | 7.03 | 3.12 |
| ALERTE : délai dépassement → bloc scellé (1re alerte), médiane (ms) | 1.90 | 5.98 | 2.07 |
| ALERTE : délai vers le registre (toutes les alertes), 95e percentile (ms) | 2.80 | 7.08 | 3.19 |
| ALERTE : part des alertes livrées à la blockchain (doit être 1) | 1.000 | 1.000 | 1.000 |
| Nombre d'alertes générées | 49 | 49 | 49 |
| Attaques ciblées (sur alerte ou proche du seuil) | 20 | 20 | 20 |
| … dont rejetées | 20 | 20 | 20 |
| Latence jusqu'à l'acceptation par le registre, médiane (ms) | 21.7 | 5.8 | 21.9 |
| Latence jusqu'à l'acceptation, 95e percentile (ms) | 22.7 | 6.9 | 23.1 |
| Latence bout en bout jusqu'au bloc scellé, médiane (ms) | 135.7 | 122.4 | 137.0 |
| Latence bout en bout jusqu'au bloc scellé, 95e percentile (ms) | 271.9 | 256.0 | 272.1 |
| Ouverture de session (bout en bout), médiane (ms) | 3.52 | 3.91 | 3.89 |
| Ouverture de session, 95e percentile (ms) | 3.79 | 4.09 | 4.07 |
| Nombre de sessions ouvertes | 40 | 799 | 40 |
| Signature d'une transaction (mesurée sur ce PC), médiane (ms) | 0.029 | 0.057 | 0.055 |
| Traitement d'une trame par l'edge (déchiffrement + pré-vérification), médiane (ms) | 0.073 | 0.007 | 0.037 |
| Vérification par le registre, médiane (ms) | 0.064 | 0.034 | 0.029 |
| Débit de transactions validées (tx/s) | 20.00 | 20.01 | 20.00 |
| Utilisation CPU de l'edge | 0.0019 | 0.0032 | 0.0010 |
| Utilisation CPU du registre | 0.0020 | 0.0014 | 0.0012 |
| CPU appareil par transaction (mis à l'échelle) (ms) | 0.053 | 0.245 | 0.079 |
| Objets crypto résidents dans l'appareil (octets) | 226 | 5 248 | 5 248 |
| Tampons crypto transitoires (KEM + signature) (octets) | 258 | 7 124 | 7 124 |
| Mémoire du processus de simulation (pic RSS hors imports, PAS la RAM d'un MCU) (Mo) | 1.6 | 8.5 | 6.1 |
| Octets radio montants par transaction (octets) | 234 | 6 463 | 2 868 |
| Octets radio descendants par transaction (octets) | 10 | 3 690 | 186 |
| Octets radio totaux par transaction (octets) | 245 | 10 152 | 3 055 |
| Paquets radio par transaction (paquets) | 1.10 | 9.01 | 3.31 |
| Retransmissions par transaction (paquets) | 0.003 | 0.013 | 0.005 |
| Octets edge→registre par transaction (octets) | 210 | 4 207 | 2 628 |
| Croissance du registre par transaction (octets) | 185 | 3 037 | 3 018 |
| Audit complet de la chaîne (s) | 0.065 | 0.032 | 0.031 |
| Part des transactions invalides rejetées dès l'edge | 1.00 | 0.00 | 1.00 |
| Transactions invalides ACCEPTÉES (doit être 0) | 0 | 0 | 0 |
| Transactions valides rejetées à tort (doit être 0) | 0.0000 | 0.0000 | 0.0000 |
| Énergie appareil par transaction (MODÈLE) (mJ) | 0.125 | 4.178 | 1.489 |

## Comparaisons (variation relative des médianes)

**A → C : coût de la migration post-quantique, avec la même aide de l'edge.**  **B → C : apport réel de l'edge** (négatif = amélioration pour les coûts).

| Métrique | A | C | A→C | B | C | B→C |
|---|---:|---:|---:|---:|---:|---:|
| ALERTE : délai dépassement → acceptation par le registre (1re alerte), médiane | 1.75 | 1.90 | +8.4 % | 5.85 | 1.90 | -67.5 % |
| ALERTE : délai dépassement → registre (1re alerte), 95e percentile | 2.73 | 3.11 | +13.8 % | 6.97 | 3.11 | -55.4 % |
| ALERTE : délai dépassement → bloc scellé (1re alerte), médiane | 1.90 | 2.07 | +9.1 % | 5.98 | 2.07 | -65.3 % |
| Latence jusqu'à l'acceptation par le registre, médiane | 21.7 | 21.9 | +0.8 % | 5.8 | 21.9 | +279.2 % |
| Latence jusqu'à l'acceptation, 95e percentile | 22.7 | 23.1 | +1.7 % | 6.9 | 23.1 | +233.0 % |
| Latence bout en bout jusqu'au bloc scellé, médiane | 135.7 | 137.0 | +1.0 % | 122.4 | 137.0 | +11.9 % |
| Ouverture de session (bout en bout), médiane | 3.52 | 3.89 | +10.5 % | 3.91 | 3.89 | -0.4 % |
| Débit de transactions validées | 20.00 | 20.00 | -0.0 % | 20.01 | 20.00 | -0.0 % |
| CPU appareil par transaction (mis à l'échelle) | 0.053 | 0.079 | +49.4 % | 0.245 | 0.079 | -67.7 % |
| Octets radio totaux par transaction | 245 | 3 055 | +1148.9 % | 10 152 | 3 055 | -69.9 % |
| Paquets radio par transaction | 1.10 | 3.31 | +199.8 % | 9.01 | 3.31 | -63.3 % |
| Octets edge→registre par transaction | 210 | 2 628 | +1151.9 % | 4 207 | 2 628 | -37.5 % |
| Croissance du registre par transaction | 185 | 3 018 | +1534.4 % | 3 037 | 3 018 | -0.6 % |
| Énergie appareil par transaction (MODÈLE) | 0.125 | 1.489 | +1089.2 % | 4.178 | 1.489 | -64.4 % |
| Audit complet de la chaîne | 0.065 | 0.031 | -52.8 % | 0.032 | 0.031 | -3.2 % |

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
| A | 1.0 | 20.10 | 25.3 | 0.0028 | 0.0021 | 0.0000 |
| A | 10.0 | 200.15 | 21.7 | 0.0178 | 0.0176 | 0.0000 |
| A | 50.0 | 980.14 | 13.1 | 0.0797 | 0.0725 | 0.0000 |
| A | 200.0 | 3 948.19 | 4.7 | 0.3409 | 0.3135 | 0.0000 |
| A | 1000.0 | 7 764.90 | 140.1 | 0.8829 | 0.7249 | 0.0000 |
| B | 1.0 | 20.09 | 7.0 | 0.0030 | 0.0015 | 0.0000 |
| B | 10.0 | 200.07 | 7.0 | 0.0316 | 0.0134 | 0.0000 |
| B | 50.0 | 994.14 | 6.2 | 0.1655 | 0.0495 | 0.0000 |
| B | 200.0 | 3 962.17 | 12.8 | 0.6734 | 0.1991 | 0.0000 |
| B | 1000.0 | 5 254.73 | 475.6 | 0.9064 | 0.2718 | 0.0000 |
| C | 1.0 | 20.10 | 25.8 | 0.0016 | 0.0014 | 0.0000 |
| C | 10.0 | 200.15 | 22.0 | 0.0096 | 0.0118 | 0.0000 |
| C | 50.0 | 980.12 | 13.5 | 0.0448 | 0.0412 | 0.0000 |
| C | 200.0 | 3 950.80 | 5.0 | 0.1936 | 0.1749 | 0.0000 |
| C | 1000.0 | 19 428.17 | 10.8 | 0.8807 | 0.8484 | 0.0000 |

## Profils réseau

| label | net | Latence jusqu'à l'acceptation par le registre p50 (ms) | Paquets radio par transaction (paquets) | Retransmissions par transaction (paquets) | Ouverture de session (bout en bout) p50 (ms) |
|---|---|---|---|---|---|
| A | 5g_iot | 30.8 | 1.28 | 0.010 | 21.82 |
| A | 6g_sim | 21.7 | 1.27 | 0.003 | 3.62 |
| A | lora_like | 475.9 | 1.32 | 0.057 | 867.12 |
| A | nb_iot | 130.3 | 1.29 | 0.023 | 216.96 |
| B | 5g_iot | 40.1 | 9.10 | 0.100 | 27.30 |
| B | 6g_sim | 5.8 | 9.02 | 0.017 | 3.94 |
| B | lora_like | 82 977.5 | 51.66 | 2.663 | 15 844.47 |
| B | nb_iot | 1 593.6 | 9.19 | 0.190 | 1 156.27 |
| C | 5g_iot | 32.8 | 3.84 | 0.043 | 27.29 |
| C | 6g_sim | 21.9 | 3.81 | 0.010 | 3.89 |
| C | lora_like | 34 411.3 | 18.77 | 0.970 | 15 818.39 |
| C | nb_iot | 457.2 | 3.88 | 0.077 | 1 156.24 |

## Pertes de paquets

| label | loss | Latence jusqu'à l'acceptation par le registre p50 (ms) | Latence jusqu'à l'acceptation p95 (ms) | Retransmissions par transaction (paquets) |
|---|---|---|---|---|
| A | 0.0 | 21.7 | 21.7 | 0.000 |
| A | 0.01 | 21.7 | 21.7 | 0.010 |
| A | 0.03 | 21.7 | 22.7 | 0.033 |
| A | 0.05 | 21.7 | 22.7 | 0.052 |
| A | 0.1 | 21.7 | 26.7 | 0.114 |
| B | 0.0 | 5.8 | 6.9 | 0.000 |
| B | 0.01 | 5.8 | 10.9 | 0.094 |
| B | 0.03 | 5.8 | 11.1 | 0.282 |
| B | 0.05 | 5.9 | 16.0 | 0.476 |
| B | 0.1 | 10.9 | 21.0 | 1.013 |
| C | 0.0 | 21.9 | 22.0 | 0.000 |
| C | 0.01 | 21.9 | 23.1 | 0.033 |
| C | 0.03 | 21.9 | 26.9 | 0.099 |
| C | 0.05 | 21.9 | 27.0 | 0.163 |
| C | 0.1 | 21.9 | 27.0 | 0.345 |

## Nombre d'appareils

| label | n | Latence jusqu'à l'acceptation par le registre p50 (ms) | Latence jusqu'à l'acceptation p95 (ms) | Débit de transactions validées (tx/s) | Utilisation CPU de l'edge | Utilisation CPU du registre |
|---|---|---|---|---|---|---|
| A | 10.0 | 21.7 | 22.7 | 5.02 | 0.0005 | 0.0006 |
| A | 40.0 | 21.7 | 21.7 | 19.99 | 0.0017 | 0.0019 |
| A | 100.0 | 20.4 | 21.7 | 49.96 | 0.0045 | 0.0043 |
| A | 200.0 | 15.5 | 21.7 | 99.94 | 0.0091 | 0.0083 |
| B | 10.0 | 5.8 | 7.0 | 5.02 | 0.0008 | 0.0006 |
| B | 40.0 | 5.8 | 7.0 | 20.00 | 0.0034 | 0.0015 |
| B | 100.0 | 5.8 | 7.0 | 50.00 | 0.0081 | 0.0031 |
| B | 200.0 | 5.8 | 7.0 | 99.90 | 0.0161 | 0.0059 |
| C | 10.0 | 21.9 | 23.1 | 5.02 | 0.0003 | 0.0005 |
| C | 40.0 | 21.9 | 22.0 | 19.99 | 0.0010 | 0.0013 |
| C | 100.0 | 20.6 | 22.0 | 49.96 | 0.0026 | 0.0028 |
| C | 200.0 | 15.8 | 22.0 | 99.94 | 0.0050 | 0.0052 |

## Profils d'appareil (hypothèses de ralentissement, à calibrer)

| label | profile | Latence jusqu'à l'acceptation par le registre p50 (ms) | CPU appareil par transaction (mis à l'échelle) (ms) | Énergie appareil par transaction (MODÈLE) (mJ) |
|---|---|---|---|---|
| A | mcu_like | 23.7 | 2.408 | 0.355 |
| A | pc | 21.7 | 0.041 | 0.119 |
| A | rpi_like | 21.9 | 0.320 | 0.147 |
| B | mcu_like | 21.8 | 17.358 | 5.889 |
| B | pc | 5.8 | 0.257 | 4.178 |
| B | rpi_like | 7.5 | 2.046 | 4.357 |
| C | mcu_like | 25.3 | 5.010 | 1.888 |
| C | pc | 21.9 | 0.080 | 1.394 |
| C | rpi_like | 22.2 | 0.627 | 1.449 |

## Ablation : apport isolé de chaque mécanisme de l'edge

| label | Latence jusqu'à l'acceptation par le registre p50 (ms) | Octets radio totaux par transaction (octets) | Octets edge→registre par transaction (octets) | Nombre de sessions ouvertes | Rejet précoce (part) | CPU appareil par transaction (mis à l'échelle) (ms) |
|---|---|---|---|---|---|---|
| B | 5.8 | 10 148 | 4 199 | 2 401 | 0.00 | 0.259 |
| B+cache | 4.8 | 10 148 | 2 736 | 2 401 | 0.00 | 0.258 |
| B+lots | 25.8 | 10 148 | 4 178 | 2 401 | 0.00 | 0.260 |
| B+prévérif | 6.8 | 10 148 | 5 628 | 2 401 | 1.00 | 0.257 |
| B+session | 1.8 | 2 804 | 2 736 | 40 | 0.00 | 0.078 |
| C | 21.9 | 2 804 | 2 580 | 40 | 1.00 | 0.079 |
| C-cache | 22.9 | 2 804 | 4 148 | 40 | 1.00 | 0.079 |
| C-lots | 1.9 | 2 804 | 2 596 | 40 | 1.00 | 0.078 |
| C-prévérif | 21.8 | 2 804 | 2 715 | 40 | 0.00 | 0.080 |
| C-session | 24.8 | 10 148 | 2 580 | 2 401 | 1.00 | 0.258 |

## Niveaux de sécurité ML-KEM / ML-DSA (scénario C)

| label | Octets radio totaux par transaction (octets) | Croissance du registre par transaction (octets) | Latence jusqu'à l'acceptation par le registre p50 (ms) | Signature d'une transaction (mesurée sur ce PC) p50 (ms) |
|---|---|---|---|---|
| ML-KEM-1024/ML-DSA-44 | 2 820 | 3 049 | 21.9 | 0.057 |
| ML-KEM-1024/ML-DSA-65 | 3 740 | 4 125 | 22.0 | 0.083 |
| ML-KEM-1024/ML-DSA-87 | 5 154 | 5 725 | 22.1 | 0.096 |
| ML-KEM-512/ML-DSA-44 | 2 792 | 3 046 | 21.9 | 0.059 |
| ML-KEM-512/ML-DSA-65 | 3 714 | 4 125 | 22.0 | 0.083 |
| ML-KEM-512/ML-DSA-87 | 5 126 | 5 725 | 22.2 | 0.098 |
| ML-KEM-768/ML-DSA-44 | 2 804 | 3 046 | 21.9 | 0.059 |
| ML-KEM-768/ML-DSA-65 | 3 725 | 4 128 | 22.0 | 0.082 |
| ML-KEM-768/ML-DSA-87 | 5 138 | 5 725 | 22.1 | 0.095 |

## Délai de l'ALERTE (dépassement de la limite) selon le réseau

| label | net | Alerte→registre p50 | Alerte→registre p95 | Alerte→registre pire cas | Alerte→bloc p50 | Alertes livrées (part) | Alertes |
|---|---|---|---|---|---|---|---|
| A | 5g_iot | 11.07 | 21.08 | 21.14 | 11.28 | 1.000 | 119 |
| A | 6g_sim | 1.77 | 2.77 | 2.79 | 1.89 | 1.000 | 119 |
| A | nb_iot | 110.11 | 219.91 | 219.94 | 110.22 | 1.000 | 119 |
| B | 5g_iot | 46.14 | 52.38 | 73.56 | 46.27 | 1.000 | 119 |
| B | 6g_sim | 5.92 | 7.08 | 7.12 | 6.05 | 1.000 | 119 |
| B | nb_iot | 2 029.43 | 2 447.78 | 2 933.83 | 2 029.54 | 1.000 | 119 |
| C | 5g_iot | 12.92 | 24.98 | 46.34 | 13.03 | 1.000 | 119 |
| C | 6g_sim | 1.96 | 3.14 | 3.19 | 2.05 | 1.000 | 119 |
| C | nb_iot | 437.03 | 873.75 | 1 270.59 | 437.14 | 1.000 | 119 |

## Attaques ciblées d'intensité croissante (masquer une alerte, fausse alarme, rejeu)

| label | attack_p | Attaques ciblées | Attaques ciblées rejetées | Invalides acceptées (doit être 0) | Alertes livrées (part) | Alerte→registre p50 | Rejet précoce (part) |
|---|---|---|---|---|---|---|---|
| A | 0.0 | 0 | 0 | 0 | 1.000 | 1.71 | 0.00 |
| A | 0.25 | 43 | 43 | 0 | 1.000 | 1.71 | 1.00 |
| A | 0.5 | 86 | 86 | 0 | 1.000 | 1.79 | 1.00 |
| A | 0.75 | 144 | 144 | 0 | 1.000 | 2.72 | 1.00 |
| A | 1.0 | 198 | 198 | 0 | 1.000 | 2.71 | 1.00 |
| B | 0.0 | 0 | 0 | 0 | 1.000 | 5.80 | 0.00 |
| B | 0.25 | 43 | 43 | 0 | 1.000 | 5.84 | 0.00 |
| B | 0.5 | 86 | 86 | 0 | 1.000 | 5.89 | 0.00 |
| B | 0.75 | 144 | 144 | 0 | 1.000 | 6.98 | 0.00 |
| B | 1.0 | 198 | 198 | 0 | 1.000 | 6.98 | 0.00 |
| C | 0.0 | 0 | 0 | 0 | 1.000 | 1.88 | 0.00 |
| C | 0.25 | 43 | 43 | 0 | 1.000 | 1.91 | 1.00 |
| C | 0.5 | 86 | 86 | 0 | 1.000 | 1.96 | 1.00 |
| C | 0.75 | 144 | 144 | 0 | 1.000 | 3.07 | 1.00 |
| C | 1.0 | 198 | 198 | 0 | 1.000 | 3.10 | 1.00 |
