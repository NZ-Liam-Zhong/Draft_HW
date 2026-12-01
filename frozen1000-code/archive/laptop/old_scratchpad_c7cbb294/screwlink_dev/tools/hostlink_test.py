"""hostlink_test.py <enclosure.usda> : a screw whose HOST is a link, on a hinged cover started open (q=-0.6 rad).

case "link_part": the asset's own terminal_screw_0 link (on its revolute) screwed into the cover link (part and host
both links; the part is cut loose and rides the cover).  case "free_part": a free 3 g cylinder built on the opened
cover, screwed into the cover.  Each: seated, 1.5 s at rest -> state, the screw's motion relative to the cover,
the cover's hinge angle, and whether the screw stands where the opened cover puts it (not the closed one)."""
import json, math, sys
import numpy as np
import robosimstudio as rss
from robosimstudio.core.mechanisms import relative_pose
from robosimstudio.core.math import compose_xforms
ASSET = sys.argv[1]; Q = -0.6
I7 = np.r_[0, 0, 0, 0, 0, 0, 1.0]
def base_scene(name):
    sc = rss.Scene(cell="void", name=name, physics=rss.MUJOCO_500HZ)
    sc.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.3, 0.3, 0.02)))
    sc.add(rss.articulated(name="enclosure", asset=ASSET, at=(0.0, 0.0, 0.0), fixed_base=False,
                           joints=(rss.JointSpec(name="cover_hinge", q=Q, friction=0.5, damping=0.05, target_ke=0, target_kd=0),)))
    return sc
def body(sim, leaf):
    labels = [str(l) for l in sim.model.body_label]
    return next(i for i, l in enumerate(labels) if l.split("/")[-1] == leaf)
def hinge(sim):
    e = next(e for e in sim.scene_entities if getattr(e, "name", "") == "enclosure") if hasattr(sim, "scene_entities") else None
    return None
def run(sim, name, part_leaf, extra=None):
    m = sim.mechanisms[name]; c = body(sim, "terminal_cover"); b = m.body_b
    q0 = sim.pipeline.state_0.body_q.numpy().copy()
    r0 = relative_pose(q0[c], q0[b])
    sim.run(int(1.5 * sim.pipeline.control_hz))
    q1 = sim.pipeline.state_0.body_q.numpy()
    r1 = relative_pose(q1[c], q1[b])
    d = dict(case=name, state=m.state, events=[list(e) for e in m.events], finite=bool(np.isfinite(q1).all()),
             screw_rel_cover_moved_mm=round(1e3 * float(np.linalg.norm(r1[:3] - r0[:3])), 3),
             screw_rel_cover_rot=round(2 * math.acos(min(1.0, abs(float(np.dot(r1[3:7], r0[3:7]))))), 4),
             screw_world_moved_mm=round(1e3 * float(np.linalg.norm(q1[b][:3] - q0[b][:3])), 3),
             cover_world_moved_mm=round(1e3 * float(np.linalg.norm(q1[c][:3] - q0[c][:3])), 3))
    if extra: d.update(extra)
    print(json.dumps(d), flush=True)
# 1. part and host both links
sc = base_scene("hostlink_a")
sc.add(rss.screw("s_link", "enclosure/terminal_screw_0", "enclosure/terminal_cover", pitch=0.0008, thread_len=0.004,
                 crack_torque=0.2, break_force=2.0, axis=(0, 0, 1) if False else None, state="seated"))
try:
    sim = sc.build()
    run(sim, "s_link", "terminal_screw_0")
except Exception as e:
    print(json.dumps(dict(case="s_link", error=f"{type(e).__name__}: {str(e)[:300]}")))
# 2. a free cylinder built on the OPENED cover, screwed into it
probe = base_scene("hostlink_probe"); simp = probe.build(); c = body(simp, "terminal_cover")
cover = simp.pipeline.state_0.body_q.numpy()[c].astype(np.float64)
local = np.r_[0.0, 0.0, 0.012, 0, 0, 0, 1.0]   # 12 mm out along the cover's own z
at = compose_xforms(cover, local)
del simp
sc = base_scene("hostlink_b")
sc.add(rss.cylinder(name="bolt", radius=0.002, half_height=0.004, at=tuple(float(v) for v in at[:3]), quat=tuple(float(v) for v in at[3:7]), mass=0.003))
sc.add(rss.screw("s_free", "bolt", "enclosure/terminal_cover", pitch=0.0008, thread_len=0.004, crack_torque=0.2, break_force=2.0, state="seated"))
try:
    sim = sc.build()
    b = body(sim, "bolt"); q = sim.pipeline.state_0.body_q.numpy()
    run(sim, "s_free", "bolt", extra=dict(bolt_built_off_open_cover_mm=round(1e3 * float(np.linalg.norm(q[b][:3] - at[:3])), 3)))
except Exception as e:
    print(json.dumps(dict(case="s_free", error=f"{type(e).__name__}: {str(e)[:300]}")))
print("HOSTLINK_DONE")
