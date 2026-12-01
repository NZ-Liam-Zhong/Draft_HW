import os, sys, types
from pathlib import Path
sp = Path(sys.argv[1]).resolve(); os.chdir(sp.parent); sys.modules.setdefault("scene", types.ModuleType("scene"))
os.environ.setdefault("SETTLE", "0")
from robosimstudio_real2sim_agent.scenefile import run_scene_file
L = run_scene_file(sp); sim = L.sim
print("SIMDIR", [a for a in dir(sim) if not a.startswith("_")])
H = sim.scene.handles
print("DEF", list(H.deformables))
for n in H.deformables:
    for how in ("sim[n]", "sim.entity(n)", "sim.entities[n]", "sim.scene.entities[n]"):
        try:
            e = eval(how); print("HOW", how, type(e).__name__, type(getattr(e, "entity", e)).__module__, type(getattr(e, "entity", e)).__name__)
        except Exception as ex:
            print("HOW", how, "ERR", type(ex).__name__, str(ex)[:80])
