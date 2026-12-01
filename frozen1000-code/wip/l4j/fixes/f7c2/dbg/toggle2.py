import os, sys, numpy as np
import robosimstudio as rss
from robosimstudio_materials.cloth import ClothMaterialSpec
from robosimstudio.domains.capabilities import host_bridge
paper = ClothMaterialSpec(shell="membrane", thickness=3.0e-4, areal_density=0.12, shell_young=1.0e6, particle_radius=1.5e-3, friction=0.6)
scene = rss.Scene(cell="void", physics=rss.SEAL_500HZ)
scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.3, 0.3, 0.02)))
scene.add(rss.box(name="strip", half=(0.015, 0.01, 0.0006), at=(0.0, 0.0, 0.0006), mass=0.002))
scene.add(rss.sheet(name="label", size=(0.03, 0.02), cells=(6, 4), at=(-0.015, -0.01, 0.0012 + 0.0015), material=paper, settle_frames=5))
scene.add(rss.stick("glue", "label", "strip", break_force=None, hold=50.0))
sim = scene.build(device="cpu")
br = host_bridge(sim.pipeline, "label")
def rep(tag):
    m = [m for m in br.mirrors if m.body == 0][0]
    c = br.contact_points("label"); print(tag, "n", len(c["gap"]), "Fz", round(float(c["force"][:, 2].sum())*1e3, 3) if len(c["gap"]) else 0, "dyn", m.dynamic, "parked", m.parked is not None,
        "label zmin mm", round(float(sim["label"].particle_q[:, 2].min()) * 1e3, 3), "actor_xyz", [round(float(v)*1e3,3) for v in m.actor.get_root_transform().translation], "prev", np.round(m.prev*1e3,3).tolist()[:3], flush=True)
rep("built"); sim.run(1).sync(); rep("t1"); sim.run(25).sync(); rep("t26")
m = [m for m in br.mirrors if m.body == 0][0]
br._contacts_of(m.actor, m.world, True); sim.run(10).sync(); rep("re-enabled")
sc = br.scene_of(0); lab = [e for e in br.actors if e["name"] == "label"][0]["actor"]
m = [m for m in br.mirrors if m.body == 0][0]
for nest in (br.physics.IncludeNestedActors.NO, br.physics.IncludeNestedActors.YES):
    sc.enable_actor_contact_asymmetric(lab.get_handle(), m.actor.get_handle(), True, nest)
    sc.enable_actor_contact_asymmetric(m.actor.get_handle(), lab.get_handle(), True, nest)
print("is_enabled?", [n for n in dir(sc) if "is_" in n and "contact" in n])
sim.run(10).sync(); rep("asym")
sc.enable_layer_contact_symmetric("mirror", "mirror", True)
print("layers", end=" "); sc.enumerate_contact_layer_names(lambda n: print(repr(n), end=" ")); print()
print("label-mirror layer enabled", sc.is_layer_contact_enabled("", "mirror") if True else None)
