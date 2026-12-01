"""Isaac (PhysX) dynamic check of soft joins in an exported stage: each named mechanism's rigid body is lifted
(an upward force of twice its weight for 0.3 s) and its soft patch must ride it.

  <isaac python> isaac_soft_dyn.py <out_dir> --mech pad_snap cord_plug ribbon_join [--gpu 0]

A patch held by an attachment: its nodes (the attachment's vtxIndicesSrc0) in the body's frame move < 3 mm while
the body rises > 2 cm. A rod's patch (a FixedJoint to its capsule): the capsule in the body's frame moves < 2 mm.
"""
import argparse, json, math, os
from pathlib import Path


def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return [aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz]


def conj(q):
    return [-q[0], -q[1], -q[2], q[3]]


def rot(q, v):
    return qmul(qmul(q, [v[0], v[1], v[2], 0.0]), conj(q))[:3]


ap = argparse.ArgumentParser()
ap.add_argument("out_dir"); ap.add_argument("--mech", nargs="+", required=True); ap.add_argument("--gpu", type=int)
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
    from pxr import Usd, UsdPhysics, UsdUtils, PhysicsSchemaTools
    import carb
    physx, sim = get_physx_interface(), get_physx_simulation_interface()
    stage = Usd.Stage.Open(str(out_dir / manifest["stage"]))
    stage_id = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
    sim.attach_stage(stage_id)
    hz = float(manifest.get("physics_hz") or 120); dt = 1.0 / hz; t = [0.0]
    desc = {d["name"]: d for d in manifest["mechanisms"]}

    def pose(path):
        g = physx.get_rigidbody_transformation(path)
        return list(g["position"]), list(g["rotation"])

    def step(n, lift=()):
        for _ in range(n):
            for path, f in lift:
                p, _ = pose(path)
                sim.apply_force_at_pos(stage_id, PhysicsSchemaTools.sdfPathToInt(path), carb.Float3(0.0, 0.0, f),
                                       carb.Float3(*map(float, p)), "Force")
            sim.simulate(dt, t[0]); sim.fetch_results(); t[0] += dt

    def patch(name):
        """The patch's points (or its capsule's origin) in the rigid body's frame."""
        d = desc[name]; soft = d["params"]["soft"]
        body = [b for b in d["bodies"] if b not in (soft.get("path"), soft.get("capsule"))][0]
        bp, bq = pose(body)
        if soft.get("kind") == "rope":
            pts = [pose(soft["capsule"])[0]]
        else:
            att = stage.GetPrimAtPath(soft["attachment"])
            vtx = list(att.GetAttribute("omniphysics:vtxIndicesSrc0").Get())
            mesh = stage.GetPrimAtPath(soft["path"])
            allp = mesh.GetAttribute("points").Get()
            pts = [tuple(map(float, allp[i])) for i in vtx]
        return body, bp, [rot(conj(bq), [p[i] - bp[i] for i in range(3)]) for p in pts]

    step(2)
    start = {n: patch(n) for n in a.mech}
    lift = []
    for n, (body, _, _) in start.items():
        mass = UsdPhysics.MassAPI(stage.GetPrimAtPath(body)).GetMassAttr().Get()
        lift.append((body, 2.0 * 9.81 * float(mass)))
    step(int(0.3 * hz), lift=lift)
    for n in a.mech:
        body, b0, p0 = start[n]
        _, b1, p1 = patch(n)
        off = max(math.dist(x, y) for x, y in zip(p0, p1))
        rise = b1[2] - b0[2]
        lim = 0.002 if desc[n]["params"]["soft"].get("kind") == "rope" else 0.003
        rep[n] = {"body": body, "body_rise_m": round(rise, 4), "patch_offset_on_body_mm": round(1e3 * off, 3),
                  "points": len(p0), "ok": rise > 0.02 and off < lim}
    rep["ok"] = all(r["ok"] for r in rep.values() if isinstance(r, dict))
    sim.detach_stage()
except Exception as exc:  # noqa: BLE001
    import traceback; traceback.print_exc()
    rep.update(ok=False, error=f"{type(exc).__name__}: {exc}")
print("DYN " + json.dumps(rep), flush=True)
(out_dir / "isaac_soft_dyn.json").write_text(json.dumps(rep, indent=1))
app.close()
