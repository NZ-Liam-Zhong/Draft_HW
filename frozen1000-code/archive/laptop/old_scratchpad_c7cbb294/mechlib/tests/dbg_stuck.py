import sys
from robosimstudio_real2sim_agent.scenefile import run_scene_file
l = run_scene_file(sys.argv[1]); sim = l.sim; m = sim.mechanisms["label_glue"]
print("after build", m.state, len(m.pins), m.bonds, m.events)
sim.run(100).sync(); print("after 100", m.state, len(m.pins), m.bonds, m.events, m.peak_force)
import numpy as np
q=sim.pipeline.state_0.particle_q.numpy(); print("label z", q[:, 2].min(), q[:, 2].max())
