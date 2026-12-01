# probe.py TWIN : per-card mean z of loose_half_a after build (incl. the sheet's own settle_frames) and after sim.run(N)
import sys, os, types, numpy as np
from pathlib import Path
scene_py = Path(sys.argv[1]).resolve() / 'scene.py'
sys.path.insert(0, str(scene_py.parent)); os.chdir(scene_py.parent)
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio.paths as _paths
_roots = _paths._candidate_roots; _paths._candidate_roots = lambda: [scene_py.parent, *_roots()]
(scene_py.parent / "run").mkdir(exist_ok=True)
from robosimstudio_real2sim_agent.scenefile import run_scene_file
loaded = run_scene_file(scene_py); sim = loaded.sim
rest = np.asarray(sim.model.particle_q.numpy())
idx = np.flatnonzero((rest[:,0]>-.031)&(rest[:,0]<.021)&(rest[:,1]>-.181)&(rest[:,1]<-.079)&(rest[:,2]<.775))
print('n particles loose_half_a', len(idx), 'rest z card means', np.round(np.unique(np.round(rest[idx,2],4))*1000,1))
def z():
    st = sim.pipeline.state_0
    q = np.asarray(st.particle_q.numpy())[idx]
    r = rest[idx,2]; o = np.argsort(r, kind='stable'); m = len(q)//12; zz = q[o,2].reshape(12,m)
    return np.round(zz.mean(1)*1000,2), np.round(np.ptp(zz,1).max()*1000,2)
print('dt', {k: getattr(sim.pipeline, k) for k in dir(sim.pipeline) if 'dt' in k.lower() and not callable(getattr(sim.pipeline, k))}, getattr(sim, 'dt', None), flush=True)
import time; T0=time.time()
print('after build', *z(), flush=True)
for n in [int(x) for x in os.environ.get("PROBE_STEPS","1 5 20 100").split()]:
    sim.run(n).sync(); print("after run", n, round(time.time()-T0,1), *z(), flush=True)
