"""
API du tableau de bord PQ-6G (FastAPI).

Expose les résultats produits par run_benchmark.py / analyze.py / trace_run.py / bench_primitives.py
et permet de relancer ces scripts depuis l'interface Angular. La sortie des scripts est diffusée
en direct (Server-Sent Events) vers la console de l'interface.

Lancement (dans ~/pq6g_project, venv activé) :
    uvicorn api.server:app --host 127.0.0.1 --port 8000 --reload
"""
from __future__ import annotations

import asyncio
import csv
import json
import os
import signal
import sys
import time
import uuid
from collections import deque
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse, StreamingResponse
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
FIGS = RESULTS / "figs"
PYTHON = sys.executable

# --------------------------------------------------------------------------------------------
# Métadonnées : scénarios, expériences, commandes autorisées
# --------------------------------------------------------------------------------------------
SCENARIOS = {
    "A": {"label": "A", "name": "Classique", "crypto": "ECDSA-P256 + ECDH-P256", "edge": "assiste (référence)"},
    "B": {"label": "B", "name": "PQ sans edge", "crypto": "ML-DSA-44 + ML-KEM-768", "edge": "simple relais"},
    "C": {"label": "C", "name": "PQ avec edge", "crypto": "ML-DSA-44 + ML-KEM-768",
          "edge": "pré-vérification, sessions, cache, lots, priorité alertes"},
}

EXPERIMENTS = {
    "main": {"title": "Référence", "question": "A, B, C dans les conditions normales", "x": None, "fig": "fig_main.png"},
    "alert": {"title": "Alerte", "question": "Délai de l'alerte jusqu'au registre selon le réseau", "x": "net",
              "fig": "fig_alert.png"},
    "attack": {"title": "Attaques", "question": "La sécurité tient-elle quand les attaques augmentent ?", "x": "attack_p",
               "fig": "fig_attack.png"},
    "load": {"title": "Charge", "question": "Comportement sous charge (fréquence d'envoi ×1 … ×200)", "x": "rate_scale",
             "fig": "fig_load.png"},
    "network": {"title": "Réseau", "question": "Effet du réseau (6g_sim, 5g_iot, nb_iot, lora_like)", "x": "net",
                "fig": "fig_network.png"},
    "loss": {"title": "Pertes", "question": "Effet des pertes de paquets (0 à 10 %)", "x": "loss", "fig": "fig_loss.png"},
    "devices": {"title": "Capteurs", "question": "Effet du nombre de capteurs", "x": "n", "fig": "fig_devices.png"},
    "devprof": {"title": "Profil appareil", "question": "Un capteur plus faible change-t-il quelque chose ?",
                "x": "profile", "fig": "fig_device_profile.png"},
    "ablation": {"title": "Ablation", "question": "Apport isolé de chaque mécanisme de l'edge", "x": "label",
                 "fig": "fig_ablation.png"},
    "kem_sig": {"title": "ML-KEM × ML-DSA", "question": "Coût d'une sécurité plus forte (scénario C)", "x": "label",
                "fig": "fig_kem_sig.png"},
}

NETWORKS = ["6g_sim", "5g_iot", "nb_iot", "lora_like"]
PROFILES = ["pc", "rpi_like", "mcu_like"]

