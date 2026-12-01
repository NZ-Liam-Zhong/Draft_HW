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
isl = man.island_of("bag_1")
print("ISL", isl.name, isl.backend.solver, isl.host_engine, dict(isl.backend.params))
rec = isl.host_recipe
print("RECIPE keys", list(rec.keys()) if isinstance(rec, dict) else type(rec))
import json
for k, v in (rec.items() if isinstance(rec, dict) else []):
    if k in ("actors", "records", "entities"):
        for a in (v[:3] if isinstance(v, list) else list(v.items())[:3]):
            print("  ACTOR", json.dumps(a, default=str)[:700])
    else:
        print("  ", k, json.dumps(v, default=str)[:300])
