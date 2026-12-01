"""stage_pull.py <export_dir> <out.json> seal=<name> point=<k> mode=ramp|const F=<N> [rest=0.3] [secs=1.0]

On an exported stage (as isaac_check steps it: sim.simulate / fetch_results at the manifest's physics_hz): rest
``rest`` s, then pull the seal point's top strip along the joint's normal (bottom -> top, the strip's local z) with a
force ramped 0 -> F over ``secs`` (mode=ramp) or held at F (mode=const) for ``secs``. Reports the point's relative
motion (top in bottom's frame vs t=0) over time and the force at which it first exceeds 1 mm."""
import json
import math
import os
import sys
from pathlib import Path

out_dir, out_json = Path(sys.argv[1]).resolve(), sys.argv[2]
kv = dict(a.split("=", 1) for a in sys.argv[3:])
seal, k, mode, F = kv["seal"], int(kv.get("point", 0)), kv.get("mode", "ramp"), float(kv["F"])
rest_s, secs = float(kv.get("rest", 0.3)), float(kv.get("secs", 1.0))
os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
_vis = [x for x in os.environ.get("CUDA_VISIBLE_DEVICES", "").split(",") if x.strip()]
if _vis:
    os.environ["CUDA_VISIBLE_DEVICES"] = _vis[0]
from isaacsim import SimulationApp

app = SimulationApp({"headless": True, "active_cuda_gpus": [0], "physics_gpu": 0, "multi_gpu": False})
from omni.physx import get_physx_interface, get_physx_simulation_interface
from pxr import Gf, Sdf, Usd, UsdUtils

manifest = json.loads((out_dir / "manifest.json").read_text())
stage = Usd.Stage.Open(str(out_dir / manifest["stage"]))
top, bot = f"/root/Mechanisms/{seal}/top_{k}", f"/root/Mechanisms/{seal}/bottom_{k}"
desc = next(d for d in manifest["mechanisms"] if d["name"] == seal)
pairs = desc["params"]["points"][k].get("pair_bodies") or [[bot, top]]
spread = kv.get("spread", "1") == "1"
pulled = [t for _, t in pairs] if spread else [top]
fas = []
for tpath in pulled:
    tp = stage.GetPrimAtPath(tpath)
    tp.AddAppliedSchema("PhysxForceAPI")
    tp.CreateAttribute("physxForce:forceEnabled", Sdf.ValueTypeNames.Bool).Set(True)
    tp.CreateAttribute("physxForce:worldFrameEnabled", Sdf.ValueTypeNames.Bool).Set(False)  # seal frame: +z = normal
    tp.CreateAttribute("physxForce:mode", Sdf.ValueTypeNames.Token).Set("force")
    a = tp.CreateAttribute("physxForce:force", Sdf.ValueTypeNames.Float3)
    a.Set(Gf.Vec3f(0, 0, 0)); fas.append(a)
share = 1.0 / len(fas)
physx, sim = get_physx_interface(), get_physx_simulation_interface()
sid = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
sim.attach_stage(sid)


def tf(b):
    g = physx.get_rigidbody_transformation(b)
    return list(g["position"]), list(g["rotation"])


def conj(q):
    return [-q[0], -q[1], -q[2], q[3]]


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return [aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz]


def rot(q, v):
    return qmul(qmul(q, [*v, 0.0]), conj(q))[:3]


def rel(b0=bot, b1=top):
    (pa, qa), (pb, qb) = tf(b0), tf(b1)
    return rot(conj(qa), [pb[i] - pa[i] for i in range(3)]), qmul(conj(qa), qb)


hz = float(manifest.get("physics_hz") or 120)
dt, t = 1.0 / hz, 0.0
p0, q0 = rel()
pair0 = [rel(a, b)[0] for a, b in pairs]
res = {"pairs": len(pairs), "pulled_bodies": len(fas), "args": kv, "physics_hz": hz, "first_over_1mm": None, "trace": []}
n_rest, n_pull = int(rest_s * hz), int(secs * hz)
for i in range(n_rest + n_pull):
    f = 0.0 if i < n_rest else (F * (i - n_rest) / n_pull if mode == "ramp" else F)
    for a in fas:
        a.Set(Gf.Vec3f(0.0, 0.0, float(f) * share))
    sim.simulate(dt, t)
    sim.fetch_results()
    t += dt
    p1, q1 = rel()
    moved = math.dist(p0, p1)
    turned = 2.0 * math.acos(min(1.0, abs(sum(a * b for a, b in zip(q0, q1)))))
    if i % max(1, int(hz / 20)) == 0:
        res["trace"].append([round(t, 3), round(f, 4), round(moved * 1e3, 3), round(turned, 4),
                             [round((p1[j] - p0[j]) * 1e3, 3) for j in range(3)]])
    if res["first_over_1mm"] is None and moved > 1e-3:
        res["first_over_1mm"] = {"t": round(t, 4), "force_n": round(f, 4), "pulling": i >= n_rest}
res["end"] = {"moved_mm": round(moved * 1e3, 3), "turned_rad": round(turned, 4), "force_n": f,
              "max_pair_moved_mm": round(max(math.dist(p, rel(a, b)[0]) for p, (a, b) in zip(pair0, pairs)) * 1e3, 3)}
res["rest_moved_mm_before_pull"] = res["trace"][max(0, n_rest // max(1, int(hz / 20)) - 1)][2] if res["trace"] else None
print("STAGE_PULL", json.dumps({k2: v for k2, v in res.items() if k2 != "trace"}))
Path(out_json).write_text(json.dumps(res, indent=1))
app.close()
