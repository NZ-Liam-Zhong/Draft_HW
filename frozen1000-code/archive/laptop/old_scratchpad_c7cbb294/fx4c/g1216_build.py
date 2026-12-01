"""fixer4c GX011216: goal with the puller unfolded. Handles apart along x, facing each other (handle_right = the
folded-U handle turned over, i.e. rotated 180 deg about y, as unfolding the U does). Each band laid as a straight strip
from its left anchors to its right anchors (no stretch: column arc length = its rest arc length), dropping from anchor
height onto the cart. Straps ride handle_right rigidly. Everything else is the L1 agent's goal.
    python g1216_build.py OUTDIR [XL ZH ZF Y0]"""
import json, sys, numpy as np
from pxr import Usd, UsdGeom
from scipy.spatial.transform import Rotation as R
out = sys.argv[1]
XL, ZH, ZF, Y0 = (float(v) for v in (sys.argv[2:6] if len(sys.argv) > 5 else (-0.20, 0.2005, 0.1925, -0.29)))
st = Usd.Stage.Open("src/isaac/scene.usda"); xc = UsdGeom.XformCache()
M = lambda p: np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(p))).T
mech = {}
for p in st.GetPrimAtPath("/root/Mechanisms").GetChildren():
    r = p.GetCustomDataByKey("rss")
    if r and "mechanism" in r:
        m = json.loads(r["mechanism"]); mech[m["name"]] = m
HX, H_OUT, RAMP = 0.0515, 0.012, 0.03          # anchor x in handle frame; flat run out of the handle; ramp length (x)
g = json.load(open("out/doability/goal.json"))
# layout v2: handle_right (body_2, carries the straps) upright on the left; handle_left (body, no straps) turned over
# about y on the right (as unfolding the U does), resting 2 mm higher (it lies over two 1 mm deck bolts)
ZHB = ZH + 0.002
deform = {}
lens = []
for k in range(3):
    pp = f"/root/Deformables/puller_band_{k}"; prim = st.GetPrimAtPath(pp)
    rest = np.array(prim.GetAttribute("omniphysics:restShapePoints").Get(), float).reshape(67, 5, 3)
    s = np.concatenate([np.zeros((1, 5)), np.cumsum(np.linalg.norm(np.diff(rest, axis=0), axis=2), axis=0)])  # per column
    lens.append(s[-1])
L = float(np.mean([l.mean() for l in lens]))
xb = XL + HX                                   # row 66 end: body_2 anchors (body_2 at XL, upright)
span = L - (2 * H_OUT + np.hypot(RAMP, ZHB - ZF) + np.hypot(RAMP, ZH - ZF)) + 2 * H_OUT + 2 * RAMP
xa = xb + span                                 # row 0 end: body anchors (body turned over, anchor faces -x)
XR = xa + HX                                   # body origin
knots = np.array([[xa, ZHB], [xa - H_OUT, ZHB], [xa - H_OUT - RAMP, ZF], [xb + H_OUT + RAMP, ZF], [xb + H_OUT, ZH], [xb, ZH]])
kl = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(knots, axis=0), axis=1))])
def P(sv):
    return np.c_[np.interp(sv, kl, knots[:, 0]), np.interp(sv, kl, knots[:, 1])]
for k in range(3):
    pp = f"/root/Deformables/puller_band_{k}"; prim = st.GetPrimAtPath(pp)
    rest = np.array(prim.GetAttribute("omniphysics:restShapePoints").Get(), float).reshape(67, 5, 3)
    s = np.concatenate([np.zeros((1, 5)), np.cumsum(np.linalg.norm(np.diff(rest, axis=0), axis=2), axis=0)])
    ay = np.array(mech[f"band_{k}_left"]["params"]["soft"]["anchors_in_body_m"])[:, 1]
    W = np.zeros((67, 5, 3))
    for c in range(5):
        sc = s[:, c] * (kl[-1] / s[-1, c])          # each column spans the path exactly (lengths agree to <0.5 %)
        xz = P(sc); W[:, c, 0] = xz[:, 0]; W[:, c, 1] = Y0 + ay[c]; W[:, c, 2] = xz[:, 1]
    np.save(f"{out}/puller_band_{k}_points.npy", W.reshape(-1, 3).astype(np.float32))
    deform[f"puller_band_{k}"] = {"file": f"puller_band_{k}_points.npy", "frame": "world", "n": 335,
        "source": f"fixer4c g1216_build.py: straight strip anchor to anchor, ramps to the cart (z {ZF}); column stretch "
                  f"{(kl[-1] / s[-1]).min():.4f}-{(kl[-1] / s[-1]).max():.4f}"}
    g["poses"].pop(f"puller_band_{k}", None)
# handles
qF = [0.0, 1.0, 0.0, 0.0]
g["poses"]["handle_left"] = [round(XR, 5), Y0, ZHB] + qF; g["poses"]["handle_right"] = [XL, Y0, ZH, 0, 0, 0, 1]
# straps: rigid with body_2, start -> goal (upright)
Mb = M("/root/Objects/body_2"); Rb = Mb[:3, :3] / np.linalg.norm(Mb[:3, :3], axis=0); tb = Mb[:3, 3]
Rg = np.eye(3); tg = np.array([XL, Y0, ZH])
for k in range(2):
    pp = f"/root/Deformables/handle_strap_{k}"; Ms = M(pp)
    v = np.array(st.GetPrimAtPath(pp).GetAttribute("points").Get(), float); Wst = v @ Ms[:3, :3].T + Ms[:3, 3]
    Wg = ((Wst - tb) @ Rb) @ Rg.T + tg
    np.save(f"{out}/handle_strap_{k}_points.npy", Wg.astype(np.float32))
    deform[f"handle_strap_{k}"] = {"file": f"handle_strap_{k}_points.npy", "frame": "world", "n": int(len(Wg)),
        "source": "fixer4c: rigid with handle_right (upright), start shape"}
    g["poses"].pop(f"handle_strap_{k}", None)
    print(f"strap_{k} goal z {Wg[:, 2].min():.4f}..{Wg[:, 2].max():.4f}")
g["deformable_points"] = deform
g["_note"] = "fixer4c: L1 agent goal (lid, bag, sheet, carton_tuck unchanged) + puller unfolded (bands as strips; handle_left turned over, handle_right upright with its straps)"
json.dump(g, open(f"{out}/goal.json", "w"), indent=1)
print(f"L={L:.4f} span {span:.4f} body x {XR:.4f} body_2 x {XL} handle distance {np.hypot(XR - XL, ZHB - ZH):.4f}")
