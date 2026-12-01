"""fixer 7e: FRICTION-STICK probe (soft_friction.plan + _FrictionStick runtime), from the settle probe for volume deformables resting on volume deformables (898c69ae packet pile).
Loads an exported scene.usda, applies a variant to the selected TetMeshes, simulates N s with no robot input and
reports per body: centroid drop, centroid speed, deepest vertex-inside-other-body penetration.

usage: isaac python soft_stack_probe.py SCENE OUT_JSON [--match packaged] [--only] [--iters N] [--rest R] [--contact C]
       [--bind] [--hz HZ] [--seconds S] [--young E] [--every 0.25] [--save-npz F]
"""
import argparse
import re
import json
import time

ap = argparse.ArgumentParser()
ap.add_argument("scene")
ap.add_argument("out")
ap.add_argument("--match", default="packaged.*", help="regex (fullmatch) of TetMesh names to keep and measure")
ap.add_argument("--only", action="store_true", help="deactivate every other deformable")
ap.add_argument("--iters", type=int, default=0)
ap.add_argument("--rest", type=float, default=-1.0)
ap.add_argument("--contact", type=float, default=-1.0)
ap.add_argument("--bind", action="store_true")
ap.add_argument("--hz", type=float, default=0.0)
ap.add_argument("--seconds", type=float, default=3.0)
ap.add_argument("--every", type=float, default=0.25)
ap.add_argument("--young", type=float, default=0.0)
ap.add_argument("--damping", type=float, default=-1.0)
ap.add_argument("--fric", type=float, default=-1.0)
ap.add_argument("--gtilt", type=float, default=0.0, help="tilt gravity by this many degrees toward +x (friction test)")
ap.add_argument("--extra", default="", help="attr=value[,attr=value] authored on each selected body (float)")
ap.add_argument("--save-npz", default="")
ap.add_argument("--stick", action="store_true", help="plan + run the friction sticks")
ap.add_argument("--stick-off-at", type=float, default=-1.0, help="drop every bond at this time (runtime-edit check)")
ap.add_argument("--k-pct", type=float, default=10.0)
ap.add_argument("--save-usd", default="")
ap.add_argument("--mech", default="", help="manifest.json: run the exporter-authored sticks through MechanismRuntime (mech_runtime.py from --mech-dir)")
ap.add_argument("--mech-dir", default="")
ap.add_argument("--gramp", default="", help="T:DEG,T:DEG,...: set the gravity tilt (deg toward +x) at these times")
args = ap.parse_args()

from isaacsim import SimulationApp  # noqa: E402

app = SimulationApp({"headless": True})

import numpy as np  # noqa: E402
from pxr import Sdf, Usd, UsdUtils, Vt  # noqa: E402
from omni.physx import get_physx_simulation_interface  # noqa: E402

stage = Usd.Stage.Open(args.scene)
sel, tets, faces = {}, {}, {}
for p in stage.Traverse():
    if p.GetTypeName() != "TetMesh" and not p.HasAttribute("omniphysics:restShapePoints"):
        continue
    if "/root/Deformables/" not in str(p.GetPath()):
        continue
    if re.fullmatch(args.match, p.GetName()) and p.GetTypeName() == "TetMesh":
        sel[p.GetName()] = p
    elif args.only:
        p.SetActive(False)
if args.only:  # surface deformables (cloth) are Mesh prims with a restShapePoints attr; any left?
    for p in list(stage.Traverse()):
        sp = str(p.GetPath())
        if sp.startswith("/root/Deformables/") and sp.count("/") == 3 and p.GetName() not in sel \
                and not p.GetName().endswith("_physics_material"):
            p.SetActive(False)

