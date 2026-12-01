import sys
import numpy as np
import warp as wp
import robosimstudio as rss

scene = rss.Scene(cell="void", physics=rss.MUJOCO_500HZ)
scene.add(rss.slab(name="table", at=(0, 0, -0.02), half=(0.3, 0.3, 0.02)))
scene.add(rss.box(name="printer", half=(0.1, 0.1, 0.05), at=(0, 0, 0.05), static=True))
scene.add(rss.box(name="key", half=(0.008, 0.008, 0.003), at=(0.05, 0, 0.1035), mass=0.005))
scene.add(rss.box(name="lever", half=(0.003, 0.003, 0.01), at=(-0.05, 0, 0.111), mass=0.003))
btn = scene.add(rss.button("power", "key", on="printer", travel=0.004, press_force=4.0, latch=bool(int(sys.argv[1]) if len(sys.argv) > 1 else 0)))
sw = scene.add(rss.switch("mains", "lever", on="printer", throw=0.6, flip_torque=0.05, pivot=(0, 0, -0.01)))
sim = scene.build(device="cpu")
m = sim.model
hz = int(sim.pipeline.control_hz)
labels = list(m.body_label)
kb, lb = labels.index("key"), labels.index("lever")

def push(b, w, steps):
    @wp.kernel
    def k(b: int, w: wp.array[wp.spatial_vector], body_f: wp.array[wp.spatial_vector]):
        wp.atomic_add(body_f, b, w[0])
    arr = wp.array([w], dtype=wp.spatial_vector, device=m.device)
    hook = lambda s, dt: wp.launch(k, 1, inputs=[b, arr], outputs=[s.body_f], device=m.device)
    sim.pipeline.hooks.rigid_force.append(hook); sim.pipeline.invalidate_graph()
    qs = []
    for _ in range(steps):
        sim.run(1); qs.append(sim.mechanisms["power" if b == kb else "mains"].q)
    sim.pipeline.hooks.rigid_force.remove(hook); sim.pipeline.invalidate_graph()
    return qs

sim.run(hz // 2)
print("rest", sim.mechanisms.report()["power"]["depth_m"], sim.mechanisms.report()["mains"]["angle_rad"], sim.mechanisms.states())
for F in (1.5, 2.5, 3.5, 4.2, 6.0, 1.0):
    qs = push(kb, [0, 0, -F, 0, 0, 0], hz // 2)
    print(f"F={F}: depth {qs[-1]*1e3:.3f} mm state {btn.state}")
    sim.run(hz // 2); print("   let go:", round(sim.mechanisms['power'].q * 1e3, 3), btn.state, sim.mechanisms['power'].presses)
for T in (0.03, 0.06, -0.03, -0.07):
    qs = push(lb, [0, 0, 0, 0, T, 0], hz // 2)
    sim.run(hz // 2)
    print(f"T={T}: under {qs[-1]:.3f} after {sim.mechanisms['mains'].q:.3f} state {sw.state}")
sim.reset()
print("after reset", sim.mechanisms.states(), sim.mechanisms['mains'].q, sim.pipeline.state_0.body_q.numpy()[lb])
sw.set_state("on"); sim.run(hz // 2); print("set on ->", sw.state, round(sim.mechanisms['mains'].q, 3))
print(sim.mechanisms.report()["power"])
