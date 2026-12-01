"""Isaac Sim 6.2 RTX path-traced front-view renders of eval scenes, matching the eval previews' recipe:
front camera looking down ~32 deg onto the focus bounds (task bodies + table, walls/floor/room excluded), 50 mm focal,
36x27 mm aperture, 1200x900, PathTracing 32 spp + OptiX denoiser, diagnostic dome 350.
--relit adds lighting only (in the session layer, never saved): brighter dome + a sphere key light above the focus
area + a fill light at the camera. Nothing is written to the scene files.

usage: isaac_render.py <jobs.txt> <outdir>   (jobs: one line per scene: <usd_path>\t<out_name>\t<relit 0|1>)"""
import os, sys, json, time, math
from isaacsim import SimulationApp

app = SimulationApp({"headless": True, "width": 1200, "height": 900})
import carb, omni.usd, numpy as np
import omni.replicator.core as rep
from pxr import Usd, UsdGeom, UsdLux, Gf, Sdf
from PIL import Image

jobs = [l.rstrip("\n").split("\t") for l in open(sys.argv[1]) if l.strip()]
outdir = sys.argv[2]; os.makedirs(outdir, exist_ok=True)
s = carb.settings.get_settings()
for k, v in {"/rtx/rendermode": "PathTracing", "/rtx/pathtracing/spp": 32, "/rtx/pathtracing/totalSpp": 32,
             "/rtx/pathtracing/clampSpp": 32, "/rtx/pathtracing/optixDenoiser/enabled": True, "/rtx/post/aa/op": 3,
             "/omni/replicator/captureOnPlay": False}.items():
    s.set(k, v)
log = open(os.path.join(outdir, "isaac_render_log.jsonl"), "a")


def focus_bounds(stage):
    cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render])
    boxes = []
    world = stage.GetDefaultPrim() or stage.GetPseudoRoot()
    prims = []
    for p in world.GetChildren():  # packaged layout: everything sits under one scene_<n> Xform -> look one level in
        prims += list(p.GetChildren()) if p.GetName().lower().startswith("scene_") else [p]
    for p in prims:
        if not p.IsActive():
            continue
        b = cache.ComputeWorldBound(p).ComputeAlignedRange()
        if b.IsEmpty():
            continue
        lo, hi = np.array(b.GetMin()), np.array(b.GetMax())
        ext = hi - lo
        name = p.GetName().lower()
        if any(k in name for k in ("floor", "wall", "room", "ground", "booth", "ceiling", "light", "camera", "env")):
            continue
        if ext.max() > 2.5 or ext[2] > 1.3 or (ext[2] > 1.0 and min(ext[0], ext[1]) < 0.06):  # room shells, wall panels
            continue
        boxes.append((lo, hi))
    if not boxes:
        return None
    lo = np.min([b[0] for b in boxes], 0); hi = np.max([b[1] for b in boxes], 0)
    lo[2] = max(lo[2], 0.0)
    return lo, hi


def set_xform(prim, M):
    x = UsdGeom.Xformable(prim); x.ClearXformOpOrder()
    x.AddTransformOp().Set(Gf.Matrix4d(*[list(r) for r in M]))


