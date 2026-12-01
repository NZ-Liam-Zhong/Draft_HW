"""Queue for scenes with NO Level 2 / 2a runs (plan_level2op.py leaves them UNRESOLVED): every by-action group is
missing, so one strict group (group_ops autoscore index K) per by-action group is queued, minus groups this VM's
twins already show (rescore_loose.passes). Bundles come from to_gcp/doability/<sid>/{twin,isaac} (cached as
plan_level2op.py caches them).   <rss venv python> plan_all.py OUT.tsv SID ..."""
import json
import subprocess
import sys
from pathlib import Path

RSS = Path.home() / "rss"
sys.path.insert(0, str(RSS))
import l2op_common as C  # noqa: E402
import rescore_loose as RL  # noqa: E402

B = "gs://rss-frozen1000-sync"
CACHE = RSS / "doab_level2op" / "_plan_cache"


def main():
    out, sids = Path(sys.argv[1]), sys.argv[2:]
    lines, notes = [], []
    for sid in sids:
        d = CACHE / sid
        for sub in ("twin", "isaac"):
            if not (d / sub).exists() or not any((d / sub).iterdir()):
                (d / sub).mkdir(parents=True, exist_ok=True)
                subprocess.run(["gcloud", "storage", "rsync", "-r", "-x", r".*\.mp4$", f"{B}/to_gcp/doability/{sid}/{sub}",
                                str(d / sub)], capture_output=True)
        twin, bundle = d / "twin", d / "isaac"
        if not (twin / "task.json").exists() or not (bundle / "manifest.json").exists():
            notes.append(f"{sid}\tno twin/task.json or bundle in to_gcp/doability (eval package?)")
            continue
        try:
            gs, task = C.groups(twin, bundle)
            _, strict_rl, loose = RL.groupings(twin, bundle)
            try:
                got, _ = RL.passes(sid, task, strict_rl)
                passed = set(got["strict"])
            except Exception:  # noqa: BLE001
                passed = set()
        except Exception as exc:  # noqa: BLE001
            notes.append(f"{sid}\tgrouping failed: {type(exc).__name__}: {str(exc)[:150]}")
            continue
        for lg in loose:
            if any(i in passed for i in lg):
                continue
            k = next((k for k, g in enumerate(gs) if set(g) & set(lg)), None)
            if k is not None:
                lines.append(f"{sid}\t{k}")
    out.write_text("\n".join(lines) + ("\n" if lines else ""))
    Path(str(out) + ".notes").write_text("\n".join(notes) + "\n")
    print(json.dumps({"scenes": len(sids), "jobs": len(lines), "skipped": len(notes)}))


if __name__ == "__main__":
    main()
