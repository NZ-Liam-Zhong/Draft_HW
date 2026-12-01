"""hostlink_dbg.py <enclosure.usda> : where the cover, the cut-loose screw and the free bolt stand at t=0 against what
each screw's seat wants (pose error of the seated row), before any step."""
import json, math, sys
import numpy as np
import robosimstudio as rss
from robosimstudio.core.mechanisms import relative_pose, pose_error
from robosimstudio.core.math import compose_xforms
ASSET = sys.argv[1]; Q = -0.6
def base_scene(name, q=Q):
    sc = rss.Scene(cell="void", name=name, physics=rss.MUJOCO_500HZ)
    sc.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.3, 0.3, 0.02)))
    sc.add(rss.articulated(name="enclosure", asset=ASSET, at=(0.0, 0.0, 0.0), fixed_base=False,
                           joints=(rss.JointSpec(name="cover_hinge", q=q, friction=0.5, damping=0.05, target_ke=0, target_kd=0),)))
    return sc
def body(sim, leaf):
    return next(i for i, l in enumerate(map(str, sim.model.body_label)) if l.split("/")[-1] == leaf)
for q in (0.0, Q):
    sc = base_scene(f"dbg_{q}", q)
    sc.add(rss.screw("s_link", "enclosure/terminal_screw_0", "enclosure/terminal_cover", pitch=0.0008, thread_len=0.004,
                     crack_torque=0.2, break_force=2.0, state="seated"))
    sim = sc.build(); m = sim.mechanisms["s_link"]
    st = sim.pipeline.state_0.body_q.numpy(); c = body(sim, "terminal_cover"); b = m.body_b
    rel = relative_pose(st[c], st[b]); gap, ang = pose_error(rel, np.asarray(m.rel_pose))
    jq = sim.pipeline.state_0.joint_q.numpy()
    print(json.dumps(dict(q=q, cover=np.round(st[c], 4).tolist(), screw=np.round(st[b], 4).tolist(),
                          seat_gap_mm=round(1e3 * gap, 3), seat_ang=round(ang, 4), body_a=m.body_a, cover_body=c)), flush=True)
    sim.run(1)
    print(json.dumps(dict(q=q, after1=m.state, force=round(float(m.force), 3), events=[list(e) for e in m.events])), flush=True)
print("DBG_DONE")