# Chaque commande : script + paramètres autorisés (type, bornes/choix). Aucun shell n'est utilisé.
COMMANDS: Dict[str, Dict[str, Any]] = {
    "tests": {"title": "Tests de correction", "desc": "python -m pytest -q (27 tests attendus)",
              "argv": ["-m", "pytest", "-q"], "params": {}, "refresh": False},
    "bench": {"title": "Primitives crypto", "desc": "Temps et tailles de chaque opération (sign, verify, encaps…)",
              "argv": ["bench_primitives.py", "--csv", "results/primitives.csv"],
              "params": {"n": {"type": "int", "min": 10, "max": 5000, "default": 300, "flag": "--n"}},
              "refresh": True},
    "demo": {"title": "Démo pas à pas", "desc": "2 capteurs : session, alerte, attaques, chaîne",
             "argv": ["demo.py"],
             "params": {"classic": {"type": "bool", "default": False, "flag": "--classic"}}, "refresh": False},
    "signatures": {"title": "Signatures", "desc": "Clés publiques et signatures de chaque capteur",
                   "argv": ["show_signatures.py"],
                   "params": {"devices": {"type": "int", "min": 1, "max": 20, "default": 2, "flag": "--devices"},
                              "classic": {"type": "bool", "default": False, "flag": "--classic"}},
                   "refresh": False},
    "trace": {"title": "Trace A/B/C", "desc": "Simulation courte, une ligne par transaction (results/trace_*.csv)",
              "argv": ["trace_run.py"],
              "params": {"devices": {"type": "int", "min": 1, "max": 50, "default": 6, "flag": "--devices"},
                         "duration": {"type": "float", "min": 5, "max": 300, "default": 40, "flag": "--duration"},
                         "network": {"type": "choice", "choices": NETWORKS, "default": "6g_sim", "flag": "--network"},
                         "limit": {"type": "float", "min": 20, "max": 80, "default": 35, "flag": "--limit"}},
              "refresh": True},
    "benchmark": {"title": "Campagne d'expériences", "desc": "run_benchmark.py (rapide : --quick)",
                  "argv": ["run_benchmark.py"],
                  "params": {"experiment": {"type": "choice", "choices": list(EXPERIMENTS) + ["all"],
                                            "default": "main", "flag": "--experiment"},
                             "quick": {"type": "bool", "default": True, "flag": "--quick"},
                             "repeats": {"type": "int", "min": 1, "max": 10, "default": 3, "flag": "--repeats"},
                             "network": {"type": "choice", "choices": NETWORKS, "default": "6g_sim",
                                         "flag": "--network"},
                             "device_profile": {"type": "choice", "choices": PROFILES, "default": "pc",
                                                "flag": "--device-profile"}},
                  "refresh": True},
    "analyze": {"title": "Analyse", "desc": "Tableaux et figures à partir des fichiers bruts",
                "argv": ["analyze.py"], "params": {}, "refresh": True},
}


# --------------------------------------------------------------------------------------------
# Lecture des fichiers de résultats
# --------------------------------------------------------------------------------------------
def _num(v: str) -> Any:
    if v is None or v == "":
        return None
    try:
        f = float(v)
    except ValueError:
        return v
    return int(f) if f.is_integer() and "." not in v and "e" not in v.lower() else f


def read_csv(path: Path) -> Dict[str, Any]:
    if not path.is_file():
        raise HTTPException(404, f"{path.relative_to(ROOT)} introuvable : lancez la commande correspondante.")
    with path.open(encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        rows = [{k: _num(v) for k, v in row.items()} for row in r]
        return {"file": str(path.relative_to(ROOT)), "columns": r.fieldnames or [], "rows": rows,
                "mtime": path.stat().st_mtime}


def _safe_name(name: str) -> str:
    if not name.replace("_", "").isalnum():
        raise HTTPException(400, "nom invalide")
    return name


# --------------------------------------------------------------------------------------------
# Console : diffusion des lignes de log à tous les clients (SSE)
# --------------------------------------------------------------------------------------------
class Console:
    def __init__(self, history: int = 2000):
        self.history: deque = deque(maxlen=history)
        self.subscribers: List[asyncio.Queue] = []
        self.seq = 0

    def emit(self, text: str, stream: str = "system", job: Optional[str] = None):
        self.seq += 1
        evt = {"seq": self.seq, "ts": time.time(), "stream": stream, "job": job, "text": text.rstrip("\n")}
        self.history.append(evt)
        for q in list(self.subscribers):
            try:
                q.put_nowait(evt)
            except asyncio.QueueFull:
                pass

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=5000)
        self.subscribers.append(q)
        return q

    def unsubscribe(self, q: asyncio.Queue):
        if q in self.subscribers:
            self.subscribers.remove(q)


console = Console()


class Job:
    def __init__(self, command: str, argv: List[str]):
        self.id = uuid.uuid4().hex[:8]
        self.command = command
        self.argv = argv
        self.status = "running"
        self.returncode: Optional[int] = None
        self.started = time.time()
        self.ended: Optional[float] = None
        self.proc: Optional[asyncio.subprocess.Process] = None

    def to_dict(self):
        return {"id": self.id, "command": self.command, "cmdline": "python " + " ".join(self.argv),
                "status": self.status, "returncode": self.returncode, "started": self.started, "ended": self.ended,
                "refresh": COMMANDS[self.command]["refresh"]}


JOBS: Dict[str, Job] = {}


