# fx7c: load a twin like rss_isaac_export does and print each deformable's handle/entity/host routing. No export.
import os, sys, types
from pathlib import Path
scene_py = Path(sys.argv[1]).resolve() / "scene.py"
sys.path.insert(0, str(scene_py.parent)); os.chdir(scene_py.parent)
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio.paths as _paths
_roots = _paths._candidate_roots; _paths._candidate_roots = lambda: [scene_py.parent, *_roots()]
(scene_py.parent / "run").mkdir(exist_ok=True)
from robosimstudio_real2sim_agent.scenefile import run_scene_file
loaded = run_scene_file(scene_py); sim = loaded.sim
print("SIM", type(sim), [a for a in dir(sim) if not a.startswith("__")][:80])
pl = sim.pipeline
print("PIPE", type(pl), [a for a in dir(pl) if not a.startswith("__")][:120])

man = pl.manifest
print("MANIFEST", type(man), [a for a in dir(man) if not a.startswith("_")][:80])
for a in dir(man):
    if a.startswith("_"): continue
    try:
        v = getattr(man, a)
        if not callable(v): print("  man.", a, repr(v)[:400])
    except Exception as e: print("  man.", a, "ERR", e)
ent = sim["bag_1"] if hasattr(sim, "__getitem__") else None
print("ENT", type(ent), [a for a in dir(ent) if not a.startswith("__")][:80])
e = getattr(ent, "entity", None); print("ENTITY", type(e))
try: print("HOST", e.host_actor())
except Exception as x: print("HOST ERR", x)
sp = getattr(pl, "solver", None); print("SOLVER", type(sp), [a for a in dir(sp) if not a.startswith("__")][:80])
