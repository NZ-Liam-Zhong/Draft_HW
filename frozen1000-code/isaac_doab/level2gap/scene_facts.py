"""Scene facts for the Level 2 graph author (no Isaac; RoboSimStudio venv python for pxr).

    <rss venv python> scene_facts.py TWIN BUNDLE OUT.json [--goal level1_goal.json] [--targets K,K,...]

Writes: checks (index, measure, args, op, value, hold_s), strict groups (group_ops autoscore order, the K of
<sid>__level2gap_g<K>), by-action groups (rescore_loose), the target groups and their operation text, objects
(dynamic, start origin, AABB extent, mass, Level 1 goal pose if any), mechanisms (type, bodies, initial state,
states), regions.
Moved Level 2 checks (task "level2_checks_*"): one group per predicate, K = len(strict_groups) + j (moved_groups.py),
listed in facts["moved_groups"]; a moved target carries kind "moved", key, predicate, clause and the moved checks."""
import argparse
import json
import re
import sys
from pathlib import Path

RSS = Path.home() / "rss"
sys.path.insert(0, str(RSS))
import group_ops  # noqa: E402
import hashlib  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import moved_groups as MG  # noqa: E402
import l2op_common as C  # noqa: E402
import rescore_loose as RL  # noqa: E402
from pxr import Usd, UsdGeom, UsdPhysics  # noqa: E402


def soft_kind(name, man, prims):
    """Deformable kind: rescore_loose's table (deformables / soft_bodies), else the manifest's cloth table (film bags
    and sheets are exported there, keyed by prim path), else a prim under /root/Deformables; rigid otherwise."""
    k = RL.soft_kind(name, man)
    if k:
        return k
    cloth = man.get("cloth") or {}
    keys = set(cloth) if isinstance(cloth, dict) else set()
    for p in prims or []:
        if p in keys or any(p.startswith(k_ + "/") for k_ in keys):
            return "film"
        if p.startswith("/root/Deformables/"):
            return "film"
    if keys and any(k_.rsplit("/", 1)[-1] == name for k_ in keys):
        return "film"
    return "rigid"


def r4(v):
    return [round(float(x), 4) for x in v]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("twin"); ap.add_argument("bundle"); ap.add_argument("out")
    ap.add_argument("--goal", default=None); ap.add_argument("--targets", default="")
    ap.add_argument("--sid", default="")
    a = ap.parse_args()
    task, stage, man, ti = group_ops.load(a.twin, a.bundle)
    strict, _ = C.groups(a.twin, a.bundle)
    _, _, loose = RL.groupings(a.twin, a.bundle)
    goal = json.loads(Path(a.goal).read_text()) if a.goal and Path(a.goal).exists() else {}
    gposes = goal.get("poses") or {}
    names = set(man.get("objects") or [])
    for c in task:
        for k in ("a", "b"):
            v = (c.get("args") or {}).get(k)
            if isinstance(v, str):
                names.add(v)
    mechs = {m.get("name"): m for m in man.get("mechanisms") or [] if m.get("name")}
    regions = {}
    sp = Path(a.twin) / "scene.py"
    if sp.exists():
        for m in re.finditer(r"RegionSpec\(name='([^']+)',frame='([^']+)',xy_ranges=\(([^)]*)\),z_range=\(([^)]*)\)",
                             sp.read_text()):
            xy = [float(v) for v in m.group(3).split(",")]
            z = [float(v) for v in m.group(4).split(",")]
            regions[m.group(1)] = {"frame": m.group(2), "lo": [xy[0], xy[1], z[0]], "hi": [xy[2], xy[3], z[1]]}
    cache = UsdGeom.BBoxCache(0, ["default", "render", "proxy", "guide"])
    xc = UsdGeom.XformCache(0)
    objs = {}
    for n in sorted(names - set(mechs) - set(regions)):
        prims = group_ops.prims_for(n, stage, ti)
        if not prims:
            continue
        p0 = stage.GetPrimAtPath(prims[0])
        dyn = any(q.HasAPI(UsdPhysics.RigidBodyAPI) for q in Usd.PrimRange(p0))
        rng = cache.ComputeWorldBound(p0).ComputeAlignedRange()
        if rng.IsEmpty():
            continue
        lo, hi = list(rng.GetMin()), list(rng.GetMax())
        org = list(xc.GetLocalToWorldTransform(p0).ExtractTranslation())
        me = RL.obj_mass_extent(n, stage, ti)
        o = {"dynamic": bool(dyn), "origin": r4(org), "aabb_lo": r4(lo), "aabb_hi": r4(hi),
             "extent": r4([h - l for l, h in zip(lo, hi)]), "mass_kg": round(me[1], 4) if me else None,
             "kind": soft_kind(n, man, prims)}
        if n in gposes:
            o["level1_goal_pose"] = r4(gposes[n])
        objs[n] = o
    mout = {}
    for n, m in mechs.items():
        mout[n] = {"type": m.get("type"), "bodies": [str(b).split("/")[-2] + "/" + str(b).split("/")[-1]
                                                     if str(b).count("/") > 1 else b for b in m.get("bodies") or []],
                   "initial_state": m.get("initial_state"), "states": sorted((m.get("states") or {}).keys()),
                   "level1_goal_state": (goal.get("mechanisms") or {}).get(n)}
        par = m.get("params") or {}
        for k in ("pitch", "thread_length", "axis", "seat_depth", "travel_m", "rel_pose"):
            if k in par:
                mout[n][k] = par[k]
    targets = [int(x) for x in a.targets.split(",") if x.strip()]
    tbytes = (Path(a.twin) / "task.json").read_bytes()
    moved = MG.moved_groups(json.loads(tbytes), len(strict))
    tg = []
    for k in targets:
        if k >= len(strict):
            m = next((x for x in moved if x["group"] == k), None)
            if m is None:
                sys.exit(f"target group {k}: no such group ({len(strict)} Level 1 + {len(moved)} moved)")
            tg.append({"group": k, "kind": "moved", "key": m["key"], "predicate": m["predicate"],
                       "clause": m["clause"], "moved_checks": m["checks"], "checks": [],
                       "operation": MG.describe(m), "by_action_group": []})
            continue
        g = strict[k]
        ba = next((i for i, lg in enumerate(loose) if set(g) & set(lg)), None)
        tg.append({"group": k, "checks": g, "operation": C.describe(g, task),
                   "by_action_group": loose[ba] if ba is not None else g})
    facts = {"sid": a.sid, "checks": [dict(index=i, **{k: c.get(k) for k in ("measure", "args", "op", "value", "hold_s")})
                                      for i, c in enumerate(task)],
             "strict_groups": strict, "by_action_groups": loose, "moved_groups": moved,
             "task_sha256": hashlib.sha256(tbytes).hexdigest(), "targets": tg, "target_groups": targets,
             "objects": objs, "mechanisms": mout, "regions": regions,
             "object_names": sorted(set(objs) | set(names)), "mechanism_names": sorted(mechs),
             "region_names": sorted(regions), "deformables": [n for n, o in objs.items() if o["kind"] != "rigid"]}
    Path(a.out).write_text(json.dumps(facts, indent=1, default=str))
    print(json.dumps({"facts": a.out, "objects": len(objs), "mechanisms": len(mout), "targets": targets}))


if __name__ == "__main__":
    main()
