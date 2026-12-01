"""How far a 1 N side push and a 0.02 N m twist move the test scene's bolt, seated and threaded (RSS)."""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_rss import Hooks  # noqa: E402

spec = importlib.util.spec_from_file_location("s", Path(__file__).resolve().parent / "scene.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
sim = mod.scene.build(**({"device": sys.argv[1]} if len(sys.argv) > 1 else {}))
labels = list(sim.model.body_label)
bolt = labels.index("bolt")
m = sim.mechanisms["bolt_screw"]
hooks = Hooks(sim, bolt, 2.5e-7)
out = {}
for state in ("seated", "threaded"):
    sim.reset()
    hooks.wrench()
    sim.run(25)
    if state == "threaded":
        sim.mechanisms.set_state("bolt_screw", "threaded")
        sim.run(25)
    q0 = sim.pipeline.state_0.body_q.numpy()[bolt].copy()
    hooks.wrench(force=(1.0, 0.0, 0.0))
    sim.run(25)
    q1 = sim.pipeline.state_0.body_q.numpy()[bolt].copy()
    hooks.wrench(torque=(0.0, 0.0, -0.02))  # tightening (no crack)
    sim.run(25)
    out[state] = {"side_push_1N_moves_m": float(np.linalg.norm(q1[:2] - q0[:2])), "state": m.state,
                  "twist_0.02Nm_rad": float(m.angle) if state == "seated" else None}
print(json.dumps(out, indent=1))
