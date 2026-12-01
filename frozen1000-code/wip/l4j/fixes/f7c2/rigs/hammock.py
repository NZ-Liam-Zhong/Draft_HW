"""f7c2 rig: film hammock (b0d6 bag film, edges pinned) + elastic rings dropped on it. Tests film-vs-FEM contact holding.
hammock.py OUT.json [SECS] ; env: HM_CELLS=16,14  HM_R=0.0015  HM_SCALES=1.0,0.45  HM_ELEM (P1Q3 default)  HM_DROP=0.003"""
import json, math, os, sys, time
from dataclasses import replace
import numpy as np
import robosimstudio as rss
from robosimstudio_materials.bag import CANVAS
from robosimstudio_materials.soft import SoftSpec, SoftMaterialSpec
from robosimstudio.domains.capabilities import host_bridge
OUT = sys.argv[1]; SECS = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
cells = tuple(int(c) for c in os.environ.get("HM_CELLS", "16,14").split(","))
R = float(os.environ.get("HM_R", "0.0015"))
scales = [float(s) for s in os.environ.get("HM_SCALES", "1.0,0.45").split(",")]
drop = float(os.environ.get("HM_DROP", "0.003"))
RING = "/home/test/rss/film_reexport/src/egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084/twin/assets/elastic_ring.npz"
FILM = replace(CANVAS, thickness=.00015, areal_density=.14, shell_young=2e6, particle_radius=R, friction=.45)
RUBBER = SoftMaterialSpec(young=2e5, poisson=.40, density=950, mass_damping=2, stiffness_damping=.004, friction=.6,
                          particle_radius=.0009, contact_padding=.001, contact_threshold=.0004, sdf_resolution=.0006)
Z0 = 0.10
if os.environ.get("HM_SDFRES"): RUBBER = replace(RUBBER, sdf_resolution=float(os.environ["HM_SDFRES"]))
if os.environ.get("HM_BAND_DENS"): RUBBER = replace(RUBBER, density=float(os.environ["HM_BAND_DENS"]))
if os.environ.get("HM_BAND_PEN"): RUBBER = replace(RUBBER, contact_penalty=float(os.environ["HM_BAND_PEN"]))
if os.environ.get("HM_BAND_SAMPLES"): RUBBER = replace(RUBBER, boundary_samples=os.environ["HM_BAND_SAMPLES"])
import superdex.physics as _sp
_orig_csa = _sp.experimental.create_shell_actor
def _csa(scene_, params):
    if os.environ.get("HM_SHELL_CET"): params.contact_element_type = getattr(_sp.ActorBoundaryElementType, os.environ["HM_SHELL_CET"])
    if os.environ.get("HM_SHELL_PCT"): params.point_cloud_collider.collider_triangle_element_type = getattr(_sp.ActorBoundaryElementType, os.environ["HM_SHELL_PCT"])
    if os.environ.get("HM_FILM_PEN"): params.contact.penalty_coefficient = float(os.environ["HM_FILM_PEN"])
    if os.environ.get("HM_FILM_SM"): params.contact.penalty_smoothing_half_distance = float(os.environ["HM_FILM_SM"])
    print("SHELLCONTACT", params.contact.penalty_coefficient, params.contact.penalty_threshold_default, params.contact.penalty_threshold_extra_padding, params.contact.penalty_smoothing_half_distance, params.point_cloud_collider.radius, flush=True)
    return _orig_csa(scene_, params)
_sp.experimental.create_shell_actor = _csa
_orig_cso = _sp.experimental.create_soft_actor
def _cso(scene_, soft, exp):
    if os.environ.get("HM_SOFT_COLL"): exp.collider_type = getattr(_sp.ColliderType, os.environ["HM_SOFT_COLL"])
    return _orig_cso(scene_, soft, exp)
