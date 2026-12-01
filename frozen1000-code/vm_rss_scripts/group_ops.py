"""Verify an agent's grouping of task checks into distinct operations, and score Level 2a (GCP, 2026-11-12).

    group_ops.py verify  <twin_dir> <bundle_dir> <operations.json>          -> prints JSON {ok, groups, problems}
    group_ops.py score   <twin_dir> <bundle_dir> <operations.json> <level2_result.json ...>   -> JSON L2a verdict

operations.json (written by the agent): {"operations": [{"name": "drive one engine bolt",
    "checks": [i, j, ...],            # indices into task.json success.checks, all instances of this operation
    "demonstrate": [i]}]}              # the check index(es) the routine completes (>= 1)
A group is accepted only if its checks are the SAME measure, op, value and `b` (target), and their `a` objects are
geometrically identical in the exported stage: same number of mesh points and the same local bounding-box extents
within 1 mm (mechanisms: same type and the same params except names). Every check must belong to exactly one group.
L2a passes when, in at least one VALID Level 2 run (valid true, finite), every group's demonstrated checks pass."""
import json, re, sys
from pathlib import Path

import numpy as np
from pxr import Usd, UsdGeom


def load(twin, bundle):
    task = json.loads((Path(twin) / "task.json").read_text())["success"]["checks"]
    stage = Usd.Stage.Open(str(Path(bundle) / "scene.usda"))
    man = json.loads((Path(bundle) / "manifest.json").read_text())
    ti = {}
    for p in (Path(twin) / "twin_info.json", Path(twin) / "doability" / "twin_info.json"):
        if p.exists():
            ti = json.loads(p.read_text()); break
    return task, stage, man, ti


def prims_for(name, stage, ti):
    paths = []
    for key in ("names", "aliases", "name_to_prims", "objects"):
        m = ti.get(key)
        if isinstance(m, dict) and name in m:
            v = m[name]; paths = v if isinstance(v, list) else [v.get("prims") or v.get("path")] if isinstance(v, dict) else [v]
            break
    if not paths:
        pat = re.compile(rf"^{re.escape(name)}(_\d+)?$")
        paths = [str(p.GetPath()) for p in stage.Traverse() if pat.match(p.GetName())]
    return [p for p in paths if p and stage.GetPrimAtPath(p)]


def signature(name, stage, ti):
    """(mesh point count, local extents rounded to 1 mm) over all prims of the object."""
    prims = prims_for(name, stage, ti)
    if not prims:
        return None
    npts, ext = 0, []
    for path in prims:
        for q in Usd.PrimRange(stage.GetPrimAtPath(path)):
            if q.IsA(UsdGeom.Mesh):
                pts = q.GetAttribute("points").Get()
                if pts is not None and len(pts):
                    a = np.asarray(pts, float); npts += len(a); ext.append(a.max(0) - a.min(0))
            elif q.IsA(UsdGeom.Cube) or q.IsA(UsdGeom.Cylinder) or q.IsA(UsdGeom.Sphere) or q.IsA(UsdGeom.Capsule):
                b = UsdGeom.Boundable(q).ComputeLocalBound(0, "default").ComputeAlignedRange()
                ext.append(np.asarray(b.GetSize(), float)); npts += 1
    if not ext:
        return None
    e = np.sort(np.round(np.max(ext, axis=0) * 1000)).tolist()  # mm, order-free
    return (npts, tuple(e))


def mech_sig(name, man, stage=None, ti=None):
    """What a mechanism IS, not where it is: type, scalar params, trigger/break numbers, and the moving body's shape."""
    def scalars(x):
        if isinstance(x, dict):
            return {k: scalars(v) for k, v in sorted(x.items()) if not isinstance(v, str) or k in ("from_state", "to_state")}
        if isinstance(x, (int, float)) and not isinstance(x, bool):
            return round(float(x), 6)
        if isinstance(x, list):
            return None  # vectors are positions, axes or paths: placement, not identity
        return x
    for d in man.get("mechanisms", []) or []:
        if d.get("name") == name:
            body = None
            b = d.get("bodies") or []
            if stage is not None and len(b) > 1 and stage.GetPrimAtPath(b[1]):
                body = signature(b[1].rsplit("/", 1)[-1], stage, ti or {})
            return (d.get("type"), json.dumps(scalars(d.get("params") or {}), sort_keys=True),
                    json.dumps(scalars(d.get("triggers") or {}), sort_keys=True), json.dumps(scalars(d.get("break") or {}), sort_keys=True),
                    json.dumps(body, default=str))
    return None


