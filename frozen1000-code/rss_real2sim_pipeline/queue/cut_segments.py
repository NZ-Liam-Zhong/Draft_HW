"""Cut the chosen segments out of long clips and add them to the queue as new scenes.

Per segment, into ``<out_root>/<scene_id>/``: ``clip.mp4`` (the segment, re-encoded H.264, no audio),
``segment.json`` (source, times, the annotated actions in English), ``camera.json`` (intrinsics from Open-AoE's
video_info.json, when there), written in that order; a folder with segment.json is done.
Then rows are added to queue.csv (diversity_round 1, after the existing round-1 rows of that material).

    python cut_segments.py --segments segments.json --nas-root <share> --out-rel Finished_Scenes/rss/_sources/segments \
        --queue queue.csv --manifest manifest.csv [--workers 3]
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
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


def scene_id(seg: dict) -> str:
    base = seg["clip_id"].replace(":", "__")
    return re.sub(r"[^A-Za-z0-9_-]", "_", f"{base}__t{int(seg['t0']):04d}")


def camera_from_video_info(info: dict) -> dict | None:
    cp = info.get("cameraParams") or {}
    try:
        w, h = (int(v) for v in str(cp["resolution"]).split("x"))
        fx, fy, cx, cy = (float(cp[k]) for k in ("fx_pixels", "fy_pixels", "cx_pixels", "cy_pixels"))
    except (KeyError, ValueError):
        return None
    return {"source_format": "Open-AoE video_info.json (iPhone)", "rgb_size": [w, h],
            "K_rgb": [[fx, 0.0, cx], [0.0, fy, cy], [0.0, 0.0, 1.0]],
            "fov_horizontal_deg": cp.get("fovHorizontal_degrees"), "fov_vertical_deg": cp.get("fovVertical_degrees"),
            "lens_distortion": cp.get("lensDistortion"),
            "note": "intrinsics only; no per-frame camera poses (the phone is head-mounted and moves)"}


def cut(seg: dict, nas: Path, out_root: Path, scratch: Path) -> dict:
    sid = scene_id(seg)
    dest = out_root / sid
    if (dest / "segment.json").exists():
        return {"scene_id": sid, "status": "skipped (done)"}
    rel = Path(seg["rel"])
    if rel.suffix.lower() in (".mp4", ".mov", ".mkv"):  # Reka, HoloAssist: the clip is the video file itself
        video, src_dir = nas / rel, nas / rel.parent
    else:  # Open-AoE: a folder with raw_video.mp4 and video_info.json
        src_dir = nas / rel
        video = src_dir / "raw_video.mp4"
    work = Path(tempfile.mkdtemp(prefix=f"{sid}.", dir=scratch))
    try:
        local = work / "src.mp4"
        shutil.copyfile(video, local)  # one sequential read off the NAS
        subprocess.run([FFMPEG, "-v", "error", "-y", "-ss", f"{seg['t0']:.2f}", "-to", f"{seg['t1']:.2f}",
                        "-i", str(local), "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "22",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(work / "clip.mp4")], check=True)
        meta = {"schema": "rss-segment/1", "scene_id": sid, "clip_id": seg["clip_id"], "source": str(video.relative_to(nas)),
                "t0": seg["t0"], "t1": seg["t1"], "duration_s": round(seg["t1"] - seg["t0"], 2),
                "family": seg["family"], "material": seg["material"], "objects": seg["objects"],
                "actions": seg["actions"], "task": seg.get("task", ""), "start_state": seg.get("start_state", ""),
                "end_state": seg.get("end_state", ""),
                "selected_by": seg.get("selected_by", "queue/segment_openaoe.py (annotation episodes)")}
        info = src_dir / "video_info.json" if rel.suffix == "" else Path("/nonexistent")
        cam = camera_from_video_info(json.loads(info.read_text())) if info.exists() else None
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(work / "clip.mp4", dest / "clip.mp4")
        if cam:
            (dest / "camera.json").write_text(json.dumps(cam, indent=1))
        (dest / "segment.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
        return {"scene_id": sid, "status": "ok", "mb": round((work / "clip.mp4").stat().st_size / 1e6, 1)}
    except Exception as exc:  # noqa: BLE001
        return {"scene_id": sid, "status": "error", "error": f"{type(exc).__name__}: {exc}"}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--segments", required=True)
    ap.add_argument("--nas-root", required=True)
    ap.add_argument("--out-rel", default="Finished_Scenes/rss/_sources/segments")
    ap.add_argument("--queue", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--scratch", default="/tmp")
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args(argv)
    nas = Path(a.nas_root)
    segs = json.loads(Path(a.segments).read_text())
    out_root = nas / a.out_rel
    out_root.mkdir(parents=True, exist_ok=True)
    ok = []
    with cf.ThreadPoolExecutor(a.workers) as pool:
        for seg, res in zip(segs, pool.map(lambda s: cut(s, nas, out_root, Path(a.scratch)), segs)):
            print(json.dumps(res), flush=True)
            if res["status"] in ("ok", "skipped (done)"):
                ok.append(seg)
    man = {r["clip_id"]: r for r in csv.DictReader(open(a.manifest, encoding="utf-8"))}
    rows = list(csv.DictReader(open(a.queue)))
    fields = list(rows[0].keys())
    have = {r["scene_id"] for r in rows}
    new = []
    for seg in ok:
        sid = scene_id(seg)
        if sid in have:
            continue
        m = man.get(seg["clip_id"], {})
        new.append({**{f: "" for f in fields}, "scene_id": sid, "clip_id": seg["clip_id"], "dataset": seg["clip_id"].split(":", 1)[0],
                    "tier": m.get("tier", ""), "family": seg["family"], "duration_s": f"{seg['t1'] - seg['t0']:.1f}",
                    "verify_status": m.get("verify_status", ""), "source": f"{a.out_rel}/{sid}/clip.mp4",
                    "copy_kind": "segment", "material": seg["material"], "cluster": f"seg-{seg.get('task_cluster_key') or seg['task_cluster']}",
                    "diversity_round": "1", "plate": "", "status": "queued"})
    # after the existing round-1 rows of the same material, before everything else of it
    out, inserted = [], set()
    for i, r in enumerate(rows):
        out.append(r)
        nxt = rows[i + 1] if i + 1 < len(rows) else None
        for mat in {s["material"] for s in new}:
            if (mat not in inserted and r.get("material") == mat and r.get("diversity_round") == "1"
                    and (nxt is None or nxt.get("material") != mat or nxt.get("diversity_round") != "1")):
                out.extend(s for s in new if s["material"] == mat)
                inserted.add(mat)
    out.extend(s for s in new if s["material"] not in inserted)
    w = csv.DictWriter(open(a.queue, "w", newline=""), fieldnames=fields)
    w.writeheader()
    w.writerows(out)
    print(f"queue: added {len(new)} segment scenes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
