import sys, types, numpy as np
from pathlib import Path
sp=Path(sys.argv[1]).resolve()/'scene.py'
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio.paths as _paths
_r=_paths._candidate_roots; _paths._candidate_roots=lambda: [sp.parent,*_r()]
from robosimstudio_real2sim_agent.scenefile import run_scene_file
sim=run_scene_file(sp).sim
s=sim['adhesive_strip'].pose; print('strip',np.round(s,4))
q=sim['plastic_bag'].particle_q; m=q[:,0]>0.545
print('bag n',len(q),'near strip',m.sum()); 
for p in q[m][np.lexsort((q[m][:,1],q[m][:,0]))][::4]: print(' ',np.round(p,4))
zs=np.round(q[:,2],4); print('bag z hist',np.unique(zs,return_counts=True))
l=sim['release_liner'].particle_q; print('liner z',np.unique(np.round(l[:,2],4)),'x',np.unique(np.round(l[:,0],4)))
