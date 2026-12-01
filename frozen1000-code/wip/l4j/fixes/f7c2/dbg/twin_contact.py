import os, sys, numpy as np
import robosimstudio as rss
from robosimstudio_materials.cloth import ClothMaterialSpec
from robosimstudio.domains.capabilities import host_bridge
paper = ClothMaterialSpec(shell="membrane", thickness=3.0e-4, areal_density=0.12, shell_young=1.0e6, particle_radius=1.5e-3, friction=0.6)
scene = rss.Scene(cell="void", physics=rss.SEAL_500HZ)
scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.3, 0.3, 0.02)))
scene.add(rss.box(name="strip", half=(0.015, 0.01, 0.0006), at=(0.0, 0.0, 0.0006), mass=0.002))
scene.add(rss.sheet(name="label", size=(0.03, 0.02), cells=(6, 4), at=(-0.015, -0.01, 0.0012 + 0.0015), material=paper, settle_frames=5))
if os.environ.get("TC_STICK", "1") == "1":
    scene.add(rss.stick("glue", "label", "strip", break_force=None, hold=50.0))
sim = scene.build(device="cpu")
br = host_bridge(sim.pipeline, "label")
sim.run(50).sync()
c = br.contact_points("label")
print(sys.argv[1], "n", len(c["gap"]), "bodies", sorted(set(c["body"].tolist())), "Fz_on_label_from_strip_mN",
      round(float(c["force"][c["body"] == 0][:, 2].sum()) * 1e3, 3) if len(c["gap"]) else None,
      "mirrors", [(m.body, m.dynamic, m.parked is not None) for m in br.mirrors if m.body >= 0] if hasattr(br.mirrors[0], "parked") else "live",
      "strip z mm", round(float(np.asarray(sim["strip"].pose)[2]) * 1e3, 3), "label zmin", round(float(sim["label"].particle_q[:, 2].min())*1e3, 3))
