"""fixer 7d minimal repro: a volume deformable (TetMesh, OmniPhysicsVolumeDeformableSimAPI) whose START points differ
from its rest shape. One stage, several copies of GX011128's wrist_weight_1 (exact export attributes, copied with
Sdf.CopySpec), each a variant, far apart, gravity off. Reads USD points after attach and after N steps.

usage: python repro_vol.py SCENE_USDA FOLD_NPY OUT_JSON [--gravity] [--steps 0,1,2,5,20,100,500] [--variants a,b,..]
"""
import json
import sys
import argparse

ap = argparse.ArgumentParser()
ap.add_argument("scene")
ap.add_argument("fold")
ap.add_argument("out")
ap.add_argument("--body", default="/root/Deformables/wrist_weight_1")
ap.add_argument("--steps", default="0,1,2,5,20,100,500")
ap.add_argument("--variants", default="")
ap.add_argument("--hz", type=float, default=500.0)
ap.add_argument("--save-points", default="")
ap.add_argument("--runtime", default="", help="variants whose points are written AFTER attach via the tensor view (USD points = rest)")
ap.add_argument("--live-usd", default="", help="variants whose USD points are set AFTER attach (USD edit, no tensor)")
ap.add_argument("--backend", default="numpy")
ap.add_argument("--view-after-step", action="store_true")
args = ap.parse_args()

from isaacsim import SimulationApp  # noqa: E402

app = SimulationApp({"headless": True})

import numpy as np  # noqa: E402
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdUtils, Vt  # noqa: E402
from omni.physx import get_physx_interface, get_physx_simulation_interface  # noqa: E402

src = Usd.Stage.Open(args.scene)
sprim = src.GetPrimAtPath(args.body)
rest0 = np.asarray(sprim.GetAttribute("omniphysics:restShapePoints").Get(), float)
start0 = np.asarray(sprim.GetAttribute("points").Get(), float)
tets = np.asarray(sprim.GetAttribute("tetVertexIndices").Get(), int)
fold = np.load(args.fold).astype(float).reshape(-1, 3)
assert fold.shape == rest0.shape, (fold.shape, rest0.shape)
mat_path = sprim.GetRelationship("material:binding:physics").GetTargets()[0]

c = rest0.mean(0)


def rotz(P, deg):
    a = np.radians(deg)
    R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    return (P - c) @ R.T + c


def bend(P, deg):
    """bend about the y axis through the middle: x>cx part rotated by deg about the line x=cx, z=zmin (a kink)."""
    a = np.radians(deg)
    out = P.copy()
    cx, z0 = c[0], P[:, 2].min()
    m = P[:, 0] > cx
    d = P[m] - [cx, 0, z0]
    R = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])
    out[m] = d @ R.T + [cx, 0, z0]
    return out


def scaled(P, s):
    return (P - c) * s + c


VARIANTS = {
    # name: (points, rest, extras)
    "ctrl": (rest0, rest0, {}),
    "export_start": (start0, rest0, {}),
    "translate": (rest0 + [0, 0, 0.05], rest0, {}),
    "rot90": (rotz(rest0, 90), rest0, {}),
    "bend20": (bend(rest0, 20), rest0, {}),
    "bend90": (bend(rest0, 90), rest0, {}),
    "fold": (fold, rest0, {}),
    "fold_extent": (fold, rest0, {"extent": True}),
    "fold_vel0": (fold, rest0, {"vel0": True}),
    "fold_rest": (fold, fold, {}),
    "scale0.8": (scaled(rest0, 0.8), rest0, {}),
}
VARIANTS["fold_bind"] = (fold, rest0, {"pose": ["bindPose"]})
VARIANTS["fold_scfp"] = (fold, rest0, {"pose": ["selfCollisionFilterPose"]})
VARIANTS["fold_both"] = (fold, rest0, {"pose": ["bindPose", "selfCollisionFilterPose"]})
VARIANTS["bend90_both"] = (bend(rest0, 90), rest0, {"pose": ["bindPose", "selfCollisionFilterPose"]})
for _nm in list(VARIANTS):
    VARIANTS["rt_" + _nm] = VARIANTS[_nm]
    VARIANTS["live_" + _nm] = VARIANTS[_nm]
names = [v for v in (args.variants.split(",") if args.variants else VARIANTS)]

stage = Usd.Stage.CreateInMemory()
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
UsdGeom.SetStageMetersPerUnit(stage, 1.0)
UsdGeom.Xform.Define(stage, "/root")
UsdGeom.Scope.Define(stage, "/root/Deformables")
Sdf.CopySpec(src.GetRootLayer(), Sdf.Path("/root/PhysicsScene"), stage.GetRootLayer(), Sdf.Path("/root/PhysicsScene"))
ps = stage.GetPrimAtPath("/root/PhysicsScene")
ps.GetAttribute("physics:gravityMagnitude").Set(0.0)
Sdf.CopySpec(src.GetRootLayer(), mat_path, stage.GetRootLayer(), mat_path)

