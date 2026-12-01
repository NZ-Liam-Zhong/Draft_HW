# fx7c: load a twin (no export) and print each deformable handle's kind-relevant fields + host/entity type.
import os, sys, types
from pathlib import Path
scene_py = Path(sys.argv[1]).resolve() / "scene.py"
sys.path.insert(0, str(scene_py.parent)); os.chdir(scene_py.parent)
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio.paths as _paths
_roots = _paths._candidate_roots; _paths._candidate_roots = lambda: [scene_py.parent, *_roots()]
(scene_py.parent / "run").mkdir(exist_ok=True)
from robosimstudio_real2sim_agent.scenefile import run_scene_file
import numpy as np
sim = run_scene_file(scene_py).sim
pl = sim.pipeline
hs = None
for owner in (getattr(sim, "scene", None), sim):
    h = getattr(getattr(owner, "handles", None), "deformables", None)
    if isinstance(h, dict): hs = h; break
print("HS", type(hs))
items = hs.items() if hasattr(hs, "items") else []
for n, h in items:
    tri = np.asarray(getattr(h, "triangles", None) if getattr(h, "triangles", None) is not None else [])
    print(n, type(h).__name__, "pr", getattr(h, "point_radius", None), "surf", type(getattr(h, "surface", None)).__name__,
          "tri", tri.size, "tube", getattr(h, "tube_radius", None), "npart", np.asarray(getattr(h, "particles", [])).size)
