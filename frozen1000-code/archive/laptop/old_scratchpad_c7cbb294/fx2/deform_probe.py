"""deform_probe.py --bundle B --prim P --out OUT.json [--seconds 6] : simulate a bundle at rest, sample a deformable's
points (stage 'points', world) every 0.25 s; save start/final world points and per-sample max motion. Isaac python."""
import argparse, json, sys
from pathlib import Path
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("--bundle", required=True); ap.add_argument("--prim", required=True)
ap.add_argument("--out", required=True); ap.add_argument("--seconds", type=float, default=6.0)
ap.add_argument("--doab", default=str(Path.home() / "rss/isaac_doab"))
a = ap.parse_args(); sys.path.insert(0, a.doab)
import level1 as L1
app = L1.start_app(None)
from pxr import Usd, UsdGeom, UsdUtils
from omni.physx import get_physx_simulation_interface
bundle = Path(a.bundle).resolve(); manifest = json.loads((bundle / "manifest.json").read_text())
stage = L1.open_stage(bundle / manifest["stage"], False)
root = stage.GetPrimAtPath(a.prim)
mesh = root if root.GetAttribute("points").Get() is not None else [c for c in Usd.PrimRange(root) if c.GetAttribute("points").Get() is not None][0]
def world():
    M = np.array(UsdGeom.XformCache().GetLocalToWorldTransform(mesh)); P = np.array(mesh.GetAttribute("points").Get(), float)
    return (np.c_[P, np.ones(len(P))] @ M)[:, :3]
sim = get_physx_simulation_interface(); sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
p0 = world(); hz = float(manifest.get("physics_hz") or 120); dt = 1 / hz; t = 0.0; ser = []
for i in range(int(a.seconds * hz)):
    sim.simulate(dt, t); sim.fetch_results(); t += dt
    if (i + 1) % int(0.25 * hz) == 0:
        p = world(); d = np.linalg.norm(p - p0, axis=1); ser.append([round(t, 2), float(d.max()), int(d.argmax()), float(np.median(d))])
p1 = world()
Path(a.out).write_text(json.dumps({"mesh": str(mesh.GetPath()), "start": p0.tolist(), "final": p1.tolist(), "series": ser}))
print("deform probe done", mesh.GetPath(), ser[-1]); app.close()
