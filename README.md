# PQ-6G : sécurité post-quantique d'une blockchain pour 6G-IoT (prototype de recherche)

**Cas d'usage : une usine qui stocke des matières inflammables.** Des capteurs de température et d'humidité envoient leurs mesures
à une passerelle (edge), qui les transmet à une blockchain permissionnée. Une alerte part dès que la température dépasse une limite.

## 1. Le projet en bref

Un capteur mesure la température et l'humidité d'une zone de stockage et en fait une **transaction** qu'il **signe** avec sa clé privée.
Il l'envoie, chiffrée, à l'**edge**, qui la vérifie puis la transmet à la **blockchain** (le registre). Le registre **revérifie seul**
la signature, la fraîcheur et l'identité du capteur, puis inscrit la transaction dans un bloc. Si la température dépasse la limite,
la transaction est une **alerte** : elle est traitée en priorité à chaque étape.

Pour résister à un futur ordinateur quantique, on remplace la cryptographie classique par la cryptographie post-quantique :
**ML-KEM** crée un secret commun entre le capteur et l'edge (la clé de session), **ML-DSA** prouve qui parle et signe chaque transaction,
**AES-256-GCM** chiffre le canal avec la clé issue du secret. Ces algorithmes sont plus lourds (une signature fait 2 420 octets contre 64
pour ECDSA). Le projet **mesure ce surcoût** et **montre ce que l'edge permet de récupérer**, en comparant trois scénarios dans les mêmes conditions :

| Scénario | Cryptographie | Rôle de l'edge |
|---|---|---|
| **A** | classique (ECDSA + ECDH) | assiste (référence) |
| **B** | post-quantique (ML-DSA + ML-KEM) | **simple relais** : il déchiffre et transmet, sans vérifier |
| **C** | post-quantique (ML-DSA + ML-KEM) | **assiste** : pré-vérification, sessions réutilisées, cache, lots, priorité aux alertes |

Le calcul cryptographique est **réel** (chronométré sur votre PC) ; le réseau, les files d'attente et les attaques sont **simulés**.

## 2. Concepts clés

