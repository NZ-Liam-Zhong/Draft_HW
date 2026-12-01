import importlib.util, os, sys
import numpy as np
sys.path.insert(0, os.path.expanduser("~/rss/dev/stage4/test_scene"))
import verify_rss as v
sim = v.load_scene().build()
seal = sim.mechanisms["zip"]
tops = [p.body_b for p in seal.points]; bots = [p.body_a for p in seal.points]
KP = float(os.environ.get("KP", "200"))
hands = v.Hands(sim, tops + bots, kp=KP)
print("kd", hands.kd, "mass", sim.model.body_mass.numpy()[tops], flush=True)
q = lambda: sim.pipeline.state_0.body_q.numpy().astype(float)
home = q()[:, :3].copy()
if os.environ.get("HOLD", "1") == "1":
    hands.hold({b: home[b] for b in tops + bots})
for k in range(10):
    sim.run(1)
    qd = sim.pipeline.state_0.body_qd.numpy()
    print(k, "dz mm", ((q()[tops + bots, 2] - home[tops + bots, 2]) * 1000).round(4).tolist(), "v", np.abs(qd[tops + bots]).max(axis=1).round(4).tolist(), seal.state, flush=True)
