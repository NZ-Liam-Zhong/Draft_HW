# l2op bag spike routine (coordinator 2026-11-18T19:34Z), run by level2_bag.py --pre-attach bag_pins.py --routine bag_routine.py
# Object-level bag tests, NO robot (the parked floating gripper is never moved):
#   BAG_MODE=open   : bottom pin holds, top pin lifts its lip along the bag normal (20 mm/s) up to BAG_LIFT_MAX (0.08 m);
#                     aperture / film stretch logged; hold 1 s; pins released (attachments disabled); 2 s spring-back.
#   BAG_MODE=insert : mouth held open (top pin lifted ~item thickness + 15 mm), item driven along a straight path from its
#                     start pose (up, over, to the mouth, straight in to the target), released, pins released, 2 s settle,
#                     then the scene's OWN L1 checks that name the item are measured (doab_eval Scene.measure).
# Item drive: dead-beat velocity servo by direct wrench (apply_force_at_pos), gravity compensated, |F| <= F_CAP where
#   F_CAP = m (g + 2 m/s^2) + F_film10, F_film10 = E * t * 0.10 * w_item (the bag film's own material: tension of ONE film
#   layer at 10% strain across the item's width at the mouth). Above that the film would be over-stretched, so a run that
#   needs more is reported as TIGHT (push limit), not as a failure of the drive. BAG_F_CAP overrides (diagnostics only);
# contact (push) force = m (v_after - v_predicted) / dt per step. Writes <out>/bag_test.json + <out>/final_state/.
import json, math, os, sys, time
from pathlib import Path
import numpy as np
import carb
from pxr import Gf, UsdGeom, UsdUtils, PhysicsSchemaTools

def _arg(k, d=None):
    v = sys.argv
    return v[v.index(k) + 1] if k in v and v.index(k) + 1 < len(v) else d
OUT = Path(_arg("--out", "."))
SPEC = json.loads(Path(os.environ["BAG_SPEC"]).read_text())
MODE = os.environ.get("BAG_MODE", "open")
LIFT_MAX = float(os.environ.get("BAG_LIFT_MAX", "0.08"))
F_CAP_ENV = os.environ.get("BAG_F_CAP")
BOT_LIFT_ENV = os.environ.get("BAG_BOTTOM_LIFT")
ST, DT = world._stage, world._s.dt
PXS = world._s.sim
def _stage_id():  # as mech_actuate_routine.py: the context stage only if it IS this stage
    try:
        import omni.usd
        ctx = omni.usd.get_context()
        if ctx.get_stage() is not None and ctx.get_stage().GetRootLayer() == ST.GetRootLayer():
            return ctx.get_stage_id()
    except Exception:  # noqa: BLE001
        pass
    return UsdUtils.StageCache.Get().Insert(ST).ToLongInt()
SID = _stage_id()
R = {"mode": MODE, "spec": {k: SPEC[k] for k in ("bag", "item", "bag_prim", "item_prim", "target_from", "mouth_width_m", "bag_depth_m")},
     "dt": DT, "events": []}
def ev(*m):
    s = " ".join(map(str, m)); R["events"].append(f"t={world.t:.3f} {s}"); log(s)

# ---------- bag geometry ----------
BAG = ST.GetPrimAtPath(SPEC["bag_prim"])
def bag_pts():
    m = UsdGeom.Xformable(BAG).ComputeLocalToWorldTransform(0)
    M = np.array([[m[i][j] for j in range(4)] for i in range(4)])
    return np.asarray(BAG.GetAttribute("points").Get(), float) @ M[:3, :3] + M[3, :3]
_fc = list(BAG.GetAttribute("faceVertexCounts").Get()); _fi = list(BAG.GetAttribute("faceVertexIndices").Get())
_E = set(); _k = 0
for c in _fc:
    f = _fi[_k:_k + c]; _k += c
    for i in range(c):
        a, b = int(f[i]), int(f[(i + 1) % c]); _E.add((min(a, b), max(a, b)))
E = np.array(sorted(_E))
P0 = bag_pts()
L0 = np.linalg.norm(P0[E[:, 0]] - P0[E[:, 1]], axis=1)
N = np.array(SPEC["n"]); TOPF, BOTF = SPEC["lips"]["top"]["full"], SPEC["lips"]["bottom"]["full"]
# vertices tied to something: pins (lips) and the bag's own attachments (seal strips etc.), for the stretch location
PINNED = set(SPEC["lips"]["top"]["vtx"]) | set(SPEC["lips"]["bottom"]["vtx"])
ATTACHED = set()
for _x in ST.Traverse():
    if "ttachment" in _x.GetTypeName() and not str(_x.GetPath()).startswith("/World/Doab"):
        _r = _x.GetRelationship("omniphysics:src0")
        if _r and SPEC["bag_prim"] in [str(t) for t in _r.GetTargets()]:
            ATTACHED |= set(int(i) for i in (_x.GetAttribute("omniphysics:vtxIndicesSrc0").Get() or []))
LOOPV = set(SPEC["loop"])
def _vkind(v):
    return "pin" if v in PINNED else "attachment" if v in ATTACHED else "mouth_edge" if v in LOOPV else "film"
