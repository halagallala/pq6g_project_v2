"""
Simulateur appareil -> edge -> blockchain (événements discrets, temps VIRTUEL).

* Le calcul cryptographique est RÉEL : chaque signature, vérification, encapsulation, chiffrement AES-GCM,
  ajout au registre est réellement exécuté et chronométré sur votre PC (time.perf_counter).
* Le réseau et l'ordonnancement sont SIMULÉS : durée = délai + sérialisation + retransmissions ; l'edge, le
  registre et chaque appareil sont des ressources à file d'attente (le calcul mesuré occupe la ressource).
* Un appareil plus lent (ESP32, Raspberry Pi) est émulé par un facteur multiplicatif sur ses temps mesurés.

Les trois scénarios (config.SCENARIOS) partagent la même charge, les mêmes attaques injectées et le même réseau.
"""
from __future__ import annotations

import gc
import heapq
import itertools
import os
import random
from collections import defaultdict, deque
from typing import Any, Dict, Generator, List, Optional, Tuple

import psutil

from .blockchain import Ledger, encode_tx, parse_tx
from .config import NETWORKS, WIRED, LinkProfile, RunConfig
from .device import Device
from .edge import Edge
from .iot_scenarios import KIND, device_events
from .network import transmit
from .suites import get_suite
from .utils import Timer, mean, percentile


# ------------------------------------------------------------------------------------------------ ordonnanceur
class Sched:
    def __init__(self):
        self.now = 0.0
        self.q: List[Tuple[float, int, Generator]] = []
        self._c = itertools.count()
        self.free: Dict[str, float] = {}
        self.busy: Dict[str, float] = defaultdict(float)

    def spawn(self, gen: Generator, delay: float = 0.0):
        heapq.heappush(self.q, (self.now + delay, next(self._c), gen))

    def run(self):
        while self.q:
            t, _, g = heapq.heappop(self.q)
            self.now = t
            try:
                req = next(g)
            except StopIteration:
                continue
            if req[0] == "cpu":                       # occupe une ressource (file FIFO)
                _, res, dur = req
                start = max(self.now, self.free.get(res, 0.0))
                end = start + dur
                self.free[res] = end
                self.busy[res] += dur
                heapq.heappush(self.q, (end, next(self._c), g))
            else:                                     # ('sleep', dt)
                heapq.heappush(self.q, (self.now + req[1], next(self._c), g))


class Batcher:
    """Regroupe les transactions pré-vérifiées avant l'envoi au registre (scénarios A et C)."""

    def __init__(self, sim: "Simulation"):
        self.sim, self.items, self.token = sim, [], 0

    def add(self, rec, tx, sig, urgent: bool):
        sc = self.sim.cfg.scenario
        self.items.append((rec, tx, sig))
        if len(self.items) >= sc.batch_size or urgent:
            self.flush()
        elif len(self.items) == 1:
            self.sim.sched.spawn(self._timer(self.token))

    def _timer(self, tok: int):
        yield ("sleep", self.sim.cfg.scenario.batch_timeout_s)
        if tok == self.token and self.items:
            self.flush()

    def flush(self):
        items, self.items = self.items, []
        self.token += 1
        self.sim.sched.spawn(self.sim._ledger_pipeline(items))


def peak_rss_mb() -> float:
    try:
        import resource  # Linux / macOS
        v = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return v / (1024 * 1024) if os.uname().sysname == "Darwin" else v / 1024
    except Exception:
        mi = psutil.Process().memory_info()           # Windows
        return getattr(mi, "peak_wset", mi.rss) / (1024 * 1024)