def build_argv(command: str, args: Dict[str, Any]) -> List[str]:
    spec = COMMANDS.get(command)
    if spec is None:
        raise HTTPException(400, f"commande inconnue : {command}")
    argv = list(spec["argv"])
    for key, val in (args or {}).items():
        p = spec["params"].get(key)
        if p is None:
            raise HTTPException(400, f"paramètre non autorisé : {key}")
        t = p["type"]
        if t == "bool":
            if bool(val):
                argv.append(p["flag"])
            continue
        if t in ("int", "float"):
            try:
                v = int(val) if t == "int" else float(val)
            except (TypeError, ValueError):
                raise HTTPException(400, f"{key} doit être un nombre")
            if not (p["min"] <= v <= p["max"]):
                raise HTTPException(400, f"{key} doit être entre {p['min']} et {p['max']}")
            argv += [p["flag"], str(v)]
        elif t == "choice":
            if val not in p["choices"]:
                raise HTTPException(400, f"{key} : valeur non autorisée")
            argv += [p["flag"], str(val)]
    return argv


async def _pump(stream: asyncio.StreamReader, name: str, job: Job):
    while True:
        line = await stream.readline()
        if not line:
            break
        console.emit(line.decode("utf-8", "replace"), name, job.id)


async def run_job(job: Job):
    console.emit(f"$ python {' '.join(job.argv)}", "cmd", job.id)
    env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8", MPLBACKEND="Agg")
    try:
        job.proc = await asyncio.create_subprocess_exec(
            PYTHON, "-u", *job.argv, cwd=str(ROOT), env=env,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, start_new_session=True)
        await asyncio.gather(_pump(job.proc.stdout, "stdout", job), _pump(job.proc.stderr, "stderr", job))
        job.returncode = await job.proc.wait()
        if job.status != "stopped":
            job.status = "done" if job.returncode == 0 else "failed"
    except Exception as e:  # noqa: BLE001
        job.status = "failed"
        console.emit(f"erreur : {e}", "stderr", job.id)
    job.ended = time.time()
    console.emit(f"[{job.command}] terminé ({job.status}, code {job.returncode}) en {job.ended - job.started:.1f} s",
                 "exit", job.id)


