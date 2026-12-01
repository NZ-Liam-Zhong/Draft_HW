import sys; sys.path.insert(0, "tests")
import numpy as np
from test_mechanism_device_cpu import _scene, _wrench, _hold, PLUG_BREAK, PLUG_MASS
from robosimstudio.core.mechanisms import relative_pose
sim = _scene().build(device="cpu"); m = sim.mechanisms["usb"]; hz = int(sim.pipeline.control_hz)
c = list(sim.model.body_label).index("charger"); p = list(sim.model.body_label).index("laptop")
def show(t):
    q = sim.pipeline.state_0.body_q.numpy()
    rel = relative_pose(q[p], q[c]); print(t, m.state, m.armed, "gap", round(m.gap, 5), "ang", round(m.angle, 4), "rel-mated", np.round(rel[:3] - m.rel_pose[:3], 5), "laptop", np.round(q[p][:3],4))
home = sim.pipeline.state_0.body_q.numpy()[c, :3].astype(float)
_hold(sim, c, home + np.array((0.03, 0, 0)), hz, stiffness=300.0, mass=PLUG_MASS); show("out")
for i in range(5):
    _hold(sim, c, home - np.array((0.001, 0, 0)), hz // 5, stiffness=300.0, mass=PLUG_MASS); show("in")
_hold(sim, c, home + np.array((0.0, 0.0025, 0)), hz, stiffness=300.0, mass=PLUG_MASS); show("side")
for i in range(5):
    _hold(sim, c, home - np.array((0.001, 0, 0)), hz // 5, stiffness=300.0, mass=PLUG_MASS); show("in2")
