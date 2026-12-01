# probe_ef6f.py <twin_dir> [steps] [chunk]: RSS settle trace of strip/bag/liner (as the exporter's settle)
import sys, types, numpy as np
from pathlib import Path
sp=Path(sys.argv[1]).resolve()/'scene.py'
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio.paths as _paths
_r=_paths._candidate_roots; _paths._candidate_roots=lambda: [sp.parent,*_r()]
(sp.parent/'run').mkdir(exist_ok=True)
from robosimstudio_real2sim_agent.scenefile import run_scene_file
L=run_scene_file(sp); sim=L.sim
N=int(sys.argv[2]) if len(sys.argv)>2 else 100; C=int(sys.argv[3]) if len(sys.argv)>3 else 5
names=set(sim.names())
def rep(t):
    s=sim['adhesive_strip'].pose; out=[f't={t:3d} strip {np.round(s[:3],4)} q {np.round(s[3:],3)}']
    for n in ('plastic_bag','release_liner'):
        if n not in names: continue
        q=sim[n].particle_q; out.append(f'{n} x[{q[:,0].min():.4f},{q[:,0].max():.4f}] z[{q[:,2].min():.4f},{q[:,2].max():.4f}]')
    print(' | '.join(out), flush=True)
rep(0)
for t in range(C,N+1,C):
    sim.run(C).sync(); rep(t)