bodies = {}
for k, nm in enumerate(names):
    pts, rest, ex = VARIANTS[nm]
    off = np.array([0.0, 0.5 * (k + 1), 0.0])  # 0.5 m apart in y
    path = f"/root/Deformables/v{k}_{nm.replace('.', '_')}"
    Sdf.CopySpec(src.GetRootLayer(), Sdf.Path(args.body), stage.GetRootLayer(), Sdf.Path(path))
    prim = stage.GetPrimAtPath(path)
    prim.GetRelationship("material:binding:physics").SetTargets([mat_path])
    P, Rr = pts + off, rest + off
    deferred = nm.startswith("rt_") or nm.startswith("live_")
    prim.GetAttribute("points").Set(Vt.Vec3fArray.FromNumpy((Rr if deferred else P).astype(np.float32)))
    if False: prim.GetAttribute("points").Set(Vt.Vec3fArray.FromNumpy(P.astype(np.float32)))
    prim.GetAttribute("omniphysics:restShapePoints").Set(Vt.Vec3fArray.FromNumpy(Rr.astype(np.float32)))
    if ex.get("extent"):
        prim.GetAttribute("extent").Set(Vt.Vec3fArray([Gf.Vec3f(*map(float, P.min(0))), Gf.Vec3f(*map(float, P.max(0)))]))
    else:  # the export's extent, moved with the offset only (what level1 leaves: stale extent)
        e = np.asarray(prim.GetAttribute("extent").Get(), float) + off
        prim.GetAttribute("extent").Set(Vt.Vec3fArray.FromNumpy(e.astype(np.float32)))
    if ex.get("pose"):
        prim.AddAppliedSchema("OmniPhysicsDeformablePoseAPI:default")
        prim.CreateAttribute("deformablePose:default:omniphysics:points", Sdf.ValueTypeNames.Point3fArray).Set(
            Vt.Vec3fArray.FromNumpy(Rr.astype(np.float32)))
        prim.CreateAttribute("deformablePose:default:omniphysics:purposes", Sdf.ValueTypeNames.TokenArray).Set(ex["pose"])
    if ex.get("vel0"):
        prim.CreateAttribute("velocities", Sdf.ValueTypeNames.Vector3fArray).Set(
            Vt.Vec3fArray([Gf.Vec3f(0, 0, 0)] * len(P)))
    bodies[nm] = (path, P, Rr)

edges = set()
for t in tets:
    for i in range(4):
        for j in range(i + 1, 4):
            a, b = sorted((int(t[i]), int(t[j])))
            edges.add((a, b))
E = np.array(sorted(edges))


def vol(P):
    a, b, cc, d = (P[tets[:, i]] for i in range(4))
    return np.einsum("ij,ij->i", np.cross(b - a, cc - a), d - a) / 6.0


def umeyama_scale(X, Y):
    """similarity fit Y ~ s R X + t: return s, rms."""
    mx, my = X.mean(0), Y.mean(0)
    Xc, Yc = X - mx, Y - my
    U, S, Vt_ = np.linalg.svd(Yc.T @ Xc / len(X))
    D = np.eye(3)
    if np.linalg.det(U) * np.linalg.det(Vt_) < 0:
        D[2, 2] = -1
    R = U @ D @ Vt_
    s = np.trace(np.diag(S) @ D) / (Xc ** 2).sum(1).mean()
    rms = np.sqrt((((s * Xc @ R.T) - Yc) ** 2).sum(1).mean())
    return float(s), float(rms)


def stats(cur, written, rest):
    lr = np.linalg.norm(rest[E[:, 0]] - rest[E[:, 1]], axis=1)
    lw = np.linalg.norm(written[E[:, 0]] - written[E[:, 1]], axis=1)
    lc = np.linalg.norm(cur[E[:, 0]] - cur[E[:, 1]], axis=1)
    J = vol(cur) / vol(rest)
    sr, rr = umeyama_scale(rest, cur)
    sw, rw = umeyama_scale(written, cur)
    q = lambda a: [round(float(np.percentile(a, p)), 4) for p in (0, 50, 100)]  # noqa: E731
    return {"edge_vs_rest_min_med_max": q(lc / lr), "edge_vs_written_min_med_max": q(lc / lw),
            "J_min_med_max": q(J), "vol_ratio": round(float(vol(cur).sum() / vol(rest).sum()), 4),
            "fit_to_rest_scale": round(sr, 4), "fit_to_rest_rms_mm": round(rr * 1e3, 2),
            "fit_to_written_scale": round(sw, 4), "fit_to_written_rms_mm": round(rw * 1e3, 2),
            "max_dev_from_written_mm": round(float(np.linalg.norm(cur - written, axis=1).max() * 1e3), 2),
            "extent_mm": [round(float(v) * 1e3, 1) for v in (cur.max(0) - cur.min(0))]}


