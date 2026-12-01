import sys, types, json, logging, numpy as np
from pathlib import Path
sp = Path(sys.argv[1]).resolve() / 'scene.py'; N=int(sys.argv[2])
sys.path.insert(0, str(sp.parent)); sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio, robosimstudio.paths as _paths
_r = _paths._candidate_roots; _paths._candidate_roots = lambda: [sp.parent, *_r()]
(sp.parent / 'run').mkdir(exist_ok=True)
import os; os.chdir(sp.parent)
from robosimstudio_real2sim_agent.scenefile import run_scene_file
L = run_scene_file(sp); sim = L.sim
prog = sim.pipeline.program
B = [h.bridge for h in prog.hosts.values() if getattr(h, 'bridge', None) is not None and hasattr(h.bridge, '_fed')][0]
m = B.model; keys = list(getattr(m, 'body_key', None) or getattr(m, 'body_label', []))
print('robosimstudio', robosimstudio.__file__)
for mi in []:
    print('mirror body', mi.body, keys[mi.body] if mi.body < len(keys) else '?', 'dyn', mi.dynamic, 'mass', float(m.body_mass.numpy()[mi.body]))
rid = {}
for pin, (b, _) in B._riders.items(): rid[b] = rid.get(b, 0) + 1
print('riders by body', {keys[b]: n for b, n in rid.items()}, 'fed', len(B._fed))
_add=B._acc.add
F={}
def add(body,force,*a,**k):
    if body==18: F.setdefault('n',[]).append(np.round(np.asarray(force,float),4).tolist()+[k.get('direct')])
    return _add(body,force,*a,**k)
B._acc.add=add
pm=[mi for mi in B.mirrors if mi.body==18][0]
def tr(a):
    r=a.get_root_transform(); return [round(float(v),4) for v in r.translation]
print('TWIN at', tr(pm.twin), 'DYN at', tr(pm.actor), 'local', np.round(pm.local[:3],4))
import logging; logging.basicConfig(level=logging.INFO, format='LOG %(name)s %(message)s')
for s in range(N):
    pm=[mi for mi in B.mirrors if mi.body==18][0]; print('pre', s+1, 'pad mirror dyn', pm.dynamic, 'parked', pm.parked is not None, 'riders', len(B._riders), 'fed', len(B._fed))
    F.clear(); sim.run(1).sync(); print('pad handed', F.get('n',[])[:3], '... n', len(F.get('n',[])), 'last', F.get('n',[None])[-1])
    p = np.asarray(sim['adhesive_pad'].pose, float)
    print('step', s+1, 'pad z %.4f' % p[2], 'v', np.round(m.body_qd.numpy()[[mi.body for mi in B.mirrors]][:, :3] if False else 0, 3) if False else '',
          {keys[b]: np.round(f, 4).tolist() for b, (f, t) in B._dynamic_handed.items()}, 'out', {keys[b]: np.round(o[:3], 4).tolist() for b, o in B._dynamic_out.items()},
          'ridden', sorted({keys[b] for b, _ in B._riders.values()}), 'dyn', [keys[mi.body] for mi in B.mirrors if mi.dynamic])
