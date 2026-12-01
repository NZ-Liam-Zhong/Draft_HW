import sys, os, numpy as np
os.chdir(sys.argv[1]); sys.path.insert(0, sys.argv[1])
from robosimstudio_real2sim_agent.scenefile import run_scene_file
sim = run_scene_file("scene.py").sim
sim.run(100).sync()               # same settle as the export
labels = list(sim.model.body_label)
q0 = np.asarray(sim._body_q()).copy()
dt = sim.scene.pipeline.sim_dt
ctrl_dt = getattr(sim.scene.pipeline, "control_dt", None) or getattr(sim, "control_dt", None)
steps = 100  # ~ the same horizon if control at 100 Hz; report time explicitly
sim.run(steps).sync()
t = sim.time() if callable(getattr(sim, "time", None)) else None
q1 = np.asarray(sim._body_q())
d = np.linalg.norm(q1[:, :3] - q0[:, :3], axis=1)
for i in np.argsort(-d)[:4]:
    print(f"ORIGINAL RSS drift {labels[i].split('/')[-1]}: {d[i]:.4f} m")
print("sim_dt", dt, "sim time now", t)
