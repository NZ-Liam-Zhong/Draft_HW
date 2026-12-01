"""D runner patch (2026-11-06): with RSS_REMOTE_EXPORT=1, isaac_export() hands the export + gates to C's exportd
(queue on the shared AutoDL disk) and waits; it falls back to the local export when C's service is not alive
(heartbeat older than 2 min), did not claim the request within 3 min, or its export crashed (exit not 0/1).
Apply: python3 patch_remote_export.py <runner.py>"""
import sys
p = sys.argv[1]; t = open(p).read()
old = '''def isaac_export(twin: Path, out: Path, gpu: int, logs: Path) -> dict:
    env = base_env(gpu)'''
assert old in t
new = '''REMOTE_Q = Path("/autodl-fs/data/rss/hosts/C/exportq")


def remote_export(twin: Path, out: Path, logs: Path) -> dict | None:
    """Ask C's exportd to run this export + gates (2026-11-06). None: do it here instead."""
    try:
        if time.time() - float((REMOTE_Q / "heartbeat").read_text()) > 120:
            return None
    except (OSError, ValueError):
        return None
    name = f"{twin.resolve().name}.{int(time.time())}"
    shutil.rmtree(out, ignore_errors=True)
    req = REMOTE_Q / f"{name}.req.json"; tmp = REMOTE_Q / f"{name}.req.tmp"
    tmp.write_text(json.dumps({"twin": str(twin.resolve()), "out": str(out.resolve()), "logs": str(logs.resolve())}))
    tmp.rename(req)
    t0 = time.time(); done = REMOTE_Q / f"{name}.done.json"
    while True:
        if done.exists():
            res = json.loads(done.read_text()); done.unlink(missing_ok=True)
            if "service_error" in res or (res.get("export") or {}).get("exit") not in (0, 1):
                log(f"{twin.name}: C's export failed ({res.get('service_error') or (res.get('export') or {}).get('exit')}); exporting here")
                return None
            return res
        if req.exists() and time.time() - t0 > 180:  # never claimed: take it back and do it here
            try:
                req.unlink(); return None
            except OSError:
                pass  # claimed just now
        if time.time() - t0 > 4 * 3600:
            return None
        time.sleep(10)


def isaac_export(twin: Path, out: Path, gpu: int, logs: Path) -> dict:
    if os.environ.get("RSS_REMOTE_EXPORT") == "1":
        res = remote_export(twin, out, logs)
        if res is not None:
            return res
    env = base_env(gpu)'''
t = t.replace(old, new)
open(p, "w").write(t); print("patched")
