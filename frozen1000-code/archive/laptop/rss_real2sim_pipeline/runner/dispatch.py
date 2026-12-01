"""Laptop side, left running: keep the build hosts fed from queue.csv.

Every --every seconds:
  1. queue.csv changed -> copy it to every host (the feeder and runner there re-read it).
  2. Rows of the wanted datasets (--datasets) that are on no host yet -> push_sources.py each to the host with the
     fewest clips waiting (job.json.hold / job.json not started). Hosts come from --hosts-file (one per line, read
     every loop, so a host is added by editing the file).
A clip lives on exactly one host, so the hosts never build the same scene.

    python dispatch.py --queue ../queue/queue.csv --manifest <manifest.csv> --nas-root <share> \
        --hosts-file hosts.txt --datasets egoinfinity [--every 120]
"""

from __future__ import annotations

import argparse
import glob
import csv
import hashlib
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def ssh(host: str, cmd: str, timeout: int = 60) -> str:
    return subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", host, cmd],
                          capture_output=True, text=True, timeout=timeout).stdout


def on_host(host: str) -> tuple[set[str], int]:
    """Scene ids with a source on the host, and how many of those have not started (no results dir). A clip claimed by
    machine E (job.json.on_E) or content-filter blocked (job.json.blocked) counts as placed (2026-11-06), so it is never
    pushed again."""
    out = ssh(host, "cd ~/rss/sources 2>/dev/null && for d in */; do d=${d%/}; "
                    "[ -e $d/job.json ] || [ -e $d/job.json.hold ] || [ -e $d/job.json.on_E ] || [ -e $d/job.json.blocked ] || continue; "
                    "ls -d ~/rss/results/${d}__* >/dev/null 2>&1 && echo \"S $d\" || echo \"W $d\"; done")
    ids, waiting = set(), 0
    for line in out.split("\n"):
        if line[:2] in ("S ", "W "):
            ids.add(line[2:])
            waiting += line[0] == "W"
    return ids, waiting


def log(msg: str) -> None:
    print(f"{time.strftime('%H:%M:%S')} {msg}", flush=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--nas-root", required=True)
    ap.add_argument("--hosts-file", required=True)
    ap.add_argument("--datasets", default="egoinfinity")
    ap.add_argument("--every", type=float, default=120)
    ap.add_argument("--scratch", default="/tmp")
    ap.add_argument("--done-dir", default="/mnt/nas/Finished_Scenes/rss", help="delivered scenes (skipped)")
    ap.add_argument("--eval-rebuild", default=str(HERE / "eval_rebuild_ids.txt"),
                    help="scene ids in Finished_Scenes/eval_* that are still dispatched (eval rebuilds)")
    ap.add_argument("--ssh-wrapper", default="", help="e.g. rssh: run as <wrapper> <host> <cmd>")
    a = ap.parse_args(argv)
    want = set(a.datasets.split(","))
    last_md5 = {}
    while True:
        # hosts.txt: "<host> [slots]" per line; clips go where waiting/slots is lowest (an 8-slot host takes
        # twice the share of a 4-slot one: plain waiting counts sent 290 to the 4-slot host and none to the 8-slot one)
        lines = [h.split() for h in Path(a.hosts_file).read_text().split("\n") if h.strip() and not h.startswith("#")]
        hosts = [x[0] for x in lines]
        slots = {x[0]: float(x[1]) if len(x) > 1 else 1.0 for x in lines}
        md5 = hashlib.md5(Path(a.queue).read_bytes()).hexdigest()
        for h in hosts:
            if last_md5.get(h) != md5:
                r = subprocess.run(["scp", "-q", a.queue, f"{h}:rss/rss_real2sim_pipeline/queue/queue.csv"])
                if r.returncode == 0:
                    last_md5[h] = md5
                    log(f"queue.csv -> {h}")
        # only the batch's own scenes: first clip of a task (round 1); Open-AoE only as cut segments; never one
        # already delivered (a new host has no results of its own, so it would rebuild finished scenes)
        done = set(os.listdir(a.done_dir)) if a.done_dir and os.path.isdir(a.done_dir) else set()
        # content-filter blocked / incomplete scenes are parked in <done>/_incomplete: never send them again (2026-11-06:
        # two blocked D clips were re-sent to C, since a blocked clip's job.json is renamed and looks unplaced)
        inc = os.path.join(a.done_dir or "", "_incomplete")
        done |= set(os.listdir(inc)) if os.path.isdir(inc) else set()
        # clips already built and evaluated in the eval_N cohorts (Finished_Scenes/eval_*/<clip>): rebuilding them only
        # makes duplicates (scene-maker feedback 2026-11-06: 27 duplicates)
        # ... except the eval clips listed in --eval-rebuild (user-approved 2026-11-06: 124 eval scenes whose soft parts
        # the EgoInfinity packager made rigid are rebuilt by RSS, at the front of the queue)
        fs = os.path.dirname(os.path.normpath(a.done_dir or ""))
        rebuild = set(Path(a.eval_rebuild).read_text().split()) if a.eval_rebuild and os.path.exists(a.eval_rebuild) else set()
        for ev in (glob.glob(os.path.join(fs, "eval_*")) if fs else []):
            if not os.path.isdir(ev):  # eval_BENCHMARK_STATUS.txt (a file) crashed the dispatcher (2026-11-06)
                continue
            for n in os.listdir(ev):
                for sid in (n, "egoinfinity__" + n):
                    if sid not in rebuild:
                        done.add(sid)
        rows = [r for r in csv.DictReader(open(a.queue)) if r["dataset"] in want and r["diversity_round"] == "1"
                and (r["dataset"] != "openaoe" or r["copy_kind"] == "segment") and r["scene_id"] not in done]
        state = {h: on_host(h) for h in hosts}
        placed = set().union(*(s[0] for s in state.values())) if state else set()
        todo = [r["scene_id"] for r in rows if r["scene_id"] not in placed]
        waiting = {h: s[1] for h, s in state.items()}
        for sid in todo:
            h = min(hosts, key=lambda x: waiting[x] / slots[x])
            r = subprocess.run([sys.executable, str(HERE / "push_sources.py"), "--queue", a.queue,
                                "--manifest", a.manifest, "--nas-root", a.nas_root, "--host", h,
                                "--scratch", a.scratch, "--only", sid], capture_output=True, text=True)
            ok = '"status": "ok"' in r.stdout
            log(f"push {sid} -> {h}: {'ok' if ok else 'FAILED ' + (r.stdout + r.stderr)[-200:]}")
            if ok:
                waiting[h] += 1
        time.sleep(a.every)


if __name__ == "__main__":
    sys.exit(main())
