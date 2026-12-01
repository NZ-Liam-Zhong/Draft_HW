"""resettle.py TWIN_DIR STEPS OUT.npz [CHUNK]: build the twin exactly as the exporter does (run_scene_file, which also
runs the scene's own settle), step it STEPS more control steps in RoboSimStudio, print how much the stock packs still move
per chunk, and write the stepped state back in assets/initial_state.npz's own format (world coordinates; every key that
the twin's npz has and whose shape matches). Hand-fix agent 2026-11-06; reads the twin, writes only OUT."""
import os, sys
from pathlib import Path
import numpy as np

twin = Path(sys.argv[1]).resolve(); steps = int(sys.argv[2]); out = sys.argv[3]
chunk = int(sys.argv[4]) if len(sys.argv) > 4 else 50
sys.path.insert(0, str(twin)); os.chdir(twin)
import types
sys.modules.setdefault("scene", types.ModuleType("scene"))
(twin / "run").mkdir(exist_ok=True)
from robosimstudio_real2sim_agent.scenefile import run_scene_file

loaded = run_scene_file(twin / "scene.py")
sim = loaded.sim
old = dict(np.load(twin / "assets" / "initial_state.npz"))
model = sim.pipeline.model
labels = list(getattr(model, "body_label", None) or getattr(model, "body_key", []) or [])
handles = None
for owner in (getattr(sim, "scene", None), sim):
    h = getattr(getattr(owner, "handles", None), "deformables", None)
    if isinstance(h, dict):
        handles = h; break
handles = handles or {}


def body_index(name):
    for i, l in enumerate(labels):
        l = str(l)
        if l == name or l.split("/")[-1] == name:
            return i
    return None


def snapshot():
    st = sim.pipeline.state_0
    pq = st.particle_q.numpy() if getattr(st, "particle_q", None) is not None else None
    bq = st.body_q.numpy() if getattr(st, "body_q", None) is not None else None
    snap = {}
    for k, v in old.items():
        name, kind = k.rsplit("__", 1)
        if kind == "points" and name in handles and pq is not None:
            parts = np.asarray(getattr(handles[name], "particles", []), np.int64).reshape(-1)
            p = pq[parts].astype(np.float64)
            if p.shape == v.shape:
                snap[k] = p
            elif len(parts) == len(v) + 1 and np.allclose(p[-1], p[0], atol=1e-6):
                snap[k] = p[:-1]
        elif kind == "pose" and bq is not None:
            b = body_index(name)
            if b is not None:
                snap[k] = bq[b].astype(np.float64)
    return snap


prev = snapshot()
print("matched keys", len(prev), "of", len(old), "missing:", sorted(set(old) - set(prev))[:20], flush=True)
done = 0
while done < steps:
    n = min(chunk, steps - done)
    sim.run(n).sync(); done += n
    cur = snapshot()
    mv = []
    for k in cur:
        if k.startswith("stock_") or k in ("label_strip__points", "pe_bag__points"):
            a, b = prev[k], cur[k]
            d = np.linalg.norm((a[..., :3] if a.ndim > 1 else a[None, :3]) - (b[..., :3] if b.ndim > 1 else b[None, :3]), axis=-1).max()
            mv.append((float(d), k))
    mv.sort(reverse=True)
    finite = all(np.isfinite(v).all() for v in cur.values())
    print(f"step +{done}: finite {finite}; max motion over the last {n} steps:",
          [(round(d * 1000, 1), k.replace('__points', '').replace('__pose', '')) for d, k in mv[:5]], flush=True)
    prev = cur
new = dict(old); new.update(prev)
np.savez(out, **new)
print("wrote", out, flush=True)
