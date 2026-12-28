# Article-writing agent brief: PQ-6G project

## Purpose of this brief

Use this document to understand the repository and draft the non-results portions of the research article. It is an implementation and methodology handoff, not a source of experimental findings.

**Do not invent, estimate, or infer experimental results.** Do not include measured values, claim a performance win, or fill in a results/discussion section with fabricated outcomes. Leave result-dependent text as clearly marked placeholders for the authors to complete from the saved CSVs and analysis. Code defaults and experiment settings below describe the design, not empirical findings.

## Article identity and research goal

**Working title:** *Post-Quantum Blockchain Security for 6G-IoT: Edge-Assisted Authentication and Transaction Signing with ML-DSA and KEMs*

**Authors in supplied draft:** Nermine Charfeddine, Hala Kallala, Mariem Bouchendira; Department of Computer Science, University of Tunis El Manar, Tunis, Tunisia.

**Research question:** Under which device, workload, and network conditions does edge assistance preserve device-origin authentication while satisfying application-specific resource budgets?

**Core proposal:** Evaluate an IoT-to-edge-to-ledger pipeline where the originating device retains its transaction-signing private key; the edge may terminate an authenticated secure channel, pre-verify signatures, cache public keys, and relay/batch transactions; and the ledger independently checks device registration, freshness, and each transaction signature before committing it.

The paper's framing is deliberately narrower than "post-quantum blockchain is new." The supplied draft recognizes prior post-quantum blockchain, embedded-PQC, network-integration, and authentication work. Its proposed gap is the controlled end-to-end evaluation of device-origin ML-DSA signatures with edge assistance and independent ledger verification, including performance, communication, resource, and modeled/where-measurable energy costs.

## What is implemented

This repository is a **research prototype and discrete-event simulator**, not a production blockchain, deployed 6G network, or physical IoT testbed.

- Cryptographic operations execute on the host machine and are timed using `time.perf_counter`.
- Device, edge, ledger, and link scheduling run in simulated time. Simulated network transfer includes link delay, serialization, packetization, packet loss, and modeled retransmission.
- The device resource profiles scale measured device CPU durations by configurable factors. These profiles are assumptions unless calibrated against actual hardware.
- Temperature and humidity readings and thermal excursions are synthetic, generated from seeded pseudorandom models.

### Cryptography

- Post-quantum: ML-KEM (FIPS 203) for session key establishment and ML-DSA (FIPS 204) for authentication and transaction/block signatures.
- Classical comparison: ECDH P-256 and ECDSA P-256.
- Both suites use AES-256-GCM for the device-edge channel. HKDF-SHA256 derives directional channel keys from the shared secret and a transcript hash.
- The handshake authenticates both endpoints with signatures over handshake data. **A KEM alone does not authenticate endpoints.**
- The code supports `oqs` (liboqs), `pqcrypto`, and Python implementations (`kyber-py`/`dilithium-py`), subject to which packages are installed. Record the selected backend in any paper reporting measurements: different implementations can change timing substantially.
- Default benchmark algorithms are ML-KEM-768 and ML-DSA-44. The `kem_sig` experiment varies all three supported parameter levels of each algorithm.

### Device, edge, and ledger trust boundaries

1. A device generates its own signing key pair and signs each transaction. Its signing private key is not sent to the edge.
2. The device authenticates its HELLO to the edge. The edge authenticates its REPLY to the device using the provisioned/pinned edge public key.
3. AES-256-GCM protects session frames in transit and includes session/sequence data as authenticated context. The channel tracks sequence numbers to reject replayed or out-of-order frames.
4. In edge-assisted scenarios, the edge checks the session/device association, nonce freshness, and device signature before forwarding. It can cache registered public keys.
5. In the relay scenario, the edge does not pre-verify transaction signatures. The ledger remains responsible for rejecting invalid transactions.
6. The permissioned ledger maintains a device-ID-to-public-key registry, checks each transaction signature independently, and enforces a monotonically increasing per-device nonce.
7. Accepted transactions enter a mempool and are sealed into a chain of blocks. Blocks include a previous-block hash, Merkle root, timestamp, proposer identifier, and administrator signature. A full chain audit can replay registration and nonce state and re-verify transaction signatures.

