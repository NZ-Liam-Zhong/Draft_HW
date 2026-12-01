"""volbind suite case (evaluator 2, from fixer 7d's repro_min.py): a VOLUME TetMesh started away from its rest shape,
no contacts. The fixed variants get their bind pose from the TOOLKIT's level1.volume_bind_pose (not authored here).
  volbind_case.py --doab DIR --out OUT.json
Fields: nobind_bend90 / nobind_scale08 median edge ratio (the PhysX rescale: 0.5 / 0.8), bound_bend90 / bound_scale08
(~1.0), second_call_bound (idempotent: 0), skipped_with_graphics_mesh_flagged (a body with another point mesh under it
is skipped and reported in unbound_rescaled)."""
import argparse, json, sys
ap = argparse.ArgumentParser(); ap.add_argument("--doab", required=True); ap.add_argument("--out", required=True)
A = ap.parse_args()
from isaacsim import SimulationApp

app = SimulationApp({"headless": True})

import numpy as np  # noqa: E402
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdUtils, Vt  # noqa: E402
from omni.physx import get_physx_simulation_interface  # noqa: E402


def beam(nx=18, ny=3, nz=1, L=0.27, W=0.075, H=0.009):
    xs, ys, zs = np.linspace(0, L, nx + 1), np.linspace(0, W, ny + 1), np.linspace(0, H, nz + 1)
    P = np.array([[x, y, z] for x in xs for y in ys for z in zs])
    idx = lambda i, j, k: (i * (ny + 1) + j) * (nz + 1) + k  # noqa: E731
    T = []
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                c = [idx(i + a, j + b, k + d) for a in (0, 1) for b in (0, 1) for d in (0, 1)]
                # 6 tets of a cube (Kuhn split along c0-c7), positively oriented
                for t in ((0, 1, 3, 7), (0, 3, 2, 7), (0, 2, 6, 7), (0, 6, 4, 7), (0, 4, 5, 7), (0, 5, 1, 7)):
                    T.append([c[t[0]], c[t[1]], c[t[2]], c[t[3]]])
    T = np.array(T)
    v = np.einsum("ij,ij->i", np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), P[T[:, 3]] - P[T[:, 0]])
    T[v < 0] = T[v < 0][:, [0, 2, 1, 3]]
    return P, T


R0, T = beam()
c = R0.mean(0)


def bend90(P):
    out, a = P.copy(), np.radians(90)
    m = P[:, 0] > c[0]
    d = P[m] - [c[0], 0, 0]
    Rm = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])
    out[m] = d @ Rm.T + [c[0], 0, 0]
    return out


VARIANTS = {"bend90": bend90(R0), "scale0.8": (R0 - c) * 0.8 + c}
stage = Usd.Stage.CreateInMemory()
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
UsdGeom.SetStageMetersPerUnit(stage, 1.0)
UsdGeom.Xform.Define(stage, "/World")
scene = UsdPhysics.Scene.Define(stage, "/World/PhysicsScene")
scene.CreateGravityMagnitudeAttr(0.0)
sp = scene.GetPrim()
sp.AddAppliedSchema("PhysxSceneAPI")
sp.CreateAttribute("physxScene:enableGPUDynamics", Sdf.ValueTypeNames.Bool).Set(True)
sp.CreateAttribute("physxScene:broadphaseType", Sdf.ValueTypeNames.Token).Set("GPU")
sp.CreateAttribute("physxScene:timeStepsPerSecond", Sdf.ValueTypeNames.UInt).Set(500)
mat = UsdGeom.Scope.Define(stage, "/World/mat").GetPrim()
mat.SetTypeName("Material")
mat.AddAppliedSchema("OmniPhysicsDeformableMaterialAPI")
for k, v in (("density", 2339.27), ("youngsModulus", 8e4), ("poissonsRatio", 0.28), ("staticFriction", 0.65),
             ("dynamicFriction", 0.65)):
    mat.CreateAttribute(f"omniphysics:{k}", Sdf.ValueTypeNames.Float).Set(v)

