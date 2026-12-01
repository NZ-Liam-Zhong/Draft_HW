"""pair_rest.py <export_dir> <out.json> [secs=1.5]: rest the stage as isaac_check does and report, per closed seal, the
largest change of any lip node pair's relative position (top tie in bottom tie's frame) -- the lips' own gap, which a
hub coupling's descriptor bodies would not show. Needs params.points[k].pair_bodies (pair / hub couplings)."""
import json
import math
import os
import sys
from pathlib import Path

out_dir, out_json = Path(sys.argv[1]).resolve(), sys.argv[2]
kv = dict(a.split("=", 1) for a in sys.argv[3:])
secs = float(kv.get("secs", 1.5))
os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
_vis = [x for x in os.environ.get("CUDA_VISIBLE_DEVICES", "").split(",") if x.strip()]
if _vis:
    os.environ["CUDA_VISIBLE_DEVICES"] = _vis[0]
from isaacsim import SimulationApp

app = SimulationApp({"headless": True, "active_cuda_gpus": [0], "physics_gpu": 0, "multi_gpu": False})
from omni.physx import get_physx_interface, get_physx_simulation_interface
from pxr import Usd, UsdUtils

manifest = json.loads((out_dir / "manifest.json").read_text())
stage = Usd.Stage.Open(str(out_dir / manifest["stage"]))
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
    pa, qa, pb = list(g0["position"]), list(g0["rotation"]), list(g1["position"])
    v = [pb[i] - pa[i] for i in range(3)]
    return qmul(qmul(conj(qa), [*v, 0.0]), qa)[:3]


seals = [d for d in manifest["mechanisms"] if d.get("type") == "seal" and d["initial_state"] == d["break"]["from_state"]]
pairs = {d["name"]: [(k, i, b0, b1) for k, p in enumerate(d["params"]["points"])
                     for i, (b0, b1) in enumerate(p.get("pair_bodies") or [p["bodies"]])] for d in seals}
start = {s: [rel(b0, b1) for _, _, b0, b1 in ps] for s, ps in pairs.items()}
hz = float(manifest.get("physics_hz") or 120)
dt, t = 1.0 / hz, 0.0
for _ in range(int(secs * hz)):
    sim.simulate(dt, t)
    sim.fetch_results()
    t += dt
res = {}
for s, ps in pairs.items():
    moved = [math.dist(a, rel(b0, b1)) for a, (_, _, b0, b1) in zip(start[s], ps)]
    worst = max(range(len(moved)), key=lambda j: moved[j])
    per_point = {}
    for (k, _, _, _), m in zip(ps, moved):
        per_point[k] = max(per_point.get(k, 0.0), m)
    res[s] = {"max_pair_gap_change_mm": round(moved[worst] * 1e3, 3), "worst_pair": [ps[worst][0], ps[worst][1]],
              "per_point_max_mm": {str(k): round(v * 1e3, 3) for k, v in per_point.items()},
              "pairs_over_2mm": sum(m > 2e-3 for m in moved), "pairs": len(moved)}
print("PAIR_REST", json.dumps(res))
Path(out_json).write_text(json.dumps(res, indent=1))
app.close()
