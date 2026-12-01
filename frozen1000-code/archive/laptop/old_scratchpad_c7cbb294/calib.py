import numpy as np, warp as wp
import robosimstudio as rss

@wp.kernel
def push(body: int, f: wp.array[wp.spatial_vector], body_f: wp.array[wp.spatial_vector]):
    wp.atomic_add(body_f, body, f[0])

for mass in (0.05, 0.5):
    s = rss.Scene(cell="void", physics=rss.MUJOCO_500HZ)
    s.add(rss.slab(name="beam", at=(0,0,0.5), half=(0.1,0.1,0.01)))
    s.add(rss.box(name="lid", half=(0.05,0.05,0.005), at=(0,0,0.3), mass=mass))
    s.add(rss.join("j", "beam", "lid"))
    sim = s.build()
    m = sim.mechanisms["j"]
    f = wp.zeros(1, dtype=wp.spatial_vector, device=sim.model.device)
    sim.pipeline.hooks.rigid_force.append(lambda st, dt: wp.launch(push, 1, inputs=[0, f], outputs=[st.body_f], device=sim.model.device))
    sim.pipeline.invalidate_graph()
    for F, T in ((0,0),(5,0),(-5,0),(20,0),(0,0.05),(0,0.5)):
        f.assign(np.array([[0,0,F, 0,0,T]],dtype=np.float32))
        sim.run(100)
        load = abs(F - mass*9.81)
        print(f"m={mass} F={F} T={T}: est F={m.force:.3f} (true {np.hypot(load, 0):.3f}) est T={m.torque:.4f} (true {T}) gap={m.gap*1e3:.3f}mm ang={m.angle:.5f}")