C0, C1 = SPEC["corners"]
def mouth_meas(P=None):
    P = bag_pts() if P is None else P
    st = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) / np.maximum(L0, 1e-6)
    a, b = P[TOPF], P[BOTF]
    c0, c1 = P[C0], P[C1]; u = c1 - c0; w = np.linalg.norm(u); u = u / max(w, 1e-9)
    gaps = []
    for f in (0.2, 0.35, 0.5, 0.65, 0.8):
        x = c0 + u * w * f
        pa = a[np.argmin(np.abs((a - c0) @ u - w * f))]; pb = b[np.argmin(np.abs((b - c0) @ u - w * f))]
        gaps.append(float(np.linalg.norm(pa - pb)))
    return {"aperture_mid_mm": round(gaps[2] * 1000, 1), "aperture_min_mm": round(min(gaps[1:4]) * 1000, 1),
            "aperture_stations_mm": [round(g * 1000, 1) for g in gaps],
            "lip_centroid_gap_mm": round(float(np.linalg.norm(a.mean(0) - b.mean(0))) * 1000, 1),
            "mouth_width_mm": round(w * 1000, 1), "stretch_max": round(float(st.max()), 3),
            "stretch_p99": round(float(np.percentile(st, 99)), 3),
            "stretch_at": [_vkind(int(v)) for v in E[int(np.argmax(st))]],
            "edges_over_1p5": int((st > 1.5).sum())}

# ---------- pins (kinematic, moved like the gripper palm: USD xform written before every physics step) ----------
PIN = {}
for lip in [k for k in ("top", "bottom", "body") if k in SPEC["lips"] and SPEC["lips"][k]["vtx"]]:  # v2.8: body pin (never moves)
    pp = f"/World/Doab/BagPin_{lip}"
    pr = ST.GetPrimAtPath(pp)
    if not pr:
        raise RuntimeError(f"pin {pp} missing (pre-attach not run?)")
    tr = pr.GetAttribute("xformOp:translate")
    PIN[lip] = {"path": pp, "tr": tr, "home": np.array(tr.Get(), float), "tgt": np.array(tr.Get(), float),
                "vtx": SPEC["lips"][lip]["vtx"], "att": ST.GetPrimAtPath(pp + "/attachment")}
    PIN[lip]["off"] = P0[PIN[lip]["vtx"]] - PIN[lip]["home"]
def _pin_kin(t):
    for p in PIN.values():
        p["tr"].Set(Gf.Vec3d(*map(float, p["tgt"])))
world._s.kin.append(_pin_kin)
def pin_err_mm(P=None):
    P = bag_pts() if P is None else P
    return {k: round(float(np.linalg.norm(P[p["vtx"]] - (p["tgt"] + p["off"]), axis=1).mean()) * 1000, 2) for k, p in PIN.items()}
def release_pins(which=None):
    for k, p in PIN.items():
        if which is None or k in which:
            p["att"].GetAttribute("omniphysics:attachmentEnabled").Set(False)
    ev(f"pins released (attachmentEnabled=False): {which or 'all'}")
SAMPLES = []
# diag (v2.2): bottom film under the target - start points within 25 mm in-plane of the target and below it along N;
# their mean drift along the inward axis / N tells whether the item drags the bottom film away from under itself
_T0 = np.array(SPEC["target"]["p"], float); _rel0 = P0 - _T0; _h0 = _rel0 @ N
_UNDER = np.where((np.linalg.norm(_rel0 - np.outer(_h0, N), axis=1) < 0.025) & (_h0 < 0))[0]
def drag_diag(P):
    out = {}
    try:
        c, _ = world.pose(SPEC["item_prim"]); out["item_p_mm"] = [round(float(x) * 1000, 1) for x in c]
    except Exception:  # noqa: BLE001
        pass
    if len(_UNDER):
        dv = (P[_UNDER] - P0[_UNDER]).mean(0); d_in = np.array(SPEC["inward"], float)
        out["under_target_drift_mm"] = {"n_pts": int(len(_UNDER)), "inward": round(float(dv @ d_in) * 1000, 1),
                                        "n": round(float(dv @ N) * 1000, 1), "abs": round(float(np.linalg.norm(dv)) * 1000, 1)}
    return out
