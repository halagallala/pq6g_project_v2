# Résultats PQ-6G (généré par analyze.py)

## Résultats principaux (médiane de 5 répétitions ; 40 appareils, réseau `6g_sim`, facteur appareil ×1)

| Métrique | A classique | B PQ sans edge | C PQ avec edge |
|---|---:|---:|---:|
| ALERTE : délai dépassement → acceptation par le registre (1re alerte), médiane (ms) | 1.93 | 6.43 | 2.06 |
| ALERTE : délai dépassement → registre (1re alerte), 95e percentile (ms) | 2.87 | 7.21 | 3.24 |
| ALERTE : délai dépassement → registre (1re alerte), pire cas (ms) | 3.14 | 7.32 | 3.43 |
| ALERTE : délai dépassement → bloc scellé (1re alerte), médiane (ms) | 2.15 | 6.79 | 2.26 |
| ALERTE : délai vers le registre (toutes les alertes), 95e percentile (ms) | 2.94 | 7.28 | 3.26 |
| ALERTE : part des alertes livrées à la blockchain (doit être 1) | 1.000 | 1.000 | 1.000 |
| Nombre d'alertes générées | 172 | 172 | 172 |
| Attaques ciblées (sur alerte ou proche du seuil) | 83 | 83 | 83 |
| … dont rejetées | 83 | 83 | 83 |
| Latence jusqu'à l'acceptation par le registre, médiane (ms) | 21.7 | 5.9 | 21.9 |
| Latence jusqu'à l'acceptation, 95e percentile (ms) | 21.9 | 7.1 | 22.1 |
| Latence bout en bout jusqu'au bloc scellé, médiane (ms) | 128.5 | 119.6 | 129.1 |
| Latence bout en bout jusqu'au bloc scellé, 95e percentile (ms) | 272.0 | 256.1 | 272.2 |
| Ouverture de session (bout en bout), médiane (ms) | 3.72 | 4.02 | 4.04 |
| Ouverture de session, 95e percentile (ms) | 3.92 | 4.27 | 4.25 |
| Nombre de sessions ouvertes | 40 | 2 401 | 40 |
| Signature d'une transaction (mesurée sur ce PC), médiane (ms) | 0.037 | 0.079 | 0.078 |
| Traitement d'une trame par l'edge (déchiffrement + pré-vérification), médiane (ms) | 0.098 | 0.010 | 0.051 |
| Vérification par le registre, médiane (ms) | 0.087 | 0.047 | 0.040 |
| Débit de transactions validées (tx/s) | 19.99 | 19.99 | 19.99 |
| Utilisation CPU de l'edge | 0.0024 | 0.0043 | 0.0013 |
| Utilisation CPU du registre | 0.0026 | 0.0019 | 0.0018 |
| CPU appareil par transaction (mis à l'échelle) (ms) | 0.056 | 0.335 | 0.104 |
| Objets crypto résidents dans l'appareil (octets) | 226 | 5 248 | 5 248 |
| Tampons crypto transitoires (KEM + signature) (octets) | 258 | 7 124 | 7 124 |
| Mémoire du processus de simulation (pic RSS hors imports, PAS la RAM d'un MCU) (Mo) | 4.4 | 20.9 | 13.7 |
| Octets radio montants par transaction (octets) | 228 | 6 461 | 2 743 |
| Octets radio descendants par transaction (octets) | 3 | 3 686 | 61 |
| Octets radio totaux par transaction (octets) | 231 | 10 148 | 2 804 |
| Paquets radio par transaction (paquets) | 1.04 | 9.01 | 3.10 |
| Retransmissions par transaction (paquets) | 0.002 | 0.009 | 0.005 |
| Octets edge→registre par transaction (octets) | 203 | 4 199 | 2 580 |
| Croissance du registre par transaction (octets) | 187 | 3 071 | 3 046 |
| Audit complet de la chaîne (s) | 0.262 | 0.120 | 0.118 |
| Part des transactions invalides rejetées dès l'edge | 1.00 | 0.00 | 1.00 |
| Transactions invalides ACCEPTÉES (doit être 0) | 0 | 0 | 0 |
| Transactions valides rejetées à tort (doit être 0) | 0.0000 | 0.0000 | 0.0000 |
| Énergie appareil par transaction (MODÈLE) (mJ) | 0.120 | 4.187 | 1.397 |

## Comparaisons (variation relative des médianes)

**A → C : coût de la migration post-quantique, avec la même aide de l'edge.**  **B → C : apport réel de l'edge** (négatif = amélioration pour les coûts).

| Métrique | A | C | A→C | B | C | B→C |
|---|---:|---:|---:|---:|---:|---:|
| ALERTE : délai dépassement → acceptation par le registre (1re alerte), médiane | 1.93 | 2.06 | +6.3 % | 6.43 | 2.06 | -68.0 % |
| ALERTE : délai dépassement → registre (1re alerte), 95e percentile | 2.87 | 3.24 | +12.6 % | 7.21 | 3.24 | -55.1 % |
| ALERTE : délai dépassement → bloc scellé (1re alerte), médiane | 2.15 | 2.26 | +5.0 % | 6.79 | 2.26 | -66.8 % |
| Latence jusqu'à l'acceptation par le registre, médiane | 21.7 | 21.9 | +0.7 % | 5.9 | 21.9 | +270.3 % |
| Latence jusqu'à l'acceptation, 95e percentile | 21.9 | 22.1 | +0.9 % | 7.1 | 22.1 | +212.5 % |
| Latence bout en bout jusqu'au bloc scellé, médiane | 128.5 | 129.1 | +0.5 % | 119.6 | 129.1 | +7.9 % |
| Ouverture de session (bout en bout), médiane | 3.72 | 4.04 | +8.6 % | 4.02 | 4.04 | +0.6 % |
| Débit de transactions validées | 19.99 | 19.99 | -0.0 % | 19.99 | 19.99 | -0.0 % |
| CPU appareil par transaction (mis à l'échelle) | 0.056 | 0.104 | +87.3 % | 0.335 | 0.104 | -68.9 % |
| Octets radio totaux par transaction | 231 | 2 804 | +1113.7 % | 10 148 | 2 804 | -72.4 % |
| Paquets radio par transaction | 1.04 | 3.10 | +199.8 % | 9.01 | 3.10 | -65.5 % |
| Octets edge→registre par transaction | 203 | 2 580 | +1170.2 % | 4 199 | 2 580 | -38.6 % |
| Croissance du registre par transaction | 187 | 3 046 | +1527.6 % | 3 071 | 3 046 | -0.8 % |
| Énergie appareil par transaction (MODÈLE) | 0.120 | 1.397 | +1062.3 % | 4.187 | 1.397 | -66.6 % |
| Audit complet de la chaîne | 0.262 | 0.118 | -54.9 % | 0.120 | 0.118 | -1.1 % |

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

| label | rate_scale | Débit de transactions validées (tx/s) | Latence jusqu'à l'acceptation (ms) | Utilisation CPU de l'edge | Utilisation CPU du registre |
|---|---|---|---|---|---|
| A | 1.0 | 20.10 | 25.6 | 0.0038 | 0.0028 |
| A | 10.0 | 200.15 | 21.8 | 0.0244 | 0.0250 |
| A | 1000.0 | 7 648.15 | 227.9 | 0.8347 | 0.7614 |
| A | 200.0 | 3 938.94 | 4.8 | 0.4223 | 0.3892 |
| A | 50.0 | 980.32 | 13.2 | 0.1063 | 0.0985 |
| B | 1.0 | 20.09 | 7.2 | 0.0043 | 0.0022 |
| B | 10.0 | 200.06 | 7.2 | 0.0429 | 0.0188 |
| B | 1000.0 | 3 947.35 | 632.4 | 0.8437 | 0.2490 |
| B | 200.0 | 3 953.37 | 13.1 | 0.8289 | 0.2427 |
| B | 50.0 | 993.86 | 6.6 | 0.2104 | 0.0623 |
| C | 1.0 | 20.10 | 26.0 | 0.0022 | 0.0019 |
| C | 10.0 | 200.14 | 22.1 | 0.0134 | 0.0155 |
| C | 1000.0 | 14 599.91 | 36.0 | 0.8814 | 0.8105 |
| C | 200.0 | 3 947.13 | 5.0 | 0.2292 | 0.2149 |
| C | 50.0 | 980.34 | 13.4 | 0.0571 | 0.0528 |

## Profils réseau

| label | net | Latence jusqu'à l'acceptation par le registre (ms) | Paquets radio par transaction (paquets) | Retransmissions par transaction (paquets) | Ouverture de session (bout en bout) (ms) |
|---|---|---|---|---|---|
| A | 5g_iot | 30.9 | 1.28 | 0.010 | 22.06 |
| A | 6g_sim | 21.7 | 1.27 | 0.003 | 3.68 |
| A | lora_like | 476.0 | 1.32 | 0.057 | 867.27 |
| A | nb_iot | 130.3 | 1.29 | 0.023 | 217.13 |
| B | 5g_iot | 40.2 | 9.10 | 0.100 | 27.41 |
| B | 6g_sim | 5.9 | 9.02 | 0.017 | 4.03 |
| B | lora_like | 82 977.9 | 51.66 | 2.663 | 15 844.57 |
| B | nb_iot | 1 593.7 | 9.19 | 0.190 | 1 156.37 |
| C | 5g_iot | 32.9 | 3.84 | 0.043 | 27.53 |
| C | 6g_sim | 21.9 | 3.81 | 0.010 | 4.04 |
| C | lora_like | 34 411.7 | 18.77 | 0.970 | 15 818.29 |
| C | nb_iot | 457.3 | 3.88 | 0.077 | 1 156.39 |

## Pertes de paquets

| label | loss | Latence jusqu'à l'acceptation par le registre (ms) | Latence jusqu'à l'acceptation (ms) | Retransmissions par transaction (paquets) |
|---|---|---|---|---|
| A | 0.0 | 21.7 | 21.9 | 0.000 |
| A | 0.01 | 21.7 | 22.0 | 0.010 |
| A | 0.03 | 21.7 | 22.8 | 0.033 |
| A | 0.05 | 21.8 | 22.9 | 0.052 |
| A | 0.1 | 21.7 | 26.8 | 0.114 |
| B | 0.0 | 5.9 | 7.1 | 0.000 |
| B | 0.01 | 5.9 | 11.0 | 0.094 |
| B | 0.03 | 6.0 | 11.5 | 0.282 |
| B | 0.05 | 6.2 | 16.1 | 0.476 |
| B | 0.1 | 11.0 | 21.2 | 1.013 |
| C | 0.0 | 21.9 | 22.2 | 0.000 |
| C | 0.01 | 21.9 | 23.1 | 0.033 |
| C | 0.03 | 21.9 | 27.0 | 0.099 |
| C | 0.05 | 21.9 | 27.0 | 0.163 |
| C | 0.1 | 21.9 | 27.1 | 0.345 |

## Nombre d'appareils

| label | n | Latence jusqu'à l'acceptation par le registre (ms) | Latence jusqu'à l'acceptation (ms) | Débit de transactions validées (tx/s) | Utilisation CPU de l'edge | Utilisation CPU du registre |
|---|---|---|---|---|---|---|
| A | 10.0 | 21.7 | 22.8 | 5.02 | 0.0006 | 0.0009 |
| A | 100.0 | 20.5 | 21.9 | 49.96 | 0.0065 | 0.0062 |
| A | 200.0 | 15.7 | 21.9 | 99.84 | 0.0132 | 0.0120 |
| A | 40.0 | 21.7 | 22.2 | 19.96 | 0.0025 | 0.0027 |
| B | 10.0 | 5.9 | 7.1 | 5.02 | 0.0011 | 0.0007 |
| B | 100.0 | 5.9 | 7.1 | 50.04 | 0.0111 | 0.0043 |
| B | 200.0 | 5.9 | 7.1 | 99.90 | 0.0215 | 0.0077 |
| B | 40.0 | 6.0 | 7.1 | 20.00 | 0.0048 | 0.0021 |
| C | 10.0 | 21.9 | 23.1 | 5.02 | 0.0003 | 0.0006 |
| C | 100.0 | 20.7 | 22.2 | 49.96 | 0.0036 | 0.0038 |
| C | 200.0 | 15.8 | 22.1 | 99.93 | 0.0067 | 0.0067 |
| C | 40.0 | 21.9 | 22.3 | 19.99 | 0.0014 | 0.0018 |

## Profils d'appareil (hypothèses de ralentissement, à calibrer)

| label | profile | Latence jusqu'à l'acceptation par le registre (ms) | CPU appareil par transaction (mis à l'échelle) (ms) | Énergie appareil par transaction (MODÈLE) (mJ) |
|---|---|---|---|---|
| A | mcu_like | 24.2 | 3.224 | 0.437 |
| A | pc | 21.7 | 0.055 | 0.120 |
| A | rpi_like | 22.0 | 0.426 | 0.157 |
| B | mcu_like | 24.6 | 20.327 | 6.186 |
| B | pc | 5.9 | 0.338 | 4.187 |
| B | rpi_like | 8.2 | 2.687 | 4.422 |
| C | mcu_like | 26.1 | 6.012 | 1.988 |
| C | pc | 21.9 | 0.104 | 1.397 |
| C | rpi_like | 22.4 | 0.831 | 1.470 |

## Ablation : apport isolé de chaque mécanisme de l'edge

| label | Latence jusqu'à l'acceptation par le registre (ms) | Octets radio totaux par transaction (octets) | Octets edge→registre par transaction (octets) | Nombre de sessions ouvertes | Rejet précoce (part) | CPU appareil par transaction (mis à l'échelle) (ms) |
|---|---|---|---|---|---|---|
| B | 5.9 | 10 148 | 4 199 | 2 401 | 0.00 | 0.338 |
| B+cache | 4.9 | 10 148 | 2 736 | 2 401 | 0.00 | 0.335 |
| B+lots | 25.9 | 10 148 | 4 178 | 2 401 | 0.00 | 0.343 |
| B+prévérif | 7.0 | 10 148 | 5 628 | 2 401 | 1.00 | 0.338 |
| B+session | 1.9 | 2 804 | 2 736 | 40 | 0.00 | 0.104 |
| C | 21.9 | 2 804 | 2 580 | 40 | 1.00 | 0.154 |
| C-cache | 22.9 | 2 804 | 4 148 | 40 | 1.00 | 0.113 |
| C-lots | 1.9 | 2 804 | 2 596 | 40 | 1.00 | 0.115 |
| C-prévérif | 21.9 | 2 804 | 2 715 | 40 | 0.00 | 0.120 |
| C-session | 24.9 | 10 148 | 2 580 | 2 401 | 1.00 | 0.367 |

## Niveaux de sécurité ML-KEM / ML-DSA (scénario C)

| label | Octets radio totaux par transaction (octets) | Croissance du registre par transaction (octets) | Latence jusqu'à l'acceptation par le registre (ms) | Signature d'une transaction (mesurée sur ce PC) (ms) |
|---|---|---|---|---|
| ML-KEM-1024/ML-DSA-44 | 2 820 | 3 046 | 21.9 | 0.078 |
| ML-KEM-1024/ML-DSA-65 | 3 740 | 4 125 | 22.0 | 0.110 |
| ML-KEM-1024/ML-DSA-87 | 5 154 | 5 729 | 22.2 | 0.127 |
| ML-KEM-512/ML-DSA-44 | 2 792 | 3 046 | 21.9 | 0.078 |
| ML-KEM-512/ML-DSA-65 | 3 714 | 4 128 | 22.0 | 0.109 |
| ML-KEM-512/ML-DSA-87 | 5 126 | 5 725 | 22.2 | 0.128 |
| ML-KEM-768/ML-DSA-44 | 2 804 | 3 049 | 21.9 | 0.078 |
| ML-KEM-768/ML-DSA-65 | 3 725 | 4 123 | 22.0 | 0.107 |
| ML-KEM-768/ML-DSA-87 | 5 138 | 5 729 | 22.2 | 0.125 |

## Délai de l'ALERTE (dépassement de la limite) selon le réseau

| label | net | Alerte→registre p50 | Alerte→registre p95 | Alerte→registre pire cas | Alerte→bloc p50 | Alertes livrées (part) | Alertes |
|---|---|---|---|---|---|---|---|
| A | 5g_iot | 11.09 | 21.15 | 21.80 | 11.31 | 1.000 | 119 |
| A | 6g_sim | 1.84 | 2.84 | 2.91 | 2.05 | 1.000 | 119 |
| A | nb_iot | 110.16 | 220.00 | 220.20 | 110.30 | 1.000 | 119 |
| B | 5g_iot | 46.52 | 52.66 | 73.84 | 46.71 | 1.000 | 119 |
| B | 6g_sim | 6.39 | 7.27 | 7.54 | 6.67 | 1.000 | 119 |
| B | nb_iot | 2 029.57 | 2 448.59 | 2 933.99 | 2 029.72 | 1.000 | 119 |
| C | 5g_iot | 12.99 | 25.06 | 46.37 | 13.22 | 1.000 | 119 |
| C | 6g_sim | 2.07 | 3.24 | 3.24 | 2.35 | 1.000 | 119 |
| C | nb_iot | 437.07 | 873.84 | 1 270.63 | 437.33 | 1.000 | 119 |

## Attaques ciblées d'intensité croissante (masquer une alerte, fausse alarme, rejeu)

| label | attack_p | Attaques ciblées | Attaques ciblées rejetées | Invalides acceptées (doit être 0) | Alertes livrées (part) | Alerte→registre p50 | Rejet précoce (part) |
|---|---|---|---|---|---|---|---|
| A | 0.0 | 0 | 0 | 0 | 1.000 | 1.76 | 0.00 |
| A | 0.25 | 43 | 43 | 0 | 1.000 | 1.83 | 1.00 |
| A | 0.5 | 86 | 86 | 0 | 1.000 | 2.08 | 1.00 |
| A | 0.75 | 144 | 144 | 0 | 1.000 | 2.76 | 1.00 |
| A | 1.0 | 198 | 198 | 0 | 1.000 | 2.77 | 1.00 |
| B | 0.0 | 0 | 0 | 0 | 1.000 | 5.91 | 0.00 |
| B | 0.25 | 43 | 43 | 0 | 1.000 | 5.97 | 0.00 |
| B | 0.5 | 86 | 86 | 0 | 1.000 | 6.09 | 0.00 |
| B | 0.75 | 144 | 144 | 0 | 1.000 | 7.08 | 0.00 |
| B | 1.0 | 198 | 198 | 0 | 1.000 | 7.13 | 0.00 |
| C | 0.0 | 0 | 0 | 0 | 1.000 | 1.93 | 0.00 |
| C | 0.25 | 43 | 43 | 0 | 1.000 | 1.97 | 1.00 |
| C | 0.5 | 86 | 86 | 0 | 1.000 | 2.07 | 1.00 |
| C | 0.75 | 144 | 144 | 0 | 1.000 | 3.11 | 1.00 |
| C | 1.0 | 198 | 198 | 0 | 1.000 | 3.14 | 1.00 |
