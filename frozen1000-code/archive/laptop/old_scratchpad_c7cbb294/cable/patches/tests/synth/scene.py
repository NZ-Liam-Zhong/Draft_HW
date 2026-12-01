"""Synthetic cable-on-host test scene.
CABLE_PHYS: generic (everything on VBD, as delivered scenes do) | split (MUJOCO_500HZ, rod on VBD) | mujoco (all MuJoCo)
CABLE_ATTACH: none | weld (scene-made fixed joint, as SolderedRod/ChargingCable do) | lib (library rss.rod(attach=...))
CABLE_POSE: on_table (rod on the bench, its start at the host's side) | on_host (rod draped over the host top)
CABLE_MECH: 1 adds an rss.snap between host and lid (needs MuJoCo)"""
import math, os
from dataclasses import replace
import numpy as np, warp as wp
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.scene.registry import register_entity
from robosimstudio_materials.rod.entity import EntityRod

PHYS = os.environ.get("CABLE_PHYS", "split"); ATT = os.environ.get("CABLE_ATTACH", "none")
POSE = os.environ.get("CABLE_POSE", "on_table"); MECH = os.environ.get("CABLE_MECH", "0") == "1"
Z = .75
_soft = rss.backend("vbd", rigid_body_contact_buffer_size=1024)
if PHYS == "generic":
    physics = rss.GENERIC.with_backend("*", _soft)
elif PHYS == "mujoco":
    physics = rss.MUJOCO_500HZ  # rods too: the ball-joint chain, in the rigid parts' island
    if os.environ.get("CABLE_MJ"):
        physics = physics.with_backend("*", eval('rss.backend("mujoco",' + os.environ["CABLE_MJ"] + ')'))
else:
    physics = rss.MUJOCO_500HZ.with_backend("rod", _soft)
    if ATT in ("weld", "weld_rev"):
        physics = physics.with_backend("welded_rod", _soft)


@register_entity("welded_rod")
class WeldedRod(EntityRod):
    """The scene-made attachment the delivered scenes use: the start capsule fixed to the host by a builder joint."""
    def _weld_anchors(self, builder, body_start, body_end):
        parent = next(i for i, l in enumerate(builder.body_label) if str(l) == "host")
        p = builder.body_q[parent]; q = builder.body_q[body_start]
        pp = wp.transform(wp.vec3(*map(float, p[:3])), wp.quat(*map(float, p[3:7])))
        cp = wp.transform(wp.vec3(*map(float, q[:3])), wp.quat(*map(float, q[3:7])))
        if ATT == "weld_rev":  # the ChargingCable direction: the capsule is the parent, the host the child
            builder.add_joint_fixed(parent=body_start, child=parent, parent_xform=wp.transform_multiply(wp.transform_inverse(cp), pp),
                                    child_xform=wp.transform_identity(), label=self.spec.name + "_weld_start")
        else:
            builder.add_joint_fixed(parent=parent, child=body_start, parent_xform=wp.transform_multiply(wp.transform_inverse(pp), cp),
                                    child_xform=wp.transform_identity(), label=self.spec.name + "_weld_start")
        (b0, b1), (j0, _), (s0, s1) = self._rod_spans
        self._rod_spans = ((b0, b1), (j0, builder.joint_count), (s0, s1))


if os.environ.get("CABLE_COUPLER"):
    physics = replace(physics, coupling=eval('rss.coupler("proxy",' + os.environ["CABLE_COUPLER"] + ')'))
scene = rss.Scene(cell="void", physics=physics, name="cable_synth", render=replace(LAB, scenery="", quality="preview"))
scene.add(rss.slab(name="table", half=(.4, .3, .02), at=(0, 0, Z - .02), color=(.6, .6, .6), friction=.6))
HM, HX, HY, HZ = map(float, os.environ.get("CABLE_HOST", ".3,.06,.04,.02").split(","))
r = float(os.environ.get("CABLE_R", ".002"))
host_z = Z + HZ + (2 * r if POSE == "under_host" else 0.0) - float(os.environ.get("CABLE_PEN", "0"))
if POSE == "hang":  # the host hangs 10 cm above the bench from the cable, the cable's top end tied to the world
    host_z = Z + .10
host = scene.add(rss.box(name="host", half=(HX, HY, HZ), at=(0, 0, host_z), mass=HM, friction=.6, color=(.2, .3, .6)))
if MECH:
    scene.add(rss.box(name="lid", half=(.06, .04, .004), at=(0, 0, Z + .044), mass=.03, friction=.6, color=(.6, .3, .2)))
    scene.add(rss.snap(name="lid_snap", a="host", b="lid", break_force=8.0, state="snapped", mated=(0, 0, .024, 0, 0, 0, 1)))
if POSE == "hang":
    zs = np.linspace(host_z + HZ + r, host_z + HZ + .15, 26); nodes = [(0.0, 0.0, float(z)) for z in zs]
elif POSE == "under_host":
    ys = np.linspace(-.12, .12, 41)
    if os.environ.get("CABLE_AXIS", "y") == "x":
        nodes = [(float(y), 0.0, Z + r) for y in ys]
    else:
        nodes = [(float(os.environ.get("CABLE_XOFF", "0")), float(y), Z + r) for y in ys]
elif POSE == "on_host":
    xs = np.linspace(-.05, .05, 21); nodes = [(float(x), 0.0, host_z + HZ + r) for x in xs]
else:
    xs = np.linspace(HX + r, HX + .2, 33); nodes = [(float(x), 0.0, Z + r) for x in xs]
kw = dict(name="cable", nodes=tuple(nodes), radius=r, density=1400, bend_ke=.0002, bend_kd=.0002, stretch_ke=2000,
          stretch_kd=.1, contact_gap=.0004, contact_ke=5000, contact_kd=.05, mu_surface=.5, mu_cable=.5,
          allow_grasp_latch=False, filter_fingertip_scenery=False)
if ATT in ("weld", "weld_rev"):
    kw.update(entity="welded_rod", anchors=("start",))
elif ATT == "lib":
    kw.update(attach=(("start", "host"),))
if POSE == "hang":
    kw.update(anchors=tuple(kw.get("anchors", ())) + ("end",))
scene.add(rss.rod(**kw))
scene.add(rss.CameraSpec(name="side", width=640, height=360, fov_y=45, eye=(.35, -.45, Z + .3), look_at=(.08, 0, Z)))