The implementation has one ledger object and one edge by default. It does not implement a production consensus protocol. The optional additional-validator setting re-validates a block; it should not be described as a complete distributed consensus system.

### Transaction and application model

The scenario is a factory storing sensitive/inflammable materials. Each synthetic sensor reports temperature and humidity. Every sample becomes a transaction; a sample above the configured temperature limit is labeled as a priority alert.

Canonical transaction data contains:

- device identifier (`d`);
- transaction kind (`k`);
- increasing device nonce (`n`);
- payload (`p`, including temperature, humidity, and alert flag in this workload);
- timestamp in milliseconds (`t`).

Transactions are serialized as canonical JSON and signed with a domain-separation prefix. The ledger's registration transactions are administrator-signed. An alert can trigger priority flushing at the edge and immediate block sealing at the ledger, as configured.

The synthetic workload classifies readings as `alert`, `near`, or `normal`. Attack injection is based on those classes. This model protects integrity/authenticity/freshness of what the device signed; it does not establish that a sensor reading is physically true.

## Scenario definitions and comparison logic

Scenario definitions are in `pq6g/config.py`.

| Label | Cryptography | Edge behavior | Comparison purpose |
|---|---|---|---|
| A | ECDH/ECDSA classical suite | Edge assistance enabled | Classical baseline |
| B | ML-KEM/ML-DSA | Relay mode; no transaction pre-verification, no session reuse, no key cache, immediate forwarding | PQ baseline without the evaluated edge assists |
| C | ML-KEM/ML-DSA | Pre-verification, session reuse, public-key cache, batching, and priority flushing | PQ design with evaluated edge assists |

Interpret comparisons carefully:

- A-to-C is intended to characterize the PQ-vs-classical difference while using the assisted architecture.
- B-to-C is intended to isolate the aggregate impact of the edge assistance in the PQ suite.
- The `ablation` experiment varies one configured mechanism at a time around B or C. Discuss each ablation as a configured simulator comparison, not as evidence about all possible edge architectures.
- A, B, and C use matched generated workload/attack seeds within a repetition. The repetition index changes the seed; the crypto backend, host, and runtime remain important measurement conditions.

## Workload and model defaults

Defaults are design inputs in `pq6g/config.py` and `run_benchmark.py`; they are not results:

- Main benchmark workload: 40 devices, 120 seconds of simulated time, two-second nominal sample period, temperature threshold 35 C.
- Device base temperature is around 22 C with modeled noise; excursions, ramps, and humidity variation are synthetic.
- Default attack probabilities are configurable for alerts, near-threshold samples, and ordinary samples.
- Default modeled radio profiles: `6g_sim`, `5g_iot`, `nb_iot`, and `lora_like`. Their latency, bandwidth, packet-loss probability, MTU, and headers are assumptions in `pq6g/config.py`; they are not measurements of deployed standards or networks.
- The edge-to-ledger link is modeled as wired and reliable.
- Device profiles `pc`, `rpi_like`, and `mcu_like` apply multiplicative factors to measured device CPU time. They are emulations, not measurements on those physical platforms.
- The energy model uses configured CPU and radio energy-per-byte/power assumptions. Unless replaced with instrumented measurements, energy must be labeled as modeled/estimated, not measured.
- The default ledger block capacity and timeout, edge batching capacity and timeout, and session reuse count are explicit configuration parameters. Refer to `pq6g/config.py` for the values used by a given run.

## Experiment plan encoded in `run_benchmark.py`

`--experiment all` runs the following experiment families. Quick mode reduces ranges/workload; it is a smoke-test or exploratory mode and should not be silently mixed with full-campaign data.

