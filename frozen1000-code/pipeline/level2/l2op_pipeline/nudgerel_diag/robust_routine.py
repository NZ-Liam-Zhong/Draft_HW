# l2op object-level check (2) ROBUSTNESS routine (coordinator 2026-11-20T06:11Z), run by level2.py --start-state <goal>
# --routine robust_routine.py (checks ON: level2.py scores the scene's own L1 checks at the end of the run = the trial result).
# One perturbation per level2.py run (each trial starts from a fresh load of the released goal; no state carries over):
#   ROB_TRIAL=b0          control: settle only (the goal must pass here, else GOAL_FAILS_L1)
#   ROB_TRIAL=n<k>        nudge: every rigid task object at once gets a random 2-5 mm translation + 2-5 deg rotation
#                         (seed = k), applied as a direct-wrench servo (gravity compensated, |F| <= m (g + ROB_NUDGE_A))
#                         over 0.2 s ramp + 0.2 s hold, then released (no robot; objects are never teleported)
#   ROB_TRIAL=s<k>        table shake: gravity vector tilted by ROB_SHAKE_A (0.5 m/s^2) horizontally in a random
#                         direction (seed = k) for ROB_SHAKE_S (0.5 s) = the scene's frame accelerated by -a (acts on
#                         every body incl. deformables), then restored
#   ROB_TRIAL=S<k>        DIAGNOSTIC shake at 5 m/s^2 (smoke only; robust.py never counts it)
# Sequence: settle 1 s -> instant checks 'baseline' -> perturb -> settle 2 s -> instant checks 'after'; level2.py then
# judges its checks (history window) = the trial verdict. Writes <out>/robust.json.
import json, math, os, sys, time
from pathlib import Path
import numpy as np
import carb
from pxr import Gf, UsdGeom, UsdPhysics, UsdUtils, PhysicsSchemaTools

def _arg(k, d=None):
    v = sys.argv
    return v[v.index(k) + 1] if k in v and v.index(k) + 1 < len(v) else d
OUT = Path(_arg("--out", "."))
TWIN = Path(_arg("--twin", "."))
TRIAL = os.environ.get("ROB_TRIAL", "b0")
KIND, SEED = TRIAL[0], int(TRIAL[1:] or 0)
# DIAG (dev l2op_nudgerel, inbox 22:49Z; NOT live): nudge trial n<V><kk> -> variant V, seed kk (n3 = n003)
#   V=0 instant release (= live), V=1 release ramped to 0 over ROB_REL_RAMP_S (0.075 s), V=2 horizontal target (u_z = 0)
#   all variants: per-step trace of the 2 s settle (displacement from end-of-hold + checks every step for 40 steps, then every 10)
VAR = SEED // 100 if KIND == "n" else 0
SEED = SEED % 100 if KIND == "n" else SEED
REL_RAMP_S = float(os.environ.get("ROB_REL_RAMP_S", "0.075"))
NUDGE_A = float(os.environ.get("ROB_NUDGE_A", "20.0"))
SHAKE_A = float(os.environ.get("ROB_SHAKE_A", "0.5"))
SHAKE_S = float(os.environ.get("ROB_SHAKE_S", "0.5"))
if KIND == "S":   # DIAGNOSTIC only (smoke): 5 m/s^2 shake, to show the gravity tilt reaches PhysX (bodies must slide)
    SHAKE_A, KIND = float(os.environ.get("ROB_SHAKE_DIAG_A", "5.0")), "s"
ST, DT = world._stage, world._s.dt
PXS = world._s.sim
def _stage_id():  # as mech_actuate_routine.py
    try:
        import omni.usd
        ctx = omni.usd.get_context()
        if ctx.get_stage() is not None and ctx.get_stage().GetRootLayer() == ST.GetRootLayer():
            return ctx.get_stage_id()
    except Exception:  # noqa: BLE001
        pass
    return UsdUtils.StageCache.Get().Insert(ST).ToLongInt()
