"""settle_probe.py --bundle B --twin T --prefix P [--prefix P2] --out OUT.json [--seconds 12] [--goal G]
Simulate the start (or a goal) with nothing held; record positions of rigid bodies under each prefix every 0.25 s
and the final poses. Isaac python. (fixer2, 2026-11-13)"""
import argparse, json, sys
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument("--bundle", required=True); ap.add_argument("--twin", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--prefix", action="append", required=True); ap.add_argument("--match", default=""); ap.add_argument("--seconds", type=float, default=12.0); ap.add_argument("--sample", type=float, default=0.25)
ap.add_argument("--goal", default=None); ap.add_argument("--task", default=None); ap.add_argument("--info", default=None); ap.add_argument("--damp", type=float, default=0.0); ap.add_argument("--damp-seconds", type=float, default=0.0); ap.add_argument("--doab", default=str(Path.home() / "rss/isaac_doab"))
a = ap.parse_args()
sys.path.insert(0, a.doab)
import level1 as L1
app = L1.start_app(None)
from pxr import Usd, UsdPhysics, UsdUtils
from omni.physx import get_physx_interface, get_physx_simulation_interface
import doab_eval as de
bundle, twin = Path(a.bundle).resolve(), Path(a.twin).resolve()
import doab_eval as de
if a.task:
    manifest, _checks, info = de.eval_package(bundle, Path(a.task).resolve(), Path(a.info).resolve()); twin = bundle
else:
    manifest = json.loads((bundle / "manifest.json").read_text()); info = None
stage = L1.open_stage(bundle / manifest["stage"], False)
if a.goal:
    info = info or de.load_twin_info(twin, bundle=bundle)
    pre = de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=manifest)
    L1.apply_goal(stage, manifest, json.loads(Path(a.goal).read_text()), pre)
from pxr import PhysxSchema, Gf, UsdGeom
def set_damp(v):
    for p0 in a.prefix:
        for p in Usd.PrimRange(stage.GetPrimAtPath(p0)):
            if p.HasAPI(UsdPhysics.RigidBodyAPI) and a.match in str(p.GetPath()):
                api = PhysxSchema.PhysxRigidBodyAPI.Apply(p)
                api.CreateLinearDampingAttr().Set(v); api.CreateAngularDampingAttr().Set(v)
if a.damp > 0: set_damp(a.damp)
physx, sim = get_physx_interface(), get_physx_simulation_interface()
sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
bodies = []
for p0 in a.prefix:
    bodies += [str(p.GetPath()) for p in Usd.PrimRange(stage.GetPrimAtPath(p0)) if p.HasAPI(UsdPhysics.RigidBodyAPI) and a.match in str(p.GetPath())]
hz = float(manifest.get("physics_hz") or 120); dt = 1 / hz; t = 0.0
series = {b: [] for b in bodies}; times = []
def snap():
    times.append(round(t, 3))
    for b in bodies:
        g = physx.get_rigidbody_transformation(b)
        series[b].append([float(v) for v in g["position"]] if g and g.get("ret_val") else None)
snap()
n = int(a.seconds * hz); every = max(1, int(a.sample * hz))
nd = int(a.damp_seconds * hz)
for i in range(n):
    if a.damp > 0 and i == nd and nd > 0:
        set_damp(0.0)
    sim.simulate(dt, t); sim.fetch_results(); t += dt
    if (i + 1) % every == 0: snap()
final = {}
# joint frames (world) of chain joints, from settled body poses
def wpt(b, lp):
    g = physx.get_rigidbody_transformation(b)
    q = g["rotation"]; R = Gf.Rotation(Gf.Quatd(q[3], q[0], q[1], q[2]))
    v = R.TransformDir(Gf.Vec3d(*lp)); return [g["position"][i] + v[i] for i in range(3)]
jpts = []
for p0 in a.prefix:
    for p in Usd.PrimRange(stage.GetPrimAtPath(p0)):
        if not p.IsA(UsdPhysics.Joint) or a.match not in str(p.GetPath()): continue
        J = UsdPhysics.Joint(p); b0 = J.GetBody0Rel().GetTargets(); b1 = J.GetBody1Rel().GetTargets()
        for bb, lp in ((b1, J.GetLocalPos1Attr().Get()), (b0, J.GetLocalPos0Attr().Get())):
            if bb and str(bb[0]) in series and lp is not None:
                jpts.append([str(p.GetPath()), str(bb[0]), wpt(str(bb[0]), lp)]); break
for b in bodies:
    g = physx.get_rigidbody_transformation(b)
    if g and g.get("ret_val"): final[b] = [float(v) for v in (*g["position"], *g["rotation"])]
Path(a.out).write_text(json.dumps({"joints": jpts, "times": times, "series": series, "final": final, "hz": hz}))
print("probe done", len(bodies), "bodies", a.seconds, "s")
app.close()
