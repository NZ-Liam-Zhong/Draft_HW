"""probe.py <scene.py> [extra_steps=100] [names-prefix]: build like the exporter (run_scene_file), report per soft
body after build (after its settle) and after extra steps: bottom/top face mean z (from the rest layout's min/max z
nodes) and stacked gaps, overlap, thickness, max drift during the extra steps, finiteness. JSON on the last line."""
import json, os, sys, time, types
from pathlib import Path
import numpy as np
scene_py = Path(sys.argv[1]).resolve()
steps = int(sys.argv[2]) if len(sys.argv) > 2 else 100
prefix = sys.argv[3] if len(sys.argv) > 3 else ""
sys.path.insert(0, str(scene_py.parent)); os.chdir(scene_py.parent)
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio.paths as _paths
_roots = _paths._candidate_roots
_paths._candidate_roots = lambda: [scene_py.parent, *_roots()]
(scene_py.parent / "run").mkdir(exist_ok=True)
from robosimstudio_real2sim_agent.scenefile import run_scene_file

if os.environ.get("PROBE_LOG_CONTACT"):
    import robosimstudio.engines.superdex.bridge as _b
    _cp = _b._contact_params
    def _logged(physics, params, **kw):
        c = _cp(physics, params, **kw)
        print("CONTACT", {k: params.get(k) for k in ("contact_threshold","contact_smoothing","contact_padding","collider")},
              "-> thr", c.penalty_threshold_default, "smooth", c.penalty_smoothing_half_distance, "pad", c.penalty_threshold_extra_padding, flush=True)
        return c
    _b._contact_params = _logged
t0 = time.time()
loaded = run_scene_file(scene_py)
sim = loaded.sim
tb = time.time() - t0
handles = sim.scene.handles.deformables if hasattr(sim, "scene") and hasattr(sim.scene, "handles") else sim.handles.deformables
specs = {getattr(s, "name", ""): s for s in loaded.scene._specs}
rest = sim.pipeline.model.particle_q.numpy().astype(np.float64)
def soft_names():
    out = []
    for n, h in handles.items():
        s = specs.get(n)
        if type(s).__name__ == "SoftSpec" and n.startswith(prefix):
            out.append(n)
    return out
names = soft_names()
faces = {}
for n in names:
    p = np.asarray(handles[n].particles, np.int64)
    r = rest[p]
    # face nodes along the body's own thin axis (smallest extent of the rest layout, as placed)
    c = r - r.mean(0)
    u, s, vt = np.linalg.svd(c, full_matrices=False)
    ax = vt[-1] * np.sign(vt[-1][2] or 1)
    h = c @ ax
    faces[n] = (p, h <= h.min() + 1e-5, h >= h.max() - 1e-5, ax)
def snap():
    q = sim.pipeline.state_0.particle_q.numpy().astype(np.float64)
    return q
def report(q, tag):
    rows = {}
    for n in names:
        p, lo, hi, ax = faces[n]
        x = q[p]
        rows[n] = dict(bot=float(x[lo, 2].mean()), top=float(x[hi, 2].mean()), zmin=float(x[:, 2].min()),
                       zmax=float(x[:, 2].max()), thick=float(x[hi, 2].mean() - x[lo, 2].mean()),
                       finite=bool(np.isfinite(x).all()), xy=x[:, :2].mean(0).tolist())
    return rows
q0 = snap(); r0 = report(q0, "built")
sim.run(steps).sync()
q1 = snap(); r1 = report(q1, "after")
drift = {}
for n in names:
    p = faces[n][0]
    drift[n] = float(np.linalg.norm(q1[p] - q0[p], axis=1).max())
def gaps(rows):
    # order by xy cluster then by bottom z; gap = bottom of upper - top of lower if footprints overlap (xy dist < 2 cm)
    out = {}
    ns = sorted(rows, key=lambda n: rows[n]["bot"])
    for i, a in enumerate(ns):
        best = None
        for b in ns[:i]:
            if np.linalg.norm(np.subtract(rows[a]["xy"], rows[b]["xy"])) < 0.02 and rows[b]["top"] < rows[a]["top"]:
                best = b
        if best is not None:
            out[a] = (best, rows[a]["bot"] - rows[best]["top"], (rows[a]["bot"]+rows[a]["top"])/2 - (rows[best]["bot"]+rows[best]["top"])/2)
    return out
g0, g1 = gaps(r0), gaps(r1)
print(f"build {tb:.1f} s; {len(names)} soft bodies; {steps} extra steps")
for n in names:
    a, b = r0[n], r1[n]
    s0 = g0.get(n); s1 = g1.get(n)
    gtxt = f" on {s0[0]} gap {s0[1]*1e3:7.3f} pitch {s0[2]*1e3:6.3f} -> gap {s1[1]*1e3:7.3f} pitch {s1[2]*1e3:6.3f}" if s0 and s1 else ""
    print(f"{n:28s} bot {a['bot']*1e3:8.3f} thick {a['thick']*1e3:6.3f} -> bot {b['bot']*1e3:8.3f} thick {b['thick']*1e3:6.3f} drift {drift[n]*1e3:7.3f} finite {b['finite']}{gtxt}")
summ = dict(build_s=tb, n=len(names),
            min_gap_built=min([v[1] for v in g0.values()], default=None), max_gap_built=max([v[1] for v in g0.values()], default=None),
            min_gap_after=min([v[1] for v in g1.values()], default=None), max_gap_after=max([v[1] for v in g1.values()], default=None),
            mean_pitch_built=float(np.mean([v[2] for v in g0.values()])) if g0 else None,
            mean_pitch_after=float(np.mean([v[2] for v in g1.values()])) if g1 else None,
            max_drift=max(drift.values(), default=None), n_through_after=sum(1 for v in g1.values() if v[1] < -1e-3), n_through_built=sum(1 for v in g0.values() if v[1] < -1e-3), finite=all(r1[n]["finite"] for n in names))
print("JSON", json.dumps(summ))
