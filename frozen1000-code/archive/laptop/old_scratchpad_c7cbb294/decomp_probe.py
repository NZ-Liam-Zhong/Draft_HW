import sys, os, types, numpy as np
from pathlib import Path
tw=Path(sys.argv[1]).resolve(); sys.path.insert(0,str(tw)); os.chdir(tw)
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio.paths as _p; _r=_p._candidate_roots; _p._candidate_roots=lambda:[tw,*_r()]
from robosimstudio_real2sim_agent.scenefile import run_scene_file
L=run_scene_file(tw/"scene.py"); sim=L.sim; m=sim.pipeline.model
import newton
lab=list(m.shape_label); sb=m.shape_body.numpy(); fl=m.shape_flags.numpy(); st=m.shape_type.numpy()
bl=list(m.body_label)
b=[i for i,l in enumerate(bl) if str(l).endswith("source_strip_01")][0]
C=int(newton.ShapeFlags.COLLIDE_SHAPES)
for s in np.flatnonzero(sb==b):
    print(s, lab[s], int(st[s]), "collide" if fl[s]&C else "-")
bq=sim.pipeline.state_0.body_q.numpy(); z0=bq[b][:3].copy()
sim.run(100).sync(); bq=sim.pipeline.state_0.body_q.numpy()
print("strip_01 drift over 100 steps (m):", float(np.linalg.norm(bq[b][:3]-z0)), "z", z0[2], bq[b][2])
src=list(getattr(m,"shape_source",[]) or [])
xf=m.shape_transform.numpy(); sc=m.shape_scale.numpy()
for s in np.flatnonzero(sb==b):
    me=src[s] if s < len(src) else None
    if me is not None and hasattr(me,"vertices"):
        v=np.asarray(me.vertices)
        print("piece",lab[s],"n",len(v),"min",v.min(0).round(4),"max",v.max(0).round(4),"xf",xf[s].round(4),"scale",sc[s])
    else:
        print("piece",lab[s],"type",int(st[s]),"xf",xf[s].round(4),"scale",sc[s])