| Concept | Explication |
|---|---|
| **Clé privée / clé publique** | Créées ensemble **par le capteur**, une seule fois. La privée signe et ne quitte jamais le capteur (elle n'est jamais affichée). La publique vérifie et est inscrite dans le registre. |
| **Signature** | Créée **par le capteur, à chaque transaction**, avec sa clé privée. Elle est liée au contenu : modifier un bit du message ou de la signature la rend invalide. Elle est **différente à chaque fois**, même pour le même message (tirage aléatoire). |
| **Transaction** | Un petit message signé : `{"d": capteur, "k": type, "n": compteur, "p": {T, H, al}, "t": heure}`. |
| **Compteur `n` (nonce)** | Augmente à chaque transaction d'un capteur. L'edge et le registre refusent un `n` inférieur ou égal au dernier accepté : c'est la protection contre le **rejeu**. |
| **Session / handshake** | Le handshake (ML-KEM + signatures ML-DSA des deux côtés) crée une clé secrète commune. Cette **session** chiffre ensuite jusqu'à 100 transactions (A et C). Dans B, un nouveau handshake est refait avant **chaque** transaction. |
| **Edge** | Passerelle entre les capteurs et la blockchain. Elle ne peut pas signer à la place d'un capteur. |
| **Registre = blockchain** | Un seul objet (`Ledger`) : l'historique en blocs et la liste « capteur → clé publique ». Permissionné : seul l'administrateur enregistre un capteur. |
| **Lot (batch)** | Groupe de transactions déjà vérifiées que l'edge envoie ensemble au registre : 10 transactions, ou 20 ms au plus. Une **alerte** vide le lot immédiatement. |
| **FIFO** | « Premier arrivé, premier servi » : une file d'attente traitée dans l'ordre d'arrivée. L'edge traite les trames en FIFO, le lot garde l'ordre d'arrivée, et la liaison edge → registre est une file FIFO. |
| **Bloc** | Groupe de transactions scellé : 50 transactions au plus, ou 250 ms, ou aussitôt après une alerte. Contient le hachage du bloc précédent, une racine de Merkle et la signature de l'administrateur. |

### Types de transaction

| Type | Quand | Priorité |
|---|---|---|
| `telemetry` | température ≤ limite : mesure normale, environ toutes les 2 s | normale |
| `alert` | température **> limite** (35 °C par défaut) : **remplace** la mesure normale | **prioritaire** |

Un capteur envoie **une transaction à chaque mesure**, pas seulement en cas de dépassement.

### Niveaux de risque d'une mesure (servent à cibler les attaques)

| Niveau | Condition |
|---|---|
| `alert` | T > limite (dépassement réel) |
| `near` | limite − 2 °C ≤ T ≤ limite (proche du seuil) |
| `normal` | le reste |

## 3. Le trajet d'une transaction (workflow)

```
CAPTEUR                          EDGE                               REGISTRE (blockchain)
1. mesure T, H
2. construit la transaction (n+1)
3. la SIGNE (clé privée, ML-DSA)
4. chiffre (AES-256-GCM, clé de session)
         ---- trame ---->
                                 5. déchiffre (étiquette GCM)
                                 6. PRÉ-VÉRIFIE (A, C) : capteur = session ?
                                    compteur n > dernier ? signature valide ?
                                    sinon : REJET précoce
                                 7. place dans le LOT (une alerte vide le lot aussitôt)
                                          ---- lot ---->
                                                                     8. REVÉRIFIE seul chaque transaction
                                                                        (capteur enregistré, compteur, signature)
                                                                     9. met dans le bloc ; scelle (aussitôt si alerte)
                                                                    10. audit possible de toute la chaîne
```

Avant tout cela, une fois par session : **handshake** capteur ↔ edge (ML-KEM pour le secret, ML-DSA pour l'identité des deux côtés).
Dans **B**, l'étape 6 n'existe pas (l'edge relaie sans vérifier) ; le rejet a lieu à l'étape 8.

## 4. Chiffres du scénario « usine »

| Paramètre | Valeur par défaut | Où le changer |
|---|---|---|
| Nombre de capteurs | **40** (`trace_run.py` : 6) | `--devices N` |
| Période de mesure | 2 s | `config.py`, `WorkloadConfig.period_s` |
| Durée simulée | 120 s (`--quick` : 40 s) | `--duration` |
| Limite de température | 35 °C | `--limit` |
| Température de base | environ 22 °C | `WorkloadConfig.t_base` |
| Dépassement | un par capteur en moyenne toutes les 120 s, durée 10 s, montée de 6 s | `WorkloadConfig` |
| Transactions par capteur | environ **60** (120 s ÷ 2 s) | |
| Transactions légitimes au total | environ **2 400** (40 × 60) | |
| Taille d'un lot / délai | 10 transactions / 20 ms | `config.py`, scénarios |
| Taille d'un bloc / délai | 50 transactions / 250 ms (ou aussitôt si alerte) | `RunConfig` |
| Transactions par session (A, C) | 100 | `config.py` |

Les valeurs de T et H sont **synthétiques** (graine fixe, mêmes valeurs à chaque lancement), pas des mesures.

## 5. Les attaques ciblées

L'attaquant glisse une transaction falsifiée **juste avant** la transaction légitime. Il **ne peut pas créer de signature valide** (il n'a pas la clé privée) :
il modifie le contenu, abîme la signature ou rejoue une ancienne transaction.

| Étiquette | Cible | Ce que fait l'attaquant | Rejetée pour |
|---|---|---|---|
| `mask_alert` | alerte | remplace T par 27 °C, garde la signature : **masquer** le dépassement | `bad_signature` |
| `replay_normal` | alerte (ou normal) | renvoie une **ancienne** transaction normale, avec sa vraie signature | `replay_nonce` (compteur périmé) |
| `forge_alarm` | proche du seuil | remplace T par 39 °C, garde la signature : **fausse alarme** | `bad_signature` |
| `bad_sig` | tout | inverse **un bit** de la signature | `bad_signature` |
| `tampered` | mesure normale | modifie un octet du message | `bad_signature` |

**Probabilités par défaut** :

| Mesure visée | Probabilité d'attaque | Répartition |
|---|---|---|
| alerte | 0,5 (`--attack-alert`) | 50 % `mask_alert`, 30 % `replay_normal`, 20 % `bad_sig` |
| proche du seuil | 0,3 (`--attack-near`) | 60 % `forge_alarm`, 40 % `bad_sig` |
| normale | 0,02 (`--invalid-rate`) | un tiers `bad_sig`, un tiers `tampered`, un tiers `replay_normal` |

**Nombre d'attaques** (varie avec la graine et les réglages) :

| Exécution | Transactions légitimes | Alertes | Falsifiées |
|---|---|---|---|
| `main` : 40 capteurs, 120 s | 2 396 | 143 | 111 (27 masquages, 8 fausses alarmes, 25 rejeux, 33 signatures corrompues, 18 altérations) |
| `trace_run.py` : 6 capteurs, 40 s | 120 | 28 | 19 (5 masquages, 2 fausses alarmes, 10 rejeux, 2 signatures corrompues) |

**Critère de sécurité** : le nombre de falsifications **acceptées** doit toujours être **0** (`invalid_accept=0`, `ACCEPTÉES : 0`).

## 6. Arborescence

| Fichier | Rôle |
|---|---|
| `pq6g/suites.py` | ML-KEM, ML-DSA (liboqs / pqcrypto / Python pur) et ECDH/ECDSA, avec la même interface |
| `pq6g/session.py` | handshake (ML-KEM + ML-DSA) → HKDF → canal AES-256-GCM |
| `pq6g/blockchain.py` | registre : revérifie chaque transaction, blocs, Merkle, audit de chaîne |
| `pq6g/device.py` | capteur : garde sa clé privée et signe |
| `pq6g/edge.py` | passerelle : pré-vérification, cache des clés, rejet précoce ; ne signe pas pour le capteur |
| `pq6g/iot_scenarios.py` | génère T et H, les dépassements et les niveaux de risque |
| `pq6g/network.py`, `config.py` | réseau, scénarios A/B/C, profils d'appareil, modèle d'énergie |
| `pq6g/simulator.py` | simulation à événements discrets : crypto réelle chronométrée, réseau et attaques simulés |
| `demo.py` | démo pas à pas (2 capteurs) : session, alerte, attaques, chaîne |
| `show_signatures.py` | affiche les clés publiques et les signatures de chaque capteur, et ce qu'une modification provoque |
| `trace_run.py` | simulation courte avec **une ligne par transaction** (valeurs, signature, attaque, résultat, délais) |
| `bench_primitives.py` | temps et tailles de chaque opération crypto |
| `run_benchmark.py` | campagnes de mesures (10 expériences) |
| `analyze.py` | tableaux et graphiques |
| `tests/test_all.py` | 27 tests de correction |

## 7. Première installation (une seule fois)

**Windows 11 avec WSL2 Ubuntu** (recommandé : liboqs donne des chiffres publiables ; `pqcrypto` sous Windows signe environ 100 fois plus lentement).

1. PowerShell en administrateur : `wsl --install -d Ubuntu`, redémarrer, ouvrir « Ubuntu » et créer un utilisateur.
2. Dans le terminal Ubuntu :
   ```
   sudo apt update
   sudo apt install -y build-essential cmake git ninja-build python3-venv python3-pip libssl-dev unzip
   ```
3. Copier le projet dans `~/pq6g_project`, puis :
   ```
   cd ~/pq6g_project
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   pip install liboqs-python
   python -c "import oqs"
   ```
   Le premier `import oqs` compile liboqs (environ 10 minutes, une seule fois). Attendez qu'il se termine.
4. Vérifier : `python -m pytest -q` doit afficher **27 passed**.

## 8. Démarrage à chaque session de travail (dans l'ordre)

**Terminal Ubuntu** (menu Démarrer → « Ubuntu ») :
```
cd ~/pq6g_project
source .venv/bin/activate
code .
```
`code .` ouvre VS Code avec **`[WSL: Ubuntu]`** en bas à gauche. Si cette mention est absente, vous êtes dans la copie Windows (moteur lent) : fermez-la et recommencez.

**Terminal de VS Code** (menu Terminal → New Terminal), dans le dossier `~/pq6g_project` :
```
source .venv/bin/activate          # seulement si "(.venv)" n'apparaît pas devant le prompt
python bench_primitives.py         # doit afficher [oqs] (moteur rapide)
```
Pour voir les fichiers Ubuntu depuis l'Explorateur Windows : `\\wsl$\Ubuntu\home\<utilisateur>\pq6g_project`.

## 9. Les commandes, leur rôle et le résultat attendu

| Commande | Rôle | Résultat attendu |
|---|---|---|
| `python -m pytest -q` | vérifie que le **code est correct** (27 tests : signatures, session, registre, chaîne, simulation) | `27 passed`. À lancer après toute modification |
| `python bench_primitives.py --n 1000 --csv results/primitives.csv` | mesure chaque opération crypto isolée (signer, vérifier, encapsuler) | tableau p50/p95 en ms et tailles, avec `[oqs]`. ML-DSA vérifie plus vite qu'ECDSA et signe environ 2 à 3 fois plus lentement |
| `python demo.py` (et `--classic`) | démo pas à pas avec 2 capteurs | sections 0 à 7 ; 4 rejets précoces de l'edge, 3 rejets du registre, alerte légitime acceptée, chaîne valide, falsification d'historique **détectée** |
| `python show_signatures.py [--devices 6] [--classic]` | montre clés publiques et signatures par capteur | signatures toutes différentes ; tests de vérification `True / False / False / False` ; valeur masquée rejetée, alerte légitime acceptée |
| `python trace_run.py` | simulation courte A, B, C (6 capteurs, 40 s) | par scénario : `ACCEPTÉES : 0`, chaîne valide, délai d'alerte ; fichiers `results/trace_A/B/C.csv` |
| `python run_benchmark.py --experiment all --quick` | **essai rapide** des 10 expériences : 3 répétitions, 40 s simulées (246 exécutions, quelques minutes) | une ligne par exécution, `invalid_accept=0` partout, un fichier `results/<expérience>.csv` par expérience |
| `python run_benchmark.py --experiment all --repeats 5` | **campagne complète** pour l'article : 5 répétitions, 120 s (environ 545 exécutions, de l'ordre de 20 à 45 minutes selon le PC) | mêmes lignes ; **remplace** les fichiers bruts |
| `python analyze.py` | transforme les fichiers bruts en tableaux et figures (médiane des répétitions) | écrit `tables.md`, `table_*.csv`, `figs/*.png` ; à relancer après chaque campagne |

Une **répétition** est une exécution complète avec les mêmes réglages : les temps varient légèrement, on prend la médiane.
Options utiles de `run_benchmark.py` : `--experiment main|alert|attack|...`, `--devices`, `--duration`, `--network`,
`--device-profile mcu_like`, `--kem ML-KEM-1024 --sig ML-DSA-65`, `--attack-alert`, `--attack-near`, `--limit`, `--backend oqs`.

**Ordre conseillé pour l'article** :
```
python -m pytest -q
python bench_primitives.py --n 1000 --csv results/primitives.csv
python run_benchmark.py --experiment all --repeats 5
python analyze.py
python trace_run.py
```

## 10. Les 10 expériences

| Expérience | Ce qui varie | Question |
|---|---|---|
| `main` | rien (référence) | A, B, C dans les conditions normales |
| `load` | fréquence d'envoi ×1, ×20, ×200 (plus en complet) | comportement sous charge |
| `network` | 6g_sim, 5g_iot, nb_iot, lora_like | effet du réseau |
| `loss` | pertes de paquets 0 à 10 % | effet des pertes |
| `devices` | nombre de capteurs | effet du nombre de capteurs |
| `devprof` | puissance du capteur (pc, rpi_like, mcu_like) | un capteur plus faible change-t-il quelque chose ? |
| `ablation` | une aide de l'edge activée ou retirée à la fois | apport isolé de chaque mécanisme de l'edge |
| `alert` | réseau, centré sur l'alerte | délai de l'alerte jusqu'au registre |
| `attack` | proportion d'attaques de 0 à 1 | la sécurité tient-elle ? |
| `kem_sig` | ML-KEM 512/768/1024 × ML-DSA 44/65/87 | coût d'une sécurité plus forte |

## 11. Le dossier `results/`

| Fichiers | Produits par | Contenu |
|---|---|---|
| `main.csv`, `load.csv`, `network.csv`, `loss.csv`, `devices.csv`, `devprof.csv`, `ablation.csv`, `alert.csv`, `attack.csv`, `kem_sig.csv` | `run_benchmark.py` | **une ligne par exécution**, toutes les mesures (résultats bruts) |
| `table_main.csv`, `table_load.csv`, … (10 fichiers) | `analyze.py` | médiane des répétitions, mesures utiles à l'article |
| `tables.md` | `analyze.py` | **tous les tableaux** : principal, comparaisons A→C et B→C, sécurité, une section par expérience |
| `figs/fig_main.png`, `fig_alert.png`, `fig_attack.png`, `fig_ablation.png`, `fig_load.png`, `fig_network.png`, `fig_loss.png`, `fig_devices.png`, `fig_device_profile.png`, `fig_kem_sig.png` | `analyze.py` | une figure par expérience, pour l'article |
| `primitives.csv` | `bench_primitives.py --csv` | temps des opérations crypto |
| `trace_A.csv`, `trace_B.csv`, `trace_C.csv` | `trace_run.py` | une ligne par transaction |

### Lire un fichier `trace_*.csv`

| Colonne | Signification |
|---|---|
| `dev`, `t_gen_s` | capteur et instant de la mesure (secondes simulées) |
| `tkind` | `telemetry`, `alert`, ou `forged` (fausse transaction de l'attaquant) |
| `T`, `H` | température (°C) et humidité (%) de la transaction |
| `risk` | `normal`, `near` ou `alert` |
| `attack` | type d'attaque (vide pour une transaction légitime) |
| `sig` | 8 premiers octets de la signature (une copie de signature = même `sig` que la ligne légitime) |
| `status`, `reason` | `committed` (dans un bloc), `rejected_edge` ou `rejected_ledger`, et la raison |
| `t_edge_ms`, `t_accept_ms`, `t_commit_ms` | délais depuis la mesure : edge, acceptation par le registre, bloc scellé |

Le **délai de l'alerte** est `t_accept_ms` (acceptée par le registre) ou `t_commit_ms` (bloc scellé) d'une ligne `alert`.
Pour vérifier : toutes les lignes `forged` doivent être `rejected_*` ; toutes les lignes légitimes `committed`.

## 12. Où lire les résultats pour chaque objectif de l'article

| Objectif | Où |
|---|---|
| Délai de l'alerte jusqu'à la blockchain, A/B/C | `tables.md` (lignes « ALERTE »), `fig_main.png`, `fig_alert.png`, `trace_*.csv` |
| Toutes les attaques ciblées rejetées, aucune alerte perdue | `att_critical_rejected`, `invalid_accept`=0, `alert_delivery`=1, `fig_attack.png` |
| Performance, ressources, communication, énergie | `tables.md` (tableau principal) |
| Isoler l'apport de l'edge (B→C) | « Comparaisons » + `ablation` / `fig_ablation.png` |
| Coût de la migration (A→C), différence de sécurité | « Comparaisons » + tableau « Différence de sécurité » |
| Messages et registre plus volumineux | `radio_total_B_per_tx`, `ledger_growth_B_per_tx` |
| L'edge n'accélère pas la signature | `pc_sign_p50_ms` identique en B et C ; `dev_cpu_ms_per_tx` |
| Rejet précoce, réutilisation de session | `early_reject_share`, `handshakes`, ablation |

Les octets par transaction dépendent de l'expérience (durée, nombre de capteurs) : comparez A, B et C **dans la même expérience**.

## 13. Limites à écrire dans l'article

* **Calcul réel, appareil émulé** : les temps sont mesurés sur le PC ; `--device-profile` applique un facteur d'hypothèse (`config.DEVICE_PROFILES`).
  Pour calibrer : mesurez sign/verify sur une vraie carte et prenez le rapport avec `bench_primitives.py`.
* **Énergie = modèle** (`config.EnergyModel`, valeurs par défaut = hypothèses) : à présenter comme estimation, jamais comme mesure.
* **Mémoire** : `rss_delta_mb` est la mémoire du processus de simulation, pas la RAM d'un microcontrôleur.
* **Données synthétiques** : T et H viennent d'un modèle aléatoire à graine fixe.
* **Vérification de la valeur** : l'edge et le registre protègent l'**authenticité, l'intégrité et la fraîcheur** de ce que le capteur a signé,
  pas la **vérité physique** de la mesure. Un capteur piraté qui signe une fausse valeur ne serait pas détecté.
* **Non couvert** : la **suppression** de messages (coupure de liaison, edge qui ne transmet pas une alerte). Piste : message de « battement de cœur ».
* **Modèle d'attaquant** : il glisse une trame dans la session du capteur (logiciel compromis) ; l'altération en transit est arrêtée avant par AES-GCM.
  Sa fausse trame passe avant la vraie sur la liaison du capteur, ce qui retarde l'alerte d'environ 1 ms : c'est un choix de modélisation prudent.
  Ses octets et son CPU ne sont pas comptés dans le coût du capteur.
* **Réseau** : modèle (latence, débit, perte par paquet, MTU) sans contention radio ni duty-cycle LoRa ; liaison edge ↔ registre filaire et de confiance ;
  un seul nœud de registre (l'option `validators`, revérification par des validateurs supplémentaires, n'est utilisée par aucune expérience) ; consensus non simulé.
* **Choix de conception** : en B, pas de réutilisation de session, de cache, de pré-vérification ni de lots ; en C, tout est actif.
  Le délai de lot (20 ms) ajoute de la latence à faible charge : c'est un résultat, pas un défaut (voir `C-lots`).
* ML-DSA est utilisé sans « contexte » FIPS 204 ; la séparation de domaine se fait par préfixe (`PQ6G-TX1`, `PQ6G-HS1`…).

## 14. Tableau de bord (interface Angular + API)

Une interface web affiche tous les résultats (tableau principal, 10 expériences, traces, primitives, figures),
un **schéma animé de l'architecture** (capteurs → edge → registre, handshake, signature, attaquant) et une
**console en direct** en bas de page (sortie des scripts, requêtes API, problèmes), comme le terminal de VS Code.

| Élément | Rôle |
|---|---|
| `api/server.py` | API FastAPI : lit `results/`, lance les scripts du projet (liste blanche, sans shell), diffuse leur sortie (SSE) |
| `frontend/` | application Angular (thème vert sauge / orange doux), graphiques SVG interactifs |
| `start_dashboard.sh` | démarre l'API (port 8000) et le frontend (port 4200) |

Première fois : `pip install -r requirements.txt` (ajoute FastAPI et Uvicorn) et Node.js ≥ 20 dans WSL
(installé ici dans `~/.local/node`). Puis :
```
./start_dashboard.sh          # ouvrir http://localhost:4200
```
Ou séparément : `uvicorn api.server:app --port 8000` et `cd frontend && npx ng serve`.

Pages : Vue d'ensemble · Architecture · Expériences · Sécurité & traces · Cryptographie · Laboratoire (les figures PNG sont dans l'onglet « Figure de l'article » de chaque expérience).
Dans la console : `help`, `run trace devices=10 network=nb_iot`, `run tests`, `stop`, `jobs`, `clear` (Tab complète, ↑/↓ historique).
Les pages se rechargent seules quand une commande qui régénère des résultats se termine.
