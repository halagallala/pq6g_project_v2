# Résultats PQ-6G (généré par analyze.py)

## Résultats principaux (médiane de 5 répétitions ; 40 appareils, réseau `6g_sim`, facteur appareil ×1)

| Métrique | A classique | B PQ sans edge | C PQ avec edge |
|---|---:|---:|---:|
| Latence jusqu'à l'acceptation par le registre, médiane (ms) | 21.7 | 5.9 | 21.9 |
| Latence jusqu'à l'acceptation, 95e percentile (ms) | 21.9 | 6.3 | 22.1 |
| Latence bout en bout jusqu'au bloc scellé, médiane (ms) | 180.4 | 165.5 | 180.8 |
| Latence bout en bout jusqu'au bloc scellé, 95e percentile (ms) | 272.0 | 256.2 | 272.2 |
| Ouverture de session (bout en bout), médiane (ms) | 3.70 | 4.02 | 4.03 |
| Ouverture de session, 95e percentile (ms) | 3.84 | 4.32 | 4.30 |
| Nombre de sessions ouvertes | 47 | 1 821 | 47 |
| Signature d'une transaction (mesurée sur ce PC), médiane (ms) | 0.037 | 0.078 | 0.076 |
| Traitement d'une trame par l'edge (déchiffrement + pré-vérification), médiane (ms) | 0.098 | 0.009 | 0.050 |
| Vérification par le registre, médiane (ms) | 0.088 | 0.047 | 0.039 |
| Débit de transactions validées (tx/s) | 14.46 | 14.46 | 14.46 |
| Utilisation CPU de l'edge | 0.0017 | 0.0033 | 0.0010 |
| Utilisation CPU du registre | 0.0019 | 0.0014 | 0.0012 |
| CPU appareil par transaction (mis à l'échelle) (ms) | 0.061 | 0.363 | 0.113 |
| Objets crypto résidents dans l'appareil (octets) | 226 | 5 248 | 5 248 |
| Tampons crypto transitoires (KEM + signature) (octets) | 258 | 7 124 | 7 124 |
| Mémoire du processus de simulation (pic RSS hors imports, PAS la RAM d'un MCU) (Mo) | 3.2 | 16.2 | 10.6 |
| Octets radio montants par transaction (octets) | 238 | 6 776 | 2 917 |
| Octets radio descendants par transaction (octets) | 6 | 3 864 | 100 |
| Octets radio totaux par transaction (octets) | 244 | 10 640 | 3 033 |
| Paquets radio par transaction (paquets) | 1.11 | 9.45 | 3.33 |
| Retransmissions par transaction (paquets) | 0.002 | 0.011 | 0.004 |
| Octets edge→registre par transaction (octets) | 205 | 4 255 | 2 589 |
| Croissance du registre par transaction (octets) | 184 | 3 055 | 3 053 |
| Audit complet de la chaîne (s) | 0.192 | 0.082 | 0.090 |
| Part des transactions invalides rejetées dès l'edge | 1.00 | 0.00 | 1.00 |
| Transactions invalides ACCEPTÉES (doit être 0) | 0 | 0 | 0 |
| Transactions valides rejetées à tort (doit être 0) | 0.0000 | 0.0000 | 0.0000 |
| Énergie appareil par transaction (MODÈLE) (mJ) | 0.127 | 4.389 | 1.500 |

## Comparaisons (variation relative des médianes)

**A → C : coût de la migration post-quantique, avec la même aide de l'edge.**  **B → C : apport réel de l'edge** (négatif = amélioration pour les coûts).

| Métrique | A | C | A→C | B | C | B→C |
|---|---:|---:|---:|---:|---:|---:|
| Latence jusqu'à l'acceptation par le registre, médiane | 21.7 | 21.9 | +0.7 % | 5.9 | 21.9 | +270.4 % |
| Latence jusqu'à l'acceptation, 95e percentile | 21.9 | 22.1 | +1.0 % | 6.3 | 22.1 | +250.5 % |
| Latence bout en bout jusqu'au bloc scellé, médiane | 180.4 | 180.8 | +0.2 % | 165.5 | 180.8 | +9.2 % |
| Ouverture de session (bout en bout), médiane | 3.70 | 4.03 | +9.0 % | 4.02 | 4.03 | +0.3 % |
| Débit de transactions validées | 14.46 | 14.46 | -0.0 % | 14.46 | 14.46 | -0.0 % |
| CPU appareil par transaction (mis à l'échelle) | 0.061 | 0.113 | +84.0 % | 0.363 | 0.113 | -68.9 % |
| Octets radio totaux par transaction | 244 | 3 033 | +1143.2 % | 10 640 | 3 033 | -71.5 % |
| Paquets radio par transaction | 1.11 | 3.33 | +199.7 % | 9.45 | 3.33 | -64.7 % |
| Octets edge→registre par transaction | 205 | 2 589 | +1165.5 % | 4 255 | 2 589 | -39.2 % |
| Croissance du registre par transaction | 184 | 3 053 | +1555.1 % | 3 055 | 3 053 | -0.0 % |
| Énergie appareil par transaction (MODÈLE) | 0.127 | 1.500 | +1084.7 % | 4.389 | 1.500 | -65.8 % |
| Audit complet de la chaîne | 0.192 | 0.090 | -53.2 % | 0.082 | 0.090 | +9.7 % |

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
| A | 1.0 | 14.08 | 25.5 | 0.0026 | 0.0018 |
| A | 10.0 | 144.82 | 21.8 | 0.0168 | 0.0142 |
| A | 1000.0 | 7 254.78 | 170.6 | 0.8241 | 0.7170 |
| A | 200.0 | 2 488.74 | 5.7 | 0.2751 | 0.2439 |
| A | 50.0 | 703.24 | 16.6 | 0.0783 | 0.0691 |
| B | 1.0 | 14.13 | 6.4 | 0.0036 | 0.0014 |
| B | 10.0 | 144.22 | 6.3 | 0.0323 | 0.0093 |
| B | 1000.0 | 2 161.29 | 1 146.6 | 0.4946 | 0.1383 |
| B | 200.0 | 2 505.60 | 131.5 | 0.5571 | 0.1606 |
| B | 50.0 | 716.40 | 6.4 | 0.1595 | 0.0462 |
| C | 1.0 | 14.08 | 26.0 | 0.0016 | 0.0012 |
| C | 10.0 | 144.81 | 22.0 | 0.0095 | 0.0080 |
| C | 1000.0 | 7 380.72 | 97.0 | 0.4405 | 0.4063 |
| C | 200.0 | 2 497.80 | 6.2 | 0.1513 | 0.1332 |
| C | 50.0 | 703.23 | 16.9 | 0.0410 | 0.0364 |

## Profils réseau

| label | net | Latence jusqu'à l'acceptation par le registre (ms) | Paquets radio par transaction (paquets) | Retransmissions par transaction (paquets) | Ouverture de session (bout en bout) (ms) |
|---|---|---|---|---|---|
| A | 5g_iot | 30.9 | 1.31 | 0.014 | 22.01 |
| A | 6g_sim | 21.7 | 1.30 | 0.000 | 3.71 |
| A | lora_like | 467.9 | 1.37 | 0.069 | 867.27 |
| A | nb_iot | 129.7 | 1.32 | 0.025 | 217.15 |
| B | 5g_iot | 40.2 | 9.57 | 0.091 | 27.40 |
| B | 6g_sim | 5.9 | 9.49 | 0.017 | 4.03 |
| B | lora_like | 124 038.9 | 54.45 | 2.776 | 15 844.61 |
| B | nb_iot | 2 269.4 | 9.67 | 0.196 | 1 156.38 |
| C | 5g_iot | 32.8 | 3.94 | 0.045 | 27.41 |
| C | 6g_sim | 21.9 | 3.90 | 0.007 | 4.04 |
| C | lora_like | 42 897.7 | 19.06 | 0.964 | 15 818.66 |
| C | nb_iot | 456.6 | 3.99 | 0.085 | 1 156.39 |

## Pertes de paquets

| label | loss | Latence jusqu'à l'acceptation par le registre (ms) | Latence jusqu'à l'acceptation (ms) | Retransmissions par transaction (paquets) |
|---|---|---|---|---|
| A | 0.0 | 21.7 | 21.9 | 0.000 |
| A | 0.01 | 21.7 | 21.9 | 0.011 |
| A | 0.03 | 21.7 | 22.0 | 0.039 |
| A | 0.05 | 21.7 | 25.5 | 0.063 |
| A | 0.1 | 21.7 | 26.8 | 0.130 |
| B | 0.0 | 5.9 | 6.3 | 0.000 |
| B | 0.01 | 5.9 | 11.0 | 0.104 |
| B | 0.03 | 6.0 | 11.2 | 0.300 |
| B | 0.05 | 6.0 | 16.1 | 0.511 |
| B | 0.1 | 11.0 | 21.1 | 1.073 |
| C | 0.0 | 21.9 | 22.1 | 0.000 |
| C | 0.01 | 21.9 | 22.4 | 0.035 |
| C | 0.03 | 21.9 | 27.0 | 0.110 |
| C | 0.05 | 21.9 | 27.0 | 0.183 |
| C | 0.1 | 21.9 | 27.1 | 0.373 |

## Nombre d'appareils

| label | n | Latence jusqu'à l'acceptation par le registre (ms) | Latence jusqu'à l'acceptation (ms) | Débit de transactions validées (tx/s) | Utilisation CPU de l'edge | Utilisation CPU du registre |
|---|---|---|---|---|---|---|
| A | 10.0 | 21.7 | 21.9 | 4.30 | 0.0006 | 0.0008 |
| A | 100.0 | 21.7 | 21.8 | 33.68 | 0.0042 | 0.0038 |
| A | 200.0 | 18.9 | 21.8 | 72.08 | 0.0090 | 0.0075 |
| A | 40.0 | 21.7 | 21.8 | 14.35 | 0.0018 | 0.0018 |
| B | 10.0 | 5.9 | 6.1 | 4.30 | 0.0010 | 0.0006 |
| B | 100.0 | 5.9 | 6.3 | 33.75 | 0.0077 | 0.0028 |
| B | 200.0 | 5.9 | 6.3 | 72.10 | 0.0161 | 0.0051 |
| B | 40.0 | 5.9 | 6.3 | 14.36 | 0.0032 | 0.0014 |
| C | 10.0 | 21.9 | 22.1 | 4.30 | 0.0003 | 0.0006 |
| C | 100.0 | 21.9 | 22.1 | 33.68 | 0.0025 | 0.0024 |
| C | 200.0 | 19.1 | 22.1 | 72.08 | 0.0049 | 0.0043 |
| C | 40.0 | 21.9 | 22.1 | 14.35 | 0.0010 | 0.0012 |

## Profils d'appareil (hypothèses de ralentissement, à calibrer)

| label | profile | Latence jusqu'à l'acceptation par le registre (ms) | CPU appareil par transaction (mis à l'échelle) (ms) | Énergie appareil par transaction (MODÈLE) (mJ) |
|---|---|---|---|---|
| A | mcu_like | 24.2 | 3.577 | 0.478 |
| A | pc | 21.7 | 0.058 | 0.126 |
| A | rpi_like | 22.0 | 0.487 | 0.169 |
| B | mcu_like | 24.5 | 21.486 | 6.515 |
| B | pc | 5.9 | 0.352 | 4.389 |
| B | rpi_like | 8.1 | 2.862 | 4.634 |
| C | mcu_like | 26.5 | 6.631 | 2.152 |
| C | pc | 21.9 | 0.115 | 1.501 |
| C | rpi_like | 22.4 | 0.919 | 1.581 |

## Ablation : apport isolé de chaque mécanisme de l'edge

| label | Latence jusqu'à l'acceptation par le registre (ms) | Octets radio totaux par transaction (octets) | Octets edge→registre par transaction (octets) | Nombre de sessions ouvertes | Part des transactions invalides rejetées dès l'edge | CPU appareil par transaction (mis à l'échelle) (ms) |
|---|---|---|---|---|---|---|
| B | 5.9 | 10 640 | 4 255 | 1 821 | 0.00 | 0.367 |
| B+cache | 4.9 | 10 640 | 2 728 | 1 821 | 0.00 | 0.345 |
| B+lots | 25.9 | 10 640 | 4 241 | 1 821 | 0.00 | 0.357 |
| B+prévérif | 7.0 | 10 640 | 5 690 | 1 821 | 1.00 | 0.359 |
| B+session | 1.9 | 3 033 | 2 735 | 47 | 0.00 | 0.116 |
| C | 21.9 | 3 033 | 2 589 | 47 | 1.00 | 0.110 |
| C-cache | 22.9 | 3 033 | 4 160 | 47 | 1.00 | 0.110 |
| C-lots | 1.9 | 3 033 | 2 602 | 47 | 1.00 | 0.114 |
| C-prévérif | 21.9 | 3 033 | 2 713 | 47 | 0.00 | 0.115 |
| C-session | 24.9 | 10 640 | 2 589 | 1 821 | 1.00 | 0.355 |

## Niveaux de sécurité ML-KEM / ML-DSA (scénario C)

| label | Octets radio totaux par transaction (octets) | Croissance du registre par transaction (octets) | Latence jusqu'à l'acceptation par le registre (ms) | Signature d'une transaction (mesurée sur ce PC) (ms) |
|---|---|---|---|---|
| ML-KEM-1024/ML-DSA-44 | 3 060 | 3 053 | 21.9 | 0.077 |
| ML-KEM-1024/ML-DSA-65 | 4 050 | 4 136 | 22.0 | 0.107 |
| ML-KEM-1024/ML-DSA-87 | 5 573 | 5 741 | 22.2 | 0.126 |
| ML-KEM-512/ML-DSA-44 | 3 014 | 3 053 | 21.9 | 0.076 |
| ML-KEM-512/ML-DSA-65 | 4 006 | 4 136 | 22.0 | 0.107 |
| ML-KEM-512/ML-DSA-87 | 5 526 | 5 741 | 22.2 | 0.125 |
| ML-KEM-768/ML-DSA-44 | 3 033 | 3 053 | 21.9 | 0.076 |
| ML-KEM-768/ML-DSA-65 | 4 026 | 4 136 | 22.0 | 0.105 |
| ML-KEM-768/ML-DSA-87 | 5 546 | 5 741 | 22.2 | 0.124 |