# --------------------------------------------------------------------------------------------
# Application
# --------------------------------------------------------------------------------------------
app = FastAPI(title="PQ-6G API", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:4200", "http://127.0.0.1:4200"],
                   allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def log_requests(request: Request, call_next):
    t0 = time.perf_counter()
    resp = await call_next(request)
    path = request.url.path
    if path.startswith("/api") and not path.startswith("/api/console") and not path.startswith("/api/jobs"):
        console.emit(f"{request.method} {path} → {resp.status_code} ({(time.perf_counter() - t0) * 1e3:.1f} ms)", "http")
    return resp


@app.on_event("startup")
async def _startup():
    console.emit(f"API PQ-6G démarrée — dossier {ROOT}", "system")
    console.emit(f"interpréteur : {PYTHON}", "system")


@app.get("/api/health")
def health():
    backend = "inconnu"
    try:
        sys.path.insert(0, str(ROOT))
        from pq6g.suites import get_pq_backend  # noqa: WPS433
        b = get_pq_backend("auto")
        backend = getattr(b, "name", type(b).__name__)
    except Exception as e:  # noqa: BLE001
        backend = f"indisponible ({e.__class__.__name__})"
    return {"status": "ok", "python": sys.version.split()[0], "pq_backend": backend, "root": str(ROOT),
            "results": RESULTS.is_dir(), "time": time.time()}


@app.get("/api/meta")
def meta():
    return {"scenarios": SCENARIOS, "experiments": EXPERIMENTS,
            "commands": {k: {kk: v[kk] for kk in ("title", "desc", "params", "refresh")} for k, v in COMMANDS.items()}}


@app.get("/api/summary")
def summary():
    """Tableau principal (médianes A/B/C) + chiffres clés."""
    data = read_csv(RESULTS / "table_main.csv")
    return data


@app.get("/api/experiments/{name}")
def experiment(name: str):
    name = _safe_name(name)
    if name not in EXPERIMENTS:
        raise HTTPException(404, "expérience inconnue")
    table = read_csv(RESULTS / f"table_{name}.csv")
    return {"name": name, **EXPERIMENTS[name], "table": table}


@app.get("/api/raw/{name}")
def raw(name: str):
    name = _safe_name(name)
    if name not in EXPERIMENTS:
        raise HTTPException(404, "fichier inconnu")
    return read_csv(RESULTS / f"{name}.csv")


@app.get("/api/primitives")
def primitives():
    return read_csv(RESULTS / "primitives.csv")


@app.get("/api/traces/{label}")
def trace(label: str):
    if label not in SCENARIOS:
        raise HTTPException(404, "scénario inconnu")
    d = read_csv(RESULTS / f"trace_{label}.csv")
    rows = d["rows"]
    forged = [r for r in rows if r["tkind"] == "forged"]
    legit = [r for r in rows if r["tkind"] != "forged"]
    alerts = [r for r in legit if r["tkind"] == "alert"]
    reasons: Dict[str, int] = {}
    attacks: Dict[str, Dict[str, int]] = {}
    for r in forged:
        reasons[r["reason"] or "?"] = reasons.get(r["reason"] or "?", 0) + 1
        a = attacks.setdefault(r["attack"] or "?", {"n": 0, "rejected": 0, "edge": 0, "ledger": 0})
        a["n"] += 1
        if str(r["status"]).startswith("rejected"):
            a["rejected"] += 1
            a["edge" if r["status"] == "rejected_edge" else "ledger"] += 1
    acc = sorted(r["t_accept_ms"] for r in alerts if isinstance(r["t_accept_ms"], (int, float)))
    d["stats"] = {
        "legit": len(legit), "alerts": len(alerts), "forged": len(forged),
        "committed": sum(r["status"] == "committed" for r in legit),
        "forged_rejected": sum(str(r["status"]).startswith("rejected") for r in forged),
        "forged_accepted": sum(r["status"] in ("accepted", "committed") for r in forged),
        "rejected_edge": sum(r["status"] == "rejected_edge" for r in forged),
        "rejected_ledger": sum(r["status"] == "rejected_ledger" for r in forged),
        "blocks": len({r["block"] for r in rows if r["block"] not in (None, "")}),
        "devices": sorted({r["dev"] for r in rows}),
        "alert_accept_p50_ms": acc[len(acc) // 2] if acc else None,
        "reasons": reasons, "attacks": attacks,
    }
    return d


@app.get("/api/figures")
def figures():
    if not FIGS.is_dir():
        return []
    return [{"file": p.name, "mtime": p.stat().st_mtime} for p in sorted(FIGS.glob("*.png"))]


@app.get("/api/figures/{file}")
def figure(file: str):
    p = (FIGS / file).resolve()
    if p.parent != FIGS.resolve() or p.suffix != ".png" or not p.is_file():
        raise HTTPException(404, "figure introuvable")
    return FileResponse(p, media_type="image/png", headers={"Cache-Control": "no-cache"})


@app.get("/api/markdown", response_class=PlainTextResponse)
def markdown():
    p = RESULTS / "tables.md"
    if not p.is_file():
        raise HTTPException(404, "tables.md introuvable : lancez analyze.py")
    return p.read_text(encoding="utf-8")


# ---------------- tâches (exécution des scripts) ----------------
class JobRequest(BaseModel):
    command: str
    args: Dict[str, Any] = {}


@app.get("/api/jobs")
def jobs():
    return [j.to_dict() for j in sorted(JOBS.values(), key=lambda j: -j.started)]


@app.post("/api/jobs")
async def start_job(req: JobRequest):
    if any(j.status == "running" for j in JOBS.values()):
        raise HTTPException(409, "une commande est déjà en cours : attendez la fin ou arrêtez-la")
    argv = build_argv(req.command, req.args)
    job = Job(req.command, argv)
    JOBS[job.id] = job
    asyncio.create_task(run_job(job))
    return job.to_dict()


@app.delete("/api/jobs/{job_id}")
def stop_job(job_id: str):
    job = JOBS.get(job_id)
    if job is None:
        raise HTTPException(404, "tâche inconnue")
    if job.status == "running" and job.proc is not None:
        job.status = "stopped"
        try:
            os.killpg(job.proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        console.emit(f"[{job.command}] arrêt demandé", "system", job.id)
    return job.to_dict()


# ---------------- console (SSE) ----------------
@app.get("/api/console/stream")
async def console_stream(request: Request):
    q = console.subscribe()

    async def gen():
        try:
            for evt in list(console.history):
                yield f"data: {json.dumps(evt, ensure_ascii=False)}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    evt = await asyncio.wait_for(q.get(), timeout=15)
                    yield f"data: {json.dumps(evt, ensure_ascii=False)}\n\n"
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
        finally:
            console.unsubscribe(q)

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/console/clear")
def console_clear():
    console.history.clear()
    return {"ok": True}
