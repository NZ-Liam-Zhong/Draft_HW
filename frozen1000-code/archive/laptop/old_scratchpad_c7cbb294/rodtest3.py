"""Spiral cable on MuJoCo vs VBD: shape after the settle and after 1 s of stepping (does it uncoil?)."""
import json, numpy as np
import robosimstudio as rss
ang=np.linspace(0,4*np.pi,33); rad=np.linspace(.018,.068,33)
nodes=tuple((.99+float(r*np.cos(a)),1.015+float(r*np.sin(a)),.0031) for a,r in zip(ang,rad))
out={}
for label in ("mujoco","vbd"):
    sc=rss.Scene(cell="void", name="rodtest3", physics=rss.MUJOCO_500HZ)
    sc.add(rss.slab(name="floor", half=(2,2,.01), at=(1,1,-.01)))
    sc.add(rss.rod(name="cord", nodes=nodes, radius=.002, density=1100, stretch_ke=2e4, bend_ke=.002, bend_kd=.01))
    if label=="vbd": sc.physics=sc.physics.with_backend("rod", rss.backend("vbd"))
    sim=sc.build()
    def pts():
        s=getattr(sim,"state",None) or getattr(sim,"state_0",None)
        try: return s.body_q.numpy()[:, :3] if sim.model.body_count else s.particle_q.numpy()
        except Exception: return sim.model.body_q.numpy()[:, :3]
    def ext(P): return [round(1000*float(np.ptp(P[:,0]))), round(1000*float(np.ptp(P[:,1])))]
    P0=pts(); r={"after_settle_extent_mm":ext(P0)}
    try:
        for _ in range(500): sim.step()
        P1=pts(); r["after_1s_extent_mm"]=ext(P1); r["max_move_mm"]=round(1000*float(np.linalg.norm(P1-P0,axis=1).max()),1)
    except Exception as e:
        r["step_error"]=f"{type(e).__name__}: {e}"[:200]
    out[label]=r
print(json.dumps({"node_extent_mm":[124,111], **out}))
