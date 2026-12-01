"""Does a rod routed to MuJoCo follow nodes=? Build an arc cable on MuJoCo and on VBD, compare body/particle positions."""
import sys, json, numpy as np
from dataclasses import replace
import robosimstudio as rss
ang = np.linspace(0, np.pi, 12)
nodes = tuple((0.4 + 0.1*np.cos(a), 0.1*np.sin(a), 0.003) for a in ang)
res = {}
for label in ("mujoco", "vbd"):
    sc = rss.Scene(cell="void", name=f"rodtest_{label}", physics=rss.MUJOCO_500HZ)
    sc.add(rss.slab(name="floor", half=(1, 1, .01), at=(0, 0, -.01)))
    sc.add(rss.rod(name="cord", nodes=nodes, radius=.002, segments=24, density=1100, stretch_ke=2e4, bend_ke=.002))
    if label == "vbd":
        sc.physics = sc.physics.with_backend("rod", rss.backend("vbd"))
    sim = sc.build(warmup=False)
    m = sim.model
    st = sim.state if hasattr(sim, "state") else None
    q = None
    try:
        bq = m.body_q.numpy(); q = bq[:, :3]
    except Exception:
        pass
    pts = None
    if m.particle_count:
        pts = m.particle_q.numpy()
    P = pts if (pts is not None and len(pts)) else q
    # distance of each built point to the arc (radius 0.1 about (0.4,0))
    d = np.abs(np.hypot(P[:, 0]-0.4, P[:, 1]) - 0.1) if P is not None else None
    res[label] = {"n": None if P is None else len(P), "bodies": int(m.body_count), "particles": int(m.particle_count),
                  "max_off_arc_mm": None if d is None else round(1000*float(d.max()), 1),
                  "x_span": None if P is None else [round(float(P[:,0].min()),3), round(float(P[:,0].max()),3)],
                  "y_span": None if P is None else [round(float(P[:,1].min()),3), round(float(P[:,1].max()),3)]}
print(json.dumps(res))