SID = _stage_id()
rng = np.random.default_rng(SEED)
R = {"diag_variant": VAR, "trial": TRIAL, "kind": {"b": "control", "d": "soft_nudge(goal points shifted)", "n": "nudge", "p": "precision(recorded)", "s": "shake" if TRIAL[0] == "s" else "shake_diag"}.get(KIND, "?"), "seed": SEED, "dt": DT, "events": []}
def ev(*m):
    s = " ".join(map(str, m)); R["events"].append(f"t={world.t:.3f} {s}"); log(s)

TASKF = Path(_arg("--task")) if _arg("--task") else TWIN / "task.json"   # s1347: eval_* packages run in --task/--info mode
CHECKS = (json.loads(TASKF.read_text()).get("success") or {}).get("checks") or []
def measure_checks():
    out = []
    for c in CHECKS:
        try:
            m = world.scene.measure(c) if world.scene is not None else {"error": "no doab_eval scene"}
        except Exception as e:  # noqa: BLE001
            m = {"error": f"{type(e).__name__}: {e}"}
        m = json.loads(json.dumps(m, default=str))
        out.append({"measure": c.get("measure"), "args": c.get("args"), "value": m.get("value"), "pass": m.get("pass"),
                    "err": m.get("error")})
    return out

# task objects = dynamic, non-kinematic rigid bodies named in the checks' args
_cj = json.dumps([c.get("args") for c in CHECKS])
OBJ = {}
for nm, path in sorted(world.paths.items()):
    if nm not in world.dynamic or f'"{nm}"' not in _cj:
        continue
    pr = ST.GetPrimAtPath(path)
    if bool(UsdPhysics.RigidBodyAPI(pr).GetKinematicEnabledAttr().Get()):
        continue
    ma = UsdPhysics.MassAPI(pr)
    m = float(ma.GetMassAttr().Get() or 0.0) if ma else 0.0
    msrc = "MassAPI"
    if m <= 0:
        lo, hi = world.bbox(nm); m = max(1e-3, 500.0 * float(np.prod(np.array(hi) - np.array(lo)))); msrc = "aabb*500kg/m3"
    di = ma.GetDiagonalInertiaAttr().Get() if ma else None
    imin = float(min(di)) if di and min(di) > 0 else m * 1e-4
    OBJ[nm] = {"path": path, "ip": PhysicsSchemaTools.sdfPathToInt(path), "mass": m, "mass_src": msrc, "imin": imin}
R["task_objects"] = {k: {"path": v["path"], "mass_kg": v["mass"], "mass_src": v["mass_src"]} for k, v in OBJ.items()}

def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw*bx + ax*bw + ay*bz - az*by, aw*by - ax*bz + ay*bw + az*bx, aw*bz + ax*by - ay*bx + az*bw, aw*bw - ax*bx - ay*by - az*bz)
def conj(q): return (-q[0], -q[1], -q[2], q[3])
def qaxis(ax, ang):
    s = math.sin(ang / 2); return (ax[0] * s, ax[1] * s, ax[2] * s, math.cos(ang / 2))
def qang_deg(a, b):
    return math.degrees(2 * math.acos(min(1.0, abs(float(np.dot(a, b))))))
def F(ip, f, at):
    PXS.apply_force_at_pos(SID, ip, carb.Float3(*map(float, f)), carb.Float3(*map(float, at)), "Force")
def couple(ip, tau, at):
    tn = float(np.linalg.norm(tau))
    if tn < 1e-12: return
    ax = tau / tn; u = np.cross(ax, [1, 0, 0]); u = u if np.linalg.norm(u) > 0.1 else np.cross(ax, [0, 1, 0]); u /= np.linalg.norm(u)
    fd = np.cross(ax, u); r = 0.01; f = tn / (2 * r)
    F(ip, fd * f, at + u * r); F(ip, -fd * f, at - u * r)
def pose(nm):
    p, q = world.pose(nm); return np.array(p, float), tuple(q)
def poses():
    return {nm: pose(nm) for nm in OBJ}
def disp(P0):
    out = {}
    for nm, (p, q) in poses().items():
        p0, q0 = P0[nm]; out[nm] = {"dp_mm": round(float(np.linalg.norm(p - p0)) * 1000, 2), "drot_deg": round(qang_deg(q, q0), 2)}
    return out

