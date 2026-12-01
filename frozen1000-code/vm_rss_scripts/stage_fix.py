"""Stage delivered RSS scenes from the bucket into the runner's layout on this VM (GCP, 2026-11-12).
    python3 stage_fix.py retry  AGENT SCENE...   -> results/<sid>__AGENT (status.json marked failed), twins, sources
    python3 stage_fix.py retrofit AGENT CSV        -> sources/<sid>/twin for runner.py --retrofit CSV
A soft-object scene that passed under the old rule is marked isaac_check_ok=False here (the corrected rule fails
it: SOFT_MOTION_NOTE.md), so runner.py --retry-failed picks it up; the original is untouched in the bucket."""
import csv, json, shutil, subprocess, sys
from pathlib import Path

ROOT = Path.home() / "rss"; BUCKET = "gs://rss-frozen1000-sync/to_gcp/redo"
LIVE = ROOT / "robosimstudio" / "examples" / "live" / "twins"


def pull(sid: str) -> Path:
    dst = ROOT / "staged" / sid
    subprocess.run(["gcloud", "storage", "rsync", "-r", f"{BUCKET}/{sid}", str(dst)], check=True, capture_output=True)
    return dst


def main():
    mode, agent = sys.argv[1], sys.argv[2]
    if mode == "retry":
        for sid in sys.argv[3:]:
            src = pull(sid); name = f"{sid}__{agent}"
            res = ROOT / "results" / name; shutil.rmtree(res, ignore_errors=True); res.mkdir(parents=True)
            st = json.loads((src / "status.json").read_text())
            st.update(name=name, agent=agent)
            st.pop("attempts", None)  # the ladder skips scenes that already went through it
            isaac = st.setdefault("isaac", {})
            if (src / "SOFT_MOTION_NOTE.md").exists() or isaac.get("isaac_check_ok") is not False:
                isaac["isaac_check_ok"] = False
                st["staged_note"] = "marked failed for the retry ladder: SOFT_MOTION_NOTE / corrected soft rule (2026-11-12)"
            (res / "status.json").write_text(json.dumps(st, indent=2))
            if (src / "isaac").exists():
                shutil.copytree(src / "isaac", res / "isaac", dirs_exist_ok=True)
            tw = LIVE / name; shutil.rmtree(tw, ignore_errors=True); shutil.copytree(src / "twin", tw)
            (tw / "ctl").chmod(0o755)
            s = ROOT / "sources" / sid; s.mkdir(parents=True, exist_ok=True)
            shutil.copy(tw / "job.json", s / "job.json")
            for f in ("clip.mp4", "camera.json"):
                if (tw / "ref" / f).exists():
                    shutil.copy(tw / "ref" / f, s / f)
            print("staged retry", name)
    elif mode == "retrofit":
        for row in csv.DictReader(open(sys.argv[3])):
            sid = row["scene_id"]; src = pull(sid)
            s = ROOT / "sources" / sid; shutil.rmtree(s / "twin", ignore_errors=True); s.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src / "twin", s / "twin"); (s / "twin" / "ctl").chmod(0o755)
            shutil.copy(s / "twin" / "job.json", s / "job.json")
            print("staged retrofit", sid)


if __name__ == "__main__":
    main()
