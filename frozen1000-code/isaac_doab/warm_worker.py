"""A warm Isaac worker: one long-lived SimulationApp that runs level1 / measure_start jobs from a queue.

    ~/rss/isaac/bin/python warm_worker.py        (holds its Isaac slot for as long as it lives)

Started by warm_start.sh (one per slot it should hold, restarted when it exits). Each job opens its stage fresh,
attaches PhysX, runs exactly level1.run(), detaches and drops the stage. The worker exits (and is restarted) when
the toolkit's source changes, after MAX_JOBS jobs, or on /tmp/doab_warm/stop. Outputs are the cold run's.
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("OMNI_KIT_ACCEPT_EULA", "YES")
os.environ["DOAB_NO_WARM"] = "1"  # never submit to ourselves
Q = Path(os.environ.get("DOAB_WARM_DIR", "/tmp/doab_warm"))
MAX_JOBS = int(os.environ.get("DOAB_WARM_MAX_JOBS", "40"))
SRC = [HERE / f for f in ("doab_eval.py", "level1.py", "warm_worker.py")]


def main() -> int:
    for d in ("jobs", "claimed", "done", "workers", "logs"):
        (Q / d).mkdir(parents=True, exist_ok=True)
    pid = os.getpid()
    hb = Q / "workers" / f"{pid}.alive"
    stop = threading.Event()

    def beat():
        while not stop.is_set():
            hb.touch()
            stop.wait(2.0)

    import level1

    app = level1.start_app(None)
    mtimes = [p.stat().st_mtime for p in SRC]
    threading.Thread(target=beat, daemon=True).start()
    print(f"warm worker {pid} ready", flush=True)
    n = 0
    try:
        while n < MAX_JOBS and not (Q / "stop").exists():
            if [p.stat().st_mtime for p in SRC] != mtimes:
                print("toolkit changed: exiting to be restarted", flush=True)
                break
            jobs = sorted((Q / "jobs").glob("*.json"))
            if not jobs:
                time.sleep(0.3)
                continue
            job = jobs[0]
            jid = job.stem
            claimed = Q / "claimed" / f"{jid}.{pid}.json"
            try:
                os.rename(job, claimed)  # atomic: one worker gets it
            except FileNotFoundError:
                continue
            n += 1
            t0 = time.time()
            res = {"worker": pid}
            try:
                kw = json.loads(claimed.read_text())
                for k in ("bundle", "twin", "out"):
                    if kw.get(k):
                        kw[k] = Path(kw[k])
                if kw.get("eval_spec"):
                    kw["eval_spec"] = {k: Path(v) for k, v in kw["eval_spec"].items()}
                res["result"] = level1.run(**kw, app=app)
            except Exception as exc:  # noqa: BLE001
                res["result"] = {"pass": False, "error": f"warm worker: {type(exc).__name__}: {exc}",
                                 "traceback": traceback.format_exc()[-3000:]}
            finally:
                try:
                    from omni.physx import get_physx_simulation_interface

                    get_physx_simulation_interface().detach_stage()
                except Exception:  # noqa: BLE001
                    pass
            res["seconds"] = round(time.time() - t0, 1)
            tmp = Q / "done" / f".{jid}.tmp"
            tmp.write_text(json.dumps(res, default=str))
            os.replace(tmp, Q / "done" / f"{jid}.json")
            claimed.unlink(missing_ok=True)
            print(f"job {jid} done in {res['seconds']} s", flush=True)
    finally:
        stop.set()
        hb.unlink(missing_ok=True)
    app.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