def nudge():
    G = np.array([0, 0, 9.81]); P0 = poses(); tgt = {}
    for nm, (p0, q0) in P0.items():
        u = rng.normal(size=3); u /= np.linalg.norm(u); d = rng.uniform(0.002, 0.005)
        if VAR == 2:
            u = np.array([u[0], u[1], 0.0]); u /= max(np.linalg.norm(u), 1e-9)
        ax = rng.normal(size=3); ax /= np.linalg.norm(ax); ang = math.radians(rng.uniform(2.0, 5.0))
        tgt[nm] = (p0 + u * d, qmul(qaxis(ax, ang), q0), round(d * 1000, 2), round(math.degrees(ang), 2))
    R["nudge_target"] = {nm: {"d_mm": t[2], "rot_deg": t[3]} for nm, t in tgt.items()}
    n_ramp, n_hold = int(0.2 / DT), int(0.2 / DT)
    n_rel = max(1, round(REL_RAMP_S / DT)) if VAR == 1 else 0
    R["diag_release"] = {"variant": VAR, "ramp_steps": n_rel, "dt": DT}
    prev = dict(P0); v = {nm: np.zeros(3) for nm in OBJ}; w = {nm: np.zeros(3) for nm in OBJ}; capped = {nm: 0 for nm in OBJ}
    for i in range(n_ramp + n_hold + n_rel):
        s = min(1.0, (i + 1) / n_ramp)
        rs = 1.0 if i < n_ramp + n_hold else 1.0 - (i - n_ramp - n_hold + 1) / (n_rel + 1)   # release ramp scale
        for nm, o in OBJ.items():
            p, q = prev[nm]; p0, q0 = P0[nm]; pt, qt, _, _ = tgt[nm]
            tp = p0 + (pt - p0) * s
            m = o["mass"]; cap = m * (9.81 + NUDGE_A)
            f = m * ((tp - p) / 0.05 - v[nm]) / DT * 0.5 + m * G
            fn = float(np.linalg.norm(f))
            if fn > cap: f = f * cap / fn; capped[nm] += 1
            qs = tuple(np.array(q0) * (1 - s) + np.array(qt) * s); qs = tuple(np.array(qs) / np.linalg.norm(qs))
            dq = qmul(qs, conj(q)); dq = dq if dq[3] >= 0 else tuple(-x for x in dq)
            tau = o["imin"] * (np.array(dq[:3]) * 2 / 0.1 - w[nm]) / DT * 0.5
            tn = float(np.linalg.norm(tau)); tcap = cap * 0.01
            if tn > tcap: tau = tau * tcap / tn
            F(o["ip"], f * rs, p); couple(o["ip"], tau * rs, p)
        world.step(1)
        for nm in OBJ:
            p1, q1 = pose(nm); p, q = prev[nm]
            v[nm] = (p1 - p) / DT
            d2 = qmul(q1, conj(q)); d2 = d2 if d2[3] >= 0 else tuple(-x for x in d2); w[nm] = np.array(d2[:3]) * 2 / DT
            prev[nm] = (p1, q1)
    R["nudge_achieved"] = disp(P0)
    R["nudge_capped_steps"] = capped
    ev("nudge achieved", json.dumps(R["nudge_achieved"]))
    return P0

