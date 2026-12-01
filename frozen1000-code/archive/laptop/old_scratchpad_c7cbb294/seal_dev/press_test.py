"""press_test.py <export_dir> <out.json> seal=<name> F=<N> [rest=0.3] [press=1.0] [after=0.3]

Press a closed seal shut: after ``rest`` s, push every point's top side toward its bottom side (-z of the seal frame)
with a total force F, split evenly over all top bodies (strips: top_k; pair / hub couplings: the top lip-node tie
bodies, i.e. on the lip itself), for ``press`` s, then release for ``after`` s. Reports per point the relative motion
of its descriptor bodies (as isaac_check measures point 0) at peak and at the end, and the lip-pair gaps where ties exist.
held = every point under 2 mm and 0.02 rad at the end and never over 2 mm during the press."""
import json
import math
import os
import sys
from pathlib import Path

out_dir, out_json = Path(sys.argv[1]).resolve(), sys.argv[2]
kv = dict(a.split("=", 1) for a in sys.argv[3:])
seal, F = kv["seal"], float(kv["F"])
rest_s, press_s, after_s = float(kv.get("rest", 0.3)), float(kv.get("press", 1.0)), float(kv.get("after", 0.3))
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
desc = next(d for d in manifest["mechanisms"] if d["name"] == seal)
pts = desc["params"]["points"]
point_bodies = [p["bodies"] for p in pts]
pair_bodies = [p.get("pair_bodies") or [] for p in pts]
tops = [t for k, p in enumerate(pts) for t in ([b for _, b in pair_bodies[k]] or [p["bodies"][1]])]
fas = []
for tpath in tops:
    tp = stage.GetPrimAtPath(tpath)
    tp.AddAppliedSchema("PhysxForceAPI")
    tp.CreateAttribute("physxForce:forceEnabled", Sdf.ValueTypeNames.Bool).Set(True)
    tp.CreateAttribute("physxForce:worldFrameEnabled", Sdf.ValueTypeNames.Bool).Set(False)
    tp.CreateAttribute("physxForce:mode", Sdf.ValueTypeNames.Token).Set("force")
    a = tp.CreateAttribute("physxForce:force", Sdf.ValueTypeNames.Float3)
    a.Set(Gf.Vec3f(0, 0, 0))
    fas.append(a)
physx, sim = get_physx_interface(), get_physx_simulation_interface()
sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())


def conj(q):
    return [-q[0], -q[1], -q[2], q[3]]


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return [aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz]


def rel(b0, b1):
    g0, g1 = physx.get_rigidbody_transformation(b0), physx.get_rigidbody_transformation(b1)
    pa, qa, pb, qb = list(g0["position"]), list(g0["rotation"]), list(g1["position"]), list(g1["rotation"])
    v = [pb[i] - pa[i] for i in range(3)]
    return qmul(qmul(conj(qa), [*v, 0.0]), qa)[:3], qmul(conj(qa), qb)


def motion(a, b):
    (p0, q0), (p1, q1) = a, b
    return math.dist(p0, p1), 2.0 * math.acos(min(1.0, abs(sum(x * y for x, y in zip(q0, q1)))))


start = [rel(*b) for b in point_bodies]
pstart = [[rel(*pb)[0] for pb in pbs] for pbs in pair_bodies]
hz = float(manifest.get("physics_hz") or 120)
dt, t = 1.0 / hz, 0.0
n_rest, n_press, n_after = int(rest_s * hz), int(press_s * hz), int(after_s * hz)
peak = [0.0] * len(pts)
peak_pair = [0.0] * len(pts)
share = F / len(fas)
for i in range(n_rest + n_press + n_after):
    pressing = n_rest <= i < n_rest + n_press
    for a in fas:
        a.Set(Gf.Vec3f(0.0, 0.0, -share if pressing else 0.0))
    sim.simulate(dt, t)
    sim.fetch_results()
    t += dt
    if i % 5 == 0 or i == n_rest + n_press + n_after - 1:
        for k, b in enumerate(point_bodies):
            peak[k] = max(peak[k], motion(start[k], rel(*b))[0])
            if pair_bodies[k]:
                peak_pair[k] = max(peak_pair[k], max(math.dist(p0, rel(*pb)[0]) for p0, pb in zip(pstart[k], pair_bodies[k])))
end = [motion(start[k], rel(*b)) for k, b in enumerate(point_bodies)]
res = {"seal": seal, "F_total_n": F, "break_force_n": desc["break"]["force"], "pressed_bodies": len(fas),
       "coupling": desc["params"].get("coupling", "strips"),
       "points": [{"k": k, "peak_mm": round(peak[k] * 1e3, 3), "end_mm": round(end[k][0] * 1e3, 3),
                   "end_rad": round(end[k][1], 4),
                   "peak_pair_gap_change_mm": round(peak_pair[k] * 1e3, 3) if pair_bodies[k] else None}
                  for k in range(len(pts))]}
res["held"] = all(p["peak_mm"] < 2.0 and p["end_mm"] < 2.0 and p["end_rad"] < 0.02 for p in res["points"])
print("PRESS", json.dumps(res))
Path(out_json).write_text(json.dumps(res, indent=1))
app.close()
