import sys, numpy as np
sys.path.insert(0, "/home/test/rss/robosimstudio")
from tests.test_mechanism_seal_cpu import _scene
sim = _scene().build(device="cpu")
hz = int(sim.pipeline.control_hz)
glue = sim.mechanisms["glue"]; seal = sim.mechanisms["zip"]
print("bonds0", glue.bonds, flush=True)
sim.reset()
for i in range(hz):
    sim.run(1)
    if i < 6 or i % 10 == 0:
        print("STEP", i, glue.state, glue.bonds, seal.state, "block z", round(float(np.asarray(sim["block"].pose)[2]), 5), flush=True)
