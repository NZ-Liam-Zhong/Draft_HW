"""fx7c: film draped over a rigid ring (the real 0ebed0ea ring_1 mesh, convexHull), then loaded. Counts film vertices
inside the ring's convex hull (depth > 0 and > 1 mm). usage: isaac python drape_ring.py SRC_USDA CASES.json OUT.json
case keys: E nu h Sb rhoA s ro co iters hz kin ccd weight_kg drape_s load_s ring rest(flat|rest) sheet_mm"""
import json, sys, math
import numpy as np
src, cases, outp = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
from omni.physx import get_physx_simulation_interface, get_physx_interface
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade, UsdUtils, Vt
from scipy.spatial import ConvexHull

srcst = Usd.Stage.Open(src)
def ring_mesh(name):
    m = UsdGeom.Mesh(srcst.GetPrimAtPath(f"/root/Objects/{name}/{name}"))
    P = np.array(m.GetPointsAttr().Get(), float)
    return P, list(m.GetFaceVertexCountsAttr().Get()), list(m.GetFaceVertexIndicesAttr().Get())

def grid(Lx, Ly, s, z):
    nx, ny = max(1, int(round(Lx / s))), max(1, int(round(Ly / s)))
    xs, ys = np.linspace(-Lx / 2, Lx / 2, nx + 1), np.linspace(-Ly / 2, Ly / 2, ny + 1)
    P = np.array([[x, y, z] for x in xs for y in ys]); T = []
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = i * (ny + 1) + j, (i + 1) * (ny + 1) + j, i * (ny + 1) + j + 1, (i + 1) * (ny + 1) + j + 1
            T += [(a, b, d), (a, d, c)] if (i + j) % 2 else [(a, b, c), (b, d, c)]
    return P, np.array(T)

