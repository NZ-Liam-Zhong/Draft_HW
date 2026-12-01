"""synth.py OUT_JSON MODES : zero-g minimal: a TPU tet cube (E 5 MPa, 1100 kg/m3) with its bottom node layer attached
(OmniPhysicsVtxXformAttachment) to a free 22 g box. MODES: n<k> grid cells per side (default 4), kin (box kinematic), hz<N>, att<frac>."""
import json, sys, itertools
import numpy as np
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
from omni.physx import get_physx_simulation_interface, get_physx_interface
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdUtils, Vt, UsdShade
out, modes = sys.argv[1], sys.argv[2].split(",")
opt = lambda p, d: next((type(d)(m[len(p):]) for m in modes if m.startswith(p) and m[len(p):].replace('.', '').isdigit()), d)
n = opt("n", 4); hz = opt("hz", 960); L = 0.04
st = Usd.Stage.CreateInMemory(); UsdGeom.SetStageUpAxis(st, UsdGeom.Tokens.z); UsdGeom.SetStageMetersPerUnit(st, 1.0)
UsdGeom.Xform.Define(st, "/root")
sc = UsdPhysics.Scene.Define(st, "/root/PhysicsScene"); sc.CreateGravityMagnitudeAttr(9.81 if "grav" in modes else 0.0); sp = sc.GetPrim()
sp.AddAppliedSchema("PhysxSceneAPI")
for k, t, v in (("physxScene:broadphaseType", Sdf.ValueTypeNames.Token, "GPU"), ("physxScene:enableGPUDynamics", Sdf.ValueTypeNames.Bool, True),
                ("physxScene:solverType", Sdf.ValueTypeNames.Token, "TGS"), ("physxScene:timeStepsPerSecond", Sdf.ValueTypeNames.UInt, hz)):
    sp.CreateAttribute(k, t).Set(v)
# tet grid
g = np.array([[i, j, k] for k in range(n + 1) for j in range(n + 1) for i in range(n + 1)], float) * (L / n) + np.array([0, 0, 1.0])
idx = lambda i, j, k: i + (n + 1) * (j + (n + 1) * k)
tets = []
for i, j, k in itertools.product(range(n), range(n), range(n)):
    c = [idx(i + a, j + b, k + cc) for cc in (0, 1) for b in (0, 1) for a in (0, 1)]  # c[bits zyx]
    for perm in itertools.permutations(range(3)):  # Kuhn: 6 tets along the main diagonal
        v = [0]; cur = 0
        for ax in perm:
            cur |= 1 << ax; v.append(cur)
        tets.append([c[x] for x in v])
tets = np.array(tets)
P = g[tets]; vol = np.einsum("ij,ij->i", np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), P[:, 3] - P[:, 0])
tets[vol < 0] = tets[vol < 0][:, [0, 2, 1, 3]]
faces = {}
for t in tets:
    for f in ((t[0], t[1], t[2]), (t[0], t[1], t[3]), (t[0], t[2], t[3]), (t[1], t[2], t[3])):
        key = tuple(sorted(f)); faces[key] = None if key in faces else f
surf = [f for f in faces.values() if f is not None]
tm = UsdGeom.TetMesh.Define(st, "/root/case"); pr = tm.GetPrim()
for s in ("OmniPhysicsDeformableBodyAPI", "OmniPhysicsVolumeDeformableSimAPI", "OmniPhysicsDeformablePoseAPI:default", "PhysicsCollisionAPI", "PhysxCollisionAPI", "MaterialBindingAPI"):
    pr.AddAppliedSchema(s)
V3 = lambda a: Vt.Vec3fArray.FromNumpy(np.asarray(a, np.float32))
g0 = g.copy()
if "kick" in modes: g = g + np.random.default_rng(1).normal(0, 0.0005, g.shape)
tm.CreatePointsAttr(V3(g)); tm.CreateTetVertexIndicesAttr(Vt.Vec4iArray([Gf.Vec4i(*map(int, t)) for t in tets]))
tm.CreateSurfaceFaceVertexIndicesAttr(Vt.Vec3iArray([Gf.Vec3i(*map(int, f)) for f in surf]))
pr.CreateAttribute("omniphysics:restShapePoints", Sdf.ValueTypeNames.Point3fArray).Set(V3(g0))
pr.CreateAttribute("omniphysics:restTetVtxIndices", Sdf.ValueTypeNames.Int4Array).Set(Vt.Vec4iArray([Gf.Vec4i(*map(int, t)) for t in tets]))
pr.CreateAttribute("deformablePose:default:omniphysics:points", Sdf.ValueTypeNames.Point3fArray).Set(V3(g))
pr.CreateAttribute("deformablePose:default:omniphysics:purposes", Sdf.ValueTypeNames.TokenArray).Set(["bindPose"])
mat = UsdShade.Material.Define(st, "/root/case_mat"); mp = mat.GetPrim(); mp.AddAppliedSchema("OmniPhysicsDeformableMaterialAPI")
for k, v in (("omniphysics:density", 1100.0), ("omniphysics:youngsModulus", 5e6), ("omniphysics:poissonsRatio", 0.42),
             ("omniphysics:staticFriction", 0.65), ("omniphysics:dynamicFriction", 0.65)):
    mp.CreateAttribute(k, Sdf.ValueTypeNames.Float).Set(v)
