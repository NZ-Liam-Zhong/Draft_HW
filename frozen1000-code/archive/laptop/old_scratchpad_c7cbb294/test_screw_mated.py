# A screw built lying apart (state="loose", mated=its seat on the plate): does it take its seat from mated,
# arm, engage when put on the hole axis at the thread entry, and thread in when turned?
import numpy as np, warp as wp, robosimstudio as rss, math
scene = rss.Scene(cell="void", name="screw_mated_test", physics=rss.MUJOCO_500HZ)
scene.add(rss.box(name="plate", half=(.05, .05, .01), at=(0, 0, .01), static=True))
scene.add(rss.cylinder(name="screw", radius=.003, half_height=.008, at=(.2, 0, .003), quat=(0, .7071068, 0, .7071068)))
SEAT = (0., 0., .018, 0., 0., 0., 1.)   # screw centre 8 mm above the plate's top face centre... in plate frame
scene.add(rss.screw("plate_screw", "screw", "plate", pitch=.001, thread_len=.006, crack_torque=.2, axis=(0, 0, 1),
                    state="loose", mated=SEAT))
sim = scene.build(); M = sim.mechanisms
m = [x for x in M.items.values()][0] if hasattr(M, "items") else None
print("seat (rel_pose) taken from mated:", np.round(m.rel_pose, 4).tolist() if m is not None else "?")
labels = [str(l) for l in sim.model.body_label]; bs = [i for i, l in enumerate(labels) if l.split("/")[-1] == "screw" or l == "screw"][0]
bp = [i for i, l in enumerate(labels) if "plate" in l]
st = lambda: M.states().get("plate_screw")
sim.run(30); print("lying apart after 30 steps:", st())
def put(z_out, turn):
    q = sim.pipeline.state_0.body_q.numpy()
    half = turn / 2.0
    q[bs] = [0., 0., .02 + .018 - .01 + z_out, 0., 0., math.sin(half), math.cos(half)]  # plate centre z=.01 -> seat z=.028
    sim.pipeline.state_0.body_q.assign(q)
    qd = sim.pipeline.state_0.body_qd.numpy(); qd[bs] = 0; sim.pipeline.state_0.body_qd.assign(qd)
put(.004, 0.0); sim.run(1); print("placed on axis 4 mm out:", st())
# turn it in: tightening = turning so travel drops (pitch 1 mm/rev -> 4 mm = 4 turns); write the twist step by step
for k in range(1, 81):
    put(max(.004 - .001 * (k / 20.0), 0.0), -2 * math.pi * k / 20.0)
    sim.run(1)
print("after turning 4 turns in:", st())
sim.run(60); print("1 s later:", st())
