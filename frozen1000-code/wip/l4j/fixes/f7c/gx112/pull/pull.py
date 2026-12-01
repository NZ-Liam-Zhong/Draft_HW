"""f7c GX011112 tape-snap law, known-load pull test (variant 2 as exported by usd_export d0c795b6 / 47ced748).
A fixed-base articulation link (the flap: 0.20 x 0.12 x 0.004 m box) and a free 6 g backing (0.42 x 0.048 x 0.0012 m) on it at the
mated pose (+2.7 mm along z, restOffset 0.1 mm), joined by the D6 the exporter writes (attributes copied from the exported scene's
bottom_adhesion_near/snapped_0). Gravity off. A force (or torque) on the backing ramps 0 -> FMAX over RAMP s; we record when the
backing first moves 1 mm / 4 mm off its mated pose (4 mm = the snap's release_pos_tol: the runtime frees it) and whether PhysX broke
the joint. Expect: pull-off (+z) lets go near 12 N (break force; authored x32 for the link-joint iteration sum); shear (x, y) slides
past ~12 N (capped drive); twist about z slips past ~0.45 N m; push (-z) is carried by contact (no motion).
usage: ~/rss/isaac/bin/python pull.py SCENE_USDA OUT.json"""
import json, math, sys
import numpy as np
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
from omni.physx import get_physx_simulation_interface, get_physx_interface
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdUtils
import carb
from pxr import PhysicsSchemaTools

src = Usd.Stage.Open(sys.argv[1])
J = src.GetPrimAtPath("/root/Mechanisms/bottom_adhesion_near/snapped_0")
jattrs = {a.GetName(): (a.Get(), a.GetTypeName()) for a in J.GetAttributes() if a.HasAuthoredValue()}
jschemas = list(J.GetAppliedSchemas())
HZ = 500
CASES = [("pull_z", (0, 0, 1), 30.0, "force"), ("push_z", (0, 0, -1), 30.0, "force"), ("shear_y", (0, 1, 0), 30.0, "force"),
         ("shear_x", (1, 0, 0), 30.0, "force"), ("twist_z", (0, 0, 1), 1.5, "torque")]
