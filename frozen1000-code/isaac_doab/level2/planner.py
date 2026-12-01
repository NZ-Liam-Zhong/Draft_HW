"""Deterministic (no-LLM) Level 2 planner for one operation group: pick-and-place through contact with floating
grippers. Replaces the agent of level2op for pick-and-place operations.

    <rss venv python> ~/rss/isaac_doab/level2/planner.py SID K [--palm-rule strict] [--record] [--grippers auto|1|2]
    <rss venv python> ~/rss/isaac_doab/level2/planner.py --queue q.txt      # "sid<TAB>K" per line (plan_level2op.py)

1. Start state for group K: ~/rss/op_start.py (the same rules as level2op) from the scene's Level 1 goal.json.
2. Steps: one pick_place per object of the group's checks (goal pose = its Level 1 goal pose), one "mechanism" step per
   mechanism_state check (handed to level2/primitives.py when it exists).
3. routine.py = PLAN + planner_lib.py (grasp sampling on the object's collision points, gripper-box collision checks
   at start and goal, lift / safe-height transit / descend with RRT-Connect fallback, place and release), run through
   level2.py with the guards. If the routine reports that the object needs two grippers, it is re-run with --grippers 2.
4. result.json in the level2op format (pass_strict / pass_relaxed / runs) + failure_reason in
   {no_grasp, no_path, slipped, attached:<joint>, start_refused, guard:<reason>, check_failed:<value>} (null on a pass).

Inputs come from the live twins on this VM (<sid>__level1 / __level2a / __isaac), else the bucket (read only):
to_gcp/doability/<sid>/{twin,isaac}, from_gcp/doability_level1/<sid>/doability/goal.json,
from_gcp/doability_level2a/<sid>/doability. Output: ~/rss/doab_level2plan/<sid>__g<K>/ (result.json, routine.py,
run_<n>/level2_result.json ...)."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()
RSS = HOME / "rss"
HERE = Path(__file__).resolve().parent
TW = RSS / "robosimstudio" / "examples" / "live" / "twins"
B = "gs://rss-frozen1000-sync"
ISAAC_PY = str(RSS / "isaac" / "bin" / "python")
RSS_PY = str(RSS / "robosimstudio" / ".venv" / "bin" / "python")
sys.path.insert(0, str(RSS))


def sh(cmd, **kw):
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)


def fetch_inputs(sid, work):
    """twin, bundle, goal.json and L2a dir for the scene (local live twins first, else the bucket)."""
    src = work / "src"
    twin, bundle = src / "twin", src / "isaac"
    if not (twin / "task.json").exists() or not (bundle / "manifest.json").exists():
        src.mkdir(parents=True, exist_ok=True)
        r = sh(["gcloud", "storage", "rsync", "-r", "-x", r".*\.mp4$", f"{B}/to_gcp/doability/{sid}", src])
        if not (twin / "task.json").exists():  # fall back to the live twins on this VM
            for cand in (TW / f"{sid}__level1", TW / f"{sid}__level2", TW / f"{sid}__level2a"):
                if (cand / "task.json").exists():
                    shutil.copytree(cand, twin, symlinks=True, dirs_exist_ok=True,
                                    ignore=shutil.ignore_patterns("doability", "run", "*.mp4"))
                    break
            if (TW / f"{sid}__isaac" / "manifest.json").exists():
                shutil.copytree(TW / f"{sid}__isaac", bundle, dirs_exist_ok=True)
        if not (twin / "task.json").exists():
            raise SystemExit(f"{sid}: no twin (bucket rsync: {r.stderr[-300:]})")
    goal = work / "level1_goal.json"
    if not goal.exists():
        g = TW / f"{sid}__level1" / "doability" / "goal.json"
        if g.exists():
            shutil.copy(g, goal)
        else:
            sh(["gcloud", "storage", "cp", f"{B}/from_gcp/doability_level1/{sid}/doability/goal.json", goal])
    # the scene's L2a runs (else Level 2 runs): this VM first, then the bucket -- as dq.py's level2op does
    l2a = None
    try:
        import l2op_common as C
        l2a = C.local_runs_dir(sid)
    except Exception:  # noqa: BLE001
        pass
    if l2a is None:
        for lvl in ("level2a", "level2"):
            l2a = work / f"{lvl}_from_bucket"
            if not l2a.exists():
                l2a.mkdir(parents=True)
                sh(["gcloud", "storage", "rsync", "-r", "-x", r".*\.mp4$",
                    f"{B}/from_gcp/doability_{lvl}/{sid}/doability", l2a])
            if list(l2a.glob("level2*/level2_result.json")):
                break
    return twin, bundle, goal, l2a


DERIVABLE = ("containment", "distance", "height")


def build_plan(twin, start_goal, goal):
    meta = start_goal.get("_meta") or {}
    task = json.loads((twin / "task.json").read_text())["success"]["checks"]
    gposes = goal.get("poses") or {}
    steps, seen, missing = [], set(), []
    for i in meta.get("checks", []):
        c = task[i]
        a = (c.get("args") or {}).get("a")
        if c["measure"] == "mechanism_state":
            steps.append({"kind": "mechanism", "check_index": i, "check": c, "goal_state": c.get("value")})
            continue
        if not isinstance(a, str) or a in seen:
            continue
        seen.add(a)
        if a not in gposes:
            # no Level 1 pose: the routine derives a target from the group's checks on this object
            ders = [task[j] for j in meta.get("checks", []) if (task[j].get("args") or {}).get("a") == a
                    and task[j]["measure"] in DERIVABLE]
            if not ders:
                missing.append(a)
                continue
            steps.append({"kind": "pick_place", "object": a, "goal": None, "derive": ders, "check_index": i})
            continue
        steps.append({"kind": "pick_place", "object": a, "goal": [float(v) for v in gposes[a]], "check_index": i})
    return {"steps": steps, "group": meta.get("group"), "checks": meta.get("checks", []),
            "operation": meta.get("operation")}, missing


def planner_events(run_dir):
    try:
        msgs = json.loads((run_dir / "level2_log.json").read_text()).get("messages", [])
    except Exception:  # noqa: BLE001
        return []
    out = []
    for m in msgs:
        if m.startswith("PLANNER "):
            try:
                out.append(json.loads(m[8:]))
            except Exception:  # noqa: BLE001
                pass
    return out


def guard_reason(reasons):
    r = (reasons or [""])[0]
    if "palm" in r:
        return "guard:palm_contact"
    if "closed on" in r:
        return "guard:closing_speed"
    if "pushed" in r:
        return "guard:finger_force"
    return "guard:" + r[:60]


def run_level2(a, twin, bundle, start, routine, out, grippers):
    cmd = [ISAAC_PY, str(HERE / "level2.py"), "--bundle", bundle, "--twin", twin, "--start-state", start,
           "--routine", routine, "--out", out, "--grippers", str(grippers), "--max-seconds", str(a.max_seconds),
           "--palm-rule", a.palm_rule]
    if a.record:
        cmd.append("--record")
    env = dict(os.environ, OMNI_KIT_ACCEPT_EULA="YES")
    t0 = time.time()
    with open(out.parent / f"{out.name}.log", "w") as f:
        p = subprocess.run([str(c) for c in cmd], stdout=f, stderr=subprocess.STDOUT, env=env, timeout=a.timeout)
    return p.returncode, round(time.time() - t0, 1)


def plan_one(sid, k, a):
    work = Path(a.work or RSS / "doab_level2plan") / f"{sid}__g{k}"
    work.mkdir(parents=True, exist_ok=True)
    twin, bundle, goal_f, l2a = fetch_inputs(sid, work)
    res = {"scene": sid, "group": k, "planner": "level2plan (deterministic, no LLM)", "started": time.strftime("%FT%T"),
           "pass_strict": False, "pass_relaxed": False, "pass": False, "runs": [], "failure_reason": None}
    if not goal_f.exists():
        res["failure_reason"] = "no_path"
        res["detail"] = "no Level 1 goal.json for the scene"
        (work / "result.json").write_text(json.dumps(res, indent=1))
        return res
    # cheap pre-check (no Isaac): a group of mechanism checks only needs level2/primitives.py; a pick-and-place
    # needs Level 1 goal poses for its objects
    try:
        import l2op_common as C
        gs, task = C.groups(twin, bundle)
        g = gs[k]
        goal0 = json.loads(goal_f.read_text())
        objs = {(task[i].get("args") or {}).get("a") for i in g if task[i]["measure"] != "mechanism_state"}
        mech = [i for i in g if task[i]["measure"] == "mechanism_state"]
        res.update(checks=g, operation=C.describe(g, task))
        if not objs and mech and not (HERE / "primitives.py").exists():
            res["failure_reason"] = "no_path"
            res["detail"] = "mechanism operation: no level2/primitives.py on this VM (not run)"
        elif objs and not any(o in (goal0.get("poses") or {}) for o in objs) and \
                not any(task[i]["measure"] in DERIVABLE for i in g):
            res["failure_reason"] = "no_path"
            res["detail"] = (f"no Level 1 goal pose for {sorted(map(str, objs))} and no target derivable from "
                             f"{sorted({task[i]['measure'] for i in g})} (not run)")
        if res["failure_reason"]:
            res["finished"] = time.strftime("%FT%T")
            (work / "result.json").write_text(json.dumps(res, indent=1, default=str))
            return res
    except Exception as exc:  # noqa: BLE001
        res["precheck_error"] = f"{type(exc).__name__}: {exc}"[:300]
    start_f = work / "start_goal.json"
    if start_f.exists():
        start_f.unlink()
    r = sh([RSS_PY, RSS / "op_start.py", twin, bundle, k, goal_f, "--out", start_f, "--l2a", l2a]
           + ([] if a.no_settle_check else ["--settle-check"]))
    if r.returncode or not start_f.exists():
        res["failure_reason"] = "start_refused"
        res["detail"] = "op_start: " + (r.stdout + r.stderr).strip()[-500:]
        (work / "result.json").write_text(json.dumps(res, indent=1))
        return res
    start = json.loads(start_f.read_text())
    plan, missing = build_plan(twin, start, json.loads(goal_f.read_text()))
    if a.max_objects:  # identical-object groups pass when one check passes: optionally move only the first N
        pp = [s for s in plan["steps"] if s["kind"] == "pick_place"][:a.max_objects]
        plan["steps"] = pp + [s for s in plan["steps"] if s["kind"] != "pick_place"]
    res.update(checks=plan["checks"], operation=plan["operation"], objects=[s.get("object") for s in plan["steps"]])
    if missing:
        res["missing_goal_poses"] = missing
    if not any(s["kind"] == "pick_place" for s in plan["steps"]) and not any(s["kind"] == "mechanism" for s in plan["steps"]):
        res["failure_reason"] = "no_path"
        res["detail"] = f"no goal pose for the group's objects {missing}"
        (work / "result.json").write_text(json.dumps(res, indent=1))
        return res
    lib = (HERE / "planner_lib.py").read_text()
    plan["all_objects"] = bool(a.all_objects)
    # two grippers are always built (the second stays parked out of the way unless an object needs both): no rerun
    n_gr = 1 if a.grippers == "1" else 2
    tries = 0
    while True:
        tries += 1
        plan["grippers"] = n_gr
        routine = work / f"routine_{tries}.py"
        routine.write_text(f"# generated by planner.py for {sid} group {k} ({plan['operation']})\n"
                           f"import json as _plan_json\nPLAN = _plan_json.loads({json.dumps(json.dumps(plan))})\n" + lib)
        shutil.copy(routine, work / "routine.py")
        out = work / f"level2op_plan{tries}"
        if out.exists():
            shutil.rmtree(out)
        rc, wall = run_level2(a, twin, bundle, start_f, routine, out, n_gr)
        ev = planner_events(out)
        if a.grippers == "auto" and n_gr == 1 and any(e.get("status") == "need_two" for e in ev):
            n_gr = 2
            res["runs"].append({"run": out.name, "grippers": 1, "note": "need_two -> rerun with 2 grippers"})
            continue
        break
    try:
        j = json.loads((out / "level2_result.json").read_text())
    except Exception:  # noqa: BLE001
        j = {}
    g = plan["checks"]
    chk = j.get("checks") or []
    ok = any(chk[i].get("pass") for i in g if i < len(chk))
    fin = j.get("finite") is not False
    vs = j.get("valid_strict", j.get("valid")) is True
    vr = j.get("valid_relaxed") is True
    res["runs"].append({"run": out.name, "grippers": n_gr, "rc": rc, "wall_s": wall, "op_check_passes": bool(ok),
                        "valid_strict": vs, "valid_relaxed": vr, "palm_rule": j.get("palm_rule"),
                        "invalid_reasons": (j.get("invalid_reasons_strict") or j.get("invalid_reasons") or [])[:3],
                        "finger_force_peak_n": j.get("finger_force_peak_n"), "planner_events": ev})
    res["pass_strict"] = bool(ok and fin and vs)
    res["pass_relaxed"] = bool(ok and fin and vr)
    res["pass"] = res["pass_strict"]
    res["check_values"] = {i: chk[i].get("value") for i in g if i < len(chk)}
    if not res["pass_strict"]:
        bad = [e for e in ev if e.get("status") in ("no_grasp", "no_path", "slipped", "attached", "error", "need_two",
                                                     "mechanism_unsupported", "mechanism_failed")]
        if bad:
            st = bad[0]["status"]
            ps = str(bad[0].get("prim_status") or "failed")
            res["failure_reason"] = {"error": "no_path", "need_two": "no_grasp",
                                     "mechanism_unsupported": "no_path",
                                     "mechanism_failed": ps if ps.startswith("guard:") else f"mechanism:{ps}",
                                     "attached": f"attached:{bad[0].get('joint')}"}.get(st, st)
            res["detail"] = f"{bad[0].get('object') or bad[0].get('check')}: {st}: {str(bad[0].get('detail', ''))[:400]}"
        elif not j:
            res["failure_reason"] = "no_path"
            res["detail"] = f"level2.py rc={rc}, no level2_result.json"
        elif not vs:
            res["failure_reason"] = guard_reason(j.get("invalid_reasons_strict") or j.get("invalid_reasons"))
            ft = (j.get("palm_contacts") or {}).get("first_t")
            if res["failure_reason"] == "guard:palm_contact" and ft is not None and ft < 0.3:
                # the harness's parked start pose already touches the scene (before the routine runs)
                res["failure_reason"] = "guard:palm_contact_at_park"
            res["detail"] = "; ".join((j.get("invalid_reasons_strict") or [])[:2])[:400]
        elif not ok:
            vals = [chk[i].get("value") for i in g if i < len(chk)]
            res["failure_reason"] = f"check_failed:{vals[0] if len(vals) == 1 else vals}"
        elif not fin:
            res["failure_reason"] = "check_failed:non-finite"
    res["finished"] = time.strftime("%FT%T")
    (work / "result.json").write_text(json.dumps(res, indent=1, default=str))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sid", nargs="?"); ap.add_argument("k", nargs="?", type=int)
    ap.add_argument("--queue", default=None, help="file of 'sid<TAB>K' lines (runs them one after another)")
    ap.add_argument("--palm-rule", default="strict", choices=("strict", "relaxed"))
    ap.add_argument("--grippers", default="auto", choices=("auto", "1", "2"))
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--no-settle-check", action="store_true", help="skip op_start's Isaac settle probe")
    ap.add_argument("--all-objects", action="store_true",
                    help="move every object of the group (default: stop after the first one placed)")
    ap.add_argument("--max-objects", type=int, default=0, help="move at most N of the group's objects (0 = all)")
    ap.add_argument("--max-seconds", type=float, default=600.0)
    ap.add_argument("--timeout", type=float, default=1500.0, help="wall seconds per level2.py run")
    ap.add_argument("--work", default=None, help="output root (default ~/rss/doab_level2plan)")
    ap.add_argument("--upload", action="store_true",
                    help="rsync each result dir (minus src/) to gs://.../from_gcp/doability_level2plan/<sid>__g<K>")
    a = ap.parse_args(argv)
    jobs = []
    if a.queue:
        for ln in Path(a.queue).read_text().splitlines():
            if ln.strip():
                s, kk = ln.split("\t")[:2]
                jobs.append((s.strip(), int(kk)))
    elif a.sid is not None and a.k is not None:
        jobs.append((a.sid, a.k))
    else:
        ap.error("give SID K or --queue")
    for sid, k in jobs:
        try:
            r = plan_one(sid, k, a)
        except Exception as exc:  # noqa: BLE001
            r = {"scene": sid, "group": k, "pass": False, "failure_reason": "no_path", "detail": f"planner error: {exc}"}
        if a.upload:
            wd = Path(a.work or RSS / "doab_level2plan") / f"{sid}__g{k}"
            sh(["gcloud", "storage", "rsync", "-r", "-x", r"^(src|l2a)/.*", wd,
                f"{B}/from_gcp/doability_level2plan/{sid}__g{k}"])
        print(json.dumps({x: r.get(x) for x in ("scene", "group", "operation", "pass_strict", "pass_relaxed",
                                                 "failure_reason", "detail")}, default=str), flush=True)


if __name__ == "__main__":
    main()
