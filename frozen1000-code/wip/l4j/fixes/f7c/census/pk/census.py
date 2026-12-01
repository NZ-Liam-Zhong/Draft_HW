# census.py <twin_dir> <out.json>: build a twin (RSS-native, no stepping beyond the scene file's own) and list every fed pin:
# body, mass, inertia, nodes, per-node k, total K, control dt, K dt^2/m. Same import shim as fbprobe.py.
import sys, types, json, time, numpy as np
from pathlib import Path
sp = Path(sys.argv[1]).resolve() / 'scene.py'; out = sys.argv[2]
sys.path.insert(0, str(sp.parent))
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio, robosimstudio.paths as _paths
_r = _paths._candidate_roots; _paths._candidate_roots = lambda: [sp.parent, *_r()]
(sp.parent / 'run').mkdir(exist_ok=True)
import os; os.chdir(sp.parent)
from robosimstudio_real2sim_agent.scenefile import run_scene_file
t0 = time.time(); L = run_scene_file(sp); sim = L.sim
hz = float(getattr(sim.pipeline, 'control_hz', 0) or 0); dt = 1.0 / hz if hz else None
rows = []
prog = getattr(sim.pipeline, 'program', None)
for hname, h in (getattr(prog, 'hosts', {}) or {}).items():
    b = getattr(h, 'bridge', None)
    if b is None or not hasattr(b, '_fed'):
        continue
    model = b.model; mass = model.body_mass.numpy(); inert = model.body_inertia.numpy()
    keys = list(getattr(model, 'body_key', []) or [])
    for pin in sorted(b._fed):
        body, local = b._riders[pin]; ent, nodes, k = b._pin_nodes[pin]
        m = float(mass[body]); n = len(nodes); K = float(k) * n
        I = np.linalg.eigvalsh(np.asarray(inert[body], float).reshape(3, 3))
        rows.append({"host": str(hname), "pin": int(pin), "entity": ent, "body": int(body), "body_key": keys[body] if body < len(keys) else None,
                     "mass_kg": m, "I_min": float(I.min()), "nodes": n, "k_node": float(k), "K_total": K,
                     "dt": dt, "Kdt2_over_m": (K * dt * dt / m) if (dt and m > 0) else None, "cap": b._fed_cap.get(pin)})
json.dump({"fed": rows, "control_hz": hz, "build_s": round(time.time() - t0, 1)}, open(out, 'w'), indent=1)
print("CENSUS", out, "fed", len(rows))
