"""Queue the EgoInfinity fix-loop failures (rss_intake.csv from the egoinfinity-e4 session) as RSS scenes.

Per row: skip a blank source, a video RSS already built (an Open-AoE clip in queue.csv or a cut segment), a task about
glue / paint / liquid (left out of RSS), a raw .r3d (needs the CaryX conversion first). Clips are scaled to <= 1920 px wide at 30 fps (sources include 5.3K/50 fps GoPro). Window: the row's
clip_t0..clip_t1 (or the whole video), trimmed to at most 90 s from its start and at least 5 s. Cut into
``<share>/Finished_Scenes/rss/_sources/egoinfinity/<scene_id>/`` -- clip.mp4, segment.json (window, the task text and
the earlier pipeline's failure, which push_sources.py puts into the agent's notes) -- then add queue rows ahead of
every row not started yet (the user: these before the remaining Open-AoE tasks).

    python egoinfinity_intake.py --intake rss_intake.csv --nas-root <share> --queue queue.csv \
        --done-scenes done.txt [--scratch DIR] [--dry-run]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
MAX_S, MIN_S = 90.0, 5.0
# "adhesive" and "ink cartridge" no longer skip (2026-11-05): stickers, adhesive pads and bag flaps are modelled now
# (rss.stick / rss.seal) and ink cartridges are solid parts; only real liquids, glue, paint stay out.
LIQUID = re.compile(r"\b(glue|paint|painting|liquid|water-slide|pour|pouring|spray|ink(?! cartridge)|oil|soap|lotion|"
                    r"sauce|water)\b", re.I)
OUT_REL = "Finished_Scenes/rss/_sources/egoinfinity"


def window(r: dict) -> tuple[float, float] | None:
    dur = float(r["duration_s"]) if r["duration_s"] else None
    t0 = float(r["clip_t0"]) if r["clip_t0"] else 0.0
    t1 = float(r["clip_t1"]) if r["clip_t1"] else dur
    if t1 is None:
        return None
    t1 = min(t1, t0 + MAX_S)
    if t1 - t0 < MIN_S:
        t1 = t0 + MIN_S if dur is None or t0 + MIN_S <= dur else dur
        t0 = max(0.0, t1 - MIN_S)
    return (round(t0, 2), round(t1, 2))


def plan(rows: list[dict], queue: list[dict], done: set[str]) -> tuple[list[dict], dict]:
    used = {q["source"].rstrip("/") for q in queue if q["copy_kind"] != "segment"} | {d.rstrip("/") for d in done}
    have = {q["scene_id"] for q in queue}
    keep, skip = [], {}
    for r in rows:
        src = r["source"].rstrip("/")
        why = None
        if r["scene_id"] in have:
            why = "already queued"
        elif not src:
            why = "no source"
        elif src.lower().endswith(".r3d"):
            why = "raw .r3d (needs CaryX conversion)"
        elif any(src == u or src.startswith(u + "/") or u.startswith(src + "/") for u in used):
            why = "same video already built by RSS"
        elif LIQUID.search(r["work_description"].split("| observed")[0]):
            why = "glue / paint / liquid task"
        elif window(r) is None:
            why = "no duration"
        if why:
            skip[why] = skip.get(why, 0) + 1
        else:
            keep.append(r)
    return keep, skip


def check_clip(path: Path, want_s: float) -> str:
    """'' when the clip decodes end to end, is <= 1920 px wide and lasts its window (+-0.5 s); else what is wrong."""
    probe = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", probe)
    v = re.search(r"Video: .*?, (\d+)x(\d+)", probe)
    if not m or not v:
        return "no video stream"
    dur = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    if abs(dur - want_s) > 0.5:
        return f"lasts {dur:.1f} s, window {want_s:.1f} s"
    if int(v[1]) > 1920:
        return f"{v[1]} px wide"
    dec = subprocess.run([FFMPEG, "-v", "error", "-i", str(path), "-f", "null", "-"], capture_output=True, text=True)
    if dec.returncode or dec.stderr.strip():
        return f"decode errors: {dec.stderr.strip()[:150]}"
    return ""


def cut(r: dict, nas: Path, scratch: Path) -> dict:
    sid = r["scene_id"]
    dest = nas / OUT_REL / sid
    if (dest / "segment.json").exists():
        return {"scene_id": sid, "status": "skipped (done)"}
    t0, t1 = window(r)
    work = Path(tempfile.mkdtemp(prefix=f"{sid}.", dir=scratch))
    try:
        local = work / "src.mp4"
        shutil.copyfile(nas / r["source"], local)
        subprocess.run([FFMPEG, "-v", "error", "-y", "-ss", f"{t0:.2f}", "-to", f"{t1:.2f}", "-i", str(local), "-an",
                        "-vf", "scale='min(1920,iw)':-2,fps=30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                        "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", str(work / "clip.mp4")], check=True)
        bad = check_clip(work / "clip.mp4", t1 - t0)
        if bad:
            return {"scene_id": sid, "status": "error", "error": f"clip check: {bad}"}
        meta = {"schema": "rss-segment/1", "scene_id": sid, "clip_id": r["clip_id"], "source": r["source"],
                "t0": t0, "t1": t1, "duration_s": round(t1 - t0, 2), "family": r["family"],
                "material": r["material"], "objects": [], "actions": [],
                "work_description": r["work_description"],
                "prior_failure": {"status": r["prior_status"], "category": r["prior_category"],
                                  "reason": r["prior_reason"]},
                "selected_by": "egoinfinity fix-loop handoff (rss_intake.csv), window trimmed to <= 90 s"}
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(work / "clip.mp4", dest / "clip.mp4")
        (dest / "segment.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
        return {"scene_id": sid, "status": "ok", "window": [t0, t1]}
    except Exception as exc:  # noqa: BLE001
        return {"scene_id": sid, "status": "error", "error": f"{type(exc).__name__}: {exc}"[:300]}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def add_rows(queue_path: Path, cut_rows: list[dict]) -> int:
    rows = list(csv.DictReader(open(queue_path)))
    fields = list(rows[0].keys())
    have = {r["scene_id"] for r in rows}
    new = []
    for r in cut_rows:
        if r["scene_id"] in have:
            continue
        t0, t1 = window(r)
        new.append({**{f: r.get(f, "") for f in fields}, "duration_s": f"{t1 - t0:.1f}",
                    "source": f"{OUT_REL}/{r['scene_id']}/clip.mp4", "copy_kind": "segment",
                    "diversity_round": "1", "status": "queued"})
    # ahead of every row: the feeder releases in file order and skips the ones already started
    w = csv.DictWriter(open(queue_path, "w", newline=""), fieldnames=fields)
    w.writeheader()
    w.writerows(new + rows)
    return len(new)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--intake", required=True)
    ap.add_argument("--nas-root", required=True)
    ap.add_argument("--queue", required=True)
    ap.add_argument("--done-scenes", default="", help="file of NAS source paths of videos RSS built (segments' rel)")
    ap.add_argument("--scratch", default="/tmp")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    rows = list(csv.DictReader(open(a.intake, encoding="utf-8")))
    queue = list(csv.DictReader(open(a.queue)))
    done = set(Path(a.done_scenes).read_text().split()) if a.done_scenes else set()
    keep, skip = plan(rows, queue, done)
    print(json.dumps({"rows": len(rows), "to_cut": len(keep), "skipped": skip}), flush=True)
    if a.dry_run:
        return 0
    ok = []
    for r in keep:
        res = cut(r, Path(a.nas_root), Path(a.scratch))
        print(json.dumps(res), flush=True)
        if res["status"] in ("ok", "skipped (done)"):
            ok.append(r)
        if len(ok) % 25 == 0 and ok and res["status"] == "ok":  # queue as we go: slots need not wait for all
            print(f"queue chunk: added {add_rows(Path(a.queue), ok)} egoinfinity scenes", flush=True)
    print(f"queue: added {add_rows(Path(a.queue), ok)} egoinfinity scenes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