# v2.7: film LAYER of every particle (graph distance along the mesh to the top lip vs the bottom lip; the layers only
# meet at the seams), and the start particles of each layer within 25 mm in-plane of the spec target. 019fe1eb (s433):
# opening the mouth slid the pouch body 40-57 mm toward the pinned mouth and buckled the bottom film 15-25 mm up, so
# the world-fixed target ended outside the pocket (grader: film only above the item). retarget() re-derives the target
# from where those particles are NOW, just before the insert leg.
from scipy.sparse import coo_matrix as _coo
from scipy.sparse.csgraph import dijkstra as _dij
_G = _coo((np.r_[L0, L0], (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(len(P0), len(P0))).tocsr()
_dT = _dij(_G, indices=sorted(set(TOPF)), min_only=True); _dB = _dij(_G, indices=sorted(set(BOTF)), min_only=True)
LAYER_TOP = _dT < _dB
_TT0 = np.array(SPEC["target"]["p"], float); _r_ = P0 - _TT0; _inp_ = np.linalg.norm(_r_ - np.outer(_r_ @ N, N), axis=1)
TOPN = np.where((_inp_ < 0.025) & LAYER_TOP)[0]; BOTN = np.where((_inp_ < 0.025) & ~LAYER_TOP)[0]
def retarget(hn, clear_m=0.001, rmax=0.015):
    """target now: shifted in-plane with the bottom-layer particles that started under it, centred along n in the pocket
    between the bottom and top layer there (mid-pocket if the gap fits the item + 2 mm, else bottom + half item + 1 mm:
    the item lifts the top film). Returns (p, info); p None -> keep the spec target."""
    P = bag_pts(); info = {"n_top": int(len(TOPN)), "n_bot": int(len(BOTN)), "n_layer_top": int(LAYER_TOP.sum()), "n_pts": int(len(P0))}
    if len(TOPN) < 3 or len(BOTN) < 3:
        info["kept"] = "too few layer particles near the target"; return None, info
    disp = (P[BOTN] - P0[BOTN]).mean(0); shift = disp - N * float(disp @ N)
    c = _TT0 + shift
    def _near(ix):
        r = P[ix] - c; h = r @ N; m = np.linalg.norm(r - np.outer(h, N), axis=1) < rmax
        return h[m] if m.sum() >= 2 else h[np.argsort(np.linalg.norm(r - np.outer(h, N), axis=1))[:4]]
    hB, hT = _near(BOTN), _near(TOPN)
    crossed = bool(np.median(hB) > np.median(hT))  # the bottom layer buckled over the top one (019fe1eb r1 end state)
    lo_, hi_ = (hT, hB) if crossed else (hB, hT)
    hb, ht = float(np.percentile(lo_, 75)), float(np.percentile(hi_, 25))  # lower layer's top / upper layer's bottom
    gap = ht - hb
    fits = gap >= 2 * hn + 0.002
    off = 0.5 * (hb + ht) if fits else hb + hn + clear_m   # the grader needs film on BOTH sides, whichever layer is up
    p = c + N * off
    info.update(shift_mm=[round(float(x) * 1000, 1) for x in shift], lower_mm=round(hb * 1000, 1), upper_mm=round(ht * 1000, 1),
                layers_crossed=crossed, gap_mm=round(gap * 1000, 1), rule="mid" if fits else "lower+half+1mm",
                p=[round(float(x), 4) for x in p], moved_mm=round(float(np.linalg.norm(p - np.array(SPEC["target"]["p"]))) * 1000, 1))
    return p, info
def item_side(P):
    """film of the bag around the item centre (in-plane r 15 mm): points above / below it along the bag normal"""
    try:
        c, _ = world.pose(SPEC["item_prim"])
    except Exception:  # noqa: BLE001
        return None
    c = np.array(c, float); rel = P - c; h = rel @ N; inpl = np.linalg.norm(rel - np.outer(h, N), axis=1)
    m = inpl < 0.015
    if not m.any():
        return {"near": 0}
    up, dn = h[m][h[m] > 0], h[m][h[m] <= 0]
    return {"near": int(m.sum()), "above": int(len(up)), "below": int(len(dn)),
            "gap_above_mm": round(float(up.min()) * 1000, 1) if len(up) else None,
            "gap_below_mm": round(float(-dn.max()) * 1000, 1) if len(dn) else None}
def sample(tag):
    P = bag_pts(); s = mouth_meas(P); s.update({"t": round(world.t, 3), "tag": tag, "pin_err_mm": pin_err_mm(P),
                                              "pin_lift_mm": round(float((PIN["top"]["tgt"] - PIN["top"]["home"]) @ N) * 1000, 1),
                                              "bottom_lift_mm": round(float((PIN["bottom"]["tgt"] - PIN["bottom"]["home"]) @ N) * 1000, 1)})
    if MODE == "insert":
        s["item_side"] = item_side(P)
        s.update(drag_diag(P))
    SAMPLES.append(s); return s
def lift_top(to_m, speed=0.02, every=25, stop=None, lip="top"):
    """move a pin (default top) along +n to `to_m` above its home at `speed` m/s; sample every `every` steps"""
    cur = float((PIN[lip]["tgt"] - PIN[lip]["home"]) @ N)
    n = max(1, int(abs(to_m - cur) / speed / DT))
    for i in range(n):
        PIN[lip]["tgt"] = PIN[lip]["home"] + N * (cur + (to_m - cur) * (i + 1) / n)
        world.step(1)
        if i % every == 0 or i == n - 1:
            s = sample("lift")
            if stop and stop(s):
                return s
    return SAMPLES[-1]
def settle(sec, tag, every=50):
    n = max(1, int(sec / DT))
    for i in range(n):
        world.step(1)
        if i % every == 0 or i == n - 1:
            sample(tag)
    return SAMPLES[-1]

# ---------- item drive ----------
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw*bx + ax*bw + ay*bz - az*by, aw*by - ax*bz + ay*bw + az*bx, aw*bz + ax*by - ay*bx + az*bw, aw*bw - ax*bx - ay*by - az*bz)
def conj(q): return (-q[0], -q[1], -q[2], q[3])
def slerp(a, b, s):
    a, b = np.array(a, float), np.array(b, float)
    if a @ b < 0: b = -b
    d = min(1.0, float(a @ b)); th = math.acos(d)
    if th < 1e-6: return tuple(a)
    return tuple((math.sin((1 - s) * th) * a + math.sin(s * th) * b) / math.sin(th))
IT = SPEC["item_prim"]
_ip = PhysicsSchemaTools.sdfPathToInt(IT)
from pxr import UsdPhysics
_ipr = ST.GetPrimAtPath(IT)
MASS = float(UsdPhysics.MassAPI(_ipr).GetMassAttr().Get() or 0.05)
_di = UsdPhysics.MassAPI(_ipr).GetDiagonalInertiaAttr().Get()
IMIN = float(min(_di)) if _di and min(_di) > 0 else MASS * 1e-4
def _film_material():
    """Young's modulus + thickness of the bag film from its bound physics material (as exported)"""
    out = {}
    try:
        r = BAG.GetRelationship("material:binding:physics")
        tg = r.GetTargets() if r else []
        mp = ST.GetPrimAtPath(tg[0]) if tg else None
        if mp:
            out["material"] = str(mp.GetPath())
            for k, names in (("E", ("omniphysics:youngsModulus", "physxDeformableSurfaceMaterial:youngsModulus", "physxDeformableBodyMaterial:youngsModulus")),
                             ("t", ("omniphysics:surfaceThickness", "physxDeformableSurfaceMaterial:thickness"))):
                for a in names:
                    at = mp.GetAttribute(a)
                    if at and at.Get() is not None:
                        out[k] = float(at.Get()); out[k + "_attr"] = a; break
    except Exception as e:  # noqa: BLE001
        out["error"] = f"{type(e).__name__}: {e}"
    return out
FILM = _film_material()
_lo, _hi = np.array(SPEC["item_aabb"][0]), np.array(SPEC["item_aabb"][1])
_across = np.cross(np.array(SPEC["inward"], float), N); _across /= max(np.linalg.norm(_across), 1e-9)
W_ITEM = float(np.abs(_across) @ (_hi - _lo))  # item extent across the mouth (start AABB, conservative)
W_ITEM = min(W_ITEM, float(SPEC.get("mouth_width_m") or W_ITEM))
if "E" in FILM and "t" in FILM:
    F_FILM10 = FILM["E"] * FILM["t"] * 0.10 * W_ITEM
    F_CAP = MASS * (9.81 + 2.0) + F_FILM10; CAP_SRC = "film10+mass"
else:
    F_FILM10 = None; F_CAP = 20.0; CAP_SRC = "fallback 20 N (film material not found)"
if F_CAP_ENV:
    F_CAP = float(F_CAP_ENV); CAP_SRC = "BAG_F_CAP env (diagnostic)"
R["push_cap"] = {"F_cap_N": round(F_CAP, 2), "F_film10_N": None if F_FILM10 is None else round(F_FILM10, 2), "w_item_m": round(W_ITEM, 4),
                 "mass_kg": MASS, "film": FILM, "source": CAP_SRC}
def ipose():
    p, q = world.pose(IT); return np.array(p, float), tuple(q)
def F(f, at):
    PXS.apply_force_at_pos(SID, _ip, carb.Float3(*map(float, f)), carb.Float3(*map(float, at)), "Force")
def couple(tau, at):
    tn = float(np.linalg.norm(tau))
    if tn < 1e-12: return
    ax = tau / tn; u = np.cross(ax, [1, 0, 0]); u = u if np.linalg.norm(u) > 0.1 else np.cross(ax, [0, 1, 0]); u /= np.linalg.norm(u)
    fd = np.cross(ax, u); r = 0.01; f = tn / (2 * r)
    F(fd * f, at + u * r); F(-fd * f, at - u * r)
T_RAMP = float(os.environ.get("BAG_T_RAMP", "2.0"))  # s for a blocked item's push to reach F_CAP (v2.9)
DRV = {"peak_contact_N": 0.0, "peak_resist_N": 0.0, "peak_contact_avg10_N": 0.0, "cap_steps": 0, "steps": 0}
_hist = []
def drive_leg(p_a, p_b, q_a, q_b, speed, tag, stall_mm=30.0, stall_s=1.0):
    """follow the straight segment p_a -> p_b (orientation slerp q_a -> q_b); returns (reached, info)"""
    p_a, p_b = np.array(p_a, float), np.array(p_b, float)
    Lg = float(np.linalg.norm(p_b - p_a)); n = max(1, int(Lg / speed / DT)); u = (p_b - p_a) / max(Lg, 1e-9)
    p, q = ipose(); prev_p, prev_q = p, q; v = np.zeros(3); w = np.zeros(3); bad = 0; worst = 0.0; done_frac = 0.0
    # v2.9 (s442): the dead-beat velocity servo alone tops out at ~m*vdes/(2 DT) when blocked (6dd5c6df carton 16 N,
    # 019fe1f5 nail file ~1 N, both << F_CAP), so its 'stall' never tested the push limit. Integral push on the
    # position error (anti-windup |I| <= F_CAP) ramps a blocked item to F_CAP in ~T_RAMP; STALL only after that.
    I = np.zeros(3); KI = F_CAP / (0.03 * T_RAMP)
    for i in range(n + int(0.5 / DT)):
        s = min(1.0, (i + 1) / n)
        tp = p_a + (p_b - p_a) * s; tq = slerp(q_a, q_b, s)
        vp = u * speed if i < n else np.zeros(3)
        vdes = vp + (tp - p) / 0.05
        e_ = tp - p
        if np.linalg.norm(e_) > 0.005:
            I = I + KI * e_ * DT
            In = float(np.linalg.norm(I))
            if In > F_CAP: I = I * F_CAP / In
        else:
            I = I * 0.98
        f = MASS * (vdes - v) / DT * 0.5 + np.array([0, 0, 9.81 * MASS]) + I
        DRV["peak_integral_N"] = max(DRV.get("peak_integral_N", 0.0), float(np.linalg.norm(I)))
        fn = float(np.linalg.norm(f))
        if fn > F_CAP:
            f = f * F_CAP / fn; DRV["cap_steps"] += 1
        dq = qmul(tq, conj(q)); dq = dq if dq[3] >= 0 else tuple(-x for x in dq)
        wdes = np.array(dq[:3]) * 2 / 0.1
        tau = IMIN * (wdes - w) / DT * 0.5
        F(f, p); couple(tau, p)
        vpred = v + (f / MASS - np.array([0, 0, 9.81])) * DT
        world.step(1); DRV["steps"] += 1
        p, q = ipose()
        v = (p - prev_p) / DT
        d2 = qmul(q, conj(prev_q)); d2 = d2 if d2[3] >= 0 else tuple(-x for x in d2); w = np.array(d2[:3]) * 2 / DT
        prev_p, prev_q = p, q
        fc = MASS * (v - vpred) / DT
        _hist.append(fc); _hist[:] = _hist[-10:]
        avg = np.mean(_hist, axis=0)
        DRV["peak_contact_N"] = max(DRV["peak_contact_N"], float(np.linalg.norm(fc)))
        DRV["peak_contact_avg10_N"] = max(DRV["peak_contact_avg10_N"], float(np.linalg.norm(avg)))
        DRV["peak_resist_N"] = max(DRV["peak_resist_N"], float(-(avg @ u)))
        err = float(np.linalg.norm(tp - p)); worst = max(worst, err)
        done_frac = max(done_frac, float(np.clip((p - p_a) @ u / max(Lg, 1e-9), 0, 1)))
        bad = bad + 1 if err > stall_mm / 1000 else 0
        if bad * DT > stall_s + T_RAMP:
            ev(f"{tag}: STALL err {err*1000:.1f} mm at {done_frac*100:.0f}% of the leg, avg10 contact {np.linalg.norm(avg):.2f} N, push {fn:.1f} N (integral {np.linalg.norm(I):.1f} N, cap {F_CAP:.1f} N)")
            return False, {"leg": tag, "reached": False, "done_frac": round(done_frac, 3), "err_mm": round(err * 1000, 1), "worst_err_mm": round(worst * 1000, 1)}
        if i % 100 == 0 and tag == "insert":
            sample("insert")
    err = float(np.linalg.norm(p_b - p))
    ok = err < 0.015
    ev(f"{tag}: end err {err*1000:.1f} mm worst {worst*1000:.1f} mm reached {ok}")
    return ok, {"leg": tag, "reached": ok, "done_frac": round(done_frac, 3), "err_mm": round(err * 1000, 1), "worst_err_mm": round(worst * 1000, 1)}

def _all_poses():
    out = {}
    try:
        names = list(world.names())
    except Exception:  # noqa: BLE001
        names = []
    for nm in names:
        try:
            p, q = world.pose(nm); out[nm] = (np.array(p, float), np.array(q, float))
        except Exception:  # noqa: BLE001
            pass
    return out
POSE0 = _all_poses()
def _world_pts(prim):
    m = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)
    M = np.array([[m[i][j] for j in range(4)] for i in range(4)])
    return np.asarray(prim.GetAttribute("points").Get(), float) @ M[:3, :3] + M[3, :3]
