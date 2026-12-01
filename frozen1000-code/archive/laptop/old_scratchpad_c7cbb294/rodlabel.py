import numpy as np, robosimstudio as rss
sc=rss.Scene(cell="void", name="lbl", physics=rss.MUJOCO_500HZ)
sc.add(rss.slab(name="floor", half=(1,1,.01), at=(0,0,-.01)))
sc.add(rss.rod(name="cordA", nodes=((0,0,.003),(.05,0,.003),(.1,.02,.003)), radius=.002))
sim=sc.build(warmup=False); m=sim.model
for a in ("body_key","body_label","body_name"):
    v=getattr(m,a,None)
    if v is not None: print(a, list(v)[:6])
print([x for x in dir(sim) if not x.startswith("_")][:60])
