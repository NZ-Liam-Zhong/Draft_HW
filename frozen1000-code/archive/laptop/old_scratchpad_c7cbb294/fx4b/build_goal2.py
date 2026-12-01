"""fixer4b 2026-11-13: goal2 for raw_88898040 = the Isaac-settled state of goal_A (fx4 build_goal.py layout A, a1 packed
sleeve shapes) for everything in the carton (packed sleeves / packed cards collapse under the packages; packed-tie rod
segments), with each hair tie RE-LAID flat (its own rest shape, no stretch) on its card's settled plane, 1.0 mm over it
(card restOffset 0.3 + tie restOffset 0.5 + 0.2 mm), centred on the card. Inputs: diag dump of goal_A's L1 settle.
    python build_goal2.py DIAGDIR GOAL_A OUTDIR"""
import json, sys, numpy as np
from pxr import Usd, UsdGeom
diag, goalA, out = sys.argv[1:4]
d = np.load(f"{diag}/diag_final.npz"); rig = json.load(open(f"{diag}/diag_rigid.json"))
st = Usd.Stage.Open("staged/isaac/scene.usda"); xc = UsdGeom.XformCache()
def usd_world(n):
    p = st.GetPrimAtPath("/root/Deformables/" + n); v = np.array(p.GetAttribute("points").Get(), float)
    M = np.array(xc.GetLocalToWorldTransform(p)).T; return v @ M[:3, :3].T + M[:3, 3]
g = json.load(open(goalA)); g["poses"] = {}; g["deformable_points"] = {}
g["_note"] = "fixer4b goal2: settled goal_A (carton contents) + ties re-laid flat on their cards"
for b, v in rig.items():
    g["poses"][b] = v
for n in d.files:
    if n.startswith("hair_tie_"):
        continue
    np.save(f"{out}/{n}_points.npy", d[n].astype(np.float32))
    g["deformable_points"][n] = {"file": f"{n}_points.npy", "frame": "world", "n": int(len(d[n])), "source": f"Isaac L1 settle of goal_A ({diag})"}
for k in (1, 2):
    c = d[f"backing_card_{k}"]; cc = c.mean(0); U, S, Vt = np.linalg.svd(c - cc); n = Vt[2] * np.sign(Vt[2][2])
    t0 = usd_world(f"hair_tie_{k}"); tc = t0.mean(0)
    # tie rest frame: its own plane (thin axis) -> card plane
    U2, S2, Vt2 = np.linalg.svd(t0 - tc); nt = Vt2[2] * np.sign(Vt2[2][2])
    v = np.cross(nt, n); s = np.linalg.norm(v); cth = float(nt @ n)
    if s < 1e-9: Rm = np.eye(3)
    else:
        vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); Rm = np.eye(3) + vx + vx @ vx * ((1 - cth) / s ** 2)
    t = (t0 - tc) @ Rm.T
    h = (t @ n).min()
    t = t + cc + n * (0.0010 - h)          # lowest tie point 1.0 mm over the card plane
    np.save(f"{out}/hair_tie_{k}_points.npy", t.astype(np.float32))
    g["deformable_points"][f"hair_tie_{k}"] = {"file": f"hair_tie_{k}_points.npy", "frame": "world", "n": int(len(t)),
        "source": "own rest shape (start mesh), laid flat on the settled card plane, 1.0 mm over it, centred on the card"}
    s_ = d[f"sleeve_{k}"]; rel = (s_ - cc) @ n; lat = np.linalg.norm((s_ - cc) - np.outer(rel, n), axis=1) < 0.03
    print(f"pkg{k}: card tilt {np.degrees(np.arccos(n[2])):.1f} deg; tie z {t[:,2].min():.4f}-{t[:,2].max():.4f}; "
          f"film over card centre along n: below {rel[lat & (rel<0)].max()*1000:.1f} mm, above {rel[lat & (rel>0)].min()*1000:.1f} mm")
json.dump(g, open(f"{out}/goal2.json", "w"), indent=1); print("wrote", f"{out}/goal2.json", len(g["poses"]), "poses", len(g["deformable_points"]), "shapes")