# ------------------------------------------------------------------------------------------------ simulation
class Simulation:
    def __init__(self, cfg: RunConfig):
        self.cfg = cfg
        sc = cfg.scenario
        self.suite = get_suite(sc.suite_kind, cfg.kem_alg, cfg.sig_alg, cfg.backend)
        self.link = cfg.network if isinstance(cfg.network, LinkProfile) else NETWORKS[cfg.network]
        self.sched = Sched()
        self.ledger = Ledger(self.suite, cfg.block_size)
        self.edge = Edge(self.suite, "edge-0", sc.edge_preverify, sc.pk_cache, self.ledger.get_pk)
        self.batcher = Batcher(self)
        self.records: List[dict] = []
        self.ops: Dict[str, List[float]] = defaultdict(list)
        self.dev_cpu: Dict[str, float] = defaultdict(float)
        self.cnt: Dict[str, float] = defaultdict(float)
        self.devices: List[Device] = []
        self._seal_timer_on = False
        self._ledger_q: deque = deque()          # lots arrivés au registre, traités un par un (FIFO)
        self._ledger_busy = False
        self._rng_dev: Dict[str, random.Random] = {}
        self.hs_times: List[float] = []

    # ------------------------------------------------------------------------------------------ préparation
    def _warmup(self):
        pk, sk = self.suite.sig_keygen()
        for _ in range(15):
            s = self.suite.sign(sk, b"warm")
            self.suite.verify(pk, b"warm", s)
            kp, ks = self.suite.kem_keygen()
            ct, ss = self.suite.kem_encaps(kp)
            self.suite.kem_decaps(ks, ct)

    def _setup(self):
        cfg = self.cfg
        rng = random.Random(cfg.seed)
        self._warmup()
        events = []
        for i in range(cfg.workload.n_devices):
            d = Device(f"dev-{i:04d}", KIND, self.suite, self.edge.id, self.edge.pk)
            self.devices.append(d)
            self.ledger.register_device(d.id, d.pk)           # provisionnement permissionné (hors mesure)
            self._rng_dev[d.id] = random.Random(cfg.seed * 1000 + i)
            inj_rng = random.Random(cfg.seed * 7919 + i)      # attaques injectées : identiques dans A, B et C
            for ev in device_events(cfg.workload, rng):
                events.append((d, ev, inj_rng.random(), inj_rng.random()))
        while self.ledger.mempool:
            self.ledger.seal(0)
        self.setup_chain_bytes = self.ledger.chain_bytes()
        events.sort(key=lambda x: x[1].t)
        if cfg.workload.max_tx:
            events = events[:cfg.workload.max_tx]
        per_dev: Dict[str, list] = defaultdict(list)
        for d, ev, r1, r2 in events:
            per_dev[d.id].append((ev, r1, r2))
        return per_dev

    # ------------------------------------------------------------------------------------------ réseau
    def _radio(self, dev: Device, nbytes: int, direction: str, attack: bool = False):
        r = transmit(self.link, nbytes, self._rng_dev[dev.id])
        if attack:                                   # trame de l'attaquant : comptée à part, pas dans le coût de l'appareil
            self.cnt["attack_bytes"] += r.wire_bytes
            yield ("sleep", r.time_s)
            return
        self.cnt[f"radio_{direction}_bytes"] += r.wire_bytes
        self.cnt[f"radio_{direction}_packets"] += r.packets + r.retx
        self.cnt["retx"] += r.retx
        self.cnt["radio_payload_bytes"] += nbytes
        self.dev_bytes[dev.id][direction] += r.wire_bytes
        yield ("sleep", r.time_s)

    def _wired(self, nbytes: int):
        ser = (nbytes + WIRED.header) * 8 / WIRED.bw_bps
        self.cnt["edge_ledger_bytes"] += nbytes + WIRED.header
        yield ("cpu", "edge_link", ser)          # file FIFO : garantit l'ordre d'arrivée
        yield ("sleep", WIRED.latency_s)

    def _fetch_pk(self):
        yield from self._wired(40)               # requête au registre
        yield from self._wired(self.suite.sizes["sig_pk"] + 40)   # réponse avec la clé publique

    # ------------------------------------------------------------------------------------------ processus
    def _handshake(self, dev: Device):
        f, res = self.cfg.device_factor, f"dev:{dev.id}"
        t_start = self.sched.now
        with Timer() as t:
            wire1 = dev.start_handshake()
        yield from self._dev_cpu(dev, res, t.dt * f, "dev_hs")
        yield from self._radio(dev, len(wire1), "up")
        pk, hit = self.edge.lookup_pk(dev.id)
        if not hit:
            yield from self._fetch_pk()
        with Timer() as t:
            wire2 = self.edge.handshake(wire1, pk)
        self.ops["edge_hs"].append(t.dt)
        yield ("cpu", "edge", t.dt)
        yield from self._radio(dev, len(wire2), "down")
        with Timer() as t:
            dev.finish_handshake(wire2)
        yield from self._dev_cpu(dev, res, t.dt * f, "dev_hs")
        self.hs_times.append(self.sched.now - t_start)
        self.cnt["handshakes"] += 1
        self.cnt["hs_bytes"] += len(wire1) + len(wire2)

    def _dev_cpu(self, dev, res, dur, label):
        self.dev_cpu[dev.id] += dur
        self.ops[label].append(dur / self.cfg.device_factor)
        yield ("cpu", res, dur)

    def _choose_attack(self, ev, roll: float, pick: float):
        """Attaque ciblée selon le risque de la mesure. Renvoie une étiquette ou None."""
        w = self.cfg.workload
        if ev.risk == "alert":                                    # dépassement réel : masquer / rejouer du « normal »
            if roll >= w.attack_p_alert:
                return None
            return "mask_alert" if pick < 0.5 else ("replay_normal" if pick < 0.8 else "bad_sig")
        if ev.risk == "near":                                     # proche du seuil : provoquer une fausse alarme
            if roll >= w.attack_p_near:
                return None
            return "forge_alarm" if pick < 0.6 else "bad_sig"
        if roll >= w.invalid_rate:                                # bruit de fond
            return None
        return "bad_sig" if pick < 1 / 3 else ("tampered" if pick < 2 / 3 else "replay_normal")

    def _forge(self, dev: Device, label: str, ev, tx: bytes, sig: bytes, ts_ms: int):
        """Construit la transaction falsifiée (mêmes nonce et signature que la légitime, valeur modifiée)."""
        w = self.cfg.workload
        n = dev.nonce
        if label == "mask_alert":      # valeur ALTÉRÉE après signature pour MASQUER le dépassement
            return encode_tx(dev.id, "telemetry", n, {"T": round(w.t_limit - 8.0, 1), "H": ev.payload["H"], "al": 0}, ts_ms), sig
        if label == "forge_alarm":     # valeur ALTÉRÉE après signature pour déclencher une FAUSSE alarme
            return encode_tx(dev.id, "alert", n, {"T": round(w.t_limit + 4.0, 1), "H": ev.payload["H"], "al": 1}, ts_ms), sig
        if label == "replay_normal" and dev.last_normal is not None:   # REJEU d'une valeur normale
            return dev.last_normal
        if label == "tampered":
            return tx[:-2] + bytes([tx[-2] ^ 1]) + tx[-1:], sig
        b = bytearray(sig)                                              # signature CORROMPUE (1 bit)
        b[len(b) // 2] ^= 0x01
        return tx, bytes(b)

    def _device_proc(self, dev: Device, events):
        sc, f, res = self.cfg.scenario, self.cfg.device_factor, f"dev:{dev.id}"
        for ev, roll, pick in events:
            if self.sched.now < ev.t:
                yield ("sleep", ev.t - self.sched.now)
            rec = {"id": len(self.records), "dev": dev.id, "tkind": ev.kind, "t_gen": ev.t, "status": "pending",
                   "reason": "", "inj": None, "risk": ev.risk, "first_alert": ev.first_alert,
                   "T": ev.payload.get("T"), "H": ev.payload.get("H")}
            self.records.append(rec)
            if dev.channel is None or dev.tx_in_session >= sc.session_reuse:
                yield from self._handshake(dev)
            ts_ms = int(self.sched.now * 1000)
            tx = dev.build_tx(ev.kind, ev.payload, ts_ms)
            with Timer() as t:
                sig = dev.sign_tx(tx)
            yield from self._dev_cpu(dev, res, t.dt * f, "dev_sign")
            rec["sig"] = sig[:8].hex()
            label = self._choose_attack(ev, roll, pick)
            if label is not None:                       # l'attaquant glisse une transaction falsifiée AVANT la légitime
                ftx, fsig = self._forge(dev, label, ev, tx, sig, ts_ms)
                _fp = (parse_tx(ftx) or {}).get("p") or {}
                frec = {"id": len(self.records), "dev": dev.id, "tkind": "forged", "t_gen": ev.t, "status": "pending",
                        "reason": "", "inj": label, "risk": ev.risk, "first_alert": False,
                        "T": _fp.get("T"), "H": _fp.get("H")}
                frec["sig"] = fsig[:8].hex()
                self.records.append(frec)
                fframe = dev.seal_raw(ftx, fsig)
                frec["t_sent"] = self.sched.now
                yield from self._radio(dev, len(fframe), "up", attack=True)
                self.sched.spawn(self._edge_pipeline(frec, fframe, False))
            with Timer() as t:
                frame = dev.seal_tx(tx, sig)
            yield from self._dev_cpu(dev, res, t.dt * f, "dev_seal")
            if ev.kind != "alert":
                dev.last_normal = (tx, sig)
            rec["t_sent"] = self.sched.now
            yield from self._radio(dev, len(frame), "up")
            self.sched.spawn(self._edge_pipeline(rec, frame, ev.priority))

    def _edge_pipeline(self, rec: dict, frame: bytes, priority: bool):
        sc = self.cfg.scenario
        dev_id = self.edge.session_device(frame)
        pk = None
        if sc.edge_preverify and dev_id is not None:
            pk, hit = self.edge.lookup_pk(dev_id)
            if not hit:
                yield from self._fetch_pk()
        with Timer() as t:
            r = self.edge.handle_frame(frame, pk)
        self.ops["edge_frame"].append(t.dt)
        yield ("cpu", "edge", t.dt)
        rec["t_edge"] = self.sched.now
        if not r.ok:
            rec["status"], rec["reason"] = "rejected_edge", r.reason
            return
        self.batcher.add(rec, r.tx, r.sig, priority and sc.priority_flush)

    def _ledger_pipeline(self, items):
        nbytes = 16 + sum(len(tx) + len(sig) + 8 for _, tx, sig in items)
        yield from self._wired(nbytes)
        # Le registre traite les lots UN PAR UN, dans l'ordre d'arrivée (file FIFO). Sans cela, sous forte charge,
        # deux lots pouvaient être vérifiés en même temps et s'entremêler : la transaction n+1 d'un capteur était
        # admise avant la n, et la n était rejetée à tort comme « replay_nonce ».
        self._ledger_q.append(items)
        if self._ledger_busy:                   # un lot est déjà en cours : il traitera celui-ci ensuite
            return
        self._ledger_busy = True
        while self._ledger_q:
            yield from self._ledger_batch(self._ledger_q.popleft())
        self._ledger_busy = False

    def _ledger_batch(self, items):
        for rec, tx, sig in items:
            with Timer() as t:
                ok, why = self.ledger.admit(tx, sig, rec)
            self.ops["ledger_admit"].append(t.dt)
            yield ("cpu", "ledger", t.dt)
            rec["t_accept"] = self.sched.now
            if ok:
                rec["status"] = "accepted"
            else:
                rec["status"], rec["reason"] = "rejected_ledger", why
        if self.cfg.alert_fast_seal and any(r["tkind"] == "alert" and r["status"] == "accepted" for r, _, _ in items):
            yield from self._seal_now()                  # une alerte ne attend pas que le bloc se remplisse
        yield from self._maybe_seal()

    def _maybe_seal(self):
        while len(self.ledger.mempool) >= self.cfg.block_size:
            yield from self._seal_now()
        if self.ledger.mempool and not self._seal_timer_on:
            self._seal_timer_on = True
            self.sched.spawn(self._seal_timer())

    def _seal_timer(self):
        yield ("sleep", self.cfg.block_timeout_s)
        self._seal_timer_on = False
        if self.ledger.mempool:
            yield from self._seal_now()
        yield from self._maybe_seal()

    def _seal_now(self):
        with Timer() as t:
            blk, metas = self.ledger.seal(int(self.sched.now * 1000))
        self.ops["ledger_seal"].append(t.dt)
        yield ("cpu", "ledger", t.dt)
        if self.cfg.validators > 1 and blk is not None:       # validateurs supplémentaires, en parallèle
            with Timer() as t2:
                assert self.ledger.revalidate_block(blk)
            yield ("sleep", t2.dt)
        for rec in metas:
            if rec is not None and rec["status"] == "accepted":
                rec["status"], rec["t_commit"], rec["block"] = "committed", self.sched.now, blk.height

    # ------------------------------------------------------------------------------------------ exécution
    def run(self) -> Dict[str, Any]:
        self.dev_bytes: Dict[str, Dict[str, int]] = defaultdict(lambda: {"up": 0, "down": 0})
        rss0 = peak_rss_mb()
        per_dev = self._setup()
        gc.collect()
        for d in self.devices:
            if d.id in per_dev:
                self.sched.spawn(self._device_proc(d, per_dev[d.id]))
        self.sched.run()
        with Timer() as ta:
            chain_ok, chain_msg = self.ledger.validate_chain(full=True)
        return self._summarize(chain_ok, chain_msg, ta.dt, peak_rss_mb() - rss0)

    # ------------------------------------------------------------------------------------------ résultats
    def _summarize(self, chain_ok, chain_msg, audit_s, rss_delta_mb) -> Dict[str, Any]:
        cfg, sc, R = self.cfg, self.cfg.scenario, self.records
        valid = [r for r in R if r["inj"] is None]
        inv = [r for r in R if r["inj"] is not None]
        committed = [r for r in valid if r["status"] == "committed"]
        e2e = [r["t_commit"] - r["t_gen"] for r in committed]
        acc = [r["t_accept"] - r["t_gen"] for r in committed]
        t0 = min((r["t_gen"] for r in R), default=0.0)
        t1 = max((r["t_commit"] for r in committed), default=t0)
        span = max(t1 - t0, 1e-9)
        n_valid = max(len(valid), 1)
        n_ok = max(len(committed), 1)
        ms = lambda v, q=50: percentile(v, q) * 1e3   # noqa: E731
        sz = self.suite.sizes
        c = self.cnt
        dev_cpu_total = sum(self.dev_cpu.values())
        up = sum(b["up"] for b in self.dev_bytes.values())
        down = sum(b["down"] for b in self.dev_bytes.values())
        e = cfg.energy
        dev_energy = dev_cpu_total * e.p_cpu_w + up * e.e_tx_j_per_byte + down * e.e_rx_j_per_byte
        edge_rej = [r for r in inv if r["status"] == "rejected_edge"]
        led_rej = [r for r in inv if r["status"] == "rejected_ledger"]
        chain_growth = (self.ledger.chain_bytes() - self.setup_chain_bytes)
        alerts = [r for r in valid if r["tkind"] == "alert"]
        alerts_ok = [r for r in alerts if r["status"] == "committed"]
        firsts = [r for r in alerts_ok if r["first_alert"]]
        a_acc = [r["t_accept"] - r["t_gen"] for r in alerts_ok]
        a_com = [r["t_commit"] - r["t_gen"] for r in alerts_ok]
        f_acc = [r["t_accept"] - r["t_gen"] for r in firsts]
        f_com = [r["t_commit"] - r["t_gen"] for r in firsts]
        crit = [r for r in inv if r["risk"] in ("alert", "near")]
        att_labels = ("mask_alert", "replay_normal", "forge_alarm", "bad_sig", "tampered")
        att = {}
        for lab in att_labels:
            sel = [r for r in inv if r["inj"] == lab]
            att[f"att_{lab}_n"] = len(sel)
            att[f"att_{lab}_rejected"] = sum(1 for r in sel if r["status"].startswith("rejected"))
        out: Dict[str, Any] = {
            # identification
            "scenario": sc.key, "suite": self.suite.name, "network": self.link.name, "loss": self.link.loss, "device_factor": cfg.device_factor,
            "n_devices": cfg.workload.n_devices, "rate_scale": cfg.workload.rate_scale,
            "session_reuse": sc.session_reuse, "pk_cache": int(sc.pk_cache), "preverify": int(sc.edge_preverify),
            "batch_size": sc.batch_size, "seed": cfg.seed,
            # volumes
            "tx_total": len(R), "tx_valid": len(valid), "tx_invalid": len(inv), "tx_committed": len(committed),
            # latences (ms) : bout en bout = génération -> bloc scellé
            "lat_e2e_p50_ms": ms(e2e), "lat_e2e_p95_ms": ms(e2e, 95), "lat_accept_p50_ms": ms(acc),
            "lat_accept_p95_ms": ms(acc, 95),
            "handshake_e2e_p50_ms": ms(self.hs_times), "handshake_e2e_p95_ms": ms(self.hs_times, 95),
            "handshakes": int(c["handshakes"]),
            # primitives mesurées sur CE PC (non mises à l'échelle)
            "pc_sign_p50_ms": ms(self.ops["dev_sign"]), "pc_sign_p95_ms": ms(self.ops["dev_sign"], 95),
            "edge_frame_p50_ms": ms(self.ops["edge_frame"]), "ledger_admit_p50_ms": ms(self.ops["ledger_admit"]),
            "ledger_seal_p50_ms": ms(self.ops["ledger_seal"]), "edge_hs_p50_ms": ms(self.ops["edge_hs"]),
            # débit
            "throughput_tps": len(committed) / span, "offered_tps": len(valid) / max(cfg.workload.duration_s, 1e-9),
            # alertes : dépassement de la limite de température (résultat clé du cas d'usine)
            "alerts": len(alerts), "alerts_first": len(firsts), "alert_delivery": len(alerts_ok) / max(len(alerts), 1),
            "alert_first_accept_p50_ms": ms(f_acc), "alert_first_accept_p95_ms": ms(f_acc, 95),
            "alert_first_accept_max_ms": max(f_acc, default=0.0) * 1e3,
            "alert_first_commit_p50_ms": ms(f_com), "alert_first_commit_p95_ms": ms(f_com, 95),
            "alert_accept_p50_ms": ms(a_acc), "alert_accept_p95_ms": ms(a_acc, 95),
            "alert_commit_p50_ms": ms(a_com), "alert_commit_p95_ms": ms(a_com, 95),
            # attaques ciblées
            "att_total": len(inv), "att_critical": len(crit),
            "att_critical_rejected": sum(1 for r in crit if r["status"].startswith("rejected")),
            "attack_B_total": c["attack_bytes"], **att,
            # ressources
            "edge_util": self.sched.busy["edge"] / span, "ledger_util": self.sched.busy["ledger"] / span,
            "dev_cpu_ms_per_tx": dev_cpu_total * 1e3 / n_valid,
            "rss_delta_mb": rss_delta_mb,
            "dev_footprint_B": self.devices[0].footprint_bytes() if self.devices else 0,
            "dev_transient_B": sz["kem_pk"] + sz["kem_sk"] + sz["kem_ct"] + sz["kem_ss"] + sz["sig"],
            "pk_B": sz["sig_pk"], "sig_B": sz["sig"], "kem_pk_B": sz["kem_pk"], "kem_ct_B": sz["kem_ct"],
            # communication
            "radio_up_B_per_tx": up / n_valid, "radio_down_B_per_tx": down / n_valid,
            "radio_total_B_per_tx": (up + down) / n_valid,
            "radio_packets_per_tx": (c["radio_up_packets"] + c["radio_down_packets"]) / n_valid,
            "retx_total": int(c["retx"]), "retx_per_tx": c["retx"] / n_valid,
            "hs_bytes_per_handshake": c["hs_bytes"] / max(c["handshakes"], 1),
            "edge_ledger_B_per_tx": c["edge_ledger_bytes"] / n_valid,
            # registre
            "ledger_growth_B_per_tx": chain_growth / n_ok, "blocks": len(self.ledger.chain),
            "chain_valid": int(chain_ok), "chain_audit_s": audit_s,
            # fiabilité / sécurité
            "valid_reject_rate": 1 - len(committed) / n_valid,       # fausses alertes : doit être 0
            "invalid_accept": sum(1 for r in inv if r["status"] in ("committed", "accepted")),  # doit être 0
            "invalid_rej_edge": len(edge_rej), "invalid_rej_ledger": len(led_rej),
            "early_reject_share": len(edge_rej) / max(len(inv), 1),
            # énergie (MODÈLE, voir config.EnergyModel)
            "energy_dev_mJ_per_tx": dev_energy * 1e3 / n_valid,
        }
        return out


def run_once(cfg: RunConfig) -> Dict[str, Any]:
    return Simulation(cfg).run()
