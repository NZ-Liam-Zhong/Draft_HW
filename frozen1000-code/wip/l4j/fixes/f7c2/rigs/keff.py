"""f7c2: effective film-vs-rigid contact stiffness. A static charm pressed into the pinned 81aae film at depth d; summed contact force.
keff.py OUT.json"""
import json, os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import robosimstudio as rss
from robosimstudio_materials.cloth import ClothMaterialSpec
from robosimstudio.domains.capabilities import host_bridge
A = "/home/test/rss/film_reexport/src/egoinfinity__raw_81aae0002258/twin/assets"
FILM = ClothMaterialSpec(shell='membrane', thickness=50e-6, areal_density=.045, shell_young=1.2e9, shell_poisson=.40, particle_radius=.0012, friction=.3)
Z0 = 0.10; out = []
for d in [float(x) for x in os.environ.get("KE_D", "-0.0005,0.0,0.0005,0.001,0.002,0.004").split(",")]:
    scene = rss.Scene(cell="void", physics=rss.SEAL_500HZ)
    scene.add(rss.sheet(name="film", size=(.18, .085), cells=(24, 12), at=(-.09, -.0425, Z0), material=FILM, settle_frames=0))
    scene.add(rss.body(name="charm", asset=rss.AssetSpec(path=f"{A}/pink.obj"), at=(0.0, 0.0, Z0 + .0015 - d), static=True, friction=.42, contact_gap=.00015))
    sim = scene.build(device="cpu")
    ent = {e.name: e for e in sim.scene.entities if getattr(e, "name", "")}
    q = lambda: sim.pipeline.state_0.particle_q.numpy().astype(np.float64)
    fp = np.asarray(ent["film"].particles, np.int64); fx = q()[fp]
    edge = (np.isclose(fx[:, 0], fx[:, 0].min()) | np.isclose(fx[:, 0], fx[:, 0].max()) | np.isclose(fx[:, 1], fx[:, 1].min()) | np.isclose(fx[:, 1], fx[:, 1].max()))
    br = host_bridge(sim.pipeline, "film"); br.pin_nodes("film", fp[edge], fx[edge], stiffness=2000.0)
    fz = []
    for i in range(50):
        sim.run(1).sync()
        c = br.contact_points("film"); fz.append(float(-c["force"][:, 2].sum()))
    c = br.contact_points("film")
    r = {"d_mm": d * 1e3, "Fz_on_charm_N_last": round(fz[-1], 5), "Fz_first5": [round(x, 4) for x in fz[:5]], "n": len(c["gap"]),
         "area_mm2": round(float(c["area"].sum()) * 1e6, 2), "gapmin_mm": round(float(c["gap"].min()) * 1e3, 3) if len(c["gap"]) else None,
         "film_min_mm": round((q()[fp][:, 2].min() - Z0) * 1e3, 3)}
    print(json.dumps(r), flush=True); out.append(r)
json.dump(out, open(sys.argv[1], "w"), indent=1)
