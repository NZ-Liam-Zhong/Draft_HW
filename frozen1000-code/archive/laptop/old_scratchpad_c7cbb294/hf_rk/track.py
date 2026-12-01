"""track.py TWIN STEPS NAME... : build the twin as the exporter does, then print body poses of the named bodies
(labels containing NAME) every 10 steps (hand-fix probe; writes nothing)."""
import os, sys, types
from pathlib import Path
import numpy as np
twin = Path(sys.argv[1]).resolve(); steps = int(sys.argv[2]); names = sys.argv[3:]
sys.path.insert(0, str(twin)); os.chdir(twin); sys.modules.setdefault("scene", types.ModuleType("scene")); (twin / "run").mkdir(exist_ok=True)
from robosimstudio_real2sim_agent.scenefile import run_scene_file
sim = run_scene_file(twin / "scene.py").sim
m = sim.pipeline.model
labels = [str(l) for l in (getattr(m, "body_label", None) or getattr(m, "body_key", []) or [])]
idx = [(i, l) for i, l in enumerate(labels) if any(n in l for n in names)]
print("tracking", idx, flush=True)
b0 = m.body_q.numpy()
def show(t):
    q = sim.pipeline.state_0.body_q.numpy()
    print(t, [(l.split("/")[-2] + "/" + l.split("/")[-1], np.round(q[i, :3], 4).tolist(), round(float(np.linalg.norm(q[i, :3] - b0[i, :3])), 4)) for i, l in idx], flush=True)
show("after scene build+settle")
for k in range(0, steps, 10):
    sim.run(10).sync(); show(f"+{k+10}")
