"""same_state.py <twin> <out> <steps>: one build, one state; render each camera with the ORIGINAL tiled.py class and
the patched one (rgb+seg), save both, and report which pixels differ and whether they are soft-body pixels."""
import importlib.util, json, os, runpy, sys
from pathlib import Path
import numpy as np
from PIL import Image

twin, out, steps = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), int(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location("tiled_orig", "/home/rss/rss/dev/tiled/orig/tiled.py")
mod = importlib.util.module_from_spec(spec); sys.modules["tiled_orig"] = mod; spec.loader.exec_module(mod)
sys.path.insert(0, str(twin)); os.chdir(twin)
scene = runpy.run_path(str(twin / "scene.py"), run_name="scene_module")["scene"]
sim = scene.build()
if steps: sim.run(steps)
sim.sync() if hasattr(sim, "sync") else None
report = {}
for cam in sim.cameras:
    old = sim.make_renderer("tiled_orig.RendererTiled", cameras=[cam], channels=["rgb", "seg"])
    new = sim.make_renderer("tiled", cameras=[cam], channels=["rgb", "seg"])
    fo, fn = old.render(sim.state)[cam.name], new.render(sim.state)[cam.name]
    a, b = np.asarray(fo["rgb"]).astype(int), np.asarray(fn["rgb"]).astype(int)
    Image.fromarray(fo["rgb"]).save(out / f"{cam.name}_orig.png"); Image.fromarray(fn["rgb"]).save(out / f"{cam.name}_new.png")
    soft_old = fo["seg"] < 0; soft_new = fn["seg"] < 0
    diff = (a != b).any(-1)
    report[cam.name] = {
        "soft_shading_active": getattr(new, "_soft", None) is not None,
        "materials": getattr(getattr(new, "_soft", None), "materials", None),
        "pixels": int(diff.size), "diff_pixels": int(diff.sum()),
        "diff_outside_soft": int((diff & ~soft_old & ~soft_new).sum()),
        "soft_pixels_old": int(soft_old.sum()), "soft_pixels_new": int(soft_new.sum()),
        "seg_changed_nonsoft": int(((fo["seg"] != fn["seg"]) & ~soft_old & ~soft_new).sum()),
    }
    old.close(); new.close()
json.dump(report, open(out / "same_state.json", "w"), indent=1)
print("SAME_STATE", json.dumps(report))
