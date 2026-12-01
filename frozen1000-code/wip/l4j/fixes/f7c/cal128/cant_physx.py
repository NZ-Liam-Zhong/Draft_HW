"""fx7c: PhysX surface-deformable cantilever. A strip clamped along x<=0 hangs under gravity; prints the tip droop and
the plate bending rigidity D it implies (elastica fit), per case.
usage: OMNI_KIT_ACCEPT_EULA=YES ~/rss/isaac/bin/python cant_physx.py CASES.json OUT.json
CASES: list of {E, nu, h, Sb, rhoA, L, W, s, hz, iters, rest:"flat"|"rest", seconds}"""
import json, sys, math
import numpy as np
cases = json.load(open(sys.argv[1])); out_path = sys.argv[2]
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
from omni.physx import get_physx_simulation_interface
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdUtils, Vt

def elastica_tip(D, q, L, n=400):
    """Tip droop of a clamped cantilever under uniform load q [N/m per unit width], rigidity D [N m]."""
    s = np.linspace(0, L, n); ds = s[1] - s[0]; th = np.zeros(n)
    for _ in range(400):
        x = np.concatenate([[0], np.cumsum(np.cos(th[:-1]) * ds)])
        # moment at s about the section: sum of weight beyond s times lever arm (x(t)-x(s))
        w = q * ds
        cx = np.cumsum((w * x)[::-1])[::-1]; cw = np.cumsum(np.full(n, w)[::-1])[::-1]
        M = cx - x * cw
        kappa = M / D
        th_new = np.concatenate([[0], np.cumsum(kappa[:-1] * ds)])
        th_new = np.minimum(th_new, math.pi / 2)
        if np.max(np.abs(th_new - th)) < 1e-9: th = th_new; break
        th = 0.5 * th + 0.5 * th_new
    z = np.concatenate([[0], np.cumsum(np.sin(th[:-1]) * ds)])
    return float(z[-1])

def fit_D(droop, q, L):
    lo, hi = 1e-12, 1e3
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if elastica_tip(mid, q, L) > droop: lo = mid
        else: hi = mid
    return math.sqrt(lo * hi)

