"""fx7c: PhysX surface-deformable two-panel hinge (no gravity). Panel A (x<=0) clamped, panel B folded about the y axis
crease by alpha (deg; 0 flat, 180 folded onto A's top, >180 through A). Rest fold alpha_rest, start fold alpha_init.
Rest bend: "flat" | "rest" (restShapeDefault) | "pairs" (flatDefault + explicit restAdjTriPairs/restBendAngles on the
crease pairs: angle 'ang', pair order 'order' "ab"|"ba"). Prints the unwrapped fold-angle trace.
usage: OMNI_KIT_ACCEPT_EULA=YES ~/rss/isaac/bin/python hinge.py CASES.json OUT.json"""
import json, sys, math
import numpy as np
cases = json.load(open(sys.argv[1])); out_path = sys.argv[2]
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
from omni.physx import get_physx_simulation_interface
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdUtils, Vt, UsdShade

def grid(a, W, s):
    nx = int(round(a / s)); ny = int(round(W / s))
    xs = np.linspace(-a, a, 2 * nx + 1); ys = np.linspace(0, W, ny + 1)
    pts = np.array([[x, y, 0.0] for x in xs for y in ys]); idx = lambda i, j: i * (ny + 1) + j
    tri = []
    for i in range(2 * nx):
        for j in range(ny):
            A, B, C, D = idx(i, j), idx(i + 1, j), idx(i, j + 1), idx(i + 1, j + 1)
            tri += [(A, B, D), (A, D, C)]
    return pts, np.array(tri)

def fold(pts, al):
    P = pts.copy(); b = P[:, 0] > 1e-9; r = P[b, 0]; t = math.radians(al)
    P[b, 0] = r * math.cos(t); P[b, 2] = r * math.sin(t); return P

