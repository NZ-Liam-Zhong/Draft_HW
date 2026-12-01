"""Build the start state for one operation (level2op) from the scene's Level 1 goal.json.

    <rss venv python> op_start.py TWIN BUNDLE K GOAL_JSON --out start_goal.json
        [--l2a DOAB_DIR] [--done j,j,...] [--stage NAME=x,y,z,qx,qy,qz,qw --shown-by J]

Rules (also in level2/README.md):
* The objects (and mechanisms) of operation K keep their START pose/state -- nothing of K is pre-done.
* Every OTHER operation counted as already done gets its Level 1 goal poses / mechanism states / joint values.
  "Done" = the operations BEFORE K in the scene's L2a operations.json order (the agent's physical order), else
  the groups whose first check index is lower than K's; --done overrides (a list of group indices).
* Staging one of K's objects next to its target (e.g. a screw at the hole mouth, unthreaded) is allowed ONLY if
  picking/placing that kind of object was shown elsewhere in the scene: --shown-by J must name a group that passes
  in the scene's best valid L2a run (checked here), and J != K.
Writes the goal-format JSON plus "_meta" (what was applied and why)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import l2op_common as C  # noqa: E402


def names_of(g, task):
    out = set()
    for i in g:
        a = (task[i].get("args") or {})
        if isinstance(a.get("a"), str):
            out.add(a["a"])
        if isinstance(a.get("joint"), str):
            out.add(a["joint"])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("twin"); ap.add_argument("bundle"); ap.add_argument("k", type=int); ap.add_argument("goal")
    ap.add_argument("--out", required=True); ap.add_argument("--l2a", default=None)
    ap.add_argument("--done", default=None); ap.add_argument("--stage", action="append", default=[])
    ap.add_argument("--shown-by", type=int, default=None)
    a = ap.parse_args(argv)
    gs, task = C.groups(a.twin, a.bundle)
    if not 0 <= a.k < len(gs):
        sys.exit(f"group {a.k} out of range (0..{len(gs) - 1})")
    goal = json.loads(Path(a.goal).read_text())
    meta = {"group": a.k, "checks": gs[a.k], "operation": C.describe(gs[a.k], task), "groups_total": len(gs)}
    # which operations count as done
    if a.done is not None:
        done = [int(x) for x in a.done.split(",") if x.strip()]
        meta["done_rule"] = "--done"
    else:
        order = None
        ops_file = Path(a.l2a) / "operations.json" if a.l2a else None
        if ops_file and ops_file.exists():
            try:
                ops = json.loads(ops_file.read_text())["operations"]
                pos = {}
                for n, op in enumerate(ops):
                    for i in op.get("checks", []):
                        pos[i] = n
                order = [min((pos.get(i, 10 ** 6) for i in g), default=10 ** 6) for g in gs]
                meta["done_rule"] = "operations before K in the L2a operations.json order"
            except Exception:  # noqa: BLE001
                order = None
        if order is None:
            order = [min(g) for g in gs]
            meta["done_rule"] = "groups whose first check index is lower than K's"
        done = [j for j in range(len(gs)) if j != a.k and order[j] < order[a.k]]
    done = [j for j in done if j != a.k]
    mine = names_of(gs[a.k], task)
    want = set().union(*[names_of(gs[j], task) for j in done]) if done else set()
    want -= mine
    out = {"poses": {}, "joints": {}, "mechanisms": {}}
    for sec in out:
        for name, v in (goal.get(sec) or {}).items():
            if name in want:
                out[sec][name] = v
    # staging one of K's objects: only if picking/placing was shown elsewhere in the scene
    staged = {}
    if a.stage:
        if a.shown_by is None or a.shown_by == a.k:
            sys.exit("--stage needs --shown-by J (another group that passes in the best valid L2a run)")
        best, shown = C.best_valid(C.l2a_runs(a.l2a), gs) if a.l2a else (None, set())
        if a.shown_by not in shown:
            sys.exit(f"--shown-by {a.shown_by}: that group does not pass in the best valid L2a run ({best})")
        for s in a.stage:
            name, vals = s.split("=", 1)
            if name not in mine:
                sys.exit(f"--stage {name}: not an object of operation {a.k} ({sorted(mine)})")
            v = [float(x) for x in vals.split(",")]
            if len(v) != 7:
                sys.exit("--stage NAME=x,y,z,qx,qy,qz,qw")
            out["poses"][name] = v
            staged[name] = v
        meta["staged"] = {"objects": staged, "shown_by_group": a.shown_by, "shown_by_run": best}
    meta.update(done_groups=done, applied={k: sorted(v) for k, v in out.items()}, kept_at_start=sorted(mine))
    out["_meta"] = meta
    Path(a.out).write_text(json.dumps(out, indent=1))
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