| Experiment key | Main factor(s) varied | Intended question |
|---|---|---|
| `main` | A, B, C | Matched reference comparison |
| `load` | Offered reporting rate / rate scale; A, B, C | Throughput and latency under increasing offered load |
| `network` | Configured link profiles; A, B, C | Sensitivity to modeled link conditions |
| `loss` | Per-packet loss probability; A, B, C | Effect of modeled loss/retransmission |
| `devices` | Number of devices; A, B, C | Effect of population size |
| `devprof` | Device CPU scaling profile; A, B, C | Sensitivity to assumed endpoint compute capacity |
| `ablation` | B plus one assist at a time; C minus one assist at a time | Contribution of pre-verification, session reuse, cache, and batching |
| `alert` | Alert latency across selected network profiles and A/B/C | Timeliness of priority alerts |
| `attack` | Attack probability/intensity; A, B, C | Whether injected invalid transactions are rejected as attack load changes |
| `kem_sig` | Every supported ML-KEM level paired with every supported ML-DSA level, in C | Algorithm/parameter-set cost sensitivity |

Benchmark repetitions execute each configuration with incrementing seeds. By default, each run is isolated in a fresh child process to reduce memory-measurement contamination. The benchmark writes raw rows to `results/<experiment>.csv`; output files with the same names are overwritten when that experiment is run again. Preserve/copy campaign data before launching a new campaign if both must be retained.

`analyze.py` reads those raw CSVs and generates aggregate tables and plots. It reports medians across repetitions and, for the main table, an IQR. Do not treat a p50/p95 over transactions as the same statistic as the median/IQR across independent repetitions; state which level each reported statistic describes.

## Measurements available in the code

Use the definitions in `pq6g/simulator.py` and `analyze.py`; verify column names and units in the raw CSV before writing a table.

- **Latency:** transaction generation to ledger acceptance; generation to block commit; handshake end-to-end; edge processing; ledger admission; alert-specific first-alert and all-alert acceptance/commit distributions.
- **Throughput/load:** committed valid transactions divided by the simulated interval between first generation and last commit; offered rate is valid transactions divided by configured simulated duration.
- **Cryptographic timing:** host-measured primitive/device signing, edge-frame handling, ledger admission/sealing, and handshake times. Device-profile scaling applies to modeled device CPU occupancy; primitive timings are explicitly identified as host timings.
- **Resource measures:** modeled device CPU time per valid transaction; edge and ledger busy-time utilization in the simulator; cryptographic object footprint/transient-size estimates; process RSS delta.
- **Communication:** radio bytes in both directions per valid transaction, packet count, retransmissions, handshake bytes, and edge-to-ledger bytes. Radio byte/packet totals include modeled headers and retransmissions as implemented.
- **Ledger:** serialized chain growth per committed valid transaction, number of blocks, and full-chain audit time.
- **Security/reliability invariants:** `invalid_accept` counts injected invalid transactions admitted/committed and must be zero; `valid_reject_rate` should be zero for legitimate generated transactions in the intended successful runs; `chain_valid` indicates the final full chain audit; `alert_delivery` is the fraction of generated legitimate alerts committed. Report the denominator and run conditions whenever presenting these.
- **Energy:** `energy_dev_mJ_per_tx` is calculated from `EnergyModel` inputs and simulated device CPU/radio activity. It is not a physical energy measurement by default.

## Repository map

- `pq6g/suites.py` — shared crypto-suite abstraction and backend selection.
- `pq6g/session.py` — authenticated handshake, HKDF derivation, and AES-GCM channel.
- `pq6g/device.py` — device identity/key handling, transaction generation/signing, channel use.
- `pq6g/edge.py` — session handling, optional public-key cache, optional pre-verification.
- `pq6g/blockchain.py` — permissioned registry, independent transaction verification, mempool, blocks, Merkle root, chain audit.
- `pq6g/config.py` — A/B/C settings, workload, network and device profiles, energy assumptions.
- `pq6g/iot_scenarios.py` — synthetic application data, excursions, alert/near/normal classes.
- `pq6g/network.py` — packetization, loss, retransmission, link-time model.
- `pq6g/simulator.py` — discrete-event scheduler and end-to-end pipeline; canonical source for metric calculations.
- `run_benchmark.py` — parameter sweeps and raw CSV generation.
- `bench_primitives.py` — isolated primitive timing/size benchmark.
- `trace_run.py` — per-transaction audit trace for scenarios A/B/C.
- `demo.py` — readable step-by-step security demonstration, including tampering and ledger checks.
- `analyze.py` — raw-data aggregation, Markdown/CSV tables, plots.
- `tests/test_all.py` — crypto, session, ledger, chain, simulation, and security-invariant tests.
- `api/server.py` and `frontend/` — optional FastAPI and Angular research dashboard; not required for running simulations.
- `requirements.txt` — Python dependencies. `frontend/package.json` describes the dashboard frontend dependencies.

