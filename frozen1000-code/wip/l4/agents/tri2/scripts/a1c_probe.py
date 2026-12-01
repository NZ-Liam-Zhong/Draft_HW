# a1c_probe.py <twin_dir>: build the twin (RSS), step once so mechanisms pin, list every FED pin:
# A1C_PIN mech type body mass_kg n_nodes n_alive k_node K_total(alive) bf
import sys, types, json, numpy as np
from pathlib import Path
sp=Path(sys.argv[1]).resolve()/'scene.py'
sys.path.insert(0, str(sp.parent))
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio.paths as _paths
_r=_paths._candidate_roots; _paths._candidate_roots=lambda: [sp.parent,*_r()]
(sp.parent/'run').mkdir(exist_ok=True)
from robosimstudio_real2sim_agent.scenefile import run_scene_file
L=run_scene_file(sp); sim=L.sim
sim.run(1).sync()
M=sim.mechanisms
model=getattr(M,'model',None)
mass=model.body_mass.numpy(); keys=list(getattr(model,'body_key',[]) or getattr(model,'body_label',[]))
items = M.items.items() if hasattr(M,'items') and not callable(M.items) else M.items().items()
rows=[]
for name,m in items:
    for p in (getattr(m,'pins',None) or []):
        if not p.feedback or p.body < 0: continue
        n=len(p.nodes); alive=n if p.alive is None else int(np.asarray(p.alive).sum())
        r=dict(mech=name, type=m.spec.type, body=keys[p.body] if p.body<len(keys) else p.body, mass=float(mass[p.body]),
               n=n, alive=alive, k=float(p.stiffness), K=float(p.stiffness)*alive, each=bool(p.each), cap=p.cap)
        rows.append(r); print('A1C_PIN '+json.dumps(r), flush=True)
print('A1C_DONE', len(rows), flush=True)