for name, p in sel.items():
    tets[name] = np.asarray(p.GetAttribute("tetVertexIndices").Get(), int)
    faces[name] = np.asarray(p.GetAttribute("surfaceFaceVertexIndices").Get(), int)
    if args.iters or args.extra:
        p.AddAppliedSchema("PhysxBaseDeformableBodyAPI")
    if args.iters:
        p.CreateAttribute("physxDeformableBody:solverPositionIterationCount", Sdf.ValueTypeNames.UInt).Set(args.iters)
    if args.rest >= 0:
        p.GetAttribute("physxCollision:restOffset").Set(args.rest)
    if args.contact >= 0:
        p.GetAttribute("physxCollision:contactOffset").Set(args.contact)
    if args.bind:
        p.AddAppliedSchema("OmniPhysicsDeformablePoseAPI:default")
        p.CreateAttribute("deformablePose:default:omniphysics:points", Sdf.ValueTypeNames.Point3fArray).Set(
            p.GetAttribute("omniphysics:restShapePoints").Get())
        p.CreateAttribute("deformablePose:default:omniphysics:purposes", Sdf.ValueTypeNames.TokenArray).Set(["bindPose"])
    if args.fric >= 0:
        mp = p.GetRelationship("material:binding:physics").GetTargets()[0]
        m = stage.GetPrimAtPath(mp)
        m.GetAttribute("omniphysics:staticFriction").Set(args.fric)
        m.GetAttribute("omniphysics:dynamicFriction").Set(args.fric)
    if args.young or args.damping >= 0:
        mp = p.GetRelationship("material:binding:physics").GetTargets()[0]
        m = stage.GetPrimAtPath(mp)
        if args.young:
            m.GetAttribute("omniphysics:youngsModulus").Set(args.young)
        if args.damping >= 0:
            m.AddAppliedSchema("PhysxDeformableMaterialAPI")
            m.CreateAttribute("physxDeformableMaterial:elasticityDamping", Sdf.ValueTypeNames.Float).Set(args.damping)
    for kv in filter(None, args.extra.split(",")):
        k, v = kv.split("=")
        a = p.GetAttribute(k)
        if a and a.IsValid():
            a.Set(type(a.Get())(float(v)) if a.Get() is not None else float(v))
        else:
            p.CreateAttribute(k, Sdf.ValueTypeNames.Float).Set(float(v))

ps = stage.GetPrimAtPath("/root/PhysicsScene")
if args.gtilt:
    from pxr import Gf
    a = np.radians(args.gtilt)
    ps0 = stage.GetPrimAtPath("/root/PhysicsScene")
    ps0.GetAttribute("physics:gravityDirection").Set(Gf.Vec3f(float(np.sin(a)), 0.0, float(-np.cos(a))))
hz = args.hz or float(ps.GetAttribute("physxScene:timeStepsPerSecond").Get() or 60.0)
if args.hz:
    ps.GetAttribute("physxScene:timeStepsPerSecond").Set(int(args.hz))


def pts(p):
    return np.asarray(p.GetAttribute("points").Get(), float)