res = []
for c in cases:
    st = Usd.Stage.CreateInMemory()
    UsdGeom.SetStageUpAxis(st, UsdGeom.Tokens.z); UsdGeom.SetStageMetersPerUnit(st, 1.0); UsdGeom.Xform.Define(st, "/root")
    sc = UsdPhysics.Scene.Define(st, "/root/PhysicsScene"); sc.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1)); sc.CreateGravityMagnitudeAttr(9.81)
    p = sc.GetPrim(); p.AddAppliedSchema("PhysxSceneAPI"); hz = int(c.get("hz", 500))
    p.CreateAttribute("physxScene:timeStepsPerSecond", Sdf.ValueTypeNames.UInt).Set(hz)
    p.CreateAttribute("physxScene:enableGPUDynamics", Sdf.ValueTypeNames.Bool).Set(True)
    p.CreateAttribute("physxScene:solverType", Sdf.ValueTypeNames.Token).Set("TGS")
    p.CreateAttribute("physxScene:enableCCD", Sdf.ValueTypeNames.Bool).Set(True)
    def material(path, mu):
        m = UsdShade.Material.Define(st, path); UsdPhysics.MaterialAPI.Apply(m.GetPrim())
        a = UsdPhysics.MaterialAPI(m.GetPrim()); a.CreateStaticFrictionAttr(mu); a.CreateDynamicFrictionAttr(mu); a.CreateRestitutionAttr(0.0)
        return m
    rmat = material("/root/rigid_mat", 0.5)
    tab = UsdGeom.Cube.Define(st, "/root/table"); tab.CreateSizeAttr(1.0)
    tab.AddTranslateOp().Set(Gf.Vec3d(0, 0, -0.5)); tab.AddScaleOp().Set(Gf.Vec3f(0.3, 0.3, 1.0))
    UsdPhysics.CollisionAPI.Apply(tab.GetPrim()); UsdShade.MaterialBindingAPI.Apply(tab.GetPrim()).Bind(rmat, UsdShade.Tokens.weakerThanDescendants, "physics")
    RP, cnt, idx = ring_mesh(c.get("ring", "ring_1"))
    RP = RP - np.array([RP[:, 0].mean(), RP[:, 1].mean(), RP[:, 2].min()])
    rh = float(RP[:, 2].max())
    body = UsdGeom.Xform.Define(st, "/root/ring"); body.AddTranslateOp().Set(Gf.Vec3d(0, 0, 0.0002))
    bp = body.GetPrim(); UsdPhysics.RigidBodyAPI.Apply(bp); UsdPhysics.MassAPI.Apply(bp).CreateMassAttr(float(c.get("ring_kg", 0.00505)))
    bp.AddAppliedSchema("PhysxRigidBodyAPI")
    bp.CreateAttribute("physxRigidBody:enableCCD", Sdf.ValueTypeNames.Bool).Set(bool(c.get("ccd", False)))
    if c.get("maxdep") is not None:
        bp.CreateAttribute("physxRigidBody:maxDepenetrationVelocity", Sdf.ValueTypeNames.Float).Set(float(c["maxdep"]))
    rk = UsdPhysics.RigidBodyAPI(bp).CreateKinematicEnabledAttr(bool(c.get("kin", True)))
    rm = UsdGeom.Mesh.Define(st, "/root/ring/mesh"); rm.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(RP.astype(np.float32)))
    rm.CreateFaceVertexCountsAttr(cnt); rm.CreateFaceVertexIndicesAttr(idx)
    UsdPhysics.CollisionAPI.Apply(rm.GetPrim()); UsdPhysics.MeshCollisionAPI.Apply(rm.GetPrim()).CreateApproximationAttr("convexHull")
    if c.get("ring_co") is not None:
        rm.GetPrim().AddAppliedSchema("PhysxCollisionAPI")
        rm.GetPrim().CreateAttribute("physxCollision:contactOffset", Sdf.ValueTypeNames.Float).Set(float(c["ring_co"]))
        rm.GetPrim().CreateAttribute("physxCollision:restOffset", Sdf.ValueTypeNames.Float).Set(float(c.get("ring_ro", 0.0)))
    UsdShade.MaterialBindingAPI.Apply(rm.GetPrim()).Bind(rmat, UsdShade.Tokens.weakerThanDescendants, "physics")
    # film
    side = c.get("sheet_mm", 60) / 1000.0
    FP, FT = grid(side, side, c["s"], rh + 0.0002 + c.get("tent", 0.0035))
    fm = UsdGeom.Mesh.Define(st, "/root/film"); fm.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(FP.astype(np.float32)))
    fm.CreateFaceVertexCountsAttr([3] * len(FT)); fm.CreateFaceVertexIndicesAttr([int(v) for v in FT.reshape(-1)])
    fp = fm.GetPrim(); fp.AddAppliedSchema("OmniPhysicsDeformableBodyAPI"); fp.AddAppliedSchema("OmniPhysicsSurfaceDeformableSimAPI")
    fp.CreateAttribute("omniphysics:restShapePoints", Sdf.ValueTypeNames.Point3fArray).Set(Vt.Vec3fArray.FromNumpy(FP.astype(np.float32)))
    fp.CreateAttribute("omniphysics:restTriVtxIndices", Sdf.ValueTypeNames.Int3Array).Set([Gf.Vec3i(*map(int, t)) for t in FT])
    UsdPhysics.CollisionAPI.Apply(fp)
    if c.get("iters"):
        fp.AddAppliedSchema("PhysxBaseDeformableBodyAPI")
        fp.CreateAttribute("physxDeformableBody:solverPositionIterationCount", Sdf.ValueTypeNames.UInt).Set(int(c["iters"]))
    for k, v in (c.get("body_attrs") or {}).items():
        fp.CreateAttribute(k, Sdf.ValueTypeNames.Float).Set(float(v))
    fp.AddAppliedSchema("PhysxCollisionAPI")
    fp.CreateAttribute("physxCollision:restOffset", Sdf.ValueTypeNames.Float).Set(float(c["ro"]))
    fp.CreateAttribute("physxCollision:contactOffset", Sdf.ValueTypeNames.Float).Set(float(c["co"]))
    m = UsdShade.Material.Define(st, "/root/film_mat"); mp = m.GetPrim()
    mp.AddAppliedSchema("OmniPhysicsDeformableMaterialAPI"); mp.AddAppliedSchema("OmniPhysicsSurfaceDeformableMaterialAPI")
    for k, v in (("density", c["rhoA"] / c["h"]), ("staticFriction", .32), ("dynamicFriction", .32), ("youngsModulus", c["E"]),
                 ("poissonsRatio", c["nu"]), ("surfaceThickness", c["h"]), ("surfaceBendStiffness", c["Sb"])):
        mp.CreateAttribute(f"omniphysics:{k}", Sdf.ValueTypeNames.Float).Set(float(v))
    UsdShade.MaterialBindingAPI.Apply(fp).Bind(m, UsdShade.Tokens.weakerThanDescendants, "physics")
    # weight: a box resting on the film over the ring, dropped at load time
    W = c.get("weight_kg", 0.0)
    if W:
        wb = UsdGeom.Cube.Define(st, "/root/weight"); wb.CreateSizeAttr(1.0)
        wt = wb.AddTranslateOp(); wt.Set(Gf.Vec3d(0, 0, 5.0)); wb.AddScaleOp().Set(Gf.Vec3f(0.03, 0.03, 0.01))
        wp = wb.GetPrim(); UsdPhysics.RigidBodyAPI.Apply(wp); UsdPhysics.MassAPI.Apply(wp).CreateMassAttr(float(W)); UsdPhysics.CollisionAPI.Apply(wp)
        UsdPhysics.RigidBodyAPI(wp).CreateKinematicEnabledAttr(True)
        UsdShade.MaterialBindingAPI.Apply(wp).Bind(rmat, UsdShade.Tokens.weakerThanDescendants, "physics")
    hull = ConvexHull(RP); eq = hull.equations  # n.x + d <= 0 inside
    sim, px = get_physx_simulation_interface(), get_physx_interface()
    sim.attach_stage(UsdUtils.StageCache.Get().Insert(st).ToLongInt())
    dt, t = 1.0 / hz, 0.0
    def inside():
        P = np.array(fm.GetPointsAttr().Get(), float)
        tr = px.get_rigidbody_transformation("/root/ring"); pos = np.array(tr["position"], float); q = tr["rotation"]  # xyzw
        x, y, z, w = q; R = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
        L = (P - pos) @ R
        depth = -(L @ eq[:, :3].T + eq[:, 3]).max(axis=1)
        return int((depth > 0).sum()), int((depth > 1e-3).sum()), float(depth.max()), pos.tolist()
    trace = []
    nd = int(c.get("drape_s", 1.5) * hz); nl = int(c.get("load_s", 1.5) * hz)
    for i in range(nd + nl):
        if i == nd:
            if not c.get("kin_load", c.get("kin", True)):
                rk.Set(False)
            if W:
                FPn = np.array(fm.GetPointsAttr().Get(), float)
                top = float(FPn[np.hypot(FPn[:, 0], FPn[:, 1]) < 0.012][:, 2].max())
                wt.Set(Gf.Vec3d(0, 0, top + 0.005 + 0.0005)); UsdPhysics.RigidBodyAPI(wp).GetKinematicEnabledAttr().Set(False)
        sim.simulate(dt, t); sim.fetch_results(); t += dt
        if i % (hz // 4) == 0 or i == nd - 1 or i == nd + nl - 1:
            n0, n1, dmax, pos = inside(); trace.append([round(t, 2), n0, n1, round(dmax * 1000, 2), [round(v, 4) for v in pos]])
    sim.detach_stage()
    r = dict(c, trace=trace, end_drape=[x for x in trace if x[0] <= nd / hz + 1e-6][-1], end=trace[-1],
             max_in_1mm=max(x[2] for x in trace))
    print("CASE", json.dumps({k: r.get(k) for k in ("name", "s", "ro", "co", "iters", "kin", "weight_kg", "end_drape", "end", "max_in_1mm")}), flush=True)
    res.append(r); json.dump(res, open(outp, "w"), indent=1)
app.close()