cache = UsdUtils.StageCache.Get()
sid = cache.Insert(stage).ToLongInt()
physx, sim = get_physx_interface(), get_physx_simulation_interface()
sim.attach_stage(sid)
res_pre = {}
views = {}
if args.view_after_step:
    sim.simulate(1e-6, 0.0); sim.fetch_results()
import omni.physics.tensors as tensors
sv = tensors.create_simulation_view(args.backend)
sv.set_subspace_roots("/")
def _np(a):
    return a.numpy() if hasattr(a, "numpy") else np.asarray(a)
for nm, (path, P, Rr) in bodies.items():
    try:
        v = sv.create_volume_deformable_body_view(path)
        views[nm] = v
        rn = _np(v.get_rest_nodal_positions()).reshape(-1, 3)[:len(P)]
        sn = _np(v.get_simulation_nodal_positions()).reshape(-1, 3)[:len(P)]
        res_pre[nm] = {"backend_rest_fit_to_authored_rest_scale": round(umeyama_scale(Rr, rn)[0], 4),
                       "backend_rest_fit_rms_mm": round(umeyama_scale(Rr, rn)[1] * 1e3, 3),
                       "backend_sim_max_dev_from_usd_mm": round(float(np.linalg.norm(sn - np.asarray(
                           stage.GetPrimAtPath(path).GetAttribute("points").Get(), float), axis=1).max() * 1e3), 3),
                       "count": int(v.count), "max_sim_nodes": int(v.max_simulation_nodes_per_body),
                       "max_coll_nodes": int(v.max_collision_nodes_per_body)}
    except Exception as exc:  # noqa: BLE001
        res_pre[nm] = {"view_error": f"{type(exc).__name__}: {exc}"}
for nm, (path, P, Rr) in bodies.items():
    if nm.startswith("rt_") and nm in views and int(views[nm].max_simulation_nodes_per_body) >= len(P):
        v = views[nm]
        n = int(v.max_simulation_nodes_per_body)
        data = np.zeros((1, n, 3), np.float32); data[0, :len(P)] = P
        idx = np.zeros((1,), np.uint32)
        if args.backend == "warp":
            import warp as wp
            dev = "cuda:0"
            v.set_simulation_nodal_positions(wp.array(data, dtype=wp.float32, device=dev), wp.array(idx, dtype=wp.uint32, device=dev))
            v.set_simulation_nodal_velocities(wp.zeros((1, n, 3), dtype=wp.float32, device=dev), wp.array(idx, dtype=wp.uint32, device=dev))
        else:
            v.set_simulation_nodal_positions(data, idx)
            v.set_simulation_nodal_velocities(np.zeros((1, n, 3), np.float32), idx)
    if nm.startswith("live_"):
        stage.GetPrimAtPath(path).GetAttribute("points").Set(Vt.Vec3fArray.FromNumpy(P.astype(np.float32)))
print("PRE", json.dumps(res_pre), flush=True)
steps = [int(s) for s in args.steps.split(",")]
dt, t = 1.0 / args.hz, 0.0
res = {"pre": res_pre, "variants": names, "hz": args.hz, "edges": int(len(E)), "tets": int(len(tets)), "by_step": {}}
saved = {}
for i in range(max(steps) + 1):
    if i:
        sim.simulate(dt, t)
        sim.fetch_results()
        t += dt
    if i in steps:
        row = {}
        for nm, (path, P, Rr) in bodies.items():
            cur = np.asarray(stage.GetPrimAtPath(path).GetAttribute("points").Get(), float)
            if nm in views:
                try:
                    tv = _np(views[nm].get_simulation_nodal_positions()).reshape(-1, 3)[:len(P)]
                    if i in steps: row.setdefault("_tensor_vs_usd_mm", {})[nm] = round(float(np.linalg.norm(tv - cur, axis=1).max() * 1e3), 3)
                except Exception as exc:  # noqa: BLE001
                    pass
            row[nm] = stats(cur, P, Rr)
            saved[f"{nm}_{i}"] = cur
        res["by_step"][i] = row
        print("STEP", i, json.dumps({k: (v["edge_vs_rest_min_med_max"], v["fit_to_written_scale"], v["max_dev_from_written_mm"], v["vol_ratio"])
                                     for k, v in row.items() if not k.startswith("_")}), row.get("_tensor_vs_usd_mm"), flush=True)
json.dump(res, open(args.out, "w"), indent=1)
if args.save_points:
    np.savez(args.save_points, **saved)
sim.detach_stage()
app.close()
