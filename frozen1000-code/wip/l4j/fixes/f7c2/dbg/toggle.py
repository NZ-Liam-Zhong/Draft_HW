import os, sys, numpy as np
import robosimstudio as rss
from robosimstudio_materials.cloth import ClothMaterialSpec
from robosimstudio.domains.capabilities import host_bridge
paper = ClothMaterialSpec(shell="membrane", thickness=3.0e-4, areal_density=0.12, shell_young=1.0e6, particle_radius=1.5e-3, friction=0.6)
scene = rss.Scene(cell="void", physics=rss.SEAL_500HZ)
scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.3, 0.3, 0.02)))
scene.add(rss.box(name="strip", half=(0.015, 0.01, 0.0006), at=(0.0, 0.0, 0.0006), mass=0.002))
scene.add(rss.sheet(name="label", size=(0.03, 0.02), cells=(6, 4), at=(-0.015, -0.01, 0.0012 + 0.0015), material=paper, settle_frames=5))
sim = scene.build(device="cpu")
br = host_bridge(sim.pipeline, "label")
m = [m for m in br.mirrors if m.body == 0][0]
def rep(tag):
    c = br.contact_points("label"); print(tag, "n", len(c["gap"]), "bodies", sorted(set(c["body"].tolist())), "label zmin mm",
        round(float(sim["label"].particle_q[:, 2].min()) * 1e3, 3), flush=True)
sim.run(25).sync(); rep("start(dyn on)")
br._contacts_of(m.actor, m.world, False); sim.run(25).sync(); rep("dyn off")
br._contacts_of(m.twin, m.world, True); sim.run(25).sync(); rep("twin on")