res = []
for c in cases:
    stage = Usd.Stage.CreateInMemory()
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z); UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    UsdGeom.Xform.Define(stage, "/root")
    sc = UsdPhysics.Scene.Define(stage, "/root/PhysicsScene")
    sc.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1)); sc.CreateGravityMagnitudeAttr(9.81)
    p = sc.GetPrim(); p.AddAppliedSchema("PhysxSceneAPI")
    p.CreateAttribute("physxScene:timeStepsPerSecond", Sdf.ValueTypeNames.UInt).Set(int(c.get("hz", 500)))
    p.CreateAttribute("physxScene:enableGPUDynamics", Sdf.ValueTypeNames.Bool).Set(True)
    p.CreateAttribute("physxScene:solverType", Sdf.ValueTypeNames.Token).Set("TGS")
    L, W, s, clamp = c["L"], c["W"], c["s"], c.get("clamp", 0.02)
    nx = int(round((L + clamp) / s)); ny = max(1, int(round(W / s)))
    xs = np.linspace(-clamp, L, nx + 1); ys = np.linspace(0, W, ny + 1)
    z0 = 0.5
    pts = np.array([[x, y, z0] for x in xs for y in ys])
    idx = lambda i, j: i * (ny + 1) + j
    tri = []
    for i in range(nx):
        for j in range(ny):
            a, b, cc, d = idx(i, j), idx(i + 1, j), idx(i, j + 1), idx(i + 1, j + 1)
            tri += [(a, b, d), (a, d, cc)] if (i + j) % 2 else [(a, b, cc), (b, d, cc)]
    tri = np.array(tri)
    mesh = UsdGeom.Mesh.Define(stage, "/root/strip")
    mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(pts.astype(np.float32)))
    mesh.CreateFaceVertexCountsAttr([3] * len(tri)); mesh.CreateFaceVertexIndicesAttr([int(v) for v in tri.reshape(-1)])
    prim = mesh.GetPrim()
    prim.AddAppliedSchema("OmniPhysicsDeformableBodyAPI"); prim.AddAppliedSchema("OmniPhysicsSurfaceDeformableSimAPI")
    prim.CreateAttribute("omniphysics:restShapePoints", Sdf.ValueTypeNames.Point3fArray).Set(Vt.Vec3fArray.FromNumpy(pts.astype(np.float32)))
    prim.CreateAttribute("omniphysics:restTriVtxIndices", Sdf.ValueTypeNames.Int3Array).Set([Gf.Vec3i(*map(int, t)) for t in tri])
    if c.get("rest") == "rest":
        prim.CreateAttribute("omniphysics:restBendAnglesDefault", Sdf.ValueTypeNames.Token).Set("restShapeDefault")
    UsdPhysics.CollisionAPI.Apply(prim)
    if c.get("iters"):
        prim.AddAppliedSchema("PhysxBaseDeformableBodyAPI")
        prim.CreateAttribute("physxDeformableBody:solverPositionIterationCount", Sdf.ValueTypeNames.UInt).Set(int(c["iters"]))
    if c.get("fattrs"):
        for api in ("PhysxBaseDeformableBodyAPI", "PhysxSurfaceDeformableBodyAPI"):
            prim.AddAppliedSchema(api)
        for k, v in c["fattrs"].items():
            prim.CreateAttribute(k, Sdf.ValueTypeNames.Float).Set(float(v))
    prim.AddAppliedSchema("PhysxCollisionAPI")
    prim.CreateAttribute("physxCollision:restOffset", Sdf.ValueTypeNames.Float).Set(1e-4)
    prim.CreateAttribute("physxCollision:contactOffset", Sdf.ValueTypeNames.Float).Set(1.2e-3)
    from pxr import UsdShade
    mat = UsdShade.Material.Define(stage, "/root/strip_mat"); mp = mat.GetPrim()
    mp.AddAppliedSchema("OmniPhysicsDeformableMaterialAPI"); mp.AddAppliedSchema("OmniPhysicsSurfaceDeformableMaterialAPI")
    f = Sdf.ValueTypeNames.Float
    h = c["h"]
    for k, v in (("density", c["rhoA"] / h), ("staticFriction", .5), ("dynamicFriction", .5), ("youngsModulus", c["E"]),
                 ("poissonsRatio", c["nu"]), ("surfaceThickness", h), ("surfaceBendStiffness", c["Sb"])):
        mp.CreateAttribute(f"omniphysics:{k}", f).Set(float(v))
    UsdShade.MaterialBindingAPI.Apply(prim).Bind(mat, UsdShade.Tokens.weakerThanDescendants, "physics")
    UsdGeom.Xform.Define(stage, "/root/anchor")
    clampv = [int(k) for k in range(len(pts)) if pts[k, 0] <= 1e-9]
    att = stage.DefinePrim("/root/clamp_att", "OmniPhysicsVtxXformAttachment")
    att.CreateRelationship("omniphysics:src0").SetTargets([Sdf.Path("/root/strip")])
    att.CreateRelationship("omniphysics:src1").SetTargets([Sdf.Path("/root/anchor")])
    att.CreateAttribute("omniphysics:vtxIndicesSrc0", Sdf.ValueTypeNames.IntArray).Set(clampv)
    att.CreateAttribute("omniphysics:localPositionsSrc1", Sdf.ValueTypeNames.Point3fArray).Set([Gf.Vec3f(*map(float, pts[k])) for k in clampv])
    att.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool).Set(True)
    sim = get_physx_simulation_interface()
    sid = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
    sim.attach_stage(sid)
    hz = int(c.get("hz", 500)); dt = 1.0 / hz; t = 0.0; trace = []
    tip = [k for k in range(len(pts)) if abs(pts[k, 0] - L) < 1e-9]
    for i in range(int(c.get("seconds", 3.0) * hz)):
        sim.simulate(dt, t); sim.fetch_results(); t += dt
        if i % (hz // 4) == 0 or i == int(c.get("seconds", 3.0) * hz) - 1:
            P = np.array(mesh.GetPointsAttr().Get())
            trace.append(round(float(z0 - P[tip, 2].mean()), 6))
    sim.detach_stage()
    droop = trace[-1]
    q = c["rhoA"] * 9.81
    D_meas = fit_D(droop, q, L) if droop > 1e-6 else float("nan")
    r = dict(c, droop_m=droop, trace=trace, D_meas=D_meas, coef=D_meas / (c["Sb"] * h ** 3) if c["Sb"] else None,
             still=abs(trace[-1] - trace[-2]) < 2e-4 if len(trace) > 1 else None)
    print("CASE", json.dumps({k: r.get(k) for k in ("name", "E", "h", "Sb", "s", "iters", "droop_m", "D_meas", "coef", "still")}), flush=True)
    res.append(r)
    json.dump(res, open(out_path, "w"), indent=1)
app.close()
