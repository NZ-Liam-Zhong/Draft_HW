import sys, json
from pathlib import Path
sys.path.insert(0, str(Path.home()/"rss/isaac_doab"))
import level1 as L1
app = L1.start_app(0)
import numpy as np, doab_eval as de
b = Path("bundle").resolve(); tw = Path(sys.argv[1]).resolve()
st = L1.open_stage(b/"scene.usda", use_context=False)
sc = de.Scene(b, tw, st, twin_info=de.load_twin_info(tw, bundle=b), physx=None, manifest=json.loads((b/"manifest.json").read_text()))
W = np.load("startdir/initial_bag_points.npy"); P = sc.deform_points(sc.deformable_of("initial_bag"))
print("CHK max_err_mm", float(np.abs(P - W).max()) * 1000, flush=True)
app.close()
