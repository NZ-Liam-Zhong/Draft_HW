"""(2026-11-09 copy for the 35 never-certified evals) Cut the eval rebuild clips into Finished_Scenes/rss/_sources/egoinfinity/<scene_id>/ (clip.mp4,
segment.json, previous_attempts.md). CaryX (.r3d) clips: whole converted rgb.mp4 + camera.json from _sources/caryx.

    python cut_eval.py [--only id,id] [--workers 3]
"""
import argparse, json, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, "/home/test/rss_real2sim_pipeline/queue")
from egoinfinity_intake import FFMPEG, check_clip  # noqa: E402

E = Path("/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/evalrebuild")
NAS = Path("/mnt/nas")
OUT = NAS / "Finished_Scenes/rss/_sources/egoinfinity"
MAX_S, MIN_S = 90.0, 3.0  # 2026-11-09: one source video is 4 s long


def window(r):
    dur = r.get("src_duration")
    t0 = float(r["anchor"] or 0.0)
    t1 = float(r["end"])
    if dur:
        t1 = min(t1, dur)
        if t0 >= t1 - MIN_S:
            t0 = max(0.0, t1 - MIN_S)
    t1 = min(t1, t0 + MAX_S)
    if t1 - t0 < MIN_S:
        t1 = min(t0 + MIN_S, dur) if dur else t0 + MIN_S
        t0 = max(0.0, t1 - MIN_S)
    return round(t0, 2), round(t1, 2)


def family_of(src):
    m = re.search(r"single_arm_workflows-2026-10-13/[AB]_[a-z]+/([a-z_]+)/", src)
    return m[1] if m else ""


def work_description(r):
    task = r["task"] or r.get("legacy_task", "")
    return task + (f" | observed: {r['observed']}" if r.get("observed") else "")


def split_soft_rigid(r):
    """(really soft, rigid in reality) among the old packager's rigid_fallback objects (softclass.py)."""
    from softclass import classify
    od = {o["id"]: o for o in r["objects"]}
    soft, rigid = [], []
    for x in r["rigid_fallback"]:
        (soft if classify(x, (od.get(x) or {}).get("description") or "") == "soft" else rigid).append(x)
    return soft, rigid


def _names(xs, cap=1100):
    t = ", ".join(xs) if xs else "(none)"
    return t if len(t) <= cap else t[:cap].rsplit(", ", 1)[0] + f", ... ({len(xs)} in all; same kinds as listed)"


def brief(r, t0, t1):
    val = ", ".join(f"{k}={v}" for k, v in (r.get("validation") or {}).items()) or "no validation results recorded"
    objs = "\n".join(
        f"- {o['id']}: {o.get('description') or ''} (role {o.get('role') or '-'}, {o.get('physics_type') or '-'})"
        + (f" -- {o['physical_behavior']}" if o.get("physical_behavior") else "")
        for o in r["objects"])
    if len(objs) > 2600:
        objs = objs[:2600].rsplit("\n", 1)[0] + f"\n- ... ({len(r['objects'])} objects in all)"
    txt = f"""PREVIOUS ATTEMPTS (eval rebuild, user-approved 2026-11-09). This clip was built before by another pipeline (the
older EgoInfinity packager) and is in evaluation cohort {r['eval']} as {r['id']}. You build it fresh.

What went wrong there: the package never passed the packager's own validation ({val}), so it was never
benchmark-ready; most often its task definition was invalid. Nothing in it was turned rigid by mistake. Do not copy
its task file: write task.json from what the video shows, using the task text below as a guide.

Build every object as it really is: hard things rigid (or articulated where they have hinges/joints), soft things the
video shows (paper, cloth, film, bags, foam, cords) as real soft bodies of the right kind that pass the Isaac check
(isaac_try_c.sh). Never make a soft thing rigid, static, fixed or kinematic to get past a gate, and never delete it.
Match the video's shapes, colours and textures, and check them with the comparison images (run/cmp_*_beside.png).

TILED RENDERER NOTE (machines C and E): Newton's tiled tracer draws every deformable plain white whatever its colour or
texture; a white soft body in the render there is not a missing colour. Check colour and texture in scene.py.

The clip you get is seconds {t0:.2f}-{t1:.2f} of the original video (the earlier task's window).

The task (from the earlier package's task definition):
{r['task'] or r.get('legacy_task', '')}
Success: {r.get('success') or '-'}
What the camera wearer does: {r.get('observed') or '-'}

Objects in that task definition:
{objs}
"""
    return txt[:8000]


