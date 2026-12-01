"""Video_3292's spiral cable (33 nodes, 2 turns, r 18-68 mm, segments=32) on MuJoCo: built shape vs nodes."""
import json, numpy as np
import robosimstudio as rss
ang=np.linspace(0,4*np.pi,33); rad=np.linspace(.018,.068,33)
nodes=tuple((.99+float(r*np.cos(a)),1.015+float(r*np.sin(a)),.0031) for a,r in zip(ang,rad))
out={}
for label, extra in (("as_scene_seg32", dict(segments=32)), ("no_segments", {})):
    sc=rss.Scene(cell="void", name="rodtest2", physics=rss.MUJOCO_500HZ)
    sc.add(rss.slab(name="floor", half=(2,2,.01), at=(1,1,-.01)))
    sc.add(rss.rod(name="cord", nodes=nodes, radius=.002, density=1100, stretch_ke=2e4, bend_ke=.002, bend_kd=.01, **extra))
    sim=sc.build(warmup=False); m=sim.model
    P=m.body_q.numpy()[:, :3]
    nd=np.array(nodes)
    d=np.array([np.min(np.linalg.norm(nd[:, :2]-p[:2], axis=1)) for p in P])
    out[label]={"bodies":int(m.body_count),"max_dist_to_nearest_node_mm":round(1000*float(d.max()),1),
                "extent_mm":[round(1000*float(np.ptp(P[:,0])),0), round(1000*float(np.ptp(P[:,1])),0)],
                "node_extent_mm":[round(1000*float(np.ptp(nd[:,0])),0), round(1000*float(np.ptp(nd[:,1])),0)]}
print(json.dumps(out))
