"""one.py <twin> <settle 0|1>: per rod (bodies <name>_edge_body_<k>): chord/path ratio and xy extent, as JSON."""
import sys, os, json, re, types
from pathlib import Path
import numpy as np
twin = Path(sys.argv[1]).resolve(); settle = sys.argv[2] == "1"
sys.dont_write_bytecode = True; sys.path.insert(0, str(twin)); os.chdir(twin)
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio.paths as _p
_r = _p._candidate_roots; _p._candidate_roots = lambda: [twin, *_r()]
from robosimstudio_real2sim_agent.scenefile import run_scene_file
(twin / "run").mkdir(exist_ok=True)
build = (lambda sc, **kw: sc.build(**kw)) if settle else (lambda sc, **kw: sc.build(**{**kw, "warmup": False}))
loaded = run_scene_file(twin / "scene.py", build=build)
sim = loaded.sim; m = sim.model
st = getattr(sim, "state", None) or getattr(sim, "state_0", None)
try:
    q = st.body_q.numpy()[:, :3]
except Exception:
    q = m.body_q.numpy()[:, :3]
groups = {}
for i, lab in enumerate(list(getattr(m, "body_label", []) or [])):
    mm = re.match(r"^(.*)_edge_body_(\d+)$", str(lab))
    if mm:
        groups.setdefault(mm[1], []).append((int(mm[2]), i))
out = {}
for name, lst in groups.items():
    idx = [i for _, i in sorted(lst)]
    P = q[idx]
    if len(P) < 3:
        continue
    path = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()); chord = float(np.linalg.norm(P[-1] - P[0]))
    out[name] = {"n": len(P), "ratio": round(chord / path, 3) if path > 0 else None,
                 "extent_mm": [round(1000 * float(np.ptp(P[:, 0]))), round(1000 * float(np.ptp(P[:, 1])))]}
print("@@ROD@@" + json.dumps(out))