UsdShade.MaterialBindingAPI(pr).Bind(mat, UsdShade.Tokens.weakerThanDescendants, "physics")
# free box below the cube
bc = np.array([L / 2, L / 2, 1.0 - 0.005])
bx = UsdGeom.Xform.Define(st, "/root/box"); bx.AddTranslateOp().Set(Gf.Vec3d(*bc)); bx.AddOrientOp().Set(Gf.Quatf(1, 0, 0, 0))
bp = bx.GetPrim(); UsdPhysics.RigidBodyAPI.Apply(bp); m = UsdPhysics.MassAPI.Apply(bp); m.CreateMassAttr(0.022)
m.CreateDiagonalInertiaAttr(Gf.Vec3f(1.2e-5, 4.6e-5, 5.8e-5)); m.CreateCenterOfMassAttr(Gf.Vec3f(0, 0, 0))
if "col" in modes:  # box collider (a body with a shape), filtered against the cube
    cb = UsdGeom.Cube.Define(st, "/root/box/geo"); cb.CreateSizeAttr(1.0); cb.AddScaleOp().Set(Gf.Vec3f(0.06, 0.02, 0.008))
    UsdPhysics.CollisionAPI.Apply(cb.GetPrim())
    UsdPhysics.FilteredPairsAPI.Apply(bp).CreateFilteredPairsRel().AddTarget("/root/case")
if "kin" in modes:
    UsdPhysics.RigidBodyAPI(bp).CreateKinematicEnabledAttr(True)
frac = opt("att", 1.0)
bottom = [i for i in range(len(g)) if abs(g[i, 2] - 1.0) < 1e-9]
if frac < 1.0: bottom = bottom[:max(1, int(len(bottom) * frac))]
at = st.DefinePrim("/root/att", "OmniPhysicsVtxXformAttachment")
at.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool).Set(True)
at.CreateRelationship("omniphysics:src0").SetTargets(["/root/case"]); at.CreateRelationship("omniphysics:src1").SetTargets(["/root/box"])
at.CreateAttribute("omniphysics:vtxIndicesSrc0", Sdf.ValueTypeNames.IntArray).Set(Vt.IntArray(bottom))
at.CreateAttribute("omniphysics:localPositionsSrc1", Sdf.ValueTypeNames.Point3fArray).Set(V3(g[bottom] - bc))
nm = np.zeros(len(g)); Pv = g[tets]; vv = np.abs(np.einsum("ij,ij->i", np.cross(Pv[:, 1] - Pv[:, 0], Pv[:, 2] - Pv[:, 0]), Pv[:, 3] - Pv[:, 0])) / 6
np.add.at(nm, tets.reshape(-1), np.repeat(1100 * vv / 4, 4))
sim = get_physx_simulation_interface(); sid = UsdUtils.StageCache.Get().Insert(st).ToLongInt(); sim.attach_stage(sid); px = get_physx_interface()
dt = 1.0 / hz; t = 0.0; hist = []
for i in range(int(1.0 * hz) + 1):
    if i: sim.simulate(dt, t); sim.fetch_results(); t += dt
    if i % 48 == 0:
        X = np.array(tm.GetPointsAttr().Get(), float); b = np.array(px.get_rigidbody_transformation("/root/box")["position"], float)
        com = (0.022 * b + nm @ X) / (0.022 + nm.sum())
        hist.append(dict(step=i, t=round(t, 4), box=[round(float(x), 5) for x in b], com=[round(float(x), 6) for x in com]))
        print("ROW", json.dumps(hist[-1]), flush=True)
json.dump(dict(modes=modes, n=n, nodes=len(g), tets=len(tets), attached=len(bottom), case_mass=float(nm.sum()), hist=hist), open(out, "w"), indent=0)
sim.detach_stage(); app.close()
