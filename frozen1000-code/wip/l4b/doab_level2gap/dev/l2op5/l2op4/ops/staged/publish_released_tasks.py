"""LAPTOP side (NAS mounted): mirror the RELEASED task.json files for the run_gap.py task re-sync guard.

    python3 publish_released_tasks.py OUT_DIR [--all] [SID ...]
    then: gcloud storage rsync -r OUT_DIR gs://rss-frozen1000-sync/level2gap/released_task   (one process; laptop limits)

Source of truth: /mnt/nas/Finished_Scenes/Usable_Scenes_1278/<sid>/twin/task.json. No directory walk (slow gvfs):
scene ids come from RELEASE_LOG.tsv rows that changed twin/task.json (default), MANIFEST.csv (--all) or the command
line. Each copy is checked against RELEASE_LOG's latest sha256 for that file when there is one; a mismatch is
reported and NOT published. Writes OUT_DIR/<sid>/task.json and OUT_DIR/index.tsv (sid, sha256, release time)."""
import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path

U = Path("/mnt/nas/Finished_Scenes/Usable_Scenes_1278")


def main():
    args = sys.argv[1:]
    out = Path(args.pop(0))
    use_all = "--all" in args
    sids = [x for x in args if not x.startswith("--")]
    latest = {}
    with open(U / "RELEASE_LOG.tsv", newline="") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            for part in (row.get("sha256_old_to_new") or "").split(";"):
                if part.startswith("twin/task.json:") and "->" in part:
                    latest[row["scene_id"]] = (part.rsplit("->", 1)[1].strip(), row["time"])
    if not sids:
        if use_all:
            with open(U / "MANIFEST.csv", newline="") as fh:
                sids = [r["scene_id"] for r in csv.DictReader(fh)]
        else:
            sids = sorted(latest)
    out.mkdir(parents=True, exist_ok=True)
    idx, bad = [], []
    for sid in sids:
        src = U / sid / "twin" / "task.json"
        try:
            b = src.read_bytes()
            json.loads(b)
        except Exception as exc:  # noqa: BLE001
            bad.append(f"{sid}\tunreadable: {type(exc).__name__}")
            continue
        h = hashlib.sha256(b).hexdigest()
        if sid in latest and latest[sid][0] != h:
            bad.append(f"{sid}\tNAS file {h[:12]} != RELEASE_LOG {latest[sid][0][:12]}: not published")
            continue
        (out / sid).mkdir(exist_ok=True)
        shutil.copy(src, out / sid / "task.json")
        idx.append(f"{sid}\t{h}\t{latest.get(sid, ('', ''))[1]}")
    (out / "index.tsv").write_text("\n".join(idx) + "\n")
    print(json.dumps({"published": len(idx), "refused": bad[:20], "n_refused": len(bad)}))


if __name__ == "__main__":
    main()
