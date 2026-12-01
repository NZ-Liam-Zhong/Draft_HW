# fixer1y: build a twin as the exporter does and print ring poses at steps 0..N (MuJoCo CPU per scene.py)
import sys,types,numpy as np
from pathlib import Path
sp=Path(sys.argv[1]).resolve(); N=int(sys.argv[2])
sys.modules.setdefault("scene",types.ModuleType("scene"))
import robosimstudio.paths as _p; _r=_p._candidate_roots; _p._candidate_roots=lambda:[sp.parent,*_r()]
(sp.parent/"run").mkdir(exist_ok=True)
from robosimstudio_real2sim_agent.scenefile import run_scene_file
L=run_scene_file(sp); sim=L.sim
names=list(sim.model.body_label)
idx={n.split("/")[-1]:i for i,n in enumerate(names)}
rings=[k for k in idx if k.startswith("ring_") and "tray" not in k]
def show(t):
    q=getattr(sim,"_body_q",None); q=q() if callable(q) else q
    q=np.asarray(q,float)
    print("STEP",t," ".join("%s:%.4f,%.4f,%.4f"%(k,*q[idx[k]][:3]) for k in sorted(rings)),flush=True)
show(0)
for t in range(N//20):
    sim.run(20).sync(); show(20*(t+1))
