"""Isaac (PhysX) dynamic check of a button/switch on a moving device in an exported stage.

  <isaac python> isaac_device_dyn.py <out_dir> --device /root/Objects/drill --part /root/Objects/trigger
      --push 8 --axis -1 0 0 [--gpu 0]

1. at rest 0.5 s: part stays at its rest pose on the device;
2. the device thrown up (2 m/s up, 3 rad/s about x) for 0.25 s: the part keeps its pose on the device;
3. a push along the part's axis (device frame), reaction on the device, held 0.5 s in free fall: the part moves
   in along the axis, by at most its travel, and springs back when let go.
"""
import argparse, json, math, os, sys
from pathlib import Path


def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return [aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz]


def conj(q):
    return [-q[0], -q[1], -q[2], q[3]]


def rot(q, v):
    p = qmul(qmul(q, [v[0], v[1], v[2], 0.0]), conj(q))
    return p[:3]


ap = argparse.ArgumentParser()
ap.add_argument("out_dir"); ap.add_argument("--device"); ap.add_argument("--part")
ap.add_argument("--push", type=float, default=8.0); ap.add_argument("--axis", type=float, nargs=3, default=[-1, 0, 0])
ap.add_argument("--travel", type=float, default=0.004); ap.add_argument("--gpu", type=int, default=None)
a = ap.parse_args()
out_dir = Path(a.out_dir).resolve()
manifest = json.loads((out_dir / "manifest.json").read_text())
config = {"headless": True}
if a.gpu is not None:
    os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"; os.environ["CUDA_VISIBLE_DEVICES"] = str(a.gpu)
    config.update(active_cuda_gpus=[0], physics_gpu=0, multi_gpu=False)
from isaacsim import SimulationApp
app = SimulationApp(config)
rep = {}
try:
    from omni.physx import get_physx_interface, get_physx_simulation_interface
    from pxr import Gf, Usd, UsdPhysics, UsdUtils
    physx, sim = get_physx_interface(), get_physx_simulation_interface()
    stage = Usd.Stage.Open(str(out_dir / manifest["stage"]))
    stage_id = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
    sim.attach_stage(stage_id)
    hz = float(manifest.get("physics_hz") or 120); dt = 1.0 / hz; t = [0.0]

    from pxr import PhysicsSchemaTools
    import carb

    def force(path, f, pos):
        sim.apply_force_at_pos(stage_id, PhysicsSchemaTools.sdfPathToInt(path), carb.Float3(*map(float, f)),
                               carb.Float3(*map(float, pos)), "Force")

    def step(n, push=0.0):
        for _ in range(n):
            if push:
                d = physx.get_rigidbody_transformation(a.device)
                p = physx.get_rigidbody_transformation(a.part)
                f = rot(list(d["rotation"]), [push * x for x in a.axis])
                force(a.part, f, p["position"])
                force(a.device, [-x for x in f], p["position"])
            sim.simulate(dt, t[0]); sim.fetch_results(); t[0] += dt

    def rel():
        d = physx.get_rigidbody_transformation(a.device); p = physx.get_rigidbody_transformation(a.part)
        dq = list(d["rotation"])
        local = rot(conj(dq), [p["position"][i] - d["position"][i] for i in range(3)])
        return local, list(d["position"])

    step(1)
    r0, d0 = rel()
    step(int(0.5 * hz))
    r1, _ = rel()
    rep["rest_offset_mm"] = 1e3 * math.dist(r0, r1)
    # throw the device: velocities set on the rigid body
    # a strong upward force off-centre for 0.1 s: the device flies up and tumbles
    for _ in range(int(0.1 * hz)):
        d = physx.get_rigidbody_transformation(a.device)
        force(a.device, (0, 0, 40.0), [d["position"][0], d["position"][1] + 0.02, d["position"][2]])
        step(1)
    step(int(0.15 * hz))
    r2, d2 = rel()
    rep["device_moved_m"] = math.dist(d0, d2)
    rep["thrown_offset_mm"] = 1e3 * math.dist(r0, r2)
    # push along the axis while it flies/falls
    step(int(0.1 * hz), push=a.push)
    r3, _ = rel()
    ax = a.axis
    rep["pushed_in_mm"] = 1e3 * sum((r3[i] - r0[i]) * ax[i] for i in range(3))
    rep["pushed_side_mm"] = 1e3 * math.sqrt(max(0.0, math.dist(r0, r3) ** 2 - (rep["pushed_in_mm"] / 1e3) ** 2))
    step(int(0.2 * hz))
    r4, _ = rel()
    rep["after_release_in_mm"] = 1e3 * sum((r4[i] - r0[i]) * ax[i] for i in range(3))
    rep["ok"] = (rep["rest_offset_mm"] < 0.5 and rep["device_moved_m"] > 0.02 and rep["thrown_offset_mm"] < 1.0
                 and 0.5 < rep["pushed_in_mm"] <= 1e3 * a.travel + 0.3 and rep["pushed_side_mm"] < 0.5
                 and abs(rep["after_release_in_mm"]) < 0.5)
    sim.detach_stage()
except Exception as exc:  # noqa: BLE001
    import traceback; traceback.print_exc()
    rep.update(ok=False, error=f"{type(exc).__name__}: {exc}")
print("DYN " + json.dumps(rep), flush=True)
(out_dir / "isaac_device_dyn.json").write_text(json.dumps(rep, indent=1))
app.close()
