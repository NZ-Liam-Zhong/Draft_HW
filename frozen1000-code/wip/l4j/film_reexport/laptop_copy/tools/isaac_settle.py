"""isaac_settle.py <bundle dir> <name regex> [--seconds-max 6] [--speed 0.002] [--gpu N]   (Isaac python)
Settle the matching deformables of an exported bundle in Isaac's own PhysX and write their settled points back as the
start state (points only; restShapePoints / rest bend untouched; every other prim unchanged). The whole scene is
simulated (so the films rest on what they rest on), but only the matching films' points are written into scene.usda.
Stops when the films' max point speed stays below --speed [m/s] for 0.5 s, or at --seconds-max. Writes settle.json."""
import argparse, json, os, re, sys
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument("out_dir"); ap.add_argument("pattern")
ap.add_argument("--seconds-max", type=float, default=6.0); ap.add_argument("--speed", type=float, default=0.002)
ap.add_argument("--gpu", type=int, default=None)
a = ap.parse_args()
out = Path(a.out_dir).resolve(); man = json.loads((out / "manifest.json").read_text())
config = {"headless": True}
if a.gpu is not None:
    _vis = [x for x in os.environ.get("CUDA_VISIBLE_DEVICES", "").split(",") if x.strip()]
    os.environ["CUDA_VISIBLE_DEVICES"] = _vis[a.gpu] if a.gpu < len(_vis) else str(a.gpu)
    config.update(active_cuda_gpus=[0], physics_gpu=0, multi_gpu=False)
from isaacsim import SimulationApp
app = SimulationApp(config)
rep = {}
try:
    import numpy as np
    from omni.physx import get_physx_simulation_interface
    from pxr import Usd, UsdUtils, Vt
    sim = get_physx_simulation_interface()
    path = str(out / man["stage"])
    # simulate a COPY: PhysX writes every simulated prim back into the open layer, and a second Usd.Stage.Open of the
    # same file shares that layer -- saving it wrote the whole simulated scene (2026-11-14 bec580c8 94408acd)
    import shutil
    sim_path = str(out / ("_settle_sim_" + man["stage"])); shutil.copyfile(path, sim_path)
    stage = Usd.Stage.Open(sim_path)
    rx = re.compile(a.pattern)
    films = [p for p in stage.Traverse() if "OmniPhysicsDeformableBodyAPI" in p.GetAppliedSchemas()
             and p.GetAttribute("points") and rx.search(p.GetName())]
    rep["films"] = [str(p.GetPath()) for p in films]
    pts = lambda: {str(p.GetPath()): np.array(p.GetAttribute("points").Get(), dtype=np.float64) for p in films}
    p0 = pts()
    sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
    hz = float(man.get("physics_hz") or 120); dt, t = 1.0 / hz, 0.0
    prev, quiet, hist = p0, 0.0, []
    for i in range(int(a.seconds_max * hz)):
        sim.simulate(dt, t); sim.fetch_results(); t += dt
        if (i + 1) % max(1, int(0.1 * hz)) == 0:
            cur = pts()
            v = max(float(np.linalg.norm(cur[k] - prev[k], axis=1).max()) for k in cur) / 0.1
            hist.append((round(t, 2), round(v, 5))); prev = cur
            quiet = quiet + 0.1 if v < a.speed else 0.0
            if quiet >= 0.5:
                break
    p1 = pts()
    rep["t_s"] = round(t, 2); rep["speed_hist"] = hist; rep["settled"] = quiet >= 0.5
    rep["moved_mm"] = {k.rsplit("/", 1)[-1]: round(1000 * float(np.linalg.norm(p1[k] - p0[k], axis=1).max()), 1) for k in p1}
    sim.detach_stage()
    # write the settled points into a fresh open of the file (points only)
    st2 = Usd.Stage.Open(path)
    assert st2.GetRootLayer() is not stage.GetRootLayer()
    for k, v in p1.items():
        st2.GetPrimAtPath(k).GetAttribute("points").Set(Vt.Vec3fArray.FromNumpy(v.astype(np.float32)))
    st2.GetRootLayer().Save()
    rep["written"] = len(p1)
    os.remove(sim_path)
except Exception as e:  # noqa: BLE001
    import traceback; traceback.print_exc(); rep["error"] = f"{type(e).__name__}: {e}"
finally:
    (out / "settle.json").write_text(json.dumps(rep, indent=1)); print(json.dumps({k: rep.get(k) for k in ("t_s", "settled", "moved_mm", "error")}))
    app.close()