def cut(r):
    sid = r["scene_id"]
    dest = OUT / sid
    if (dest / "segment.json").exists():
        return {"scene_id": sid, "status": "skipped (done)"}
    work = Path(tempfile.mkdtemp(prefix=f"{sid}.", dir=E / "cutwork"))
    try:
        cam = None
        if r["source"].endswith(".r3d"):
            em = re.search(r"EM1-\d+", r["source"])[0]
            cdir = NAS / "Finished_Scenes/rss/_sources/caryx" / f"caryx__{em}"
            if not (cdir / "source_info.json").exists():
                return {"scene_id": sid, "status": "waiting (caryx conversion)"}
            shutil.copyfile(cdir / "rgb.mp4", work / "clip.mp4")
            cam = cdir / "camera.json"
            probe = subprocess.run([FFMPEG, "-i", str(work / "clip.mp4")], capture_output=True, text=True).stderr
            m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", probe)
            t0, t1 = 0.0, round(int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]), 2)
            src_rel = f"Finished_Scenes/rss/_sources/caryx/caryx__{em}/rgb.mp4 (from {r['source']})"
        else:
            t0, t1 = window(r)
            src = NAS / r["source"]
            cmd = lambda inp: ["nice", "-n", "19", FFMPEG, "-v", "error", "-y", "-threads", "2", "-ss", f"{t0:.2f}",
                               "-to", f"{t1:.2f}", "-i", str(inp), "-an", "-threads", "2", "-filter_threads", "1", "-vf", "scale='min(1920,iw)':-2,fps=30", "-c:v", "libx264", "-preset",
                               "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                               str(work / "clip.mp4")]
            if subprocess.run(cmd(src), capture_output=True).returncode != 0:  # retry from a local copy
                shutil.copyfile(src, work / "src.mp4")
                subprocess.run(cmd(work / "src.mp4"), check=True, capture_output=True)
            bad = check_clip(work / "clip.mp4", t1 - t0)
            if bad:
                return {"scene_id": sid, "status": "error", "error": f"clip check: {bad}"}
            src_rel = r["source"]
        meta = {"schema": "rss-segment/1", "scene_id": sid, "clip_id": f"egoinfinity:{r['id']}",
                "source": src_rel, "t0": t0, "t1": t1, "duration_s": round(t1 - t0, 2),
                "family": family_of(r["source"]), "material": "flexible", "objects": [], "actions": [],
                "work_description": work_description(r),
                "prior_failure": {
                    "status": f"in {r['eval']}, never benchmark-ready (EgoInfinity packager validation failed)",
                    "category": "packager validation failed",
                    "reason": "the old package failed its own checks: " + (", ".join(f"{k}={v}" for k, v in (r.get("validation") or {}).items()) or "no results recorded")},
                "eval_cohort": r["eval"], "eval_id": r["id"], "source_found_via": r["source_via"],
                "task_window_s": [r["anchor"], r["end"]],
                "selected_by": "eval never-certified rebuild (user-approved 2026-11-09), EgoInfinity task window, <= 90 s"}
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(work / "clip.mp4", dest / "clip.mp4")
        if cam and cam.exists():
            shutil.copyfile(cam, dest / "camera.json")
        (dest / "previous_attempts.md").write_text(brief(r, t0, t1))
        (dest / "segment.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))  # last: complete
        return {"scene_id": sid, "status": "ok", "window": [t0, t1]}
    except Exception as exc:  # noqa: BLE001
        return {"scene_id": sid, "status": "error", "error": f"{type(exc).__name__}: {exc}"[:300]}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    rows = json.load(open(E / "intake35.json"))["ok"]
    if a.only:
        want = set(a.only.split(","))
        rows = [r for r in rows if r["id"] in want or r["scene_id"] in want]
    (E / "cutwork").mkdir(exist_ok=True)
    with ThreadPoolExecutor(a.workers) as ex:
        for res in ex.map(cut, rows):
            print(json.dumps(res), flush=True)


if __name__ == "__main__":
    main()
