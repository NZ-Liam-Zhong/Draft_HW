"""Hand a level1 / measure_start run to a warm Isaac worker (warm_worker.py) when one is up.

``submit(kw)`` returns the run's result dict, or None when no worker is alive / the job was not picked up / the
worker died -- the caller then runs cold. Queue: $DOAB_WARM_DIR (default /tmp/doab_warm): jobs/<id>.json,
claimed/<id>.<pid>.json, done/<id>.json, workers/<pid>.alive (heartbeat mtime).
"""

from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path

Q = Path(os.environ.get("DOAB_WARM_DIR", "/tmp/doab_warm"))
ALIVE_S = 20.0          # a worker whose heartbeat is older than this is gone
PICKUP_S = float(os.environ.get("DOAB_WARM_PICKUP_S", "600"))  # unclaimed this long: withdraw, run cold
JOB_MAX_S = 1800.0


def alive_workers() -> list[str]:
    now = time.time()
    out = []
    for f in (Q / "workers").glob("*.alive"):
        try:
            if now - f.stat().st_mtime < ALIVE_S:
                out.append(f.stem)
        except FileNotFoundError:
            pass
    return out


def _ser(kw: dict) -> dict:
    return {k: (str(v) if isinstance(v, Path) else ({kk: str(vv) for kk, vv in v.items()} if isinstance(v, dict)
                                                    and k == "eval_spec" else v)) for k, v in kw.items()}


def submit(kw: dict):
    if not alive_workers():
        return None
    for d in ("jobs", "claimed", "done"):
        (Q / d).mkdir(parents=True, exist_ok=True)
    jid = f"{int(time.time() * 1000)}_{os.getpid()}_{uuid.uuid4().hex[:6]}"
    job = Q / "jobs" / f"{jid}.json"
    tmp = Q / "jobs" / f".{jid}.tmp"
    tmp.write_text(json.dumps(_ser(kw)))
    os.replace(tmp, job)
    print(f"submitted to a warm Isaac worker: {jid}", flush=True)
    t0 = time.time()
    done = Q / "done" / f"{jid}.json"
    while True:
        if done.exists():
            res = json.loads(done.read_text())
            done.unlink(missing_ok=True)
            r = res.get("result") or {}
            summary = {k: r.get(k) for k in ("pass", "checks_pass", "stable", "finite", "error", "sim_wall_s")}
            summary["checks"] = [(c["check"].get("measure"), (c["check"].get("args") or {}).get("a"), c["value"], c["pass"])
                                 for c in r.get("checks", [])]
            summary["warm_worker"] = res.get("worker")
            print("DOAB_RESULT " + json.dumps(summary, default=str), flush=True)
            return r
        claimed = list((Q / "claimed").glob(f"{jid}.*.json"))
        if not claimed:
            if time.time() - t0 > PICKUP_S or not alive_workers():
                try:
                    job.unlink()  # withdrawn before any worker took it
                    print("no warm worker took the job: running cold", flush=True)
                    return None
                except FileNotFoundError:
                    pass  # just claimed: keep waiting
        else:
            pid = claimed[0].name.split(".")[1]
            hb = Q / "workers" / f"{pid}.alive"
            stale = (not hb.exists()) or time.time() - hb.stat().st_mtime > ALIVE_S
            if stale or time.time() - t0 > JOB_MAX_S:
                print(f"warm worker {pid} died on the job: running cold", flush=True)
                return None
        time.sleep(0.5)


def cold_reexec_if_slotless():
    """A client let past the slot limiter (the wrapper does so when a warm worker is up: DOAB_WARM_CLIENT=1) that
    must run cold after all goes back through the wrapper, so the cold run holds a slot like any other."""
    if os.environ.get("DOAB_WARM_CLIENT"):
        import sys

        env = {k: v for k, v in os.environ.items() if k not in ("DOAB_SLOT_HELD", "DOAB_WARM_CLIENT")}
        env["DOAB_NO_WARM"] = "1"
        wrapper = os.path.expanduser("~/rss/isaac/bin/python")
        os.execve(wrapper, [wrapper] + sys.argv, env)
