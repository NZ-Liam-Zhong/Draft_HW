# gen063.py (fixer6b): 063f1648 wallets-into-mailers. Run with isaac python in the scene work dir.
# Writes staged/twin/task.json (+14 one-to-one containment checks), goal_in.json (14 mailers stacked flat on the
# right, each wallet turned 90 deg about z to lie along the bag's 0.28 m interior), pack_cfg.json.
import json, math, sys
import numpy as np
from pxr import Usd, UsdGeom

PITCH = float(sys.argv[1]) if len(sys.argv) > 1 else 0.027
PITCHES = json.loads(sys.argv[2]) if len(sys.argv) > 2 else None  # per-layer pitch (layer i -> i+1)
CLEAR = float(sys.argv[3]) if len(sys.argv) > 3 else None
Y_C = 0.235          # runner spans y 0.095..0.335; bag 0.20 wide -> 0.135..0.335 (fully on the runner)
X_MIN = 0.19         # bag x span 0.30 (incl. 0.02 lip at the mouth, +x) -> 0.19..0.49 inside region x 0.18..0.5
RUNNER_TOP = 0.753
RO = 0.0001

s = Usd.Stage.Open("staged/isaac/scene.usda")
pts = {}
for p in s.Traverse():
    n = str(p.GetPath())
    for i in range(1, 15):
        if n == f"/root/Deformables/mailer_{i:02d}" and p.GetAttribute("points"):
            P = np.array(p.GetAttribute("points").Get(), float)
            M = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)).T
            pts[i] = P @ M[:3, :3].T + M[:3, 3]
assert len(pts) == 14, sorted(pts)

src_task = json.load(open("src/twin/task.json"))
task = json.loads(json.dumps(src_task))
for i in range(1, 15):
    task["success"]["checks"].append({
        "measure": "containment", "args": {"a": f"wallet_{i:02d}", "b": f"mailer_{i:02d}"},
        "op": ">=", "value": 1.0, "units": "fraction", "hold_s": 1.0, "holds_at_start": False,
        "why": "fixer6b 2026-11-14: one-to-one bagging (wallet_i inside its own mailer_i: the evaluator's bag-pocket "
               "test -- centre between the films, no film through it, film holding it up); the region checks alone "
               "passed with the wallets through the films (L1 NOT SHOWN)"})
json.dump(task, open("staged/twin/task.json", "w"), indent=2)

poses = {}
q_w = [0.0, 0.0, math.sqrt(0.5), math.sqrt(0.5)]  # wallet long side (local y, 0.19) along world x
for i in range(1, 15):
    W = pts[i]
    lo, hi = W.min(0), W.max(0)
    bottom = RUNNER_TOP + RO + (sum(PITCHES[:i - 1]) if PITCHES else (i - 1) * PITCH)
    d = [X_MIN - lo[0], Y_C - 0.5 * (lo[1] + hi[1]), bottom - lo[2]]
    poses[f"mailer_{i:02d}"] = [round(v, 6) for v in d] + [0, 0, 0, 1]
    xin = X_MIN + 0.5 * ((hi[0] - lo[0]) - 0.02)  # interior centre (closed end .. mouth, lip excluded)
    poses[f"wallet_{i:02d}"] = [round(xin, 6), Y_C, round(bottom + 0.0006 + 0.011, 6)] + q_w
goal = {"poses": poses, "joints": {}, "mechanisms": {},
        "why": f"fixer6b: 14 mailers stacked flat on the right (pitch {PITCH} m), each with its own wallet laid along "
               "the bag; bags packed round their contents by the deployed packer (isaac_pack b911)"}
json.dump(goal, open("goal_in.json", "w"), indent=1)
cfg = {"centre_items": [f"mailer_{i:02d}" for i in range(1, 15)],
       "why_centre": "fixer6b: each wallet centred in its mailer interior"}
if CLEAR:
    cfg["clear_m"] = CLEAR
    cfg["why_clear"] = f"fixer6b: tent start clearance {CLEAR*1000:.1f} mm (default 2.2 left mailer_04 2.19 mm clear); start shape only, rest untouched"
if PITCHES:
    goal["why"] += f"; per-layer pitch (each bag's tent height + margin): {PITCHES}"
json.dump(goal, open("goal_in.json", "w"), indent=1)
json.dump(cfg, open("pack_cfg.json", "w"), indent=1)
print("ok", PITCH, poses["mailer_01"], poses["wallet_01"], poses["wallet_14"])
