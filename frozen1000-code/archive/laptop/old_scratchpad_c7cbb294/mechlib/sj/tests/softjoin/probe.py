import json, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
ns = {"__name__": "scene"}
exec(compile((HERE / "scene.py").read_text(), "scene.py", "exec"), ns)
t0 = time.time(); sim = ns["scene"].build(device="cuda"); print("built", round(time.time() - t0, 1))
M = sim.mechanisms
for m in M:
    print(m.name, m.state, len(m.pins[0].nodes) if m.pins else None, m.soft_side, m.deformable)
    print("  anchors", np.round(m.pins[0].local[:3], 4).tolist())
pq0 = sim.pipeline.state_0.particle_q.numpy().copy(); bq0 = sim.pipeline.state_0.body_q.numpy().copy()
sim.run(50)
pq1 = sim.pipeline.state_0.particle_q.numpy(); bq1 = sim.pipeline.state_0.body_q.numpy()
print("drift particles mm", float(np.abs(pq1 - pq0).max()) * 1e3, "bodies mm", float(np.abs(bq1[:, :3] - bq0[:, :3]).max()) * 1e3)
print(json.dumps({n: {k: v for k, v in r.items() if k != "events"} for n, r in M.report().items()}, indent=0, default=str))
