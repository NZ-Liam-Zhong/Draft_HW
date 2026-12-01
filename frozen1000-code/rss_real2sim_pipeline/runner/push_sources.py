"""Laptop side: copy queued clips from the NAS to the scene host, in queue order, ahead of the runner.

Per clip, on the host: ``~/rss/sources/<scene_id>/clip.mp4`` (+ ``camera.json`` for CaryX captures: intrinsics and
per-frame poses) and ``job.json`` (the manifest's notes on the clip), written last: its presence means the clip is
there whole. A clip already there is skipped, so this can be rerun or left running.

    python push_sources.py --queue queue.csv --manifest manifest.csv --nas-root <share> --host scene-creation \
        [--material rigid] [--limit N] [--only id,id]
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def remote_done(host: str) -> set[str]:
    out = subprocess.run(["ssh", "-o", "BatchMode=yes", host,
                          "cd ~/rss/sources 2>/dev/null && ls -d */job.json */job.json.hold 2>/dev/null"],
                         capture_output=True, text=True).stdout
    return {line.split("/")[0] for line in out.split()}


def egoinfinity_notes(segment: dict) -> str:
    """A clip handed over by the EgoInfinity fix loop: its task, and why that pipeline's twin of it failed."""
    pf = segment["prior_failure"]
    return (f"This clip is seconds {segment['t0']:.0f}-{segment['t1']:.0f} of a longer video. The task in it: "
            f"{segment.get('work_description', '')}\n"
            f"An earlier pipeline built a twin of this clip and it failed ({pf.get('status', '')}; "
            f"{pf.get('category', '')}): {pf.get('reason', '')}\n"
            "Do not repeat that: check exactly that kind of failure in your own scene before you finish "
            "(for overlaps, `./ctl check` penetration; for things that tumble or settle, rest; for a task whose "
            "goal holds at the start, write checks that are false as built).")


def push(row: dict, man: dict, nas: Path, host: str, scratch: Path) -> dict:
    sid = row["scene_id"]
    src = nas / row["source"]
    stage = Path(tempfile.mkdtemp(prefix=f"{sid}.", dir=scratch))
    try:
        shutil.copyfile(src, stage / "clip.mp4")
        cam = src.parent / "camera.json"
        if cam.exists():  # CaryX captures and Open-AoE segments carry the phone's intrinsics
            shutil.copyfile(cam, stage / "camera.json")
        m = man.get(row["clip_id"], {})
        seg_file = src.parent / "segment.json"
        segment = json.loads(seg_file.read_text()) if seg_file.exists() else None
        job = {
            "scene_id": sid, "clip_id": row["clip_id"], "dataset": row["dataset"], "tier": row["tier"],
            "family": row["family"], "material": row.get("material", ""),
            "duration_s": float(row["duration_s"] or 0),
            "work_description": (m.get("work_description", "") if not segment else
                                 egoinfinity_notes(segment) if segment.get("prior_failure") else
                                 f"This clip is seconds {segment['t0']:.0f}-{segment['t1']:.0f} of a longer recording; "
                                 "the dataset's action annotations for it (seconds from the clip's start): "
                                 + " | ".join(segment["actions"])
                                 + f". Notes on the whole recording: {m.get('work_description', '')}"),
            "blockers": m.get("blockers", ""), "hand_usage": m.get("hand_usage", ""),
            "workstation": m.get("workstation", ""), "nas_source": row["source"],
            "license_note": m.get("license_note", ""), "pushed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }
        (stage / "job.json.next").write_text(json.dumps(job, indent=2, ensure_ascii=False))
        dest = f"{host}:rss/sources/{sid}/"
        subprocess.run(["ssh", "-o", "BatchMode=yes", host, f"mkdir -p ~/rss/sources/{sid}"], check=True)
        subprocess.run(["rsync", "-a", "--exclude", "job.json.next", f"{stage}/", dest], check=True)
        # arrives held: feeder.py releases clips to the runner in queue order
        subprocess.run(["rsync", "-a", str(stage / "job.json.next"), f"{dest}job.json.hold"], check=True)
        mb = sum(p.stat().st_size for p in stage.iterdir()) / 1e6
        return {"scene_id": sid, "status": "ok", "mb": round(mb, 1)}
    except Exception as exc:  # noqa: BLE001
        return {"scene_id": sid, "status": "error", "error": f"{type(exc).__name__}: {exc}"}
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--nas-root", required=True)
    ap.add_argument("--host", default="scene-creation")
    ap.add_argument("--scratch", default="/tmp")
    ap.add_argument("--material", default="", help="only rows with this material (e.g. rigid)")
    ap.add_argument("--round", default="", help="only rows of this diversity_round (1 = one per distinct task)")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    rows = list(csv.DictReader(open(a.queue)))
    if a.material:
        mats = set(a.material.split(","))
        rows = [r for r in rows if r.get("material") in mats]
    if a.round:
        rows = [r for r in rows if r.get("diversity_round") == a.round]
    if a.only:
        want = a.only.split(",")
        rows = [r for r in rows if r["scene_id"] in want]
    if a.limit:
        rows = rows[: a.limit]
    man = {r["clip_id"]: r for r in csv.DictReader(open(a.manifest, encoding="utf-8"))}
    done = remote_done(a.host)
    todo = [r for r in rows if r["scene_id"] not in done]
    print(f"push: {len(rows)} wanted, {len(rows) - len(todo)} already on {a.host}, {len(todo)} to send", flush=True)
    for i, r in enumerate(todo, 1):
        t = time.time()
        res = push(r, man, Path(a.nas_root), a.host, Path(a.scratch))
        res["seconds"] = round(time.time() - t, 1)
        print(f"[{i}/{len(todo)}] {json.dumps(res)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
