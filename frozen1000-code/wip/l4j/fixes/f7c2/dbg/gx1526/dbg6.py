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
def liner():
    q=np.asarray(sim['release_liner'].particle_q,float); c=np.array([-0.085,-0.035]); r=np.linalg.norm(q[:,:2]-c,axis=1)
    inn=q[r<0.031]; return 'liner over pad: n %d zmin %.4f zmed %.4f | all zmin %.4f'%(len(inn), inn[:,2].min() if len(inn) else -1, np.median(inn[:,2]) if len(inn) else -1, q[:,2].min())
print('BUILD', liner(), 'pad', np.round(np.asarray(sim['adhesive_pad'].pose,float)[:3],4).tolist())
import logging; logging.basicConfig(level=logging.INFO, format='LOG %(name)s %(message)s')
for s in range(N):
    print('pre', s+1, 'riders', len(B._riders), 'fed', len(B._fed))
    F.clear(); sim.run(1).sync(); print('pad handed', F.get('n',[])[:3], '... n', len(F.get('n',[])), 'last', F.get('n',[None])[-1])
    p = np.asarray(sim['adhesive_pad'].pose, float)
    print('L', liner()); print('step', s+1, 'pad', np.round(np.asarray(sim['adhesive_pad'].pose,float)[:3],4).tolist())