def _pt_tri(X, A, B, C):
    """distance of points X (n,3) to triangles (m,3 each): (n,m) -- Ericson's closest point, vectorised."""
    X = X[:, None]; A = A[None]; B = B[None]; C = C[None]
    ab, ac, ap_ = B - A, C - A, X - A
    d1 = (ab * ap_).sum(-1); d2 = (ac * ap_).sum(-1)
    bp = X - B; d3 = (ab * bp).sum(-1); d4 = (ac * bp).sum(-1)
    cp = X - C; d5 = (ab * cp).sum(-1); d6 = (ac * cp).sum(-1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = va + vb + vc; den = np.where(np.abs(den) < 1e-30, 1e-30, den)
    v = vb / den; w = vc / den
    P = A + ab * v[..., None] + ac * w[..., None]
    # edge / vertex regions
    def seg(P0, P1):
        d = P1 - P0; t = np.clip(((X - P0) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-30), 0, 1)
        return P0 + d * t[..., None]
    out = (va < 0) | (vb < 0) | (vc < 0)
    if out.any():
        cands = [seg(A, B), seg(B, C), seg(A, C)]
        dd = np.stack([np.linalg.norm(X - q, axis=-1) for q in cands], 0).min(0)
        return np.where(out, dd, np.linalg.norm(X - P, axis=-1))
    return np.linalg.norm(X - P, axis=-1)


def inside_depth(P, Q, T, F):
    """deepest vertex of P inside the tets T of body Q, depth = distance to Q's surface triangles F."""
    lo, hi = Q.min(0) - 1e-4, Q.max(0) + 1e-4
    m = np.all((P > lo) & (P < hi), 1)
    if not m.any():
        return 0.0, 0
    X = P[m]
    A = Q[T[:, 0]]
    M = np.stack([Q[T[:, 1]] - A, Q[T[:, 2]] - A, Q[T[:, 3]] - A], -1)  # (t,3,3)
    try:
        Minv = np.linalg.inv(M)
    except np.linalg.LinAlgError:
        return 0.0, 0
    b = np.einsum("tij,ntj->nti", Minv, X[:, None, :] - A[None])  # (n,t,3)
    lam = np.concatenate([b, 1 - b.sum(-1, keepdims=True)], -1)
    ins = (lam > 1e-6).all(-1).any(1)
    if not ins.any():
        return 0.0, 0
    d = _pt_tri(X[ins], Q[F[:, 0]], Q[F[:, 1]], Q[F[:, 2]]).min(1)
    return float(d.max()), int(ins.sum())


def _tilt(P, P0):
    """rotation angle of the best-fit rigid motion P0 -> P (Kabsch)."""
    a, b = P0 - P0.mean(0), P - P.mean(0)
    U, _, Vt = np.linalg.svd(b.T @ a)
    R = U @ np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]) @ Vt
    return np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))


p0 = {n: pts(p) for n, p in sel.items()}
sticks, plan_rep = [], None
if args.stick:
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import soft_friction
    from pxr import UsdGeom as _UG
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fric_runtime.py")).read())
    def _rot_mat(q):
        x, y, z, w = q
        return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    descs, plan_rep = soft_friction.plan(stage)
    print("PLAN", json.dumps({k: v for k, v in plan_rep.items() if k != "pairs"}), flush=True)
    for pr in plan_rep["pairs"]:
        print("  PAIR", pr, flush=True)
    sticks = [_FrictionStick(stage, d) for d in descs]
    def _pose(path):
        m = _UG.Xformable(stage.GetPrimAtPath(path)).ComputeLocalToWorldTransform(0)
        tr = m.ExtractTranslation(); q = m.RemoveScaleShear().ExtractRotationQuat()
        return (tr[0], tr[1], tr[2]), (*q.GetImaginary(), q.GetReal())
    if args.save_usd:
        stage.Export(args.save_usd)
if args.mech:
    import sys, os
    sys.path.insert(0, args.mech_dir)
    import mech_runtime as _MR
    from omni.physx import get_physx_interface
    _man = json.load(open(args.mech))
    _rt = _MR.MechanismRuntime(stage, _man, get_physx_interface())
    print("MECH sticks", {k: (type(v).__name__, getattr(v, "rows", None)) for k, v in _rt.sticks.items()}, "unsupported", _rt.unsupported, flush=True)
    sticks = list(_rt.sticks.values())
    _pose = _rt._pose
