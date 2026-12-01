"""Trace each deformable's centroid and bounding box over 2 s in Isaac PhysX."""
import json, math, os, sys
from pathlib import Path
out = Path(sys.argv[1]); os.environ["CUDA_VISIBLE_DEVICES"] = sys.argv[2] if len(sys.argv) > 2 else "1"
from isaacsim import SimulationApp
app = SimulationApp({"headless": True, "active_cuda_gpus": [0], "physics_gpu": 0, "multi_gpu": False})
from omni.physx import get_physx_simulation_interface
from pxr import Usd, UsdUtils
import numpy as np
sim = get_physx_simulation_interface()
stage = Usd.Stage.Open(str(out / "scene.usda"))
defs = [p for p in stage.Traverse() if "OmniPhysicsDeformableBodyAPI" in p.GetAppliedSchemas()]
sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
hz = json.loads((out / "manifest.json").read_text()).get("physics_hz") or 120
def snap(t):
    for p in defs:
        a = np.array(p.GetAttribute("points").Get(), float)
        print(f"t={t:4.2f} {p.GetName():8s} centroid {np.round(a.mean(0),3)} zmin {a[:,2].min():.3f} zmax {a[:,2].max():.3f} xy-extent {np.round(a[:,:2].max(0)-a[:,:2].min(0),3)}", flush=True)
snap(0.0)
t = 0.0
for i in range(int(2.0 * hz)):
    sim.simulate(1.0 / hz, t); sim.fetch_results(); t += 1.0 / hz
    if i in (0, 2, 10, int(0.5*hz), int(hz), int(2*hz) - 1): snap(t)
sim.detach_stage(); app.close()
