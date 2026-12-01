import sys; sys.path.insert(0, "/home/test/dev/stage5/test_scene")
import numpy as np
from verify_rss import load_scene, Hands
sim = load_scene().build(device="cpu"); hz = int(sim.pipeline.control_hz)
labels = list(sim.model.body_label); fb = labels.index("flex_head"); ch = labels.index("charger")
flex = sim.mechanisms["flex"]
print("mass", sim.model.body_mass.numpy()[fb], "body_a", flex.body_a, flex.body_b, fb, "mass/inertia", flex.mass, flex.inertia)
h = Hands(sim)
home = sim.pipeline.state_0.body_q.numpy()[fb, :3].astype(float)
for st in (50.0, 150.0, 1500.0):
    h.hold(fb, home + (0, 0, 0.015), stiffness=st)
    for i in range(5):
        sim.run(10); print(st, i, flex.state, round(flex.force, 4), np.round(sim.pipeline.state_0.body_q.numpy()[fb, :3], 5))
    if flex.state != "plugged": break
