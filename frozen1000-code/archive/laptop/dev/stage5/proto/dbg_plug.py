import sys; sys.path.insert(0, "tests")
import numpy as np
from test_mechanism_device_cpu import _scene, _wrench, PLUG_BREAK
from robosimstudio.core.mechanisms import relative_pose
sim = _scene().build(device="cpu"); m = sim.mechanisms["usb"]; hz = int(sim.pipeline.control_hz)
c = list(sim.model.body_label).index("charger"); p = list(sim.model.body_label).index("phone")
def show(t):
    q = sim.pipeline.state_0.body_q.numpy()
    rel = relative_pose(q[p], q[c]); print(t, m.state, m.armed, "gap", round(m.gap, 5), "ang", round(m.angle, 4), "rel-mated", np.round(rel[:3] - m.rel_pose[:3], 5))
_wrench(sim, c, (2.0 * PLUG_BREAK, 0, 0, 0, 0, 0), hz, until=lambda: m.breaks > 0); show("broke")
_wrench(sim, c, (0.3, 0, 0, 0, 0, 0), hz, until=lambda: m.gap > 0.01); show("out")
for i in range(4):
    _wrench(sim, c, (-0.3, 0, 0, 0, 0, 0), hz // 2, until=lambda: m.state == "plugged"); show("push")
print("---- trace")
sim.reset()
_wrench(sim, c, (2.0 * PLUG_BREAK, 0, 0, 0, 0, 0), hz, until=lambda: m.breaks > 0)
_wrench(sim, c, (0.3, 0, 0, 0, 0, 0), hz, until=lambda: m.gap > 0.01)
for i in range(12):
    _wrench(sim, c, (-0.3, 0, 0, 0, 0, 0), 2)
    q = sim.pipeline.state_0.body_q.numpy(); show(f"t{i}"); print("   phone", np.round(q[p][:3], 4), "charger", np.round(q[c][:3], 4))
