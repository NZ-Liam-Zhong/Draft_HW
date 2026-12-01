# fbprobe.py <twin_dir> <out.json> [steps] [chunk]: RSS-native run of a twin: fed-pin count, every rigid body pose and deformable
# centroid/extent per chunk, NaN/escape flags. Same script for both arms (the arm = which robosimstudio is on PYTHONPATH).
import sys, types, json, time, logging, numpy as np
logging.basicConfig(level=logging.WARNING); logging.getLogger('robosimstudio.engines.superdex.bridge').setLevel(logging.INFO)  # (ss) shell sampling info lines
from pathlib import Path
sp = Path(sys.argv[1]).resolve() / 'scene.py'; out = sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 200; C = int(sys.argv[4]) if len(sys.argv) > 4 else 20
sys.path.insert(0, str(sp.parent))  # twins import local modules (environment.py)
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio, robosimstudio.paths as _paths
_r = _paths._candidate_roots; _paths._candidate_roots = lambda: [sp.parent, *_r()]
(sp.parent / 'run').mkdir(exist_ok=True)
import os; os.chdir(sp.parent)  # twins read assets/*.json relative to the twin dir (as rss_isaac_export does)
from robosimstudio_real2sim_agent.scenefile import run_scene_file
t0 = time.time(); L = run_scene_file(sp); sim = L.sim; tb = time.time() - t0
fed, bridges = 0, 0
prog = getattr(sim.pipeline, 'program', None)
for h in (getattr(prog, 'hosts', {}) or {}).values():
    b = getattr(h, 'bridge', None)
    if b is not None and hasattr(b, '_fed'):
        bridges += 1; fed += len(b._fed)
def snap():
    d = {}
    for n in sim.names():
        try:
            e = sim[n]
        except Exception:
            continue
        try:
            q = np.asarray(e.particle_q, float)
            if q.ndim == 2 and len(q):
                d[n] = {"c": q.mean(0).round(5).tolist(), "lo": q.min(0).round(5).tolist(), "hi": q.max(0).round(5).tolist(), "nan": bool(np.isnan(q).any())}; continue
        except Exception:
            pass
        try:
            p = np.asarray(e.pose, float)
            if p.shape[-1] == 7:
                d[n] = {"p": p.round(5).tolist(), "nan": bool(np.isnan(p).any())}
        except Exception:
            pass
    return d
frames = [{"t": 0, "s": snap()}]
t1 = time.time()
for t in range(C, N + 1, C):
    sim.run(C).sync(); frames.append({"t": t, "s": snap()})
dyn = []
for h in (getattr(prog, 'hosts', {}) or {}).values():
    b = getattr(h, 'bridge', None)
    for m in getattr(b, 'mirrors', ()) or ():
        if getattr(m, 'dynamic', False) or getattr(m, 'parked', None) is not None:
            dyn.append({"body": int(m.body), "dynamic": bool(m.dynamic)})
json.dump({"robosimstudio": robosimstudio.__file__, "fed_pins": fed, "dynamic_mirrors": dyn, "bridges": bridges, "build_s": round(tb, 1), "run_s": round(time.time() - t1, 1),
           "steps": N, "frames": frames}, open(out, 'w'))
print("DMPROBE", out, "fed", fed, "dyn", len(dyn), "bridges", bridges, "run_s", round(time.time() - t1, 1))