cache = UsdUtils.StageCache.Get()
sid = cache.Insert(stage).ToLongInt()
sim = get_physx_simulation_interface()
t_wall = time.time()
sim.attach_stage(sid)
dt, t = 1.0 / hz, 0.0
n_steps = int(round(args.seconds * hz))
every = max(1, int(round(args.every * hz)))
rows, prev, prev_t, saved = [], {n: p0[n].mean(0) for n in sel}, 0.0, {}
_gramp = [tuple(map(float, x.split(":"))) for x in args.gramp.split(",")] if args.gramp else []
for i in range(n_steps + 1):
    if i:
        if args.gramp:
            for _tt, _dg in _gramp:
                if abs(t - _tt) < dt / 2:
                    from pxr import Gf
                    _a = np.radians(_dg)
                    stage.GetPrimAtPath("/root/PhysicsScene").GetAttribute("physics:gravityDirection").Set(Gf.Vec3f(float(np.sin(_a)), 0.0, float(-np.cos(_a))))
                    print("GRAMP", t, _dg, flush=True)
        sim.simulate(dt, t)
        sim.fetch_results()
        t += dt
        for sk in sticks:
            if args.stick_off_at >= 0 and t >= args.stick_off_at and sk.alive.any():
                sk.alive[:] = False; sk.restick = False; sk._write(); sk.events.append({"t": t, "event": "forced_off"})
            sk.step(_pose, t)
    if i % every == 0 or i == n_steps:
        cur = {n: pts(p) for n, p in sel.items()}
        row = {"t": round(t, 3), "bodies": {}}
        for n, P in cur.items():
            c = P.mean(0)
            v = np.linalg.norm(c - prev[n]) / max(t - prev_t, 1e-9) if i else 0.0
            row["bodies"][n] = {"dz_mm": round((c[2] - p0[n].mean(0)[2]) * 1e3, 2),
                                "dxy_mm": round(float(np.linalg.norm(c[:2] - p0[n].mean(0)[:2])) * 1e3, 2),
                                "dx_mm": round(float(c[0] - p0[n].mean(0)[0]) * 1e3, 2), "dy_mm": round(float(c[1] - p0[n].mean(0)[1]) * 1e3, 2),
                                "tilt_deg": round(float(np.degrees(_tilt(P, p0[n]))), 2),
                                "v_mps": round(float(v), 4), "finite": bool(np.isfinite(P).all()),
                                "h_mm": round(float(np.ptp(P[:, 2])) * 1e3, 1)}
            prev[n] = c
        if i % (every * 4) == 0 or i == n_steps:  # penetration is costly
            pen = {}
            for a, P in cur.items():
                for b, Q in cur.items():
                    if a != b:
                        d, k = inside_depth(P, Q, tets[b], faces[b])
                        if k:
                            pen[f"{a}>{b}"] = [round(d * 1e3, 2), k]
            row["pen"] = pen
        prev_t = t
        if sticks:
            row["sticks"] = {sk.name: {"bonds": int(sk.alive.sum()), "lr": sk.last.get("max_load_ratio"), "dn": sk.last.get("max_dn_m"), "sum_t": sk.report().get("sum_load_t_n"), "cap": sk.report().get("capacity_n"), "N": sk.last.get("load_n_now"), "off": sk.last.get("column_off")} for sk in sticks}
            print("   sticks bonds", sum(int(sk.alive.sum()) for sk in sticks), "of", sum(sk.rows for sk in sticks),
                  "max load ratio", max([sk.last.get("max_load_ratio") or 0 for sk in sticks] or [0]), flush=True)
        rows.append(row)
        B = row["bodies"]
        print(f"t={t:.2f} max_drop_mm={min(x['dz_mm'] for x in B.values()):.2f} max_v={max(x['v_mps'] for x in B.values()):.4f} "
              f"pen_pairs={len(row.get('pen', {}))} worst_pen_mm={max([v[0] for v in row.get('pen', {}).values()] or [0])}",
              flush=True)
        if args.save_npz:
            for n, P in cur.items():
                saved[f"{n}@{t:.2f}"] = P
res = {"plan": plan_rep, "stick_reports": [sk.report() for sk in sticks], "scene": args.scene, "args": vars(args), "hz": hz, "wall_s": round(time.time() - t_wall, 1), "rows": rows}
json.dump(res, open(args.out, "w"), indent=1)
if args.save_npz:
    np.savez_compressed(args.save_npz, **saved)
sim.detach_stage()
app.close()