def shake():
    scn = next((p for p in ST.Traverse() if p.IsA(UsdPhysics.Scene)), None)
    if scn is None:
        R["shake_error"] = "no UsdPhysics.Scene"; return poses()
    S = UsdPhysics.Scene(scn)
    d0, g0 = S.GetGravityDirectionAttr().Get(), S.GetGravityMagnitudeAttr().Get()
    d0v = np.array(d0 if d0 is not None and np.linalg.norm(d0) > 0 else (0, 0, -1), float)
    g0v = 9.81 if g0 is None or g0 < 0 or not math.isfinite(g0) else float(g0)   # -inf = USD 'earth gravity' default
    ang = rng.uniform(0, 2 * math.pi); h = np.array([math.cos(ang), math.sin(ang), 0.0])
    gv = d0v / np.linalg.norm(d0v) * g0v - h * SHAKE_A   # frame accelerated by +a*h -> inertial force -m a h
    R["shake"] = {"a_mps2": SHAKE_A, "s": SHAKE_S, "dir_deg": round(math.degrees(ang), 1), "gravity_before": [list(map(float, d0v)), g0]}
    P0 = poses()
    for o in OBJ.values():   # a gravity change does not wake sleeping PhysX actors (s545: parts read 0.0 mm under 5 m/s^2)
        PXS.wake_up(SID, o["ip"])
    S.GetGravityDirectionAttr().Set(Gf.Vec3f(*map(float, gv / np.linalg.norm(gv)))); S.GetGravityMagnitudeAttr().Set(float(np.linalg.norm(gv)))
    R["shake"]["gravity_set_readback"] = [list(S.GetGravityDirectionAttr().Get()), S.GetGravityMagnitudeAttr().Get()]
    world.wait(SHAKE_S)
    R["shake"]["during"] = disp(P0)
    S.GetGravityDirectionAttr().Set(Gf.Vec3f(*map(float, d0v))); S.GetGravityMagnitudeAttr().Set(g0 if g0 is not None else -float("inf"))
    ev("shake", json.dumps(R["shake"]["during"]))
    return P0

def precision():
    """s1350 RECORDED precision: PhysX pose write (tensor view, velocities zeroed, NO physics step) -> read checks -> restore."""
    import omni.physics.tensors as T
    sv = T.create_simulation_view("numpy", stage_id=SID)
    base = measure_checks(); keep = [i for i, c in enumerate(base) if c["pass"] is True]
    TS, RS = (0.002, 0.005, 0.010, 0.020), (2.0, 5.0, 10.0, 20.0)
    DIRS = [("+x", "t", (1, 0, 0)), ("-x", "t", (-1, 0, 0)), ("+y", "t", (0, 1, 0)), ("-y", "t", (0, -1, 0)), ("+z", "t", (0, 0, 1)),
            ("rz+", "r", (0, 0, 1)), ("rz-", "r", (0, 0, -1)), ("rx", "r", (1, 0, 0)), ("ry", "r", (0, 1, 0))]
    P = {"method": "instant pose offset (no settle), checks that pass at the settled goal must stay passing",
         "baseline_pass_idx": keep, "objects": {}}
    def sync():
        try:
            world._physx.update_transformations(False, True)   # PhysX -> USD so USD-reading measures agree
        except Exception:  # noqa: BLE001
            pass
    for nm, o in OBJ.items():
        rb = sv.create_rigid_body_view(o["path"])
        if rb is None or rb.count != 1:
            P["objects"][nm] = {"error": f"rigid body view count {getattr(rb, 'count', None)}"}; continue
        idx = np.array([0], dtype=np.uint32)
        tf0 = np.array(rb.get_transforms(), dtype=np.float32).reshape(1, 7); vel0 = np.array(rb.get_velocities(), dtype=np.float32).reshape(1, 6)
        p0, q0 = tf0[0, :3].astype(float), tuple(float(x) for x in tf0[0, 3:])
        rel = [i for i, c in enumerate(CHECKS) if f'"{nm}"' in json.dumps(c.get("args"))]
        per = {}
        for dn, kd, ax in DIRS:
            rows = []
            for m in (TS if kd == "t" else RS):
                tf = tf0.copy()
                if kd == "t":
                    tf[0, :3] = p0 + np.array(ax, float) * m
                else:
                    tf[0, 3:] = qmul(qaxis(ax, math.radians(m)), q0)
                rb.set_transforms(tf, idx); rb.set_velocities(np.zeros((1, 6), np.float32), idx); sync()
                got, gq = pose(nm)
                mc = measure_checks()
                ok = all(mc[i]["pass"] is True for i in keep) if keep else None
                rows.append({"mag": m * 1000 if kd == "t" else m, "pass": ok, "readback_dp_mm": round(float(np.linalg.norm(got - p0)) * 1000, 2), "readback_drot_deg": round(qang_deg(gq, q0), 2),
                             "failing": [i for i in keep if mc[i]["pass"] is not True][:6]})
            rb.set_transforms(tf0, idx); rb.set_velocities(vel0, idx); sync()
            best = 0.0
            for r in rows:
                if r["pass"] is True: best = r["mag"]
                else: break
            per[dn] = {"unit": "mm" if kd == "t" else "deg", "largest_pass": best, "ladder": rows}
        tmin = min(v["largest_pass"] for k, v in per.items() if v["unit"] == "mm")
        rmin = min(v["largest_pass"] for k, v in per.items() if v["unit"] == "deg")
        P["objects"][nm] = {"checks_involving": rel, "dirs": per, "min_trans_mm": tmin, "min_rot_deg": rmin,
                            "pass_at_10mm_all_dirs": all(v["largest_pass"] >= 10 for v in per.values() if v["unit"] == "mm"),
                            "pass_at_10deg_all_dirs": all(v["largest_pass"] >= 10 for v in per.values() if v["unit"] == "deg")}
    after = measure_checks()
    P["restored_pass"] = all(after[i]["pass"] is True for i in keep) if keep else None
    ob = [v for v in P["objects"].values() if "min_trans_mm" in v]
    P["summary"] = {"n_objects": len(ob), "min_trans_mm": min((v["min_trans_mm"] for v in ob), default=None),
                    "min_rot_deg": min((v["min_rot_deg"] for v in ob), default=None),
                    "all_pass_10mm": all(v["pass_at_10mm_all_dirs"] for v in ob) if ob else None,
                    "all_pass_10deg": all(v["pass_at_10deg_all_dirs"] for v in ob) if ob else None,
                    "restored_pass": P["restored_pass"]}
    R["precision"] = P
    ev("precision", json.dumps(P["summary"]))
    return poses()

