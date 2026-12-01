"""Isaac probe: open a stage, apply session-layer edits (--edit file.py defining edit(stage)), step, report blow-ups.
usage: <isaac python> probe.py <stage.usda> [--edit e.py] [--seconds 1.5] [--watch prefix ...] [--hz N]"""
import argparse, json, math, os, sys, time
ap = argparse.ArgumentParser()
ap.add_argument("stage"); ap.add_argument("--edit"); ap.add_argument("--seconds", type=float, default=1.5)
ap.add_argument("--watch", nargs="*", default=[]); ap.add_argument("--every", type=int, default=0)
ap.add_argument("--deform", action="store_true")
a = ap.parse_args()
os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"; os.environ["CUDA_VISIBLE_DEVICES"] = "0"
from isaacsim import SimulationApp
app = SimulationApp({"headless": True, "active_cuda_gpus": [0], "physics_gpu": 0, "multi_gpu": False})
from omni.physx import get_physx_interface, get_physx_simulation_interface
from pxr import Usd, UsdPhysics, UsdUtils
physx, sim = get_physx_interface(), get_physx_simulation_interface()
stage = Usd.Stage.Open(a.stage)
stage.SetEditTarget(stage.GetSessionLayer())
if a.edit:
    ns = {}; exec(open(a.edit).read(), ns); print("edit:", ns["edit"](stage), flush=True)
scene = [p for p in stage.Traverse() if p.IsA(UsdPhysics.Scene)][0]
hz = scene.GetAttribute("physxScene:timeStepsPerSecond").Get()
print("solver", scene.GetAttribute("physxScene:solverType").Get(), "hz", hz)
bodies = [str(p.GetPath()) for p in stage.Traverse() if p.HasAPI(UsdPhysics.RigidBodyAPI) and p.IsActive()]
deformables = [p for p in stage.Traverse() if "OmniPhysicsDeformableBodyAPI" in p.GetAppliedSchemas() and p.IsActive()]
def lows():
    out = {}
    for p in deformables:
        pts = p.GetAttribute("points").Get()
        if pts is not None and len(pts): out[str(p.GetPath()).split("/")[-1]] = min(v[2] for v in pts)
    return out
d0 = lows()
sid = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
sim.attach_stage(sid)
def poses():
    out = {}
    for b in bodies:
        tf = physx.get_rigidbody_transformation(b)
        if tf and tf.get("ret_val"): out[b] = [float(v) for v in tf["position"]]
    return out
dt = 1.0 / hz; t = 0.0
sim.simulate(dt, t); sim.fetch_results(); t += dt
start = poses(); prev = start
n = int(a.seconds * hz); first_bad = None; t0 = time.time()
for k in range(n):
    sim.simulate(dt, t); sim.fetch_results(); t += dt
    if a.every and (k % a.every == 0 or k < 20):
        cur = poses()
        bad = [b for b, p in cur.items() if not all(map(math.isfinite, p))]
        step = sorted(((math.dist(cur[b], prev[b]) if b not in bad else 1e9, b) for b in cur), reverse=True)[:3]
        if bad and first_bad is None: first_bad = (k, bad[:5])
        w = {b.split("/")[-2] + "/" + b.split("/")[-1]: [round(x, 4) for x in cur[b]] for b in cur if any(b.startswith(x) for x in a.watch)}
        print(k, "maxstep", [(round(s, 5), b) for s, b in step], "nonfinite", len(bad), w if w else "", flush=True)
        prev = cur
end = poses()
drift = sorted(((math.dist(end[b], start[b]) if all(map(math.isfinite, end[b])) else float("inf"), b) for b in end if b in start), reverse=True)
print("steps", n, "wall", round(time.time() - t0, 1), "first_bad", first_bad)
print("worst drift", [(round(d, 4), b) for d, b in drift[:12]])
print("n over 2cm", sum(1 for d, b in drift if not d < 0.02), "n nonfinite", sum(1 for d, b in drift if d == float("inf")))
if a.deform or deformables:
    d1 = lows(); print("deform drop", sorted(((round(d0[k] - d1[k], 4), k) for k in d0 if k in d1), reverse=True)[:8])
sim.detach_stage(); app.close()
