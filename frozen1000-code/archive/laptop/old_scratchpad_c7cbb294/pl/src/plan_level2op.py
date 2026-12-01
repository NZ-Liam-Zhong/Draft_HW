"""Planner for Level 2 single-operation mode: for each scene, the operation groups NOT shown in its best valid
Level 2a run, as a dqq queue ("sid<TAB>group_index" per line) plus a readable plan.

    <rss venv python> plan_level2op.py SCENE_OR_PREFIX ... --queue q_level2op.txt [--plan plan_level2op.tsv]

A scene may be given by a unique substring of its id (e.g. Video_3c3f6195b0a0, 019fe645). Data comes from the bucket:
to_gcp/doability/<sid>/{twin,isaac} (task + geometry for the grouping) and from_gcp/doability_level2a/<sid>/ (the
L2a runs). Groups are group_ops autoscore's, so group k is the same everywhere."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import l2op_common as C  # noqa: E402

B = "gs://rss-frozen1000-sync"
CACHE = Path.home() / "rss" / "doab_level2op" / "_plan_cache"


def sh(*cmd):
    return subprocess.run(list(cmd), capture_output=True, text=True)


def resolve(token, known):
    """The scene id containing ``token`` (unique), else None (no match) or the list of matches."""
    hits = [s for s in known if token in s]
    return hits[0] if len(hits) == 1 else (hits or None)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="+"); ap.add_argument("--queue", required=True)
    ap.add_argument("--plan", default=None)
    a = ap.parse_args(argv)
    known = [p.rstrip("/").rsplit("/", 1)[-1] for p in sh("gcloud", "storage", "ls", f"{B}/from_gcp/doability_level2a/").stdout.split()]
    q, plan = [], [("scene", "group", "checks", "n_checks", "operation", "best_valid_l2a_run")]
    for tok in a.scenes:
        sid = resolve(tok, known)
        if not isinstance(sid, str):
            print(f"{tok}: {'ambiguous ' + str(sid) if sid else 'no Level 2a results in the bucket'}", file=sys.stderr)
            plan.append((tok, "-", "-", "-", "UNRESOLVED: " + (str(sid) if sid else "no L2a results"), "-"))
            continue
        d = CACHE / sid
        for sub, dst in ((f"to_gcp/doability/{sid}/twin", d / "twin"), (f"to_gcp/doability/{sid}/isaac", d / "isaac"),
                         (f"from_gcp/doability_level2a/{sid}", d / "l2a")):
            dst.mkdir(parents=True, exist_ok=True)
            sh("gcloud", "storage", "rsync", "-r", "-x", r".*\.mp4$", f"{B}/{sub}", str(dst))
        twin = d / "twin"
        doab = next((p for p in (d / "l2a" / "doability", d / "l2a") if list(p.glob("level2a*/level2_result.json"))),
                    d / "l2a" / "doability")
        try:
            gs, task = C.groups(twin, d / "isaac")
        except Exception as exc:  # noqa: BLE001
            plan.append((sid, "-", "-", "-", f"GROUPING FAILED: {type(exc).__name__}: {exc}"[:200], "-"))
            continue
        best, shown = C.best_valid(C.l2a_runs(doab), gs)
        for k, g in enumerate(gs):
            if k in shown:
                continue
            q.append(f"{sid}\t{k}")
            plan.append((sid, str(k), ",".join(map(str, g)), str(len(g)), C.describe(g, task),
                         str(Path(best).parent.name) if best else "(no valid L2a run)"))
        print(f"{sid}: {len(gs)} groups, shown {len(shown)} in {Path(best).parent.name if best else 'no valid run'}, "
              f"missing {len(gs) - len(shown)}", file=sys.stderr)
    Path(a.queue).write_text("\n".join(q) + ("\n" if q else ""))
    if a.plan:
        Path(a.plan).write_text("\n".join("\t".join(r) for r in plan) + "\n")
    print(json.dumps({"queue": a.queue, "lines": len(q)}))


if __name__ == "__main__":
    main()