def verify(twin, bundle, ops_path):
    task, stage, man, ti = load(twin, bundle)
    ops = json.loads(Path(ops_path).read_text())["operations"]
    problems, seen = [], {}
    for g in ops:
        idx = g.get("checks", [])
        if not idx or not g.get("demonstrate"):
            problems.append(f"{g.get('name')}: empty checks or demonstrate"); continue
        if not set(g["demonstrate"]) <= set(idx):
            problems.append(f"{g.get('name')}: demonstrate not within its checks")
        for i in idx:
            if i in seen:
                problems.append(f"check {i} in two groups ({seen[i]}, {g.get('name')})")
            seen[i] = g.get("name")
        cs = [task[i] for i in idx if 0 <= i < len(task)]
        keys = {(c["measure"], c.get("op"), json.dumps(c.get("value")), json.dumps((c.get("args") or {}).get("b"))) for c in cs}
        if len(keys) > 1:
            problems.append(f"{g.get('name')}: checks differ in measure/op/value/target: {sorted(keys)[:3]}")
        sigs = set()
        for c in cs:
            a = (c.get("args") or {}).get("a")
            s = mech_sig(a, man, stage, ti) if c["measure"] == "mechanism_state" else signature(a, stage, ti)
            if s is None:
                problems.append(f"{g.get('name')}: cannot read geometry of {a!r}")
            sigs.add(json.dumps(s, default=str))
        if len(sigs) > 1:
            problems.append(f"{g.get('name')}: objects are not identical ({len(sigs)} distinct shapes)")
    missing = [i for i in range(len(task)) if i not in seen]
    if missing:
        problems.append(f"checks not in any group: {missing}")
    return {"ok": not problems, "groups": len(ops), "checks": len(task), "problems": problems}


def score(twin, bundle, ops_path, results):
    v = verify(twin, bundle, ops_path)
    ops = json.loads(Path(ops_path).read_text())["operations"]
    best = None
    for rp in results:
        r = json.loads(Path(rp).read_text())
        if r.get("valid") is not True or r.get("finite") is False:
            continue
        ok = {i: bool(c.get("pass")) for i, c in enumerate(r.get("checks", []))}
        shown = [g["name"] for g in ops if all(ok.get(i) for i in g["demonstrate"])]
        full = sum(ok.values())
        cand = {"run": str(rp), "operations_shown": len(shown), "of": len(ops), "shown": shown,
                "checks_passed": full, "checks_total": len(ok)}
        if best is None or (cand["operations_shown"], full) > (best["operations_shown"], best["checks_passed"]):
            best = cand
    l2a = bool(v["ok"] and best and best["operations_shown"] == best["of"])
    return {"grouping": v, "best_valid_run": best, "L2a_all_operations_demonstrated": l2a,
            "L2b_full_task": bool(best and best["checks_passed"] == best["checks_total"] and best["checks_total"] > 0)}





def autoscore(twin, bundle, results):
    """Group every check automatically (same measure/op/value/target on identical objects), then L2a = every group
    has at least one passing check in ONE valid run. Returns the same shape as score()."""
    task, stage, man, ti = load(twin, bundle)
    groups = {}
    for i, c in enumerate(task):
        a = (c.get("args") or {}).get("a")
        sig = mech_sig(a, man, stage, ti) if c["measure"] == "mechanism_state" else signature(a, stage, ti)
        key = (c["measure"], c.get("op"), json.dumps(c.get("value")), json.dumps((c.get("args") or {}).get("b")),
               json.dumps(sig, default=str) if sig is not None else f"unique:{a}")
        groups.setdefault(key, []).append(i)
    ops = list(groups.values())
    best = None
    for rp in results:
        r = json.loads(Path(rp).read_text())
        if r.get("valid") is not True or r.get("finite") is False:
            continue
        ok = {i: bool(c.get("pass")) for i, c in enumerate(r.get("checks", []))}
        shown = sum(1 for g in ops if any(ok.get(i) for i in g))
        full = sum(ok.values())
        cand = {"run": str(rp), "operations_shown": shown, "of": len(ops), "checks_passed": full, "checks_total": len(ok)}
        if best is None or (shown, full) > (best["operations_shown"], best["checks_passed"]):
            best = cand
    return {"groups": [[task[g[0]]["measure"], len(g)] for g in ops], "best_valid_run": best,
            "L2a_all_operations_demonstrated": bool(best and best["operations_shown"] == best["of"]),
            "L2b_full_task": bool(best and best["checks_passed"] == best["checks_total"] and best["checks_total"] > 0)}


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "verify":
        print(json.dumps(verify(*sys.argv[2:5]), indent=1))
    elif cmd == "autoscore":
        print(json.dumps(autoscore(sys.argv[2], sys.argv[3], sys.argv[4:]), indent=1))
    else:
        print(json.dumps(score(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:]), indent=1))
