"""Requalify eval-format packages on rss-fix-l4h (2026-11-12): convert -> measure_start -> scripted Level 1 goals.

    python3 e_run.py PKG_DIR...      (each PKG_DIR has task_definition.json + scene.usda)

Per package writes <pkg>/doab/{task_rss.json,doab_info.json,convert.log}, <pkg>/doab_out/start, l1_c<k>, and
<pkg>/requalify.json: {isaac_rest: finite/stable/moved, start: per check value at start, l1: verdict, why}.
Goals: each containment check whose subject is not already inside at the start gets its subject placed at its region
(xy centre for candidate 0, then spread along the region's long axis, one slot per subject), z = region floor + rest
offset; authored orientation kept. Accept the first candidate that passes every check."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ISAAC = os.path.expanduser("~/rss/isaac/bin/python"); TK = os.path.expanduser("~/rss/isaac_doab")
CONV = os.path.expanduser("~/rss/fixes/convert_eval.py")
ENV = dict(os.environ, OMNI_KIT_ACCEPT_EULA="YES")


def sh(cmd, log, timeout=1800):
    with open(log, "w") as f:
        try:
            return subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, env=ENV, timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            return "timeout"


def l1(p, goal, out):
    sh([ISAAC, f"{TK}/level1.py", "--bundle", str(p), "--task", str(p / "doab/task_rss.json"), "--info",
        str(p / "doab/doab_info.json"), "--goal", str(goal), "--out", str(out)], out.with_suffix(".log"))
    try:
        return json.loads((out / "level1_result.json").read_text())
    except Exception:
        return None


def _name_of(path, info):
    """object name for a prim path (doab_info objects' asset_root / body_prim, deformable_subjects), or the name."""
    if not isinstance(path, str):
        return None
    if path in (info.get("objects") or {}):
        return path
    for k, v in (info.get("objects") or {}).items():
        if isinstance(v, dict) and path in (v.get("asset_root"), v.get("body_prim")):
            return k
        if isinstance(v, dict) and v.get("asset_root") and path.startswith(v["asset_root"] + "/"):
            return k
    for k, v in (info.get("deformable_subjects") or {}).items():
        if path == v or (isinstance(v, str) and path.startswith(v)):
            return k
    return None


def _pred_args(c, info):
    """[subject, support] of a containment check: its pred_args, else derived from args a / b.frame (2026-11-13:
    GX011579's fixer-edited task has checks without pred_args); None when not derivable or b is not a region box."""
    b = (c.get("args") or {}).get("b")
    if not isinstance(b, dict) or "xy_ranges" not in b or "z_range" not in b:
        return None
    pa = c.get("pred_args")
    if isinstance(pa, list) and len(pa) >= 2:
        return pa
    subj, sup = _name_of(c["args"].get("a"), info), _name_of(b.get("frame"), info)
    if subj is None or sup is None:
        return None
    return [subj, sup]


def goals(p, start):
    t = json.loads((p / "doab/task_rss.json").read_text()); info = json.loads((p / "doab/doab_info.json").read_text())
    todo = []
    joint_goals = {c["args"]["joint"]: float(c["value"]) + 0.1 for c, st in zip(t["success"]["checks"], start["checks"])
                   if c["measure"] == "joint_position" and c["op"].startswith(">") and not st["pass"]}  # fix-VM 2026-11-12
    for c, s in zip(t["success"]["checks"], start["checks"]):
        if c["measure"] == "containment" and not s["pass"]:
            pa = _pred_args(c, info)
            if pa is None:
                continue  # no subject/support derivable (fixer-edited check, named region): no scripted goal for it
            todo.append({**c, "pred_args": pa})
    if not todo and joint_goals:
        g = p / "doab/goal_c0.json"; g.write_text(json.dumps({"poses": {}, "joints": joint_goals, "mechanisms": {}})); return [g]
    if not todo:
        return []
    cands = []
    for k in range(4):
        poses = {}
        for j, c in enumerate(todo):
            b = c["args"]["b"]; subj = c["pred_args"][0]; sup = c["pred_args"][1]
            o = info["objects"].get(sup, {}).get("world_origin")
            if o is None:
                return []
            x0, y0, x1, y1 = b["xy_ranges"]; lx = (x1 - x0) >= (y1 - y0)
            n = len(todo) if k else 1
            f = 0.5 if k == 0 else ((j + 0.5) / n if k == 1 else ((j + 0.5) / n * 0.8 + 0.1 if k == 2 else (j + 0.25) / n))
            if k == 0 and len(todo) > 1:
                f = (j + 0.5) / len(todo)
            x = o[0] + (x0 + f * (x1 - x0) if lx else (x0 + x1) / 2)
            y = o[1] + ((y0 + y1) / 2 if lx else y0 + f * (y1 - y0))
            z = o[2] + b["z_range"][0] + (0.012 if c.get("predicate") == "OnTop" else 0.010) + (0.0 if k < 3 else 0.01)
            poses[subj] = [round(x, 4), round(y, 4), round(z, 4)]
        g = p / f"doab/goal_c{k}.json"; g.write_text(json.dumps({"poses": poses, "joints": joint_goals, "mechanisms": {}}))
        cands.append(g)
    return cands


def one(p):
    p = Path(p); (p / "doab").mkdir(exist_ok=True); (p / "doab_out").mkdir(exist_ok=True)
    res = {"pkg": p.name}
    rc = sh([ISAAC, CONV, str(p), str(p / "doab")], p / "doab/convert.log", 900)
    if not (p / "doab/task_rss.json").exists():
        res.update(verdict="CONVERT_FAILED", why=(p / "doab/convert.log").read_text()[-300:])
        (p / "requalify.json").write_text(json.dumps(res, indent=1)); return res
    t = json.loads((p / "doab/task_rss.json").read_text())
    res["n_numeric_checks"] = len(t["success"]["checks"]); res["not_converted"] = t.get("not_converted", [])
    sh([ISAAC, f"{TK}/measure_start.py", "--bundle", str(p), "--task", str(p / "doab/task_rss.json"), "--info",
        str(p / "doab/doab_info.json"), "--out", str(p / "doab_out/start")], p / "doab_out/start.log")
    try:
        ms = json.loads((p / "doab_out/start/measure_start.json").read_text())
    except Exception:
        res.update(verdict="START_FAILED", why=(p / "doab_out/start.log").read_text()[-300:])
        (p / "requalify.json").write_text(json.dumps(res, indent=1)); return res
    res["isaac_rest"] = {"finite": ms["finite"], "stable": ms["stable"], "moved": ms["bodies_moved_over_20mm_after_settle"][:5],
                         "worst": ms["worst_motion_after_settle"][:2], "joint_breaks": ms["joint_breaks"][:3]}
    res["start"] = [(c["check"].get("predicate"), c["check"].get("pred_args"), c["check"]["measure"], c["value"], c["pass"]) for c in ms["checks"]]
    if not t["success"]["checks"]:
        res.update(l1="NOT_APPLICABLE", why="no numeric checks after conversion (voter-only / deformable predicates)")
    elif all(c["pass"] for c in ms["checks"]):
        res.update(l1="NOT_APPLICABLE", why="every converted numeric check already holds at the start")
    else:
        res["l1"] = "NO_VALID_GOAL_FOUND"; res["candidates"] = []
        for g in goals(p, ms):
            r = l1(p, g, p / f"doab_out/l1_{g.stem}")
            if r is None or "checks" not in r:
                res["candidates"].append([g.name, "error", (r or {}).get("error") if isinstance(r, dict) else None]); continue
            res["candidates"].append([g.name, r["pass"], f'{sum(c["pass"] for c in r["checks"])}/{len(r["checks"])}', r["stable"]])
            if r["pass"]:
                res.update(l1="GOAL_VALID", goal=g.name); break
        if res["l1"] != "GOAL_VALID" and not res["candidates"]:
            res.update(l1="NO_SCRIPTED_GOAL", why="failing checks are not containment (or support unknown)")
    res["verdict"] = "ISAAC_OK" if ms["finite"] and ms["stable"] else "ISAAC_UNSTABLE"
    (p / "requalify.json").write_text(json.dumps(res, indent=1)); print(p.name, res["verdict"], res.get("l1"), flush=True)
    return res


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(one, sys.argv[1:]))
