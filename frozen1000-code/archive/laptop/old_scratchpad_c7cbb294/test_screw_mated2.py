# Screw built 3 cm above its hole on the axis (state="loose", mated = seat on the plate): it arms, falls onto the
# axis entry and should engage (threaded). Control: the same without mated (its seat = where it was built, 3 cm up).
import sys, numpy as np, robosimstudio as rss
use_mated = sys.argv[1] == "mated"
scene = rss.Scene(cell="void", name="screw_mated_test2", physics=rss.MUJOCO_500HZ)
scene.add(rss.box(name="plate", half=(.05, .05, .01), at=(0, 0, .01), static=True))
scene.add(rss.cylinder(name="screw", radius=.003, half_height=.008, at=(0, 0, .058)))
kw = dict(mated=(0., 0., .018, 0., 0., 0., 1.)) if use_mated else {}
scene.add(rss.screw("plate_screw", "screw", "plate", pitch=.001, thread_len=.006, crack_torque=.2, axis=(0, 0, 1),
                    state="loose", **kw))
sim = scene.build(); M = sim.mechanisms
labels = [str(l) for l in sim.model.body_label]; bs = [i for i, l in enumerate(labels) if l.endswith("screw")][0]
seen = []
for k in range(60):
    sim.run(1); s = M.states().get("plate_screw"); z = float(sim.pipeline.state_0.body_q.numpy()[bs][2])
    if not seen or seen[-1][0] != s: seen.append((s, k, round(z, 4)))
print("mated" if use_mated else "no mated", "-> state changes (state, step, screw z):", seen, "| final z", round(z, 4))
