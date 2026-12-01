import time, numpy as np
import robosimstudio as rss
t=time.time()
s = rss.Scene(cell="void", physics=rss.MUJOCO_500HZ)
s.add(rss.slab(name="table", at=(0,0,-0.02), half=(0.3,0.3,0.02)))
s.add(rss.box(name="case", half=(0.05,0.05,0.03), at=(0,0,0.03)))
s.add(rss.box(name="lid", half=(0.05,0.05,0.005), at=(0,0,0.065), mass=0.05))
sim = s.build()
c = sim.scene
print(time.time()-t, sim.platform)
for e in c.entities:
    print(e.name, type(e).__name__, e.owned_bodies(), getattr(e,'domain',None))
m=sim.model
print(m.body_label, m.joint_type.numpy(), m.joint_parent.numpy(), m.joint_child.numpy(), m.body_mass.numpy(), m.body_flags.numpy())
print(c.program.summary())