_sp.experimental.create_soft_actor = _cso
scene = rss.Scene(cell="void", physics=rss.SEAL_500HZ)
scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.3, 0.3, 0.02)))
scene.add(rss.sheet(name="film", size=(.115, .100), cells=cells, at=(-.0575, -.05, Z0), material=FILM, settle_frames=0))
grid = [(-.03, -.022), (0., -.022), (.03, -.022), (-.03, .022), (0., .022), (.03, .022)]
for k, s in enumerate(scales):
    gx, gy = grid[k % 6] if len(scales) > 1 else (0.0, 0.0)
    th = math.radians(37.0 * k + float(os.environ.get("HM_ROT0", "0")))
    scene.add(SoftSpec(name=f"band_{k}", asset=rss.AssetSpec(path=RING, scale=s), pose=(gx, gy, Z0 + drop + .0009 * s),
                       quat=(0, 0, math.sin(th / 2), math.cos(th / 2)), material=RUBBER, settle_frames=0))
t0 = time.time()
sim = scene.build(device=os.environ.get("HM_DEV", "cpu"))
hz = int(sim.pipeline.control_hz)
ent = {e.name: e for e in sim.scene.entities if getattr(e, "name", "")}
q = lambda: sim.pipeline.state_0.particle_q.numpy().astype(np.float64)
fp = np.asarray(ent["film"].particles, np.int64)
p0 = q()
fx = p0[fp]
edge = (np.isclose(fx[:, 0], fx[:, 0].min()) | np.isclose(fx[:, 0], fx[:, 0].max()) | np.isclose(fx[:, 1], fx[:, 1].min()) | np.isclose(fx[:, 1], fx[:, 1].max()))
br = host_bridge(sim.pipeline, "film")
br.pin_nodes("film", fp[edge], fx[edge], stiffness=float(os.environ.get("HM_PINK", "2000")))
bands = {n: np.asarray(e.particles, np.int64) for n, e in ent.items() if n.startswith("band_")}
def film_z_under(pts, P):
    F = P[fp]
    out = []
    for p in pts:
        d = np.hypot(F[:, 0] - p[0], F[:, 1] - p[1]); i = np.argsort(d)[:3]; w = 1 / (d[i] + 1e-4)
        out.append(float((F[i, 2] * w).sum() / w.sum()))
    return np.asarray(out)
rows = []
n = int(SECS * hz)
for i in range(n):
    sim.run(1).sync()
    if os.environ.get("HM_TRACE") and 0.1 <= (i+1)/hz <= 0.3:
        P = q(); b = P[bands[sorted(bands)[-1]]]; fz = film_z_under(b, P)
        print("TR", round((i+1)/hz,3), "bminz", round((b[:,2].min()-Z0)*1e3,3), "gapmin", round(float((b[:,2]-fz).min()*1e3),3), "below", round(float((b[:,2]<fz).mean()),3), "cxy", np.round(b[:,:2].mean(0)*1e3,2).tolist(), flush=True)
        for nm_ in (sorted(bands)[-1], "film"):
            try:
                c = br.contact_points(nm_)
                print("  C", nm_, "n", len(c["gap"]), "Fz", round(float(c["force"][:, 2].sum())*1e3, 4), "mN gapmin", round(float(c["gap"].min())*1e3, 3) if len(c["gap"]) else None,
                      "gapmax", round(float(c["gap"].max())*1e3, 3) if len(c["gap"]) else None, "areasum_mm2", round(float(c["area"].sum())*1e6, 2), flush=True)
            except Exception as ex:
                print("  C", nm_, "ERR", repr(ex)[:200], flush=True)
    if (i + 1) % max(1, hz // 10) == 0 or i == n - 1:
        P = q(); r = {"t": round((i + 1) / hz, 2), "film_min_z_mm": round((P[fp][:, 2].min() - Z0) * 1e3, 2)}
        for nm, idx in bands.items():
            b = P[idx]; fz = film_z_under(b, P)
            r[nm] = {"cz_mm": round((b[:, 2].mean() - Z0) * 1e3, 2), "below_frac": round(float((b[:, 2] < fz).mean()), 3),
                     "min_gap_mm": round(float((b[:, 2] - fz).min() * 1e3), 2)}
        rows.append(r); print(json.dumps(r), flush=True)
fin = rows[-1]
res = {"cells": cells, "R": R, "scales": scales, "secs": SECS, "wall_s": round(time.time() - t0, 1),
       "through": {nm: fin[nm]["below_frac"] > 0.5 for nm in bands}, "final": fin}
json.dump({"summary": res, "rows": rows}, open(OUT, "w"), indent=1)
print("SUMMARY", json.dumps(res))
