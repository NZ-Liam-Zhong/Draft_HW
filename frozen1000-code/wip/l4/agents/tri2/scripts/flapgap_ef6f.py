# flapgap_ef6f.py <twin_dir> [reach]: at build, bag nodes vs adhesive_strip box (stick bonding set + preload), bag-liner clearance
import sys, types, numpy as np
from pathlib import Path
sp=Path(sys.argv[1]).resolve()/'scene.py'; reach=float(sys.argv[2]) if len(sys.argv)>2 else .001
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio.paths as _paths
_r=_paths._candidate_roots; _paths._candidate_roots=lambda: [sp.parent,*_r()]
(sp.parent/'run').mkdir(exist_ok=True)
from robosimstudio_real2sim_agent.scenefile import run_scene_file
L=run_scene_file(sp); sim=L.sim
s=sim['adhesive_strip'].pose; q=np.asarray(sim['plastic_bag'].particle_q); R=.002
h=np.array([.0075,.039,.0006]); d=np.abs(q-s[:3])-h
dist=np.linalg.norm(np.maximum(d,0),axis=1)+np.minimum(d.max(1),0)
near=dist<=reach+R
print('strip',np.round(s[:3],5),'top',round(s[2]+.0006,5))
print('bonded n',near.sum(),'dist',np.round(np.unique(np.round(dist[near],5)),5),'preload stretch max mm',round(max(0,(dist[near]-R).max())*1e3,3) if near.any() else None)
o=np.sort(dist)[:60]; print('nearest 60 dists mm',np.round(np.unique(np.round(o*1e3,2)),2))
lq=np.asarray(sim['release_liner'].particle_q); D=np.linalg.norm(q[:,None,:]-lq[None,:,:],axis=2)
print('bag-liner min node dist mm',round(D.min()*1e3,3),'(contact ~2.35)')
print('liner z',np.unique(np.round(lq[:,2],5)),'x',np.unique(np.round(lq[:,0],5)))