t_w0 = time.time()
try:
    world.wait(1.0)
    R["baseline"] = measure_checks()
    R["baseline_pass"] = all(c["pass"] is True for c in R["baseline"]) if R["baseline"] else None
    if KIND == "n":
        P0 = nudge()
    elif KIND == "s":
        P0 = shake()
    elif KIND == "p":
        P0 = precision()
    else:
        P0 = poses()
    if KIND == "n":   # DIAG trace of the settle (same 2 s, stepped one by one)
        PH = poses(); base_ok = [c["pass"] is True for c in (R.get("baseline") or [])]; tr = []; ff = None
        for k in range(1, max(1, round(2.0 / DT)) + 1):
            world.step(1)
            if k <= 40 or k % 10 == 0:
                dd = disp(PH); mx = max(dd, key=lambda nm: dd[nm]["dp_mm"] + dd[nm]["drot_deg"]) if dd else None
                cc = measure_checks(); bad = [j for j, c in enumerate(cc) if j < len(base_ok) and base_ok[j] and c["pass"] is not True]
                if bad and ff is None: ff = k
                tr.append({"k": k, "max_obj": mx, "dp_mm": dd[mx]["dp_mm"] if mx else None, "drot": dd[mx]["drot_deg"] if mx else None, "failing": bad})
        R["diag_trace"] = tr; R["diag_first_fail_step"] = ff
        R["diag_final_failing"] = tr[-1]["failing"] if tr else None
        ev("diag first_fail_step", ff, "final_failing", R["diag_final_failing"])
    else:
        world.wait(2.0)
    R["after_settle_2s"] = disp(P0)
    R["after"] = measure_checks()
    R["after_pass"] = all(c["pass"] is True for c in R["after"]) if R["after"] else None
    R["verdict_line"] = (f"ROBUST {TRIAL} baseline_pass {R['baseline_pass']} after_pass {R['after_pass']} "
                         f"objects {len(OBJ)} settled_disp {json.dumps(R['after_settle_2s'])}")
except Exception as e:  # noqa: BLE001
    import traceback
    R["error"] = f"{type(e).__name__}: {e}"; R["traceback"] = traceback.format_exc()[-2000:]
    R["verdict_line"] = f"ROBUST ERROR {R['error']}"
finally:
    R["wall_s"] = round(time.time() - t_w0, 1)
    (OUT / "robust.json").write_text(json.dumps(R, indent=1, default=str))
    log(R["verdict_line"])
