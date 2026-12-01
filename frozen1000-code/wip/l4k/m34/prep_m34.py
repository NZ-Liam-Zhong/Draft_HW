"""On rss-fix-l4k: build ~/rss/sources/egoinfinity__<id>/ {clip.mp4, camera.json?, job.json, previous_attempts.md}
for the missing-34 rebuilds from gs://rss-frozen1000-sync/to_gcp/m34_src/<id>/ and briefs.json.

    python3 prep_m34.py [--only id,id]
CaryX .r3d -> convert_r3d.convert_one (rgb.mp4 + camera.json). Plain videos -> the package's task window
(original/current_task/task.json anchor/end); a window over 90 s is played faster to fit 90 s (whole task visible).
Writes ~/rss/m34/m34_queue.csv (scene_id, material) for runner.py --queue ... --material ''."""
import argparse, csv, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

H = Path.home(); M = H / "rss/m34"; SRC = H / "rss/sources"; B = "gs://rss-frozen1000-sync/to_gcp/m34_src"
sys.path.insert(0, str(H / "rss/rss_real2sim_pipeline/r3d"))
MAX_S = 90.0


def sh(*a, **k):
    return subprocess.run(list(a), check=True, capture_output=True, text=True, **k)


def dur(p):
    return float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)).stdout.strip())


def window(pkg):
    for rel in ("original/current_task/task.json", "original/native_package/task.json"):
        f = M / "pkgs" / pkg / rel
        if f.exists():
            t = json.loads(f.read_text())
            if t.get("end_time_s") is not None:
                return float(t.get("anchor_time_s") or 0.0), float(t["end_time_s"])
    return None


def one(bid, b):
    sid = "egoinfinity__" + bid
    dest = SRC / sid
    if (dest / "job.json").exists() or (dest / "job.json.hold").exists():
        return f"{sid} skipped (done)"
    work = Path(tempfile.mkdtemp(prefix=bid[:12] + ".", dir=M / "work"))
    try:
        sh("gsutil", "-q", "-m", "cp", "-r", f"{B}/{bid}/*", str(work) + "/")
        files = sorted(p.name for p in work.iterdir())
        cam = None; note = ""
        r3d = [f for f in files if f.endswith(".r3d")]
        if r3d:
            from convert_r3d import convert_one
            convert_one(work / r3d[0], work / "conv")
            clip = work / "conv/rgb.mp4"; cam = work / "conv/camera.json"
            t0, t1 = 0.0, dur(clip)
            note = f"\nThe clip is the whole Record3D capture ({t1:.1f} s, 30 fps); ref/camera.json has its true camera."
        elif "segment.json" in files:  # already cut for an earlier rebuild
            clip = work / "clip.mp4"; seg = json.loads((work / "segment.json").read_text())
            t0, t1 = float(seg.get("t0", 0)), float(seg.get("t1", dur(clip)))
            note = f"\nThe clip is seconds {t0:.2f}-{t1:.2f} of the original video."
        else:
            vid = work / [f for f in files if f.lower().endswith(".mp4")][0]
            full = dur(vid)
            w = window(b["pkg"]) if b.get("pkg") else (tuple(b["window_s"]) if b.get("window_s") else None)
            t0, t1 = (w if w else (0.0, full)); t1 = min(t1, full)
            if t1 - t0 < 3:
                t0, t1 = 0.0, full
            span = t1 - t0; speed = max(1.0, span / MAX_S)
            vf = "scale='min(1920,iw)':-2,fps=30" + (f",setpts=PTS/{speed:.4f}" if speed > 1 else "")
            sh("nice", "-n", "10", "ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.2f}", "-to", f"{t1:.2f}", "-i", str(vid),
               "-an", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(work / "clip.mp4"))
            clip = work / "clip.mp4"
            note = (f"\nThe clip is seconds {t0:.2f}-{t1:.2f} of the original video (the task's window)"
                    + (f", played {speed:.2f}x faster so the whole task fits in {MAX_S:.0f} s: real motions are "
                       f"{speed:.2f}x slower than they look." if speed > 1 else "."))
        d = dur(clip)
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(clip, dest / "clip.mp4")
        if cam and cam.exists():
            shutil.copyfile(cam, dest / "camera.json")
        (dest / "previous_attempts.md").write_text(b["brief_core"].replace("{WINDOW_NOTE}", note))
        fam = {"plug": "snap_fit_assembly_insertion", "unplug": "snap_fit_assembly_insertion", "snap": "snap_fit_assembly_insertion",
               "band": "stacking_palletizing", "bag": "packaging_bagging_sealing", "bagfill": "packaging_bagging_sealing", "stamp": "other"}.get(b["kind"], "")
        job = {"scene_id": sid, "clip_id": f"egoinfinity:{bid}", "dataset": "egoinfinity", "tier": "", "family": fam,
               "material": "flexible" if b["kind"] in ("band", "bag", "bagfill", "plug", "unplug", "soft") else "rigid",
               "duration_s": round(d, 1),
               "work_description": f"The task in this clip (benchmark scene {b['frozen_scene_id']}; keep it exactly): {b['task']}"
                                   f" | Its mechanism must be modelled and checked in task.json (see PREVIOUS_ATTEMPTS.md).",
               "blockers": "", "hand_usage": "", "workstation": "",
               "nas_source": b.get("source", ""), "license_note": "",
               "m34": {"frozen_scene_id": b["frozen_scene_id"], "kind": b["kind"], "pkg": b.get("pkg"),
                       "window_s": [t0, t1]}}
        (dest / "job.json.hold").write_text(json.dumps(job, indent=2, ensure_ascii=False))  # last: complete; the orchestrator releases it
        return f"{sid} ok {d:.1f}s {b['kind']}"
    except Exception as exc:  # noqa: BLE001
        return f"{sid} ERROR {type(exc).__name__}: {str(exc)[:300]} {getattr(exc, 'stderr', '')[-300:] if hasattr(exc, 'stderr') and exc.stderr else ''}"
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--only", default=""); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    br = json.loads((M / "briefs.json").read_text())
    skip = {"0ebed0ea016d4819a9b14222c9d2e3db"}  # untraceable source video
    ids = [k for k in br if k not in skip and (not a.only or k in a.only.split(","))]
    (M / "work").mkdir(exist_ok=True)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(a.workers) as ex:
        for r in ex.map(lambda k: one(k, br[k]), ids):
            print(r, flush=True)
    # queue: band/bag/snap/stamp and the hard ones first? plain order: plug scenes interleaved with others
    allids = [k for k in br if k not in skip]
    front = [k for k in allids if br[k].get("front")]
    order = front + sorted([k for k in allids if k not in front], key=lambda k: (k != "347354e9644a4dc1b9c3da23c5a4ba88", br[k]["kind"] in ("plug", "unplug"), k))
    with open(M / "m34_queue.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["scene_id", "material"])
        for k in order:
            if (SRC / f"egoinfinity__{k}" / "job.json").exists() or (SRC / f"egoinfinity__{k}" / "job.json.hold").exists():
                w.writerow([f"egoinfinity__{k}", "any"])


if __name__ == "__main__":
    main()