for usd, name, relit in jobs:
    t0 = time.time(); rec = {"usd": usd, "name": name, "relit": relit == "1"}
    try:
        from isaacsim.core.utils.stage import open_stage, is_stage_loading
        open_stage(usd)
        for _ in range(20):
            app.update()
        while is_stage_loading():
            app.update()
        for _ in range(30):
            app.update()
        ctx = omni.usd.get_context()
        stage = ctx.get_stage()
        mpu = UsdGeom.GetStageMetersPerUnit(stage) or 1.0
        fb = focus_bounds(stage)
        if fb is None:
            raise RuntimeError("no focus bounds")
        lo, hi = fb
        c = (lo + hi) / 2
        diag = float(np.linalg.norm(hi - lo))
        dist = max(2.65 * diag, 1.2 / mpu)
        dirv = np.array([0.0, -0.849056603773585, 0.5283018867924528])
        pos = c + dirv * dist
        sess = stage.GetSessionLayer()
        scene_lights = [p for p in stage.Traverse() if p.IsA(UsdLux.BoundableLightBase) or p.IsA(UsdLux.NonboundableLightBase)]
        with Usd.EditContext(stage, sess):
            for p in scene_lights:  # several per-asset dome lights fight each other in RTX (black/dark renders): lighting only, session layer
                p.SetActive(False)
        rec["scene_lights_off"] = len(scene_lights)
        with Usd.EditContext(stage, sess):
            rig = "/__render_rig"
            cam = UsdGeom.Camera.Define(stage, rig + "/front")
            cam.GetFocalLengthAttr().Set(50.0); cam.GetHorizontalApertureAttr().Set(36.0); cam.GetVerticalApertureAttr().Set(27.0)
            cam.GetClippingRangeAttr().Set(Gf.Vec2f(0.001, 100.0 / mpu))
            M = [[1, 0, 0, 0], [0, 0.5283018867924528, 0.849056603773585, 0], [0, -0.849056603773585, 0.5283018867924528, 0],
                 [float(pos[0]), float(pos[1]), float(pos[2]), 1]]
            set_xform(cam.GetPrim(), M)
            dome = UsdLux.DomeLight.Define(stage, rig + "/dome")
            dome.CreateIntensityAttr(350.0 if relit != "1" else 900.0); dome.CreateColorAttr(Gf.Vec3f(0.85, 0.88, 0.92))
            if relit == "1":
                key = UsdLux.SphereLight.Define(stage, rig + "/key")
                key.CreateRadiusAttr(0.25 / mpu); key.CreateIntensityAttr(60000.0); key.CreateColorAttr(Gf.Vec3f(1.0, 0.97, 0.92))
                kp = c + np.array([0.15 * diag, -0.35 * diag, max(1.1 / mpu, (hi[2] - lo[2]) + 0.9 / mpu)])
                set_xform(key.GetPrim(), [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [float(kp[0]), float(kp[1]), float(kp[2]), 1]])
                fill = UsdLux.SphereLight.Define(stage, rig + "/fill")
                fill.CreateRadiusAttr(0.3 / mpu); fill.CreateIntensityAttr(25000.0)
                fp = c + dirv * (0.55 * dist)
                set_xform(fill.GetPrim(), [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [float(fp[0]), float(fp[1]), float(fp[2]), 1]])
                for L in (key, fill):
                    L.CreateTreatAsPointAttr(False)
        rep.settings.set_render_pathtraced(samples_per_pixel=32)
        rp = rep.create.render_product(rig + "/front", (1200, 900))
        ann = rep.AnnotatorRegistry.get_annotator("rgb"); ann.attach(rp)
        for _ in range(120):  # let textures/shaders load and the path tracer warm up before capturing
            app.update()
        img = None
        for attempt in range(6):
            rep.orchestrator.step(rt_subframes=32, delta_time=0.0)
            d = ann.get_data()
            a_ = np.asarray(d) if d is not None else None
            if d is not None and np.asarray(d).size and np.asarray(d)[..., :3].mean() > 2.0:
                img = np.asarray(d)[..., :3].astype(np.uint8); break
            for _ in range(30):
                app.update()
        if img is None:
            raise RuntimeError("render stayed black after warm-up")
        Image.fromarray(img).save(os.path.join(outdir, name + ".png"))
        rec.update(ok=True, mean=float(img.mean()), focus=[lo.tolist(), hi.tolist()], secs=round(time.time() - t0, 1))
        ann.detach(); rp.destroy()
    except Exception as e:
        import traceback; traceback.print_exc()
        rec.update(ok=False, error=f"{type(e).__name__}: {e}"[:300], secs=round(time.time() - t0, 1))
    log.write(json.dumps(rec) + "\n"); log.flush()
    print("RENDER", json.dumps(rec), flush=True)
app.close()