## How to run and validate the code

From the repository root in PowerShell:

```powershell
cd D:\projets\pq6g_project_v2
.\.venv\Scripts\Activate.ps1
python -m pytest -q
python demo.py
python trace_run.py
```

On Windows, the checked project environment has used the `pqcrypto` backend. Use an installed backend explicitly, or omit `--backend` to allow automatic selection:

```powershell
python bench_primitives.py --n 1000 --backend pqcrypto --csv results/primitives.csv
python run_benchmark.py --experiment main --repeats 5 --backend pqcrypto
python analyze.py
```

Do not pass `--backend oqs` unless `oqs`/liboqs is actually installed and working in the active Python environment. A Windows run with `pqcrypto` is valid for a carefully labeled within-environment comparison, but do not claim its absolute timing represents liboqs or a constrained device.

Optional dashboard: install Python requirements, install the frontend packages with npm, start the FastAPI service and Angular development server using the project's dashboard instructions. The dashboard is a presentation/experiment-launch interface; CSVs and scripts remain the underlying experiment pipeline.

## Threat model and security claims to keep bounded

The simulated attacker can inject a transaction before the corresponding legitimate one and can replay an old signed transaction, modify a signed payload, or corrupt a signature. The attacker is not given the device signing private key and cannot generate a valid device signature. The simulation includes attacks such as:

- `mask_alert`: alter an alert payload to hide an over-threshold reading;
- `forge_alarm`: alter a near-threshold payload to create a false alert;
- `replay_normal`: replay an old legitimately signed transaction;
- `bad_sig`: corrupt a signature;
- `tampered`: modify a transaction payload after signing.

The protocol tests also cover channel tampering/replay, unknown devices, fake edge identity, and chain-history modification. These are prototype checks, not a formal proof or comprehensive security evaluation.

Do not claim the system:

- verifies the physical truth of a sensor reading or protects a compromised sensor;
- prevents message suppression, denial of service, or an edge that drops an alert;
- implements a distributed blockchain consensus protocol or production ledger;
- measures performance on an ESP32, Raspberry Pi, radio network, or 6G deployment unless separate hardware/instrumentation evidence is supplied;
- provides side-channel, fault-injection, key-compromise, or implementation-level attack resistance;
- makes all parts of the system post-quantum. Describe the implemented cryptographic components and explicitly note any classical components if relevant.

## Limitations and careful interpretation

State these limitations in the article unless the authors provide new evidence that changes them:

1. **Simulation scope:** one modeled edge, a permissioned ledger implementation, and discrete-event network/resource scheduling; not a deployed end-to-end 6G-IoT system.
2. **Host dependence:** cryptographic operations run on the benchmarking host. Backend, OS, Python, compiler/library build, and CPU affect absolute timings.
3. **Endpoint profiles:** device profiles are CPU-time scaling assumptions; they do not model MCU instruction sets, memory constraints, hardware accelerators, RTOS contention, or measured power unless calibrated.
4. **Energy and memory:** energy uses model coefficients. RSS is process memory, not microcontroller RAM. Avoid presenting either as physical endpoint measurement.
5. **Network simplification:** link parameters and loss are model inputs. The simulator does not model radio contention, duty-cycle constraints, mobility, or a full deployment stack; edge-to-ledger is modeled as reliable wired transport.
6. **Synthetic workload:** sensor readings and anomaly episodes are generated data, not field measurements.
7. **Security scope:** injected integrity/replay attacks test particular invariants. They do not establish formal protocol security or cover all adversaries.
8. **Ledger/consensus scope:** the ledger has an administrator-signed chain and independent transaction checks, but no production consensus or multi-node fault-tolerance evaluation.
9. **Literature-gap scope:** phrase the gap relative to the studies actually reviewed in the manuscript. Avoid universal claims such as "no prior work" unless a systematic search supports them.

