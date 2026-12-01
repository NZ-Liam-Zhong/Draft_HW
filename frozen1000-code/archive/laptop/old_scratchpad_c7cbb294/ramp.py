import sys; sys.path.insert(0, "/home/test/dev/stage3")
import proto_rss as P, numpy as np
sim = P.build("cpu"); hz = 50
bolt = list(sim.model.body_label).index("bolt"); m = sim.mechanisms["bolt_screw"]
w = P.Wrench(sim, bolt)
sim.run(hz)
for k in range(30):
    t = (0.5 + k / 24.0) * 0.02
    w.set(torque=(0, 0, t)); sim.run(1)
    print(round(t, 5), round(m.torque, 5), round(m.angle, 5), round(m.gap * 1e3, 4), m.state)
    if m.state != "seated": break
