"""Isaac check + render for a raw (non-RoboSimStudio) USD scene: the naive-Astra baseline (2026-11-11).
Usage: <isaac python> isaac_naive_check.py <scene.usda> <out_dir> [--seconds 1.5]
Same physical bars as our Isaac gate where they apply without an RSS manifest:
  opens / PhysX parses every rigid body / finite after N s / no body moves > 20 mm at rest (x1.5 relaxed).
Renders /World/EgoCamera (if present) plus a 3/4 overview, 1280x720. Writes check.json, ego.png, view_34.png."""
import argparse, json, math, os, sys

ap = argparse.ArgumentParser(); ap.add_argument("usd"); ap.add_argument("out"); ap.add_argument("--seconds", type=float, default=1.5)
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
from isaacsim import SimulationApp
app = SimulationApp({"headless": True, "width": 1280, "height": 720})
import omni.usd, omni.kit.app
from pxr import Usd, UsdGeom, UsdPhysics, Gf
res = {"usd": a.usd, "opens": False}
try:
    ok = omni.usd.get_context().open_stage(a.usd)
    for _ in range(20): omni.kit.app.get_app().update()
    st = omni.usd.get_context().get_stage()
    res["opens"] = bool(ok and st and st.GetPseudoRoot())
except Exception as e:
    res["open_error"] = repr(e)[:500]
if res["opens"]:
    xc = UsdGeom.XformCache()
    bodies = [p for p in st.Traverse() if p.HasAPI(UsdPhysics.RigidBodyAPI)]
    cols = [p for p in st.Traverse() if p.HasAPI(UsdPhysics.CollisionAPI)]
    joints = [p for p in st.Traverse() if p.IsA(UsdPhysics.Joint)]
    res.update(prims=sum(1 for _ in st.Traverse()), rigid_bodies=len(bodies), colliders=len(cols), joints=len(joints),
               physics_scene=any(p.IsA(UsdPhysics.Scene) for p in st.Traverse()), ego_camera=bool(st.GetPrimAtPath("/World/EgoCamera")))

    def pos(p):
        return Gf.Vec3d(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(Usd.TimeCode.Default()).ExtractTranslation())
    p0 = {str(b.GetPath()): pos(b) for b in bodies}
    import omni.timeline
    from omni.physx import get_physx_simulation_interface, get_physx_interface
    errs = []
    try:
        get_physx_interface().start_simulation()
        n = int(a.seconds * 60)
        for i in range(n):
            get_physx_simulation_interface().simulate(1 / 60, i / 60); get_physx_simulation_interface().fetch_results()
        get_physx_interface().update_transformations(False, True, True, True)
    except Exception as e:
        errs.append(repr(e)[:300])
    drift = {}
    for b in bodies:
        q = pos(b); d = (q - p0[str(b.GetPath())]).GetLength(); drift[str(b.GetPath())] = d if math.isfinite(d) else float("inf")
    worst = max(drift.values(), default=0.0)
    res.update(sim_errors=errs, max_rest_drift_m=worst, nonfinite=[k for k, v in drift.items() if not math.isfinite(v)],
               movers=sorted(((k, round(v, 4)) for k, v in drift.items() if v > 0.02), key=lambda x: -x[1])[:15])
    res["isaac"] = ("fail" if not bodies or errs or res["nonfinite"] else
                    "strict" if worst <= 0.02 else "relaxed" if worst <= 0.03 else "fail")
    # renders: reset to authored poses by reopening, then camera shots
    omni.usd.get_context().open_stage(a.usd)
    for _ in range(20): omni.kit.app.get_app().update()
    st = omni.usd.get_context().get_stage()
    import omni.replicator.core as rep
    from pxr import UsdLux
    if not any(p.IsA(UsdLux.BoundableLightBase) or p.IsA(UsdLux.NonboundableLightBase) for p in st.Traverse()):
        UsdLux.DomeLight.Define(st, "/World/_naive_dome").CreateIntensityAttr(1000)
    bb = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "render"]).ComputeWorldBound(st.GetPseudoRoot()).ComputeAlignedRange()
    c = bb.GetMidpoint(); r = max(bb.GetSize()) if not bb.IsEmpty() else 2.0
    r = min(r, 8.0)
    shots = [("view_34", rep.create.camera(position=(c[0] + 0.9 * r, c[1] - 0.9 * r, c[2] + 0.7 * r), look_at=tuple(c)))]
    if res["ego_camera"]:
        shots.insert(0, ("ego", "/World/EgoCamera"))
    for name, cam in shots:
        rp = rep.create.render_product(cam, (1280, 720))
        w = rep.WriterRegistry.get("BasicWriter"); w.initialize(output_dir=os.path.join(a.out, "_" + name), rgb=True); w.attach([rp])
        for _ in range(3): rep.orchestrator.step(rt_subframes=16)
        w.detach()
        import glob, shutil
        f = sorted(glob.glob(os.path.join(a.out, "_" + name, "rgb_*.png")))
        if f: shutil.copy(f[-1], os.path.join(a.out, name + ".png"))
json.dump(res, open(os.path.join(a.out, "check.json"), "w"), indent=1)
print(json.dumps({k: res.get(k) for k in ("opens", "rigid_bodies", "joints", "max_rest_drift_m", "isaac")}))
app.close()
