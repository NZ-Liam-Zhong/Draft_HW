# FIX-VM COPY (2026-11-12): <sid>__fixed reads its twin/bundle from fixes_staged/<sid>/as_doability.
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
sys.path.insert(0, str(Path.home() / "rss"))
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
    ap.add_argument("--by-action", dest="by_action", action="store_true", default=True,
                    help="(default) queue one strict group per still-missing BY-ACTION group (rescore_loose.py)")
    ap.add_argument("--no-by-action", dest="by_action", action="store_false")
    a = ap.parse_args(argv)
    known = [p.rstrip("/").rsplit("/", 1)[-1] for p in sh("gcloud", "storage", "ls", f"{B}/from_gcp/doability_level2a/").stdout.split()]
    known += [p.rstrip("/").rsplit("/", 1)[-1] for p in sh("gcloud", "storage", "ls", f"{B}/from_gcp/doability_level2/").stdout.split()]
    known += [p.name for p in Path.home().joinpath("rss", "doab_level2").glob("*") if p.is_dir()]
    known += [t for t in a.scenes if (C.LIVE / f"{t}__level2").exists() or (C.LIVE / f"{t}__level2a").exists()]
    known = sorted(set(k for k in known if not k.startswith("_")))
    q, plan = [], [("scene", "group", "checks", "n_checks", "operation", "best_valid_run", "queue")]
    for tok in a.scenes:
        sid = resolve(tok, known)
        if not isinstance(sid, str):
            print(f"{tok}: {'ambiguous ' + str(sid) if sid else 'no Level 2a results in the bucket'}", file=sys.stderr)
            plan.append((tok, "-", "-", "-", "UNRESOLVED: " + (str(sid) if sid else "no L2a results"), "-"))
            continue
        d = CACHE / sid
        # twin + bundle: this VM's copies if present, else the bucket's
        twin = next((p for p in (C.LIVE / f"{sid}__level2a", C.LIVE / f"{sid}__level2", C.LIVE / f"{sid}__level1")
                     if (p / "task.json").exists()), None)
        bundle = C.LIVE / f"{sid}__isaac" if (C.LIVE / f"{sid}__isaac" / "manifest.json").exists() else None
        if twin is None or bundle is None:
            for sub, dst in (((f"fixes_staged/{sid[:-7]}/as_doability/twin" if sid.endswith("__fixed") else f"to_gcp/doability/{sid}/twin"), d / "twin"), ((f"fixes_staged/{sid[:-7]}/as_doability/isaac" if sid.endswith("__fixed") else f"to_gcp/doability/{sid}/isaac"), d / "isaac")):
                dst.mkdir(parents=True, exist_ok=True)
                sh("gcloud", "storage", "rsync", "-r", "-x", r".*\.mp4$", f"{B}/{sub}", str(dst))
            twin, bundle = twin or d / "twin", bundle or d / "isaac"
        # runs: Level 2a if any, else Level 2 (this VM first, then the bucket)
        doab = C.local_runs_dir(sid)
        if doab is None:
            for lvl in ("level2a", "level2"):
                dst = d / lvl
                dst.mkdir(parents=True, exist_ok=True)
                sh("gcloud", "storage", "rsync", "-r", "-x", r".*\.mp4$", f"{B}/from_gcp/doability_{lvl}/{sid}", str(dst))
                cand = next((p for p in (dst / "doability", dst) if C.l2a_runs(p)), None)
                if cand:
                    doab = cand
                    break
        doab = doab or d
        try:
            gs, task = C.groups(twin, bundle)
        except Exception as exc:  # noqa: BLE001
            plan.append((sid, "-", "-", "-", f"GROUPING FAILED: {type(exc).__name__}: {exc}"[:200], "-"))
            continue
        best, shown = C.best_valid(C.l2a_runs(doab), gs)
        todo = [k for k in range(len(gs)) if k not in shown]
        note = {}
        if a.by_action:
            # by-action grouping (rescore_loose.py): queue ONE strict group per by-action group that is still missing
            try:
                import rescore_loose as RL
                _, strict_rl, loose = RL.groupings(twin, bundle)
                passed = set()
                try:
                    got, _n = RL.passes(sid, task, strict_rl)
                    passed |= set(got["strict"])
                except Exception:  # noqa: BLE001
                    pass
                for k in shown:  # the best valid run's shown groups (bucket copies included)
                    passed |= set(gs[k])
                sel = []
                for lg in loose:
                    if any(i in passed for i in lg):
                        continue
                    cands = [k for k in todo if set(gs[k]) & set(lg)]
                    if cands:
                        sel.append(cands[0])
                        for k in cands[1:]:
                            note[k] = f"skipped: same by-action group as {cands[0]}"
                skipped = [k for k in todo if k not in sel]
                for k in skipped:
                    note.setdefault(k, "skipped: its by-action group is already shown")
                todo = sorted(set(sel))
            except Exception as exc:  # noqa: BLE001
                print(f"{sid}: by-action grouping failed ({type(exc).__name__}: {exc}); queuing all strict groups",
                      file=sys.stderr)
        for k in range(len(gs)):
            if k in shown:
                continue
            g = gs[k]
            if k in todo:
                q.append(f"{sid}\t{k}")
            plan.append((sid, str(k), ",".join(map(str, g)), str(len(g)), C.describe(g, task),
                         (str(Path(best).parent.name) if best else "(no valid run)") + f" in {doab}",
                         "QUEUED" if k in todo else note.get(k, "skipped")))
        print(f"{sid}: {len(gs)} strict groups, shown {len(shown)} in {Path(best).parent.name if best else 'no valid run'}, "
              f"missing {len(gs) - len(shown)}, queued {len(todo)}" + (" (by action)" if a.by_action else ""),
              file=sys.stderr)
    Path(a.queue).write_text("\n".join(q) + ("\n" if q else ""))
    if a.plan:
        Path(a.plan).write_text("\n".join("\t".join(r) for r in plan) + "\n")
    print(json.dumps({"queue": a.queue, "lines": len(q)}))


if __name__ == "__main__":
    main()