def dump_final():
    """the whole scene's simulated end state as a Level 1 goal file (every deformable's points + every body that
    moved > 2 mm / 2 deg), so the f7c precheck judges FILM_IN_RIGID against where the films really are"""
    d = OUT / "final_state"; d.mkdir(parents=True, exist_ok=True)
    g = {"poses": {}, "deformable_points": {}}
    for nm, (p1, q1) in _all_poses().items():
        p0_, q0_ = POSE0.get(nm, (None, None))
        moved = p0_ is None or np.linalg.norm(p1 - p0_) > 0.002 or abs(float(np.dot(q1, q0_))) < math.cos(math.radians(1.0))
        if moved or nm == SPEC["item"]:
            g["poses"][nm] = [*map(float, p1), *map(float, q1)]
    for path in ((world._s.manifest or {}).get("cloth") or {}):
        pr = ST.GetPrimAtPath(path)
        if not pr or pr.GetAttribute("points").Get() is None:
            continue
        nm = path.rsplit("/", 1)[1]
        np.save(d / f"{nm}_points.npy", _world_pts(pr))
        g["deformable_points"][nm] = {"file": f"{nm}_points.npy", "frame": "world", "source": "l2op bag spike final state"}
    for nm in list(g["deformable_points"]):
        g["poses"].pop(nm, None)
    (d / "goal_final.json").write_text(json.dumps(g, indent=1))
    R["final_state"] = {"poses": len(g["poses"]), "deformables": len(g["deformable_points"])}
