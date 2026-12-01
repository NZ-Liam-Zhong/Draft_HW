"""Can each converted eval scene's task be measured with what is in its scene? (2026-11-13)
For each package: every task predicate -> which objects it needs, whether those objects exist in scene.usda as
simulated prims (rigid body / deformable sim mesh / hollow container), and whether the predicate needs a mechanism
or soft-body state that the scene must actually simulate. Verdict per scene: RETROFIT (add measured checks) or REBUILD."""
import json, re, sys
from pathlib import Path

ROOT = Path("/mnt/nas/Finished_Scenes")
IDS = ["2243fac5", "535f7809", "6a56e9ab", "GX011579", "raw_343c4d385157", "raw_b8f1b53fb677", "GX011449"]

SPATIAL = {"inside": "containment", "in": "containment", "ontop": "on-top/support", "on": "on-top/support",
           "on_top_of": "on-top/support", "nextto": "distance", "next_to": "distance", "near": "distance",
           "aligned_with_guide": "pose alignment", "aligned_with": "pose alignment", "under": "relative height",
           "above": "relative height", "upright": "orientation", "stacked_on": "on-top/support"}
STATE = {"sealed": "seal mechanism", "closed": "hinge/lid joint", "open": "hinge/lid joint", "folded": "cloth fold state",
         "plugged_into": "plug/socket mechanism", "plugged": "plug/socket mechanism", "wiped_with": "contact history (wipe)",
         "screwed": "screw joint", "attached": "attach/stick", "hanging_on": "hook/hang support", "tied": "rope/knot",
         "wrapped": "wrap/encircle", "covered_by": "cover containment", "filled": "fill level", "turned_on": "switch",
         "pressed": "button", "cut": "cut state", "zipped": "zip mechanism"}


def norm(p):
    return re.sub(r"[^a-z_]", "", p.lower())


def check(pkg):
    t = json.loads((pkg / "task_definition.json").read_text())
    usda = (pkg / "scene.usda").read_text(errors="ignore")
    binds = t.get("native_object_bindings", {})
    preds = (t.get("success_conditions") or {}).get("all_scene_predicates") or []
    goals = t.get("original_goals") or []
    joints = len(re.findall(r"Physics(Revolute|Prismatic|Spherical|Fixed|D6)?Joint\b", usda))
    rev = len(re.findall(r"PhysicsRevoluteJoint|PhysicsPrismaticJoint", usda))
    objs = {}
    for name, b in binds.items():
        root = b.get("asset_root", "")
        present = bool(root) and (root.rsplit("/", 1)[-1] in usda)
        soft = b.get("deformable") or {}
        simmesh = soft.get("sim_prim_path", "")
        objs[name] = {"present": present, "rigid_bodies": len(b.get("body_paths") or []),
                      "soft": bool(soft), "soft_sim": bool(simmesh) and simmesh.rsplit("/", 1)[-1] in usda,
                      "role": b.get("manifest_role", ""), "phys": b.get("source_physics_type", "")}
    rows = []
    src = preds if preds else [{"predicate": g.get("predicate"), "args": [g.get("subject"), g.get("object")],
                                "check": "?"} for g in goals]
    for p in src:
        name = norm(p.get("predicate", ""))
        args = [a for a in (p.get("args") or []) if isinstance(a, str)]
        missing = [a for a in args if a not in objs or not objs[a]["present"]]
        softargs = [a for a in args if a in objs and objs[a]["soft"]]
        soft_not_sim = [a for a in softargs if not objs[a]["soft_sim"]]
        if name in SPATIAL:
            kind, need = "spatial", SPATIAL[name]
            ok = not missing and not soft_not_sim
            how = f"measure {need} from geometry" + (" (deformable points)" if softargs else "")
        elif name in STATE:
            kind, need = "state", STATE[name]
            mech = rev > 0 if "joint" in need or "hinge" in need else False
            ok = False if not mech else not missing
            how = f"needs {need} simulated" + (" - joint present" if mech else " - NOT in scene")
        else:
            kind, need, ok, how = "unknown", "?", False, "predicate not recognised"
        rows.append({"predicate": p.get("predicate"), "args": args, "was": p.get("check"), "kind": kind,
                     "measurable_with_scene": ok, "how": how, "missing_objects": missing,
                     "soft_without_sim": soft_not_sim})
    verdict = "RETROFIT" if rows and all(r["measurable_with_scene"] for r in rows) else "REBUILD"
    return {"id": pkg.name, "task": t.get("task"), "n_predicates": len(rows), "joints": joints,
            "objects": objs, "predicates": rows, "verdict": verdict,
            "physics_contract_certified": t.get("physics_contract_certified"),
            "status": json.loads((pkg / "BENCHMARK_STATUS.json").read_text()).get("status")}


out = []
for i in IDS:
    pkg = next(iter(sorted(ROOT.glob(f"eval_*/{i}*"))), None)
    if pkg is None:
        print(i, "NOT FOUND"); continue
    r = check(pkg); out.append(r)
    print(f"\n== {r['id']} [{pkg.parent.name}] verdict={r['verdict']} status={r['status']} joints={r['joints']}")
    print("   task:", (r["task"] or "")[:200])
    for p in r["predicates"]:
        flag = "OK " if p["measurable_with_scene"] else "NO "
        extra = (f" missing={p['missing_objects']}" if p["missing_objects"] else "") + \
                (f" soft_not_sim={p['soft_without_sim']}" if p["soft_without_sim"] else "")
        print(f"   {flag} {p['predicate']}({', '.join(p['args'])}) [{p['was']}] {p['how']}{extra}")
Path(sys.argv[1] if len(sys.argv) > 1 else "e7_check.json").write_text(json.dumps(out, indent=1))
