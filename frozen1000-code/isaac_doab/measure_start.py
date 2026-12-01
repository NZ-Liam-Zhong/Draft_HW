"""Measure every success check at the START state (no goal applied): a sanity check of doab_eval against each
check's ``holds_at_start``.

    <isaac python> measure_start.py --bundle <isaac dir> --twin <twin dir> --out <dir> [--seconds S]

Loads the stage like level1.py, steps PhysX for max(hold_s) (default 1 s) from t=0, and judges each check over
[0, hold_s] -- a speed check over [0.5 s, 0.5 s + hold_s], after the settle the goal test also gets (also
reports its t=0 value). Writes <out>/measure_start.json; per check ``agrees_with_holds_at_start``.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from level1 import run  # noqa: E402


def _cold_run():
    """run in this process, not the warm worker: DOAB_NO_WARM, or a pose-map limit set for THIS run (the worker
    imported doab_eval with its own environment, so the limit would never reach it -- Release N, fixer 6)"""
    return bool(os.environ.get("DOAB_NO_WARM") or os.environ.get("DOAB_POSE_MAP_TIMEOUT_S")
                or os.environ.get("DOAB_POSE_MAP_RETRY_TIMEOUT_S"))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--twin", help="RoboSimStudio twin folder (or --task/--info for an Isaac-native package)")
    ap.add_argument("--task", help="eval package mode: task_rss.json")
    ap.add_argument("--info", help="eval package mode: doab_info.json")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seconds", type=float, default=None)
    ap.add_argument("--sample-dt", type=float, default=0.05)
    ap.add_argument("--gpu", type=int, default=None)
    a = ap.parse_args(argv)
    ev = {"task": Path(a.task).resolve(), "info": Path(a.info).resolve()} if a.task else None
    if not ev and not a.twin:
        ap.error("--twin, or --task and --info")
    twin = Path(a.twin).resolve() if a.twin else None
    task_file = ev["task"] if ev else twin / "task.json"
    checks = json.loads(Path(task_file).read_text()).get("success", {}).get("checks", [])
    secs = a.seconds or max([float(c.get("hold_s") or 0.0) for c in checks] + [1.0])
    if not a.seconds and any(c.get("measure") == "speed" for c in checks):
        from level1 import SETTLE_S

        # speed checks are judged over [SETTLE_S, SETTLE_S + hold_s] (level1 start mode): run long enough
        secs = max([SETTLE_S + float(c.get("hold_s") or 0.0) for c in checks if c.get("measure") == "speed"] + [secs])
    kw = dict(bundle=Path(a.bundle).resolve(), twin=twin, out=Path(a.out).resolve(), seconds=secs, goal=None,
              render=False, sample_dt=a.sample_dt, gpu=a.gpu, mode="start", eval_spec=ev)
    r = None
    if not _cold_run():
        import warm_client

        r = warm_client.submit(kw)
    if r is None:
        if not _cold_run():
            warm_client.cold_reexec_if_slotless()
        run(**kw)
    return 0


if __name__ == "__main__":
    sys.exit(main())
