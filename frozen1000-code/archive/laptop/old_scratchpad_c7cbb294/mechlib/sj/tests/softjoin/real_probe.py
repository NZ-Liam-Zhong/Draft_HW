"""Build a twin (dev copy first) and report where a soft part lies against a rigid one.
usage: real_probe.py <twin dir> <soft entity> <rigid entity>"""
import json, sys, time
from pathlib import Path
import numpy as np
tw = Path(sys.argv[1]).resolve(); soft, rigid = sys.argv[2], sys.argv[3]
sys.path.insert(0, str(tw))
ns = {"__name__": "scene", "__file__": str(tw / "scene.py")}
exec(compile((tw / "scene.py").read_text(), str(tw / "scene.py"), "exec"), ns)
t0 = time.time(); sim = ns["scene"].build(device="cuda"); print("built", round(time.time() - t0, 1))
from robosimstudio.scene.mechanisms import nearest_on_body
from robosimstudio.core.math import quat_to_mat
h = sim.scene.handles.deformables[soft]
parts = np.asarray(h.particles)
labels = list(sim.model.body_label)
b = next(i for i, l in enumerate(labels) if l.split("/")[-1] == rigid)
bq = sim.pipeline.state_0.body_q.numpy()[b].astype(float)
q = sim.pipeline.state_0.particle_q.numpy()[parts].astype(float)
loc = (q - bq[:3]) @ quat_to_mat(bq[3:7])
_, _, d = nearest_on_body(sim.model, b, loc)
print("nodes", len(parts), "first3 dist mm", np.round(d[:3] * 1e3, 2).tolist(), "last3", np.round(d[-3:] * 1e3, 2).tolist(),
      "min", round(float(d.min()) * 1e3, 2), "at", int(np.argmin(d)), "within 5mm", int((d < 0.005).sum()))
print("first node", np.round(q[0], 4).tolist(), "last", np.round(q[-1], 4).tolist(), "body", np.round(bq[:3], 4).tolist())
print("radius", getattr(getattr(getattr(sim.scene, "handles", None), "deformables", {}).get(soft), "tube_radius", None))
