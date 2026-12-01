import sys, math; sys.path.insert(0, "tests")
import numpy as np
import test_mechanism_device_cpu as T
sim = T._scene().build(device="cpu"); m = sim.mechanisms["usb"]; hz = int(sim.pipeline.control_hz)
c = list(sim.model.body_label).index("charger")
home = sim.pipeline.state_0.body_q.numpy()[c, :3].astype(float)
T._hold(sim, c, home + np.array((0.03, 0, 0)), hz, stiffness=300.0, mass=T.PLUG_MASS)
print("out", m.state, m.breaks)
path = [(0.03, 0.0), (0.005, 0.0), (-0.001, 0.0)]
import itertools
for (x0, y0), (x1, y1) in itertools.pairwise(path):
    n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 0.02 * hz))
    for k in range(1, n + 1):
        f = k / n
        target = home + np.array((x0 + f * (x1 - x0), y0 + f * (y1 - y0), 0.0))
        T._hold(sim, c, target, 1, stiffness=300.0, mass=T.PLUG_MASS)
        if m.snaps or m.state == "plugged" or k % 5 == 0:
            print(round(target[0]-home[0], 4), m.state, m.snaps, m.breaks, round(m.gap, 5), round(m.force, 3), m.zip_in)
for i in range(15):
    T._hold(sim, c, target, 1, stiffness=300.0, mass=T.PLUG_MASS); print("hold", m.state, m.breaks, round(m.gap, 5), round(m.force, 3), m.zip_in)
