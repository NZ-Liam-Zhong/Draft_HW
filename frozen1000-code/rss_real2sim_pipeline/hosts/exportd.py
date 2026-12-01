"""Export service on C (2026-11-06): runs D's Isaac export + gates for D's runner, so D's workers do not spend
their CPU on it. D's runner (RSS_REMOTE_EXPORT=1) writes <queue>/<name>.req.json and waits for <name>.done.json.
The work is D's own code: this imports D's runner.py from the shared pipeline and calls its isaac_export() with
C's GPUs; the twin, the output and the logs are on the shared AutoDL disk.
Run on C as rss:  python -u exportd.py --gpus 0,1,2"""
import argparse, json, os, sys, threading, time, traceback
from pathlib import Path

Q = Path("/autodl-fs/data/rss/hosts/C/exportq")
os.environ.setdefault("RSS_ROOT", "/home/rss/rss")        # C's tree: same shared repo/pipeline, C's Isaac
sys.path.insert(0, "/autodl-fs/data/rss/shared/rss_real2sim_pipeline/runner")
import runner  # noqa: E402  D's own export code
D_ONLY: set = set()

def log(msg):
    print(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}", flush=True)

def worker(gpu: int, stop: threading.Event):
    while not stop.is_set():
        try:
            _one(gpu)
        except Exception as exc:  # noqa: BLE001  a worker must outlive any error
            log(f"worker gpu {gpu}: {type(exc).__name__}: {exc}"); time.sleep(10)

def _one(gpu: int):
    if True:
        try:  # another worker may claim (rename) a request between the listing and the stat
            # D's production exports first (names <scene>__codex.<t>), then hand-fix/diagnosis jobs; the D-only
            # worker never takes anything else, so D's exports are always picked up within seconds.
            reqs = sorted(Q.glob("*.req.json"), key=lambda p: (0 if "__codex." in p.name else 1,
                                                               p.stat().st_mtime if p.exists() else 0))
            # the D-only worker also takes a hand-fix/diagnosis job, but only when no D export is waiting
            # (user-approved 2026-11-06): D still goes first everywhere, and GPU 2 no longer sits idle
            if gpu in D_ONLY and any("__codex." in r.name for r in reqs):
                reqs = [r for r in reqs if "__codex." in r.name]
        except OSError:
            time.sleep(1); return
        job = None
        for r in reqs:
            work = r.with_name(r.name.replace(".req.json", ".work.json"))
            try:
                r.rename(work); job = work; break   # claim: rename is atomic on one file system
            except OSError:
                continue
        if job is None:
            time.sleep(5); return
        name = job.name.replace(".work.json", "")
        t0 = time.time()
        try:
            req = json.loads(job.read_text())
            log(f"{name}: export on gpu {gpu}")
            res = runner.isaac_export(Path(req["twin"]), Path(req["out"]), gpu, Path(req["logs"]))
            res["exported_on"] = f"C gpu {gpu}"
        except Exception as exc:  # noqa: BLE001
            res = {"service_error": f"{type(exc).__name__}: {exc}", "trace": traceback.format_exc()[-1500:]}
        res["service_seconds"] = round(time.time() - t0, 1)
        tmp = job.with_name(name + ".done.tmp"); tmp.write_text(json.dumps(res, default=str))
        tmp.rename(job.with_name(name + ".done.json")); job.unlink(missing_ok=True)
        log(f"{name}: done in {res['service_seconds']} s ({(res.get('export') or {}).get('exit')}, isaac {res.get('isaac_check_ok')})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--gpus", default="0,1,2")
    ap.add_argument("--d-only", default="2", help="GPUs whose worker serves D's production exports first, and other jobs only when none is waiting")
    a = ap.parse_args()
    D_ONLY.update(int(g) for g in a.d_only.split(",") if g != "")
    Q.mkdir(parents=True, exist_ok=True)
    # a restart must not lose work: requests claimed by a previous instance go back in the queue
    for w in Q.glob("*.work.json"):
        w.rename(w.with_name(w.name.replace(".work.json", ".req.json"))); log(f"requeued {w.name}")
    stop = threading.Event()
    ts = [threading.Thread(target=worker, args=(int(g), stop), daemon=True) for g in a.gpus.split(",")]
    for t in ts: t.start()
    log(f"exportd: {len(ts)} workers on gpus {a.gpus}, queue {Q}")
    while True:
        (Q / "heartbeat").write_text(str(time.time())); time.sleep(30)