res = []
for c in cases:
    stage = Usd.Stage.CreateInMemory()
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z); UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    UsdGeom.Xform.Define(stage, "/root")
    sc = UsdPhysics.Scene.Define(stage, "/root/PhysicsScene")
    sc.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1)); sc.CreateGravityMagnitudeAttr(0.0)
    p = sc.GetPrim(); p.AddAppliedSchema("PhysxSceneAPI")
    hz = int(c.get("hz", 500))
    p.CreateAttribute("physxScene:timeStepsPerSecond", Sdf.ValueTypeNames.UInt).Set(hz)
    p.CreateAttribute("physxScene:enableGPUDynamics", Sdf.ValueTypeNames.Bool).Set(True)
    p.CreateAttribute("physxScene:solverType", Sdf.ValueTypeNames.Token).Set("TGS")
    a, W, s = c.get("a", 0.03), c.get("W", 0.03), c.get("s", 0.005)
    pts, tri = grid(a, W, s)
    rest = fold(pts, c["rest_deg"]) + [0, 0, 0.5]; init = fold(pts, c["init_deg"]) + [0, 0, 0.5]
    mesh = UsdGeom.Mesh.Define(stage, "/root/strip")
    mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(init.astype(np.float32)))
    mesh.CreateFaceVertexCountsAttr([3] * len(tri)); mesh.CreateFaceVertexIndicesAttr([int(v) for v in tri.reshape(-1)])
    prim = mesh.GetPrim()
    prim.AddAppliedSchema("OmniPhysicsDeformableBodyAPI"); prim.AddAppliedSchema("OmniPhysicsSurfaceDeformableSimAPI")
    prim.CreateAttribute("omniphysics:restShapePoints", Sdf.ValueTypeNames.Point3fArray).Set(Vt.Vec3fArray.FromNumpy(rest.astype(np.float32)))
    prim.CreateAttribute("omniphysics:restTriVtxIndices", Sdf.ValueTypeNames.Int3Array).Set([Gf.Vec3i(*map(int, t)) for t in tri])
    if c["mode"] == "rest":
        prim.CreateAttribute("omniphysics:restBendAnglesDefault", Sdf.ValueTypeNames.Token).Set("restShapeDefault")
    if c.get("dflt"):
        prim.CreateAttribute("omniphysics:restBendAnglesDefault", Sdf.ValueTypeNames.Token).Set(c["dflt"])
    if c["mode"] == "pairs":
        on = lambda v: abs(pts[v, 0]) < 1e-9
        pairs = []
        for f in range(len(tri)):
            for g in range(f + 1, len(tri)):
                sh = set(tri[f]) & set(tri[g])
                if len(sh) == 2 and all(on(v) for v in sh):
                    fa, fb = (f, g) if pts[tri[f], 0].mean() < 0 else (g, f)
                    pairs.append((fa, fb) if c.get("order", "ab") == "ab" else (fb, fa))
        prim.CreateAttribute("omniphysics:restAdjTriPairs", Sdf.ValueTypeNames.Int2Array).Set([Gf.Vec2i(*q) for q in pairs])
        prim.CreateAttribute("omniphysics:restBendAngles", Sdf.ValueTypeNames.FloatArray).Set([float(c["ang"])] * len(pairs))
    UsdPhysics.CollisionAPI.Apply(prim)
    prim.AddAppliedSchema("PhysxBaseDeformableBodyAPI")
    for k, v, t in (("solverPositionIterationCount", 64, Sdf.ValueTypeNames.UInt), ("selfCollision", False, Sdf.ValueTypeNames.Bool),
                    ("sleepThreshold", 0.0, Sdf.ValueTypeNames.Float), ("settlingThreshold", 0.0, Sdf.ValueTypeNames.Float),
                    ("settlingDamping", 0.0, Sdf.ValueTypeNames.Float), ("linearDamping", c.get("damp", 0.5), Sdf.ValueTypeNames.Float)):
        prim.CreateAttribute(f"physxDeformableBody:{k}", t).Set(v)
    mat = UsdShade.Material.Define(stage, "/root/mat"); mp = mat.GetPrim()
    mp.AddAppliedSchema("OmniPhysicsDeformableMaterialAPI"); mp.AddAppliedSchema("OmniPhysicsSurfaceDeformableMaterialAPI")
    h = c.get("h", 0.001); E = c.get("E", 1e7); nu = 0.3; D = E * h ** 3 / 12 / (1 - nu * nu)
    for k, v in (("density", 0.3 / h), ("staticFriction", .5), ("dynamicFriction", .5), ("youngsModulus", E),
                 ("poissonsRatio", nu), ("surfaceThickness", h), ("surfaceBendStiffness", D / (0.42 * h ** 3))):
        mp.CreateAttribute(f"omniphysics:{k}", Sdf.ValueTypeNames.Float).Set(float(v))
    UsdShade.MaterialBindingAPI.Apply(prim).Bind(mat, UsdShade.Tokens.weakerThanDescendants, "physics")
    UsdGeom.Xform.Define(stage, "/root/anchor")
    clampv = [int(k) for k in range(len(pts)) if pts[k, 0] <= 1e-9]
    att = stage.DefinePrim("/root/clamp_att", "OmniPhysicsVtxXformAttachment")
    att.CreateRelationship("omniphysics:src0").SetTargets([Sdf.Path("/root/strip")])
    att.CreateRelationship("omniphysics:src1").SetTargets([Sdf.Path("/root/anchor")])
    att.CreateAttribute("omniphysics:vtxIndicesSrc0", Sdf.ValueTypeNames.IntArray).Set(clampv)
    att.CreateAttribute("omniphysics:localPositionsSrc1", Sdf.ValueTypeNames.Point3fArray).Set([Gf.Vec3f(*map(float, init[k])) for k in clampv])
    att.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool).Set(True)
    sim = get_physx_simulation_interface(); sid = UsdUtils.StageCache.Get().Insert(stage).ToLongInt(); sim.attach_stage(sid)
    tip = [k for k in range(len(pts)) if abs(pts[k, 0] - a) < 1e-9]
    dt = 1.0 / hz; t = 0.0; prev = c["init_deg"]; trace = []
    for i in range(int(c.get("seconds", 2.0) * hz)):
        sim.simulate(dt, t); sim.fetch_results(); t += dt
        if i % (hz // 20) == 0:
            P = np.array(mesh.GetPointsAttr().Get()); d = P[tip].mean(0) - np.array([0, W / 2, 0.5])
            al = math.degrees(math.atan2(d[2], d[0])); al += 360 * round((prev - al) / 360); prev = al
            trace.append(round(al, 1))
    sim.detach_stage()
    r = dict(c, trace=trace, final=trace[-1]); res.append(r)
    print("CASE", c["name"], "final %.1f" % trace[-1], "trace", trace[::4], flush=True)
    json.dump(res, open(out_path, "w"), indent=1)
app.close()