RAMP = 3.0
res = []
for name, d, fmax, kind in CASES:
    st = Usd.Stage.CreateInMemory(); UsdGeom.SetStageUpAxis(st, UsdGeom.Tokens.z); UsdGeom.SetStageMetersPerUnit(st, 1.0)
    UsdGeom.Xform.Define(st, "/root")
    sc = UsdPhysics.Scene.Define(st, "/root/PhysicsScene"); sc.CreateGravityMagnitudeAttr(0.0)
    sp = sc.GetPrim(); sp.AddAppliedSchema("PhysxSceneAPI")
    sp.CreateAttribute("physxScene:timeStepsPerSecond", Sdf.ValueTypeNames.UInt).Set(HZ)
    sp.CreateAttribute("physxScene:enableGPUDynamics", Sdf.ValueTypeNames.Bool).Set(True)
    sp.CreateAttribute("physxScene:solverType", Sdf.ValueTypeNames.Token).Set("TGS")
    # flap: fixed-base articulation root link
    UsdGeom.Xform.Define(st, "/root/frame"); fr = st.GetPrimAtPath("/root/frame")
    UsdPhysics.ArticulationRootAPI.Apply(fr); fr.AddAppliedSchema("PhysxArticulationAPI")
    fr.CreateAttribute("physxArticulation:solverPositionIterationCount", Sdf.ValueTypeNames.Int).Set(32)
    fl = UsdGeom.Xform.Define(st, "/root/frame/flap"); fl.AddTranslateOp().Set(Gf.Vec3d(0, 0, 0.5))
    UsdPhysics.RigidBodyAPI.Apply(fl.GetPrim()); UsdPhysics.MassAPI.Apply(fl.GetPrim()).CreateMassAttr(0.05)
    c = UsdGeom.Cube.Define(st, "/root/frame/flap/box"); c.CreateSizeAttr(2.0); c.AddScaleOp().Set(Gf.Vec3f(0.10, 0.06, 0.002))
    UsdPhysics.CollisionAPI.Apply(c.GetPrim())
    fj = UsdPhysics.FixedJoint.Define(st, "/root/frame/anchor"); fj.CreateBody1Rel().SetTargets([Sdf.Path("/root/frame/flap")])
    fj.CreateLocalPos0Attr(Gf.Vec3f(0, 0, 0.5)); fj.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
    # backing at the mated pose: +2.7 mm (flap half 2.0 + backing half 0.6 + gap 0.1)
    z0 = 0.5 + 0.0027
    bk = UsdGeom.Xform.Define(st, "/root/backing"); bk.AddTranslateOp().Set(Gf.Vec3d(0, 0, z0))
    UsdPhysics.RigidBodyAPI.Apply(bk.GetPrim()); UsdPhysics.MassAPI.Apply(bk.GetPrim()).CreateMassAttr(0.006)
    bc = UsdGeom.Cube.Define(st, "/root/backing/box"); bc.CreateSizeAttr(2.0); bc.AddScaleOp().Set(Gf.Vec3f(0.21, 0.024, 0.0006))
    bcp = bc.GetPrim(); UsdPhysics.CollisionAPI.Apply(bcp); bcp.AddAppliedSchema("PhysxCollisionAPI")
    bcp.CreateAttribute("physxCollision:restOffset", Sdf.ValueTypeNames.Float).Set(1e-4)
    bcp.CreateAttribute("physxCollision:contactOffset", Sdf.ValueTypeNames.Float).Set(2e-3)
    # the exported D6, verbatim (bodies re-targeted; frames: flap-side frame at the mated offset)
    jp = st.DefinePrim("/root/snap", "PhysicsJoint")
    for s in jschemas:
        jp.AddAppliedSchema(s)
    for k, (v, tn) in jattrs.items():
        if k.startswith("physics:body") or k in ("physics:localPos0", "physics:localPos1"):
            continue
        a = jp.CreateAttribute(k, tn)
        a.Set(True if k == "physics:jointEnabled" else v)
    jp.CreateRelationship("physics:body0").SetTargets([Sdf.Path("/root/frame/flap")])
    jp.CreateRelationship("physics:body1").SetTargets([Sdf.Path("/root/backing")])
    jp.CreateAttribute("physics:localPos0", Sdf.ValueTypeNames.Point3f).Set(Gf.Vec3f(0, 0, 0.0027))
    jp.CreateAttribute("physics:localPos1", Sdf.ValueTypeNames.Point3f).Set(Gf.Vec3f(0, 0, 0))
    sim = get_physx_simulation_interface(); px = get_physx_interface()
    sid = UsdUtils.StageCache.Get().Insert(st).ToLongInt(); sim.attach_stage(sid); BK = PhysicsSchemaTools.sdfPathToInt(Sdf.Path('/root/backing'))
    dt = 1.0 / HZ; t = 0.0; first1 = first4 = None; hist = []
    xf = UsdGeom.Xformable(st.GetPrimAtPath("/root/backing"))
    for i in range(int((RAMP + 0.5) * HZ)):
        f = fmax * min(1.0, t / RAMP)
        v = carb.Float3(*[float(f * x) for x in d])
        if kind == "force":
            sim.apply_force_at_pos(sid, BK, v, carb.Float3(0, 0, float(z0)), "Force")
        else:  # torque about z: a couple of two opposite forces 0.2 m apart along x, along y
            fy = f / 0.2
            sim.apply_force_at_pos(sid, BK, carb.Float3(0, fy, 0), carb.Float3(0.1, 0, float(z0)), "Force")
            sim.apply_force_at_pos(sid, BK, carb.Float3(0, -fy, 0), carb.Float3(-0.1, 0, float(z0)), "Force")
        sim.simulate(dt, t); sim.fetch_results(); t += dt
        m = xf.ComputeLocalToWorldTransform(Usd.TimeCode.Default())
        p = np.array(m.ExtractTranslation()); off = p - np.array([0, 0, z0])
        rz = math.degrees(math.atan2(m[0][1], m[0][0]))
        dist = float(np.linalg.norm(off)) if kind == "force" else abs(rz) * math.pi / 180 * 0.21  # end displacement for twist
        if first1 is None and dist > 0.001: first1 = round(f, 3)
        if first4 is None and dist > 0.004: first4 = round(f, 3)
        if i % 100 == 0: hist.append([round(t, 2), round(f, 3), [round(x * 1e3, 3) for x in off], round(rz, 3)])
    en = st.GetPrimAtPath("/root/snap")
    r = {"case": name, "kind": kind, "load_at_1mm": first1, "load_at_4mm": first4, "final_off_mm": [round(x * 1e3, 3) for x in off],
         "final_rz_deg": round(rz, 3), "hist": hist[-6:]}
    res.append(r); print("CASE", json.dumps(r), flush=True)
    sim.detach_stage()
json.dump({"joint_schemas": jschemas, "joint_attrs": {k: str(v[0]) for k, v in jattrs.items()}, "cases": res}, open(sys.argv[2], "w"), indent=1)
app.close()
