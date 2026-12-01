"""Prototype: a box's free joint swapped for a world prismatic/revolute with MuJoCo passive stiffness."""
import sys
import numpy as np
import newton
import warp as wp
import robosimstudio as rss

MODE = sys.argv[1] if len(sys.argv) > 1 else "button"
LKE = float(sys.argv[2]) if len(sys.argv) > 2 else 1e5
LKD = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0
ARM = float(sys.argv[4]) if len(sys.argv) > 4 else 0.05
DAMP = float(sys.argv[5]) if len(sys.argv) > 5 else 0.5
orig = newton.ModelBuilder.add_body
info = {}

def add_body(self, *, xform=None, label=None, **kw):
    if label != "btn":
        return orig(self, xform=xform, label=label, **kw)
    b = self.add_link(xform=xform, label=label, **kw)
    ca = {}
    if MODE == "button":
        k = 4.0 / (2 * 0.002)
        ca = {"mujoco:dof_passive_stiffness": k, "mujoco:dof_springref": -0.002}
        j = self.add_joint_prismatic(-1, b, parent_xform=xform, child_xform=wp.transform_identity(),
                                     axis=(0, 0, -1), limit_lower=0.0, limit_upper=0.004, damping=DAMP, armature=ARM,
                                     label="btn_joint", custom_attributes=ca, limit_ke=LKE, limit_kd=LKD)
    else:
        k = -0.05 / 0.3
        ca = {"mujoco:dof_passive_stiffness": k, "mujoco:dof_springref": 0.3}
        piv = wp.transform((0, 0, -0.01), wp.quat_identity())
        j = self.add_joint_revolute(-1, b, parent_xform=wp.transform_multiply(xform, piv), child_xform=piv,
                                    axis=(0, 1, 0), limit_lower=0.0, limit_upper=0.6, damping=DAMP, armature=ARM,
                                    label="btn_joint", custom_attributes=ca, limit_ke=LKE, limit_kd=LKD)
    self.add_articulation([j], label="btn_art")
    info["joint"] = j
    return b

newton.ModelBuilder.add_body = add_body
from robosimstudio.domains.rigid.entity import EntityRigid
_wiq = EntityRigid.write_initial_q
def wiq(self, builder, episode):
    if self.spec.name == "btn":
        self.coord_start = self.dof_start = -1
        mine = [i for i, bb in enumerate(builder.shape_body) if bb == self.body]
        dev = [i for i, l in enumerate(builder.shape_label) if "printer" in str(l)]
        print("filter", mine, dev)
        for x in mine:
            for y in dev:
                builder.add_shape_collision_filter_pair(x, y)
        return
    return _wiq(self, builder, episode)
EntityRigid.write_initial_q = wiq
scene = rss.Scene(cell="void", physics=rss.MUJOCO_500HZ)
scene.add(rss.slab(name="printer", at=(0, 0, 0.05), half=(0.1, 0.1, 0.05)))
if MODE == "button":
    scene.add(rss.box(name="btn", half=(0.008, 0.008, 0.003), at=(0, 0, 0.1035), mass=0.005))
else:
    scene.add(rss.box(name="btn", half=(0.003, 0.003, 0.01), at=(0, 0, 0.111), mass=0.003))
sim = scene.build(device="cpu")
m = sim.model
print("stiff", m.mujoco.dof_passive_stiffness.numpy(), "springref", m.mujoco.dof_springref.numpy())
j = info["joint"]
c = int(m.joint_q_start.numpy()[j]); d = int(m.joint_qd_start.numpy()[j])
b = list(m.body_label).index("btn")
hz = int(sim.pipeline.control_hz)
print("control hz", hz, "coord", c)

def q():
    return float(sim.pipeline.state_0.joint_q.numpy()[c])

def push(f, steps, local=(0,0,-1), at=None):
    @wp.kernel
    def k(b: int, w: wp.array[wp.spatial_vector], body_f: wp.array[wp.spatial_vector]):
        wp.atomic_add(body_f, b, w[0])
    w = wp.array([[*f, 0.0, 0.0, 0.0] if at is None else [*f, *at]], dtype=wp.spatial_vector, device=m.device)
    hook = lambda s, dt: wp.launch(k, 1, inputs=[b, w], outputs=[s.body_f], device=m.device)
    sim.pipeline.hooks.rigid_force.append(hook); sim.pipeline.invalidate_graph()
    out = []
    for _ in range(steps):
        sim.run(1); out.append(q())
    sim.pipeline.hooks.rigid_force.remove(hook); sim.pipeline.invalidate_graph()
    return out

sim.run(hz // 2)
print("rest q", q(), "pose", sim.pipeline.state_0.body_q.numpy()[b])
if MODE == "button":
    for F in (1.0, 1.9, 2.5, 3.5, 4.5, 6.0, 9.0):
        out = push((0, 0, -F), hz // 2)
        print(f"F={F}: q={out[-1]*1000:.3f} mm, min/max {min(out)*1000:.3f}/{max(out)*1000:.3f}")
        sim.run(hz // 2); print("   released q", q() * 1000)
else:
    # torque about world y
    for T in (0.02, 0.04, 0.06, 0.08):
        out = [push((0, 0, 0), hz // 2, at=(0, T, 0))[-1]]
        sim.run(hz // 2)
        print(f"T={T}: q under load {out[-1]:.3f}, after release {q():.3f}")
    for T in (-0.04, -0.06, -0.08):
        out = push((0, 0, 0), hz // 2, at=(0, T, 0))
        sim.run(hz // 2)
        print(f"T={T}: q under load {out[-1]:.3f}, after release {q():.3f}")
print("pose", sim.pipeline.state_0.body_q.numpy()[b])
