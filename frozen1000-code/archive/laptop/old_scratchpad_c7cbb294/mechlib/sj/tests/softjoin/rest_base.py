"""Rest drift of a twin's deformable over 100 control steps (no edits): which nodes move, how far.
usage: rest_base.py <twin dir> <soft entity>"""
import json, sys, time
from pathlib import Path
import numpy as np
tw = Path(sys.argv[1]).resolve(); soft = sys.argv[2]
sys.path.insert(0, str(tw))
ns = {"__name__": "scene", "__file__": str(tw / "scene.py")}
exec(compile((tw / "scene.py").read_text(), str(tw / "scene.py"), "exec"), ns)
sim = ns["scene"].build(device="cuda")
parts = np.asarray(sim.scene.handles.deformables[soft].particles)
p0 = sim.pipeline.state_0.particle_q.numpy()[parts].astype(float)
sim.run(100)
d = np.linalg.norm(sim.pipeline.state_0.particle_q.numpy()[parts] - p0, axis=1)
print("REST", json.dumps({"max_mm": float(d.max()) * 1e3, "argmax": int(d.argmax()), "of": len(parts),
      "last5_mm": np.round(d[-5:] * 1e3, 3).tolist(), "centroid_mm": float(np.linalg.norm(
      sim.pipeline.state_0.particle_q.numpy()[parts].mean(0) - p0.mean(0))) * 1e3}))
