"""f7c2 rig: 81aae pouch film hammock (24x12 cells on 180x85 mm, R 1.2 mm, PP 50 um), rigid charms (1.2 g, 3 mm thick) dropped on it.
charm.py OUT.json [SECS]; env CH_KINDS=blue,pink,yellow,mint  CH_DROP=0.002  CH_HOST=scene|default"""
import json, math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hooks  # noqa
import robosimstudio as rss
from robosimstudio_materials.cloth import ClothMaterialSpec
from robosimstudio.domains.capabilities import host_bridge
OUT = sys.argv[1]; SECS = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
A = "/home/test/rss/film_reexport/src/egoinfinity__raw_81aae0002258/twin/assets"
kinds = os.environ.get("CH_KINDS", "blue,pink,yellow,mint").split(",")
drop = float(os.environ.get("CH_DROP", "0.002")); mass = float(os.environ.get("CH_MASS", "0.0012"))
FILM = ClothMaterialSpec(shell='membrane', thickness=50e-6, areal_density=.045, shell_young=1.2e9, shell_poisson=.40, particle_radius=.0012, friction=.3)
if os.environ.get("CH_HOST", "scene") == "scene":
    HOST = rss.backend('superdex', substeps=int(os.environ.get('CH_SUB', '2')), feedback_dv_max=20.0, linear_solver='cg', preconditioner='jacobi', linear_iterations=200, newton_iterations=6, mirror_exact_boxes=True)
    PHYS = rss.SEAL_500HZ.with_backend('bag', HOST).with_backend('cloth', HOST).with_backend('soft', HOST)
else:
    PHYS = rss.SEAL_500HZ
Z0 = 0.10
scene = rss.Scene(cell="void", physics=PHYS)
scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.3, 0.3, 0.02)))
scene.add(rss.sheet(name="film", size=(.18, .085), cells=(24, 12), at=(-.09, -.0425, Z0), material=FILM, settle_frames=0))
xs = np.linspace(-0.06, 0.06, len(kinds))
for k, (kind, x) in enumerate(zip(kinds, xs)):
    th = 0.4 * k
    away = float(os.environ.get("CH_AWAY", "0"))  # >0: on the table, this far in +y off the film (never touches it)
    scene.add(rss.body(name=f"charm_{k}", asset=rss.AssetSpec(path=f"{A}/{kind}.obj"), at=(float(x), away, (Z0 + drop + .0015) if not away else .0015 + drop),
                       quat=(0, 0, math.sin(th / 2), math.cos(th / 2)), mass=mass, friction=.42, contact_gap=.00015))
t0 = time.time()
sim = scene.build(device="cpu")
hz = int(sim.pipeline.control_hz)
ent = {e.name: e for e in sim.scene.entities if getattr(e, "name", "")}
q = lambda: sim.pipeline.state_0.particle_q.numpy().astype(np.float64)
fp = np.asarray(ent["film"].particles, np.int64); fx = q()[fp]
edge = (np.isclose(fx[:, 0], fx[:, 0].min()) | np.isclose(fx[:, 0], fx[:, 0].max()) | np.isclose(fx[:, 1], fx[:, 1].min()) | np.isclose(fx[:, 1], fx[:, 1].max()))
br = host_bridge(sim.pipeline, "film"); pin = br.pin_nodes("film", fp[edge], fx[edge], stiffness=2000.0)
LIFT = float(os.environ.get("CH_LIFT", "0"))  # raise the film's pinned edges by this much [m] between t=0.5 and 1.5 s
names = [f"charm_{k}" for k in range(len(kinds))]
rows = []; n = int(SECS * hz); vmax = {nm: 0.0 for nm in names}
for i in range(n):
    if LIFT:
        tt = (i + 1) / hz; a = min(max((tt - 0.5) / 1.0, 0.0), 1.0); a = 0.5 - 0.5 * math.cos(math.pi * a)
        br.set_pin_targets(pin, fx[edge] + np.array([0.0, 0.0, LIFT * a]))
    sim.run(1).sync()
    if os.environ.get("CH_TRACE") and i < int(os.environ["CH_TRACE"]):
        st = sim.pipeline.state_0
        print("TR", i + 1, " ".join(f"{nm}:z{(np.asarray(sim[nm].pose, float)[2]-Z0)*1e3:.2f}" for nm in names), flush=True)
    for nm in names:
        p = np.asarray(sim[nm].pose, float)
        vmax[nm] = max(vmax[nm], abs(p[2] - Z0))
    if (i + 1) % max(1, hz // 10) == 0 or i == n - 1:
        F = q()[fp]
        r = {"t": round((i + 1) / hz, 2), "film_min_mm": round((F[:, 2].min() - Z0) * 1e3, 2)}
        for nm in names:
            p = np.asarray(sim[nm].pose, float)
            d = np.hypot(F[:, 0] - p[0], F[:, 1] - p[1]); j = np.argsort(d)[:4]
            r[nm] = {"z_mm": round((p[2] - Z0) * 1e3, 2), "rel_film_mm": round((p[2] - F[j, 2].mean()) * 1e3, 2)}
        rows.append(r); print(json.dumps(r), flush=True)
fin = rows[-1]
res = {"kinds": kinds, "mass": mass, "secs": SECS, "wall_s": round(time.time() - t0, 1), "through": {nm: bool(fin[nm]["rel_film_mm"] < -1.0) for nm in names},
       "max_abs_dz_mm": {nm: round(v * 1e3, 1) for nm, v in vmax.items()}, "final": fin}
json.dump({"summary": res, "rows": rows}, open(OUT, "w"), indent=1)
print("SUMMARY", json.dumps(res))
