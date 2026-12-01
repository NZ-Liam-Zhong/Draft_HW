"""Cut the eval soft-part rebuild clips into Finished_Scenes/rss/_sources/egoinfinity/<scene_id>/ (clip.mp4,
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
MAX_S, MIN_S = 90.0, 5.0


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
    soft, rigid = split_soft_rigid(r)
    conv = "; ".join(sorted(set(c for c in r["conversion"] if c)))[:300]
    objs = "\n".join(
        f"- {o['id']}: {o.get('description') or ''} (role {o.get('role') or '-'}, {o.get('physics_type') or '-'})"
        + (f" -- {o['physical_behavior']}" if o.get("physical_behavior") else "")
        for o in r["objects"])
    if len(objs) > 2600:
        objs = objs[:2600].rsplit("\n", 1)[0] + f"\n- ... ({len(r['objects'])} objects in all)"
    txt = f"""PREVIOUS ATTEMPTS (cross-machine rebuild, user-approved 2026-11-06; brief corrected 2026-11-07). This clip was
built before by another pipeline (the older EgoInfinity packager) and is in evaluation cohort {r['eval']} as {r['id']}.
You build it fresh.

What went wrong there: the packager's deformable conversion failed ({conv or 'deformable conversion failed'}) and it
fell back to RIGID bodies for a list of objects. That list mixes genuinely soft things with things that are hard in
reality, so do NOT treat the whole list as soft.

(a) REALLY SOFT -- build these as real soft bodies of the right kind (cloth for sheets, film, fabric, towels, tissue,
wrap and labels; paper/card as thin cloth with suitable bending stiffness; bags, sacks and pouches as rss.bag; strings,
cords, cables, rubber bands and loops as rods/ropes; foam pads/inserts and silicone molds/trays as soft bodies that keep
their real shape) and make them pass the Isaac check (isaac_try_c.sh) as soft bodies:
{_names(soft) if soft else "(none -- every object in the old list is rigid in reality; build the soft things the video shows, if any, as soft)"}
Never turn one of these into a rigid, static, fixed or kinematic body to get past a gate, and never delete it. If one
truly cannot be made to pass as a soft body, say so plainly in REPORT.md instead of shipping it rigid.

(b) RIGID IN REALITY -- these were in the old list too, but they are hard objects (plastic housings and parts, tools,
cups, bottles, containers, bins, boxes, metal/wood/ceramic parts, machines) and MUST stay rigid (or articulated where
they have hinges/joints):
{_names(rigid)}
Never make a rigid object soft: no rss.sponge / soft block / cloth / paper / bag on any of them. (An earlier build
turned a hard molded plastic housing into a soft foam block, which showed as a white slab -- that is wrong.)

(c) MATCH THE VIDEO'S SHAPES AND LOOK. A crumpled tissue is crumpled (a wadded, irregular lump), not a flat sheet; a
bunched or rolled towel is bunched or rolled; a stack is a stack; a bag that is full is full. Colours, prints and
textures should match the clip. Use the comparison images (run/cmp_*_beside.png) to check every object's shape and
appearance against the video, not only the physics checks.

(d) TILED RENDERER NOTE (machines C and E render with Newton's tiled tracer, robosimstudio solvers/render/tiled.py):
that tracer draws every deformable -- cloth, paper, bags, soft bodies (one shared soft triangle mesh) and particle
ropes -- without looking up any colour or texture, so they come out plain white there whatever the scene states
(robosimstudio core/render/palette.py says so; only rigid shapes and capsule-chain rods get their colour). So on C and E
a white soft body in the render does NOT mean its colour or texture is missing: do not "fix" it, do not drop it, and do
not replace it with a rigid stand-in to get colour. Check colour and texture in scene.py (the material/texture you set),
and check its shape by geometry (vertex positions, extents, the silhouette in the comparison image).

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
                    "status": f"in {r['eval']} with soft parts made rigid (EgoInfinity packager rigid fallback)",
                    "category": "soft parts rigid",
                    "reason": "the packager's deformable conversion failed and fell back to rigid bodies; really soft (build as "
                              "real soft bodies that pass Isaac): " + ", ".join(split_soft_rigid(r)[0])
                              + "; rigid in reality (must stay rigid): " + ", ".join(split_soft_rigid(r)[1])},
                "eval_cohort": r["eval"], "eval_id": r["id"], "source_found_via": r["source_via"],
                "task_window_s": [r["anchor"], r["end"]],
                "selected_by": "eval soft-part rebuild (user-approved 2026-11-06), EgoInfinity task window, <= 90 s"}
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
    rows = json.load(open(E / "intake.json"))["ok"]
    if a.only:
        want = set(a.only.split(","))
        rows = [r for r in rows if r["id"] in want or r["scene_id"] in want]
    (E / "cutwork").mkdir(exist_ok=True)
    with ThreadPoolExecutor(a.workers) as ex:
        for res in ex.map(cut, rows):
            print(json.dumps(res), flush=True)


if __name__ == "__main__":
    main()