def measure_checks():
    out = []
    for c in SPEC["checks"]:
        try:
            m = world.scene.measure(c) if world.scene is not None else {"error": "no doab_eval scene"}
        except Exception as e:  # noqa: BLE001
            m = {"error": f"{type(e).__name__}: {e}"}
        out.append({"check": c, "measured": json.loads(json.dumps(m, default=str))})
    return out

# ---------- run ----------
t_w0 = time.time()
try:
    R["start"] = sample("start"); R["pin_err_start_mm"] = R["start"]["pin_err_mm"]
    R["item_body"] = {"prim": IT, "kinematic": bool(UsdPhysics.RigidBodyAPI(_ipr).GetKinematicEnabledAttr().Get()),
                      "mass_kg": MASS, "inertia_min": IMIN, "stage_id_ctx_match": SID != UsdUtils.StageCache.Get().Insert(ST).ToLongInt()}
    if MODE == "open":
        s = lift_top(LIFT_MAX, 0.02)
        R["at_max_lift"] = s
        ok_stretch = [x for x in SAMPLES if x["tag"] == "lift" and x["stretch_max"] <= 1.10]
        R["max_aperture_mm_stretch_le_10pct"] = max([x["aperture_mid_mm"] for x in ok_stretch], default=None)
        R["max_aperture_mm"] = max(x["aperture_mid_mm"] for x in SAMPLES if x["tag"] == "lift")
        R["held_1s"] = settle(1.0, "hold")
        release_pins()
        R["after_release_2s"] = settle(2.0, "released")
        R["release_effective"] = max(R["after_release_2s"]["pin_err_mm"].values()) > 1.0
        h, a = R["held_1s"]["aperture_mid_mm"], R["after_release_2s"]["aperture_mid_mm"]
        R["springs_back"] = (a < 0.5 * h) if R["release_effective"] else None
        R["verdict_line"] = (f"OPEN max_aperture {R['max_aperture_mm']} mm (<=10% stretch: {R['max_aperture_mm_stretch_le_10pct']}) "
                             f"held {h} mm after_release {a} mm springs_back {R['springs_back']} stretch_max {max(x['stretch_max'] for x in SAMPLES)} "
                             f"pin_err {R['held_1s']['pin_err_mm']}")
    else:
        hn = float(SPEC["item_half_along_n_m"])
        # (1) flat bags (normal near vertical): the bottom lip is lifted a few mm too, and the item enters 4 mm above the
        #     lifted bottom lip, sloping down into the pocket (in the spike the item entered at table height and slid
        #     UNDER the bottom film of a flat pouch).
        flat = abs(float(N[2])) > 0.7
        blift = float(BOT_LIFT_ENV) if BOT_LIFT_ENV else (0.006 if flat else 0.0)
        lift = max(min(0.06, max(0.025, 2 * hn + 0.015)), blift + 2 * hn + 0.012)
        R["mouth_lift_m"] = lift; R["bottom_lift_m"] = blift; R["bag_flat"] = flat
        if blift > 0:
            lift_top(blift, 0.01, lip="bottom")
        R["opened"] = lift_top(lift, 0.02)
        p0, q0 = ipose()
        tgt = np.array(SPEC["target"]["p"]); tq = tuple(SPEC["target"]["q"])
        Mc = np.array(SPEC["mouth_centre"]); d = np.array(SPEC["inward"])
        entry_n = (blift + hn + 0.004) if blift > 0 else lift / 2
        pre = Mc - d * (float(SPEC["item_half_along_inward_m"]) + 0.03) + N * entry_n
        R["entry_height_above_bottom_lip_mm"] = round((entry_n - hn - blift) * 1000, 1)
        # (2) transit (not part of the test): collision-free route for the item's ORIENTED box (local bound + 3 mm,
        #     orientation interpolated as driven; read-only PhysX overlap queries; the item, the bag, its seal strips and
        #     /World/Doab ignored). The spike used one bounding CUBE of the longest side, which hit the table for flat
        #     items and fell back to an unchecked height. Search order: direct; up/over/down; up/via/over/down (detour
        #     ring); slide-out first. The last 4 cm above the mouth point are not checked (bag + support by design).
        #     No route -> NO_TRANSIT (tool result), nothing is driven unchecked.
        from scipy.spatial.transform import Rotation as _Rot
        _bb = UsdGeom.BBoxCache(0, ["default", "render", "proxy"]).ComputeUntransformedBound(_ipr).ComputeAlignedRange()
        _bl, _bh = np.array(_bb.GetMin(), float), np.array(_bb.GetMax(), float)
        if not np.all(np.isfinite(_bl)) or np.any(_bh < _bl):
            q0n = np.array(SPEC["item_start"]["q"]); hw = (_hi - _lo) / 2
            _bl, _bh = -np.abs(_Rot.from_quat(q0n).as_matrix().T) @ hw, np.abs(_Rot.from_quat(q0n).as_matrix().T) @ hw
        HL = (_bh - _bl) / 2 + 0.003; COFF = (_bh + _bl) / 2
        R["transit_box_half_m"] = [round(float(x), 4) for x in HL]
        ign = ("/World/Doab", IT, SPEC["bag_prim"]) + tuple(m_["bodies"][0].rsplit("/", 1)[0] for m_ in
              (world._s.manifest or {}).get("mechanisms", []) if (m_.get("params") or {}).get("bag") == SPEC["bag_prim"])
        NQ = [0]
        def clear(a_, b_, qa=None, qb=None, step=0.01, ig=None):
            qa = q0 if qa is None else qa; qb = qa if qb is None else qb
            a_, b_ = np.array(a_, float), np.array(b_, float)
            n_ = max(1, int(math.ceil(np.linalg.norm(b_ - a_) / step)))
            for k_ in range(n_ + 1):
                qk = slerp(qa, qb, k_ / n_); Rm = _Rot.from_quat(np.array(qk, float)).as_matrix()
                c_ = a_ + (b_ - a_) * k_ / n_ + Rm @ COFF; NQ[0] += 1
                if world.overlap(tuple(map(float, c_)), tuple(map(float, HL)), tuple(map(float, qk)), ignore=ign if ig is None else ig):
                    return False
            return True
        # v2.4: side neighbours the item already touches at its start pose (row of wallets / cartons side by side, within
        # the 3 mm box margin) blocked every route at start+12 mm (c06c78 wallet_01/03/08 vs wallet_02/04, 6dd5c6df carton_04
        # vs carton_16: AABBs side by side, not stacked). The straight vertical lift-off may slide past them (a hand lifting
        # one item out of a row); every other leg is still checked against them. Covered items are excluded in bag_spec.
        _m0 = _Rot.from_quat(np.array(q0, float)).as_matrix(); _c0 = p0 + _m0 @ COFF
        H0 = tuple(str(x) for x in list(world.overlap(tuple(map(float, _c0)), tuple(map(float, HL)), tuple(map(float, q0)), ignore=ign) or []))
        ign_lift = ign + H0
        R["start_contacts_tolerated_on_lift"] = list(H0)
        if H0: ev("transit: start contacts tolerated on the vertical lift-off only:", list(H0))
        pre_hi = pre + np.array([0, 0, 0.04])
        s0 = p0 + np.array([0, 0, 0.012])
        legs, route = None, None
        if clear(s0, pre_hi, q0, tq):
            route = "direct"
            legs = [("direct", p0, pre_hi, q0, tq, 0.04), ("down", pre_hi, pre, tq, tq, 0.02)]
        zl = [max(p0[2], pre_hi[2]) + dz for dz in np.arange(0.04, 0.62, 0.04)]
        if legs is None:
            for zs in zl:
                a1, a2 = np.array([p0[0], p0[1], zs]), np.array([pre[0], pre[1], zs])
                if clear(s0, a1, ig=ign_lift) and clear(a1, a2, q0, tq) and clear(a2, pre_hi, tq, tq):
                    route = f"up/over/down at z {zs:.3f}"
                    legs = [("up", p0, a1, q0, q0, 0.05), ("over", a1, a2, q0, tq, 0.05), ("down", a2, pre, tq, tq, 0.03)]
                    break
        if legs is None:  # detour ring around the straight crossing
            mid = (p0 + pre) / 2; dxy = (pre - p0)[:2]; dl = np.linalg.norm(dxy)
            perp = np.array([-dxy[1], dxy[0], 0]) / dl if dl > 1e-6 else np.array([1.0, 0, 0])
            par = np.array([dxy[0], dxy[1], 0]) / dl if dl > 1e-6 else np.array([0, 1.0, 0])
            for zs in zl[:8]:
                for r_ in (0.15, 0.3, 0.45):
                    for v_ in (perp, -perp, perp + par, perp - par, -perp + par, -perp - par):
                        a1 = np.array([p0[0], p0[1], zs]); via = np.array([mid[0], mid[1], zs]) + r_ * v_ / np.linalg.norm(v_)
                        a2 = np.array([pre[0], pre[1], zs])
                        if clear(s0, a1, ig=ign_lift) and clear(a1, via) and clear(via, a2, q0, tq) and clear(a2, pre_hi, tq, tq):
                            route = f"up/via/over/down at z {zs:.3f} via {np.round(via, 3).tolist()}"
                            legs = [("up", p0, a1, q0, q0, 0.05), ("via", a1, via, q0, q0, 0.05), ("over", via, a2, q0, tq, 0.05),
                                    ("down", a2, pre, tq, tq, 0.03)]
                            break
                    if legs: break
                if legs: break
        if legs is None:  # item boxed in from above: slide it out sideways on its support first
            for r_ in (0.05, 0.10, 0.15):
                for ang in np.arange(0, 360, 45):
                    sv = p0 + np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0]) * r_ + np.array([0, 0, 0.004])
                    if not clear(p0 + np.array([0, 0, 0.004]), sv):
                        continue
                    for zs in zl[:8]:
                        a1, a2 = np.array([sv[0], sv[1], zs]), np.array([pre[0], pre[1], zs])
                        if clear(sv, a1) and clear(a1, a2, q0, tq) and clear(a2, pre_hi, tq, tq):
                            route = f"slide {r_:.2f} m @{ang:.0f} deg then up/over/down at z {zs:.3f}"
                            legs = [("slide", p0, sv, q0, q0, 0.03), ("up", sv, a1, q0, q0, 0.05), ("over", a1, a2, q0, tq, 0.05),
                                    ("down", a2, pre, tq, tq, 0.03)]
                            break
                    if legs: break
                if legs: break
        R["transit_queries"] = NQ[0]
        if legs is None:
            # diagnosis: what blocks the box at the key poses (start lift, high above start, above mouth, entry)
            def _hits(c0, qq):
                Rm = _Rot.from_quat(np.array(qq, float)).as_matrix(); c_ = np.array(c0, float) + Rm @ COFF
                h_ = world.overlap(tuple(map(float, c_)), tuple(map(float, HL)), tuple(map(float, qq)), ignore=ign) or []
                return [str(x) for x in list(h_)[:8]]
            _diag = {"start+12mm": _hits(s0, q0), "start_high": _hits([p0[0], p0[1], zl[3]], q0),
                     "above_mouth_high": _hits([pre[0], pre[1], zl[3]], tq), "pre_hi": _hits(pre_hi, tq), "pre": _hits(pre, tq)}
            R["transit_block"] = _diag; ev("transit block:", json.dumps(_diag))
            R["transit_route"] = "NO_TRANSIT"; ev("transit: NO clear route found (direct, up/over, detour ring, slide-out); not driven")
            raise RuntimeError("NO_TRANSIT: no collision-free route for the item to the bag mouth")
        legs.append(("insert", pre, tgt, tq, tq, 0.02))
        R["transit_route"] = route; ev("transit:", route, "box half", R["transit_box_half_m"], "queries", NQ[0])
        R["legs"] = []
        for tag, a_, b_, qa, qb, sp in legs:
            if tag == "insert" and not os.environ.get("BAG_NO_RETARGET"):
                _p, _inf = retarget(hn); R["retarget"] = _inf; ev("retarget:", json.dumps(_inf))
                if _p is not None:
                    b_ = tgt = _p
            ok, info = drive_leg(a_, b_, qa, qb, sp, tag)
            R["legs"].append(info)
            if not ok and tag != "insert":
                break
        R["drive"] = dict(DRV, mass_kg=MASS, f_cap_N=F_CAP)
        R["tight"] = bool(F_FILM10 is not None and DRV["peak_resist_N"] > F_FILM10)
        try:  # what the item touches at the end of the drive (rigid colliders; read-only overlap query)
            from scipy.spatial.transform import Rotation as _Rot
            q0n = np.array(SPEC["item_start"]["q"]); hw = (np.array(SPEC["item_aabb"][1]) - np.array(SPEC["item_aabb"][0])) / 2
            hl = np.abs(_Rot.from_quat(q0n).as_matrix().T) @ hw
            pc, qc = ipose()
            R["drive_end_touching"] = world.overlap(tuple(map(float, pc)), tuple(map(float, hl + 0.002)), tuple(map(float, qc)),
                                                    ignore=("/World/Doab", IT))[:12]
        except Exception as e:  # noqa: BLE001
            R["drive_end_touching"] = f"? {type(e).__name__}: {e}"
        ev("item released (drive off)")
        settle(0.5, "item_released")
        if blift > 0:  # put the bottom lip back on its support before letting go (the spike dropped the pouch)
            lift_top(0.0, 0.01, lip="bottom")
        # v2.6: close the mouth before letting go. 019fe1eb (s429): releasing the top pin 25 mm up shot the whole pouch
        # 150 mm off the item at ~1 m/s within 0.7 s (pin vtx err 52 mm in 52 ms), item left on the table, containment 0.
        # A hand lets the lip down first: top pin back to its home at 10 mm/s, settle 1 s, then release.
        R["checks_held_open"] = measure_checks()
        lift_top(0.0, 0.01, lip="top")
        R["closed_1s"] = settle(1.0, "closed")
        R["checks_before_release"] = measure_checks()
        P0r = bag_pts(); world.step(1); P1r = bag_pts()
        R["pin_vtx_speed_before_release_mps"] = {k: round(float(np.linalg.norm(P1r[p["vtx"]] - P0r[p["vtx"]], axis=1).max() / DT), 4) for k, p in PIN.items()}
        # v2.8: let go of the lips first, keep pressing the sealed end through the 2 s settle, then let go of it too
        release_pins([k for k in PIN if k != "body"])
        R["after_settle_2s"] = settle(2.0, "released")
        R["release_effective"] = max(v for k, v in R["after_settle_2s"]["pin_err_mm"].items() if k != "body") > 1.0
        if "body" in PIN:
            R["checks_body_held"] = measure_checks()
            release_pins(["body"])
            R["after_body_release_1s"] = settle(1.0, "body_released")
        p, q = ipose()
        R["item_final"] = {"p": [round(float(x), 4) for x in p], "dist_to_target_mm": round(float(np.linalg.norm(p - tgt)) * 1000, 1)}
        R["checks"] = measure_checks()
        ins = [x for x in R["legs"] if x["leg"] == "insert"]
        R["inserted_leg_reached"] = bool(ins and ins[0]["reached"])
        vals = []
        for c in R["checks"]:
            m = c["measured"]; vals.append((c["check"].get("measure"), m.get("value"), m.get("ok", m.get("pass"))))
        R["verdict_line"] = (f"INSERT reached {R['inserted_leg_reached']} (leg {ins[0]['done_frac'] if ins else 0}) checks {vals} "
                             f"peak_push avg10 {DRV['peak_contact_avg10_N']:.2f} N resist {DRV['peak_resist_N']:.2f} N cap {F_CAP:.1f} N film10 {F_FILM10 if F_FILM10 is None else round(F_FILM10, 1)} N tight {R['tight']} "
                             f"route {R['transit_route'][:40]} bottom_lift {blift*1000:.0f} mm "
                             f"stretch_max {max(x['stretch_max'] for x in SAMPLES)} final dist {R['item_final']['dist_to_target_mm']} mm" + (" | v2.6 containment held_open " + str([c["measured"].get("value") for c in R["checks_held_open"]])
                                + " closed " + str([c["measured"].get("value") for c in R["checks_before_release"]])
                                + f" pin_vtx_speed {R['pin_vtx_speed_before_release_mps']} m/s")
                             + (" | v2.8 body pin n_vtx %d held_after_release %s" % (len(PIN["body"]["vtx"]), [c["measured"].get("value") for c in R["checks_body_held"]]) if "body" in PIN and R.get("checks_body_held") is not None else "")
                             + (" | v2.7 retarget " + json.dumps({k: R['retarget'].get(k) for k in ('shift_mm', 'layers_crossed', 'gap_mm', 'rule', 'moved_mm', 'kept')}) if R.get('retarget') else ""))
    dump_final()
except Exception as e:  # noqa: BLE001
    import traceback
    R["error"] = f"{type(e).__name__}: {e}"; R["traceback"] = traceback.format_exc()[-2000:]
    log("BAG ERROR", R["error"])
R["samples"] = SAMPLES
R["wall_s"] = round(time.time() - t_w0, 1)
(OUT / "bag_test.json").write_text(json.dumps(R, indent=1, default=str))
log("BAG RESULT", R.get("verdict_line", R.get("error")))
