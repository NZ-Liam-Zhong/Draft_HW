"""Cut the remaining eval rebuild clips on machine E (laptop only copies): source -> E local disk, ffmpeg there as rss,
source copy deleted, clip back -> Finished_Scenes/rss/_sources/egoinfinity/<sid>/ (+ segment.json, previous_attempts.md).

    python e_cut.py --ids remaining.txt [--workers 2]
"""
import argparse, json, re, shlex, subprocess, sys, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cut_eval import E, NAS, OUT, window, family_of, work_description, brief, split_soft_rigid  # noqa: E402

EDIR = "/root/autodl-tmp/rss-home/evalcut"  # = /home/rss/rss/evalcut, E's local disk
FF = "/opt/rss/venv/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2"


def ssh(cmd, **kw):
    return subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", "rss-e", cmd],
                          capture_output=True, text=True, **kw)


def as_rss(cmd):
    return ssh("su rss -c " + shlex.quote(cmd))


def one(r):
    sid = r["scene_id"]
    dest = OUT / sid
    if (dest / "segment.json").exists():
        return {"scene_id": sid, "status": "skipped (done)"}
    t0, t1 = window(r)
    ext = Path(r["source"]).suffix
    src_e, clip_e = f"{EDIR}/{sid}.src{ext}", f"{EDIR}/{sid}.clip.mp4"
    try:
        with open(NAS / r["source"], "rb") as f:
            up = subprocess.run(["ssh", "-o", "BatchMode=yes", "rss-e",
                                 "su rss -c " + shlex.quote(f"cat > {src_e}")], stdin=f, capture_output=True, text=True)
        if up.returncode:
            return {"scene_id": sid, "status": "error", "error": "upload: " + up.stderr[-200:]}
        enc = (f"nice -n 10 {FF} -v error -y -threads 8 -ss {t0:.2f} -to {t1:.2f} -i {src_e} -an -threads 8 "
               f"-vf \"scale='min(1920,iw)':-2,fps=30\" -c:v libx264 -preset veryfast -crf 22 -pix_fmt yuv420p "
               f"-movflags +faststart {clip_e}; rc=$?; rm -f {src_e}; [ $rc -eq 0 ] || exit $rc; "
               f"{FF} -i {clip_e} 2>&1 | grep -E 'Duration|Video:'; {FF} -v error -i {clip_e} -f null - 2>&1 | head -3")
        res = as_rss(enc)
        if res.returncode:
            as_rss(f"rm -f {src_e} {clip_e}")
            return {"scene_id": sid, "status": "error", "error": "encode: " + (res.stdout + res.stderr)[-300:]}
        m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", res.stdout)
        v = re.search(r"Video: .*?, (\d+)x(\d+)", res.stdout)
        dur = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else -1
        tail = res.stdout.split("\n")
        decode_err = [l for l in tail if l and "Duration" not in l and "Video:" not in l and "setlocale" not in l]
        bad = ("no video" if not m or not v else f"lasts {dur:.1f} s, window {t1 - t0:.1f} s"
               if abs(dur - (t1 - t0)) > 0.5 else f"{v[1]} px wide" if int(v[1]) > 1920
               else f"decode errors: {decode_err[:2]}" if decode_err else "")
        if bad:
            as_rss(f"rm -f {clip_e}")
            return {"scene_id": sid, "status": "error", "error": "clip check: " + bad}
        work = Path(tempfile.mkdtemp(prefix=f"{sid}.", dir=E / "cutwork"))
        try:
            with open(work / "clip.mp4", "wb") as f:
                dl = subprocess.run(["ssh", "-o", "BatchMode=yes", "rss-e", f"cat {clip_e}"], stdout=f)
            if dl.returncode:
                return {"scene_id": sid, "status": "error", "error": "download failed"}
            as_rss(f"rm -f {clip_e}")
            meta = {"schema": "rss-segment/1", "scene_id": sid, "clip_id": f"egoinfinity:{r['id']}",
                    "source": r["source"], "t0": t0, "t1": t1, "duration_s": round(t1 - t0, 2),
                    "family": family_of(r["source"]), "material": "flexible", "objects": [], "actions": [],
                    "work_description": work_description(r),
                    "prior_failure": {
                        "status": f"in {r['eval']} with soft parts made rigid (EgoInfinity packager rigid fallback)",
                        "category": "soft parts rigid",
                        "reason": "the packager's deformable conversion failed and fell back to rigid bodies; really soft (build "
                                  "as real soft bodies that pass Isaac): " + ", ".join(split_soft_rigid(r)[0])
                                  + "; rigid in reality (must stay rigid): " + ", ".join(split_soft_rigid(r)[1])},
                    "eval_cohort": r["eval"], "eval_id": r["id"], "source_found_via": r["source_via"],
                    "task_window_s": [r["anchor"], r["end"]], "cut_on": "rss-e",
                    "selected_by": "eval soft-part rebuild (user-approved 2026-11-06), EgoInfinity task window, <= 90 s"}
            dest.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(work / "clip.mp4", dest / "clip.mp4")
            (dest / "previous_attempts.md").write_text(brief(r, t0, t1))
            (dest / "segment.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
        finally:
            shutil.rmtree(work, ignore_errors=True)
        return {"scene_id": sid, "status": "ok", "window": [t0, t1], "duration": dur}
    except Exception as exc:  # noqa: BLE001
        as_rss(f"rm -f {src_e} {clip_e}")
        return {"scene_id": sid, "status": "error", "error": f"{type(exc).__name__}: {exc}"[:300]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", required=True)
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    want = [l.strip() for l in open(a.ids) if l.strip()]
    rows = {r["id"]: r for r in json.load(open(E / "intake.json"))["ok"]}
    todo = [rows[i] for i in want if i in rows and rows[i]["source"] and not rows[i]["source"].endswith(".r3d")]
    with ThreadPoolExecutor(a.workers) as ex:
        for res in ex.map(one, todo):
            print(json.dumps(res), flush=True)


if __name__ == "__main__":
    main()