bodies = {}
k = 0
for nm, start in VARIANTS.items():
    for bind in (False, True):
        off = np.array([0.0, 0.5 * k, 0.0])
        k += 1
        path = f"/World/b{k}_{nm.replace('.', '_')}_{'bind' if bind else 'nobind'}"
        tm = UsdGeom.TetMesh.Define(stage, path)
        S, R = start + off, R0 + off
        tm.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(S.astype(np.float32)))
        tm.CreateTetVertexIndicesAttr([Gf.Vec4i(*map(int, t)) for t in T])
        tm.GetSurfaceFaceVertexIndicesAttr().Set(UsdGeom.TetMesh.ComputeSurfaceFaces(tm))
        p = tm.GetPrim()
        p.AddAppliedSchema("OmniPhysicsDeformableBodyAPI")
        p.AddAppliedSchema("OmniPhysicsVolumeDeformableSimAPI")
        p.CreateAttribute("omniphysics:restShapePoints", Sdf.ValueTypeNames.Point3fArray).Set(
            Vt.Vec3fArray.FromNumpy(R.astype(np.float32)))
        p.CreateAttribute("omniphysics:restTetVtxIndices", Sdf.ValueTypeNames.Int4Array).Set(
            [Gf.Vec4i(*map(int, t)) for t in T])
        UsdPhysics.CollisionAPI.Apply(p)
        p.AddAppliedSchema("MaterialBindingAPI")
        p.CreateRelationship("material:binding:physics").SetTargets([Sdf.Path("/World/mat")])
        bodies[path] = (nm, bind, S, R)

# THE FIX under test: the toolkit's level1.volume_bind_pose on the "bind" bodies only
sys.path.insert(0, A.doab)
import level1  # noqa: E402
bound = level1.volume_bind_pose(stage, [p for p, v in bodies.items() if v[1]])
again = level1.volume_bind_pose(stage, [p for p, v in bodies.items() if v[1]])
# a body with a graphics mesh under it: skipped (not ours to guess), and its rescale reported
gx = UsdGeom.Xform.Define(stage, "/World/gbody").GetPrim()
gt = UsdGeom.TetMesh.Define(stage, "/World/gbody/sim")
Sg = VARIANTS["scale0.8"] + [0, 3.0, 0]
gt.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(Sg.astype(np.float32)))
gt.CreateTetVertexIndicesAttr([Gf.Vec4i(*map(int, t)) for t in T])
gp = gt.GetPrim()
gp.AddAppliedSchema("OmniPhysicsVolumeDeformableSimAPI")
gp.CreateAttribute("omniphysics:restShapePoints", Sdf.ValueTypeNames.Point3fArray).Set(Vt.Vec3fArray.FromNumpy((R0 + [0, 3.0, 0]).astype(np.float32)))
gx.AddAppliedSchema("OmniPhysicsDeformableBodyAPI")
UsdGeom.Mesh.Define(stage, "/World/gbody/visual").CreatePointsAttr(Vt.Vec3fArray.FromNumpy(Sg.astype(np.float32)))
gres = level1.volume_bind_pose(stage, ["/World/gbody/sim"])
stage.RemovePrim("/World/gbody")

E = np.array(sorted({tuple(sorted((int(t[i]), int(t[j])))) for t in T for i in range(4) for j in range(i + 1, 4)}))
sim = get_physx_simulation_interface()
sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
for i in range(500):
    sim.simulate(1 / 500, i / 500)
    sim.fetch_results()
res, ok = {}, True
for path, (nm, bind, S, R) in bodies.items():
    cur = np.asarray(stage.GetPrimAtPath(path).GetAttribute("points").Get(), float)
    ratio = np.linalg.norm(cur[E[:, 0]] - cur[E[:, 1]], axis=1) / np.linalg.norm(R[E[:, 0]] - R[E[:, 1]], axis=1)
    pred = float(np.ptp(S, 0).max() / np.ptp(R, 0).max())
    med = float(np.median(ratio))
    res[path] = {"variant": nm, "bind_pose": bind, "edge_ratio_p5_p50_p95": [round(float(x), 4) for x in np.percentile(ratio, [5, 50, 95])],
                 "predicted_bug_scale": round(pred, 4)}
    ok &= (abs(med - pred) < 0.02) if not bind else (abs(med - 1.0) < 0.03)
    print(path, res[path], flush=True)
med = {f"{'bound' if v['bind_pose'] else 'nobind'}_{v['variant'].replace('.', '').replace('scale08', 'scale08')}":
       v["edge_ratio_p5_p50_p95"][1] for v in res.values()}
outd = {"pass": bool(ok), "checks": [], **{k.replace("scale0.8", "scale08"): x for k, x in med.items()},
        "bound_n": len(bound["bound"]), "second_call_bound": len(again["bound"]),
        "skipped_with_graphics_mesh_flagged": "/World/gbody/sim" in (gres.get("unbound_rescaled") or {}),
        "detail": res}
json.dump(outd, open(A.out, "w"), indent=1)
print("VOLBIND", json.dumps({k: v for k, v in outd.items() if k != "detail"}), flush=True)
sim.detach_stage()
app.close()
sys.exit(0)
