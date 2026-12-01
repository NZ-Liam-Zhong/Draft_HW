"""f7c2 rig: b0d6 task bag (rss.bag, FILM, 16x14) hung mouth-up by its mouth rows, elastic rings placed in the pocket.
bagrig.py OUT.json [SECS]; env BR_SCALES=1,1  BR_CELLS=16,14  BR_TILT (deg lean about x, 0 = vertical)"""
import json, math, os, sys, time
from dataclasses import replace
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hooks  # noqa
import robosimstudio as rss
from robosimstudio_materials.bag import CANVAS
from robosimstudio_materials.soft import SoftSpec, SoftMaterialSpec
from robosimstudio.domains.capabilities import host_bridge
OUT = sys.argv[1]; SECS = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
cells = tuple(int(c) for c in os.environ.get("BR_CELLS", "16,14").split(","))
scales = [float(s) for s in os.environ.get("BR_SCALES", "1,1").split(",")]
RING = "/home/test/rss/film_reexport/src/egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084/twin/assets/elastic_ring.npz"
FILM = replace(CANVAS, thickness=.00015, areal_density=.14, shell_young=2e6, particle_radius=.0015, friction=.45)
RUBBER = SoftMaterialSpec(young=2e5, poisson=.40, density=950, mass_damping=2, stiffness_damping=.004, friction=.6,
                          particle_radius=.0009, contact_padding=.001, contact_threshold=.0004, sdf_resolution=.0006)
Z0 = 0.15
s2 = math.sqrt(.5)
scene = rss.Scene(cell="void", physics=rss.SEAL_500HZ)
scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.3, 0.3, 0.02)))
scene.add(rss.bag(name="bag", size=(.115, .100), cells=cells, at=(0, 0, Z0), material=FILM, lip=.007, lip_angle=.5,
                  quat=(0, -s2, 0, s2), settle_frames=0))
for k, s in enumerate(scales):
    y = (-0.025 + 0.05 * k / max(1, len(scales) - 1)) if len(scales) > 1 else 0.0
    scene.add(SoftSpec(name=f"band_{k}", asset=rss.AssetSpec(path=RING, scale=s), pose=(0.0, y, Z0 - 0.025),
                       quat=(0, s2, 0, s2), material=RUBBER, settle_frames=0))
t0 = time.time()
sim = scene.build(device="cpu")
hz = int(sim.pipeline.control_hz)
ent = {e.name: e for e in sim.scene.entities if getattr(e, "name", "")}
q = lambda: sim.pipeline.state_0.particle_q.numpy().astype(np.float64)
bp = np.asarray(ent["bag"].particles, np.int64)
P0 = q(); B0 = P0[bp]
print("bag bbox mm", np.round(B0.min(0) * 1e3, 1).tolist(), np.round(B0.max(0) * 1e3, 1).tolist())
bands = {n: np.asarray(e.particles, np.int64) for n, e in ent.items() if n.startswith("band_")}
for n, i in bands.items(): print(n, "bbox mm", np.round(P0[i].min(0) * 1e3, 1).tolist(), np.round(P0[i].max(0) * 1e3, 1).tolist())
top = B0[:, 2] > B0[:, 2].max() - 0.0125
br = host_bridge(sim.pipeline, "bag")
br.pin_nodes("bag", bp[top], B0[top], stiffness=2000.0)
seam0 = B0[:, 2].min()
rows = []; n = int(SECS * hz)
for i in range(n):
    sim.run(1).sync()
    if (i + 1) % max(1, hz // 10) == 0 or i == n - 1:
        P = q(); B = P[bp]; r = {"t": round((i + 1) / hz, 2), "seam_z_mm": round((B[:, 2].min() - seam0) * 1e3, 2),
                                 "bag_x_mm": [round(B[:, 0].min() * 1e3, 1), round(B[:, 0].max() * 1e3, 1)]}
        for nm, idx in bands.items():
            b = P[idx]
            r[nm] = {"zmin_rel_seam_mm": round((b[:, 2].min() - B[:, 2].min()) * 1e3, 2), "x_mm": [round(b[:, 0].min() * 1e3, 1), round(b[:, 0].max() * 1e3, 1)],
                     "cz_mm": round(b[:, 2].mean() * 1e3, 1)}
        rows.append(r); print(json.dumps(r), flush=True)
fin = rows[-1]
B = q()[bp]
res = {"cells": cells, "scales": scales, "secs": SECS, "wall_s": round(time.time() - t0, 1),
       "through": {nm: bool(fin[nm]["zmin_rel_seam_mm"] < -1.0 or fin[nm]["x_mm"][1] < B[:, 0].min() or fin[nm]["x_mm"][0] > B[:, 0].max()) for nm in bands}, "final": fin}
json.dump({"summary": res, "rows": rows}, open(OUT, "w"), indent=1)
print("SUMMARY", json.dumps(res))
