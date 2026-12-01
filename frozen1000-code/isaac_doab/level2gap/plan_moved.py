"""Queue lines for moved Level 2 groups (task "level2_checks_*", moved_groups.py): one job per moved predicate,
K = n_L1 + j after the Level 1 groups (L1 numbering unchanged). Twin + bundle from plan_all.py's cache
(to_gcp/doability/<sid>/{twin,isaac}).   <rss venv python> plan_moved.py OUT.tsv SID ...
OUT.tsv: sid<TAB>K ; OUT.tsv.plan: plan.tsv rows (scene, group, checks, n_checks, operation, best_valid_run, queue)."""
import json
import subprocess
import sys
from pathlib import Path

RSS = Path.home() / "rss"
sys.path[:0] = [str(RSS), str(Path(__file__).resolve().parent)]
import l2op_common as C  # noqa: E402
import moved_groups as MG  # noqa: E402

B = "gs://rss-frozen1000-sync"
CACHE = RSS / "doab_level2op" / "_plan_cache"


def main():
    out, sids = Path(sys.argv[1]), sys.argv[2:]
    lines, plan, notes = [], [], []
    for sid in sids:
        d = CACHE / sid
        twin, bundle = d / "twin", d / "isaac"
        try:
            task = json.loads((twin / "task.json").read_text()) if (twin / "task.json").exists() else None
        except Exception:  # noqa: BLE001
            task = None
        if task is not None and not MG.moved_entries(task):
            continue                                   # cheap exit: no moved checks (most scenes)
        for sub in ("twin", "isaac"):
            if not (d / sub).exists() or not any((d / sub).iterdir()):
                (d / sub).mkdir(parents=True, exist_ok=True)
                subprocess.run(["gcloud", "storage", "rsync", "-r", "-x", r".*\.mp4$",
                                f"{B}/to_gcp/doability/{sid}/{sub}", str(d / sub)], capture_output=True)
        if not (twin / "task.json").exists() or not (bundle / "manifest.json").exists():
            notes.append(f"{sid}\tno twin/task.json or bundle")
            continue
        task = json.loads((twin / "task.json").read_text())
        if not MG.moved_entries(task):
            continue
        try:
            gs, _ = C.groups(twin, bundle)
        except Exception as exc:  # noqa: BLE001
            notes.append(f"{sid}\tgrouping failed: {type(exc).__name__}: {str(exc)[:150]}")
            continue
        for m in MG.moved_groups(task, len(gs)):
            lines.append(f"{sid}\t{m['group']}")
            plan.append(f"{sid}\t{m['group']}\tmoved:{m['key']}[{m['predicate']}]\t{len(m['checks'])}\t"
                        f"{MG.describe(m)[:200]}\t-\tqueued")
    out.write_text("\n".join(lines) + ("\n" if lines else ""))
    Path(str(out) + ".plan").write_text("\n".join(plan) + ("\n" if plan else ""))
    Path(str(out) + ".notes").write_text("\n".join(notes) + "\n")
    print(json.dumps({"scenes": len(sids), "moved_jobs": len(lines), "skipped": len(notes)}))


if __name__ == "__main__":
    main()
