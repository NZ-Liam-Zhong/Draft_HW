"""Generic drop repro: rigid body <body> dropped 3 cm onto surface deformable <soft> (all other objects,
deformables and robots deactivated). Usage:
  OMNI_KIT_ACCEPT_EULA=YES ~/rss/isaac/bin/python repro_any.py <scene.usda> <body> <soft> <mode>[,<mode>] [seconds]
  modes: base | nocap (body's maxDepenetrationVelocity removed) | nobody (body sent 5 m away: the film alone)
         | restbend (film omniphysics:restBendAnglesDefault = restShapeDefault: folds keep their rest dihedrals)
         | ro<mm> (the film's restOffset = mm, contactOffset = 2*rest + 0.4 mm)
Prints penetration = (max film z under the body's footprint) - (body bottom z) at the end; > ~1 mm = through.
In memory only."""
import json, sys
scene, BODY, SOFT, mode = sys.argv[1:5]
seconds = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
from omni.physx import get_physx_interface, get_physx_simulation_interface
from pxr import Gf, Usd, UsdGeom, UsdUtils

stage = Usd.Stage.Open(scene)
for scope, keep in (("/root/Objects", BODY), ("/root/Deformables", SOFT)):
    for p in stage.GetPrimAtPath(scope).GetChildren():
        if p.GetTypeName() == ("Mesh" if scope.endswith("Deformables") else p.GetTypeName()) and str(p.GetPath()) != keep:
            p.SetActive(False)
if stage.GetPrimAtPath("/root/Robots"):
    stage.GetPrimAtPath("/root/Robots").SetActive(False)
soft, body = stage.GetPrimAtPath(SOFT), stage.GetPrimAtPath(BODY)
cache = UsdGeom.BBoxCache(0, ["default", "guide", "proxy", "render"])
lb = cache.ComputeUntransformedBound(body).ComputeAlignedRange()
half_xy = (0.5 * (lb.GetMax()[0] - lb.GetMin()[0]), 0.5 * (lb.GetMax()[1] - lb.GetMin()[1]))
zlo = lb.GetMin()[2]
pts0 = [tuple(map(float, v)) for v in soft.GetAttribute("points").Get()]
cx = sum(p[0] for p in pts0) / len(pts0); cy = sum(p[1] for p in pts0) / len(pts0)
ztop = max(p[2] for p in pts0)
body.GetAttribute("xformOp:translate").Set(Gf.Vec3d(cx, cy, ztop + 0.03 - zlo))
body.GetAttribute("xformOp:orient").Set(Gf.Quatf(1, 0, 0, 0))
modes = set(mode.split(","))
if "nocap" in modes:
    body.RemoveProperty("physxRigidBody:maxDepenetrationVelocity")
if "nobody" in modes:
    body.GetAttribute("xformOp:translate").Set(Gf.Vec3d(cx, cy + 5.0, 2.0))
if "restbend" in modes:
    from pxr import Sdf
    soft.CreateAttribute("omniphysics:restBendAnglesDefault", Sdf.ValueTypeNames.Token).Set("restShapeDefault")
for m in modes:
    if m.startswith("ro"):
        r = float(m[2:]) / 1000
        soft.GetAttribute("physxCollision:restOffset").Set(r); soft.GetAttribute("physxCollision:contactOffset").Set(2 * r + 0.0004)
physx, sim = get_physx_interface(), get_physx_simulation_interface()
sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
dt, t, tr = 1 / 960.0, 0.0, []
for i in range(int(seconds * 960) + 1):
    sim.simulate(dt, t); sim.fetch_results(); t += dt
    if i % 96 == 0:
        w = [float(v) for v in physx.get_rigidbody_transformation(BODY)["position"]]
        pts = soft.GetAttribute("points").Get()
        fx, fy = 0.8 * half_xy[0], 0.8 * half_xy[1]
        under = [p[2] for p in pts if abs(p[0] - w[0]) < fx and abs(p[1] - w[1]) < fy]
        tr.append({"t": round(t, 2), "bottom": round(w[2] + zlo, 5), "film_under_max": round(max(under), 5) if under else None,
                   "film_zmax": round(max(p[2] for p in pts), 4)})
e = tr[-1]
print("RESULT " + json.dumps({"body": BODY, "soft": SOFT, "mode": mode, "film_top0": round(ztop, 5),
      "penetration_m": round(e["film_under_max"] - e["bottom"], 5) if e["film_under_max"] else None, "trace": tr}))
app.close()
