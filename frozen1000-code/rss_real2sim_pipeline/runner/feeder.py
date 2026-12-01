"""Scene host side: decide which clip the runner builds next, by holding the rest back.

The runner builds any clip whose ``~/rss/sources/<scene_id>/job.json`` exists. Uploads arrive as ``job.json.hold``;
this releases them (renames to ``job.json``) in ``queue.csv`` order -- the diversity order -- keeping ``--ready``
released clips not yet started, so the queue order can change while the runner is running.

    python feeder.py --queue queue.csv [--material rigid] [--round 1] [--ready 3] [--hold-all]
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

ROOT = Path.home() / "rss"
SOURCES, RESULTS = ROOT / "sources", ROOT / "results"


def started(sid: str) -> bool:
    return any(RESULTS.glob(f"{sid}__*"))  # the runner makes results/<name>/ when a job starts


def tick(order: list[str], ready: int) -> list[str]:
    released = [s for s in order if (SOURCES / s / "job.json").exists() and not started(s)]
    out = []
    for s in order:
        if len(released) >= ready:
            break
        hold = SOURCES / s / "job.json.hold"
        if hold.exists() and not started(s):
            hold.rename(SOURCES / s / "job.json")
            released.append(s)
            out.append(s)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", default=str(ROOT / "rss_real2sim_pipeline" / "queue" / "queue.csv"))
    ap.add_argument("--material", default="rigid", help="comma list, e.g. rigid,granular,flexible; '' = all")
    ap.add_argument("--weights", default="", help="comma list matching --material: clips taken per round, e.g. 2,1,1")
    ap.add_argument("--ready", type=int, default=3)
    ap.add_argument("--round", default="1", help="only clips of this diversity_round (one per distinct task); '' = all")
    ap.add_argument("--hold-all", action="store_true", help="first hold every released clip not yet started")
    ap.add_argument("--every", type=float, default=20)
    a = ap.parse_args(argv)
    if a.hold_all:
        n = 0
        for j in SOURCES.glob("*/job.json"):
            if not started(j.parent.name):
                j.rename(j.with_name("job.json.hold"))
                n += 1
        print(f"held {n} clips", flush=True)
    while True:
        rows = list(csv.DictReader(open(a.queue)))  # re-read: the order may be changed while running
        mats = [m for m in a.material.split(",") if m]
        by = {m: [r["scene_id"] for r in rows if r.get("material") == m
                  and (not a.round or r.get("diversity_round") == a.round)] for m in mats}
        if not mats:
            order = [r["scene_id"] for r in rows if not a.round or r.get("diversity_round") == a.round]
        else:
            # interleave the materials by their weights (rigid:granular:flexible = 2:1:1 by default), so the
            # deformable clips run alongside the rigid ones instead of after all of them
            w = {m: int(x) for m, x in zip(mats, (a.weights or "").split(",")) if x} if a.weights else {}
            order, idx = [], {m: 0 for m in mats}
            while any(idx[m] < len(by[m]) for m in mats):
                for m in mats:
                    for _ in range(w.get(m, 1)):
                        if idx[m] < len(by[m]):
                            order.append(by[m][idx[m]])
                            idx[m] += 1
        for s in tick(order, a.ready):
            print(f"{time.strftime('%H:%M:%S')} released {s}", flush=True)
        time.sleep(a.every)


if __name__ == "__main__":
    sys.exit(main())
