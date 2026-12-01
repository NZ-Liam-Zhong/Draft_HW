# probe2.py <out_dir> <variant> : papers' point bounds before/after 1.5 s
import json, sys
from pathlib import Path
out = Path(sys.argv[1]); variant = sys.argv[2] if len(sys.argv) > 2 else "none"
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
from omni.physx import get_physx_interface, get_physx_simulation_interface
from pxr import Usd, UsdUtils, UsdPhysics, Sdf
import numpy as np
physx, sim = get_physx_interface(), get_physx_simulation_interface()
man = json.loads((out / "manifest.json").read_text())
stage = Usd.Stage.Open(str(out / man["stage"]))
if variant == "noartcab":
    p = stage.GetPrimAtPath("/root/Robots/Asset_2"); p.RemoveAppliedSchema("PhysicsArticulationRootAPI"); p.RemoveAppliedSchema("PhysxArticulationAPI")
if variant == "kincab":
    for p in Usd.PrimRange(stage.GetPrimAtPath("/root/Robots/Asset_2")):
        if p.HasAPI(UsdPhysics.RigidBodyAPI): UsdPhysics.RigidBodyAPI(p).CreateKinematicEnabledAttr(True)
if variant.startswith("respace"):
    gap = float(variant.split("=")[1]) if "=" in variant else 0.0011
    order = ["cabinet_paper_1","cabinet_paper_2","cabinet_paper_3","cabinet_paper_4","cabinet_paper_5","load_paper"]
    for i, n in enumerate(order):
        a = stage.GetPrimAtPath("/root/Deformables/" + n).GetAttribute("points"); P = np.array(a.Get(), float)
        P[:, 2] += (0.7766 + i * gap) - P[:, 2].min()
        from pxr import Vt; a.Set(Vt.Vec3fArray.FromNumpy(P.astype(np.float32)))
papers = [p for p in stage.Traverse() if str(p.GetPath()).startswith("/root/Deformables/") and p.GetAttribute("points") and p.GetAttribute("points").Get() is not None]
def pts(p): return np.array(p.GetAttribute("points").Get(), float)
start = {str(p.GetPath()): pts(p) for p in papers}
sid = UsdUtils.StageCache.Get().Insert(stage).ToLongInt(); sim.attach_stage(sid)
hz = float(man.get("physics_hz") or 120); dt = 1 / hz; t = 0
for k in range(int(1.5 * hz)):
    sim.simulate(dt, t); sim.fetch_results(); t += dt
for p in papers:
    a, b = start[str(p.GetPath())], pts(p)
    print("PAPER", str(p.GetPath()).split('/')[-1], "start", np.round(a.min(0), 3).tolist(), np.round(a.max(0), 3).tolist(), "end", np.round(b.min(0), 3).tolist(), np.round(b.max(0), 3).tolist(), flush=True)
app.close()