## Suggested structure for the remaining article (excluding Results)

Follow the target venue's template, but a coherent continuation after the existing Introduction, Technical Background, Related Work, and Research Gap is:

1. **System model and architecture**
   - Actors, trust boundaries, key ownership, provisioning assumptions, transaction flow.
   - State that edge verification is an optimization/rejection point, not the source of ledger trust.
   - Explain authenticated session establishment separately from transaction signing.
2. **Threat model and security objectives**
   - Capabilities and exclusions above.
   - Objectives: device-origin attribution, transaction integrity, freshness/replay resistance, endpoint authentication, independent ledger verification, and alert delivery under modeled conditions.
   - Distinguish cryptographic authenticity from physical-sensor truth and availability.
3. **Prototype and implementation**
   - Describe the code modules and real-vs-simulated boundary.
   - Identify crypto algorithms, backend, parameter sets, domain separation, session cipher/KDF, and ledger checks.
4. **Experimental methodology**
   - Hardware/software environment fields to be filled by the authors from their actual run.
   - Matched A/B/C configurations, seeds/repetitions, workload inputs, experiment factors, metrics and definitions.
   - Explain quick mode is reduced exploration, not directly interchangeable with full runs.
   - Describe aggregation level for percentiles, medians, and IQRs.
5. **Results** — intentionally omitted from this handoff. Insert only values recalculated from archived raw CSVs, with units, denominators, run metadata, and uncertainty.
6. **Discussion** — defer result-dependent claims until results are available; interpret trade-offs, practical implications, and how they answer the research question.
7. **Limitations, validity threats, and future work**
   - Include the limitations above, plus backend/platform reproducibility and simulator assumptions.
   - Future work may include calibrated MCU measurements, instrumented energy, a real constrained link, and distributed-ledger integration; label these as future work, not completed functionality.
8. **Conclusion** — summarize the actual contribution and evidence only after the authors have supplied and checked results.

## Citation and manuscript guidance

- The supplied paper draft contains references numbered [1]–[19]. Treat its bibliography as author-provided metadata, not independently verified source evidence. Preserve numbering only if the final bibliography order is unchanged.
- Do not invent references, publication venues, dates, page numbers, DOIs, or claims attributed to a reference. Verify each citation against the actual source before strengthening a claim.
- Keep claims aligned with the implementation and cite the source for external literature claims.
- Use standard terms consistently: ML-KEM for key encapsulation/key establishment; ML-DSA for digital signatures; "post-quantum" rather than claiming quantum computers currently break deployed keys.
- Avoid stating a signature encrypts a transaction. Signatures provide authenticity/integrity; the session channel provides confidentiality and integrity in transit.
- Make clear that signatures provide device-origin attribution only under the key provisioning and device-integrity assumptions.

## Instructions to the writing agent

1. Read this brief, the existing manuscript PDFs, and the relevant code before drafting.
2. Draft only the article sections requested by the user; do not rewrite the Results section or supply numerical findings unless raw campaign files are explicitly provided and the user asks for analysis.
3. Keep a clear distinction between implemented behavior, simulator assumptions, design intent, and future work.
4. Do not describe the dashboard as part of the cryptographic protocol.
5. Do not claim experimental validation on physical constrained devices or real 6G infrastructure.
6. Where information is missing (venue format, run host specification, final campaign/repetition choices, verified bibliographic metadata), use explicit placeholders rather than guessing.
