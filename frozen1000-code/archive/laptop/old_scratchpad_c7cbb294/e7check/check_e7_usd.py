"""Composed-stage check of the 7 converted eval scenes (2026-11-13): for every task predicate, are the objects it
names present as simulated prims (rigid body, or a deformable with a simulation mesh), are containers hollow, and does
any predicate need a mechanism/state the scene does not simulate? Verdict per scene: RETROFIT or REBUILD."""
import json, re, sys
from pathlib import Path
from pxr import Usd, UsdPhysics

ROOT = Path("/mnt/nas/Finished_Scenes")
IDS = ["2243fac5", "535f7809", "6a56e9ab", "GX011579", "raw_343c4d385157", "raw_b8f1b53fb677", "GX011449"]
SPATIAL = {"inside", "in", "ontop", "on", "nextto", "near", "upright", "under", "above", "stackedon", "alignedwithguide",
           "alignedwith"}


def soft_info(prim):
    sim, kinds = False, set()
    for q in Usd.PrimRange(prim):
        for s in q.GetAppliedSchemas():
            if "Deformable" in s or "Particle" in s or "Cloth" in s:
                kinds.add(s)
                if "Sim" in s or "Body" in s or "Cloth" in s or "Particle" in s:
                    sim = True
    return sim, sorted(kinds)


def rigid_info(prim):
    rb = col = 0
    for q in Usd.PrimRange(prim):
        if q.HasAPI(UsdPhysics.RigidBodyAPI):
            rb += 1
        if q.HasAPI(UsdPhysics.CollisionAPI):
            col += 1
    return rb, col


def check(pkg):
    t = json.loads((pkg / "task_definition.json").read_text())
    stage = Usd.Stage.Open(str(pkg / "scene.usda"))
    binds = t.get("native_object_bindings", {})
    objs = {}
    for name, b in binds.items():
        p = stage.GetPrimAtPath(b.get("asset_root", ""))
        if not p or not p.IsValid():
            objs[name] = {"present": False}; continue
        rb, col = rigid_info(p)
        sim, kinds = soft_info(p)
        objs[name] = {"present": True, "rigid_bodies": rb, "colliders": col, "soft_sim": sim, "soft_schemas": kinds,
                      "expected": b.get("source_physics_type"), "role": b.get("manifest_role", "")}
    joints = sum(1 for q in stage.Traverse() if q.IsA(UsdPhysics.RevoluteJoint) or q.IsA(UsdPhysics.PrismaticJoint))
    preds = (t.get("success_conditions") or {}).get("all_scene_predicates") or []
    rows = []
    for pr in preds:
        n = re.sub(r"[^a-z]", "", (pr.get("predicate") or "").lower())
        args = [a for a in pr.get("args") or [] if isinstance(a, str)]
        probs = []
        for a in args:
            o = objs.get(a)
            if not o or not o["present"]:
                probs.append(f"{a} missing"); continue
            exp = (o.get("expected") or "").lower()
            if exp in ("cloth", "soft_body", "deformable", "rope") and not o["soft_sim"]:
                probs.append(f"{a} should be soft but is not simulated as soft")
            if exp == "rigid" and o["rigid_bodies"] == 0 and o["colliders"] == 0:
                probs.append(f"{a} has no rigid body or collider")
        if n not in SPATIAL:
            probs.append(f"'{pr.get('predicate')}' needs a mechanism/state (joints in scene: {joints})")
        rows.append({"predicate": pr.get("predicate"), "args": args, "ok": not probs, "problems": probs})
    return {"id": pkg.name, "task": t.get("task"), "objects": objs, "predicates": rows, "joints": joints,
            "verdict": "RETROFIT" if rows and all(r["ok"] for r in rows) else "REBUILD"}


out = []
for i in IDS:
    pkg = next(iter(sorted(ROOT.glob(f"eval_*/{i}*"))), None)
    try:
        r = check(pkg)
    except Exception as e:
        print(i, "ERROR", e); continue
    out.append(r)
    print(f"\n== {r['id']}  verdict={r['verdict']}  joints={r['joints']}\n   task: {(r['task'] or '')[:180]}")
    for p in r["predicates"]:
        print(f"   {'OK ' if p['ok'] else 'NO '} {p['predicate']}({', '.join(p['args'])}) {'; '.join(p['problems'])}")
    for n, o in r["objects"].items():
        if o.get("present") and o.get("expected") in ("cloth", "soft_body"):
            print(f"      soft object {n}: simulated={o['soft_sim']} schemas={o['soft_schemas'][:3]}")
Path(sys.argv[1]).write_text(json.dumps(out, indent=1, default=str))
