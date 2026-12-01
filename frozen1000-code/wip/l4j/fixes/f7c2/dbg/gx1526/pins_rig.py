# pins_rig.py <twin_dir>: build only; at stick pin creation print liner node distance stats + pad pose
import sys, types, numpy as np
from pathlib import Path
sp = Path(sys.argv[1]).resolve() / 'scene.py'
sys.path.insert(0, str(sp.parent)); sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio, robosimstudio.paths as _paths
_r = _paths._candidate_roots; _paths._candidate_roots = lambda: [sp.parent, *_r()]
import os; os.chdir(sp.parent)
import robosimstudio.scene.mechanisms as M
_n = M.nearest_on_body
def nob(model, body, pts):
    out = _n(model, body, pts); d = out[2]
    print('PINRIG body', body, 'nodes', len(d), 'within 2.4mm', int((d <= .0024).sum()), 'dist mm pct 5/50/95',
          np.round(np.percentile(d, [5, 50, 95]) * 1e3, 2).tolist(), 'local z mm pct', np.round(np.percentile(pts[:, 2], [5, 50, 95]) * 1e3, 2).tolist(), flush=True)
    return out
M.nearest_on_body = nob
from robosimstudio_real2sim_agent.scenefile import run_scene_file
print('robosimstudio', robosimstudio.__file__)
L = run_scene_file(sp); sim = L.sim
sim.run(1).sync()
print('PINRIG pad pose', np.round(np.asarray(sim['adhesive_pad'].pose, float), 5).tolist())
