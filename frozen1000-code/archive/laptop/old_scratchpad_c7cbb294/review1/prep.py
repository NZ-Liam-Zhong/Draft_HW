#!/usr/bin/env python3
"""prep.py <scene_dir> <job_dir>: gather the small review inputs of one NAS scene into job_dir (read-only on the NAS).

Writes job_dir/{beside.jpg, look.jpg, ref.jpg, sim.jpg, prompt.txt, job.json}. Images downscaled (<= 1600 px wide,
long edge <= 1568). job.json: {"mode": "beside"|"snap"|"skip", ...}. Never copies ref/clip.mp4.
"""
import json, re, sys
from pathlib import Path
from PIL import Image

MAXW, MAXL = 1600, 1568
TXT_CAP = 3500


def shrink(src: Path, dst: Path, maxw=MAXW, maxl=MAXL):
    im = Image.open(src).convert("RGB")
    w, h = im.size
    s = min(1.0, maxw / w, maxl / max(w, h))
    if s < 1.0:
        im = im.resize((max(1, int(w * s)), max(1, int(h * s))), Image.LANCZOS)
    im.save(dst, quality=85)
    return list(im.size)


def num(p: Path):
    m = re.search(r"_(\d+)", p.name)
    return int(m.group(1)) if m else -1


def text(p: Path, cap=TXT_CAP):
    try:
        t = p.read_text(errors="replace")
    except Exception:
        return None
    return t if len(t) <= cap else t[:cap] + "\n[... truncated ...]"


def main(scene: Path, job: Path):
    job.mkdir(parents=True, exist_ok=True)
    for f in job.glob("*.jpg"):
        f.unlink()
    twin, run = scene / "twin", scene / "twin" / "run"
    info = {"scene_id": scene.name, "images": []}
    besides = sorted(run.glob("cmp_*_beside.png"), key=num) if run.is_dir() else []
    if besides:
        b = besides[-1]
        info.update(mode="beside", beside=str(b.relative_to(scene)))
        shrink(b, job / "beside.jpg")
        info["images"].append(("beside.jpg", "sim render LEFT half, real video frame RIGHT half"))
        look = b.with_name(b.name.replace("_beside.png", "_look.png"))
        if look.exists():
            shrink(look, job / "look.jpg", maxw=900, maxl=1568)
            info["images"].append(("look.jpg", "close-up/detail comparison sheet of the same round (sim vs real crops)"))
    else:
        refs = sorted((twin / "ref").glob("t*.jpg")) if (twin / "ref").is_dir() else []
        snaps = [p for p in (sorted(run.glob("snap_*.png"), key=num) if run.is_dir() else [])
                 if not p.name.endswith("_vs_ref.png")]
        if refs and snaps:
            info.update(mode="snap", ref=str(refs[0].relative_to(scene)), sim=str(snaps[-1].relative_to(scene)))
            shrink(refs[0], job / "ref.jpg", maxw=1200, maxl=1200)
            shrink(snaps[-1], job / "sim.jpg", maxw=1200, maxl=1200)
            info["images"] += [("ref.jpg", "REAL video frame (first frame)"),
                               ("sim.jpg", "SIM render (may be from a different camera view than the video)")]
        else:
            info["mode"] = "skip"
    task = text(twin / "task.json", 6000)
    try:  # compact the task: instruction + objects only
        t = json.loads((twin / "task.json").read_text())
        task = json.dumps({"instruction": t.get("instruction"), "objects": t.get("objects")}, ensure_ascii=False)
    except Exception:
        pass
    parts = [f"Scene {scene.name}.", "",
             "TASK (twin/task.json, instruction and task objects):", task or "(no task.json)", ""]
    fid = text(twin / "FIDELITY.md")
    if fid:
        parts += ["FIDELITY.md (the BUILDER's own claims; may be optimistic or wrong - trust the images):", fid, ""]
    rep = text(twin / "REPORT.md", 2500)
    if rep:
        parts += ["REPORT.md excerpt (builder's claims, same caveat):", rep, ""]
    parts += ["IMAGES - use the Read tool on each of these files in this directory (read them all at once):"]
    parts += [f"- {n}: {d}" for n, d in info["images"]]
    if info.get("mode") == "snap":
        parts += ["", "Note: no side-by-side exists; the sim snapshot may be from another viewpoint, so do not "
                  "flag the camera view; judge objects, colours, shapes and sizes."]
    parts += ["", "Review the sim against the real video now and answer with the JSON object only."]
    (job / "prompt.txt").write_text("\n".join(parts))
    (job / "job.json").write_text(json.dumps(info, indent=1))
    print(info["mode"])


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
