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
R = {"trial": TRIAL, "kind": {"b": "control", "d": "soft_nudge(goal points shifted)", "n": "nudge", "p": "precision(recorded)", "s": "shake" if TRIAL[0] == "s" else "shake_diag"}.get(KIND, "?"), "seed": SEED, "dt": DT, "events": []}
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
_FAPP = {}
def F(ip, f, at):
    _FAPP[ip] = [round(float(a) + float(b), 5) for a, b in zip(_FAPP.get(ip, (0, 0, 0)), f)]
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

# ---- snapdbg: per-step log (poses of every task object + applied forces), one physics step at a time ----
DBG = os.environ.get("DBG_MODE", "")
_IP2NM = {o["ip"]: nm for nm, o in OBJ.items()}
STEPLOG = {"names": sorted(OBJ), "mass": {nm: OBJ[nm]["mass"] for nm in OBJ}, "dt": DT, "t": [], "pose": [], "F": [], "mark": []}
_JPC = [c for c in CHECKS if c.get("measure") == "joint_position"] if world.scene is not None else []
STEPLOG["jp_checks"] = [c.get("args") for c in _JPC]; STEPLOG["jp"] = []
_s_step = world._s.step
def _step1(n=1):
    for _ in range(int(n)):
        _s_step(1)
        STEPLOG["t"].append(round(world.t, 5))
        row = []
        for nm in STEPLOG["names"]:
            p, q = pose(nm); row.append([round(float(x), 7) for x in (*p, *q)])
        STEPLOG["pose"].append(row)
        STEPLOG["F"].append({_IP2NM.get(k, str(k)): v for k, v in _FAPP.items()}); _FAPP.clear()
        if _JPC:
            jr = []
            for c in _JPC:
                try: jr.append(world.scene.measure(c).get("value"))
                except Exception: jr.append(None)  # noqa: BLE001
            STEPLOG["jp"].append(jr)
world.step = _step1
world.wait = lambda seconds: _step1(max(1, round(seconds / DT)))
def mark(s):
    STEPLOG["mark"].append([round(world.t, 5), s])

def _mech(name):
    for d in (world.scene.mech.values() if world.scene is not None else []):
        if d.get("name") == name: return d
    raise KeyError(name)

def drop(h_mm):
    """lift every task object by the same h (servo as the nudge's, no rotation, same target offset), hold, release at once"""
    G = np.array([0, 0, 9.81]); P0 = poses(); h = h_mm / 1000.0
    names = [nm for nm in OBJ if os.environ.get("DBG_ONLY", "") in ("", nm) or nm in os.environ.get("DBG_ONLY", "").split(",")]
    prev = dict(P0); v = {nm: np.zeros(3) for nm in OBJ}
    n_ramp, n_hold = int(0.2 / DT), int(0.2 / DT)
    for i in range(n_ramp + n_hold):
        s = min(1.0, (i + 1) / n_ramp)
        for nm in names:
            o = OBJ[nm]; p, q = prev[nm]; p0, q0 = P0[nm]; tp = p0 + np.array([0, 0, h]) * s
            m = o["mass"]; cap = m * (9.81 + NUDGE_A)
            f = m * ((tp - p) / 0.05 - v[nm]) / DT * 0.5 + m * G
            fn = float(np.linalg.norm(f))
            if fn > cap: f = f * cap / fn
            F(o["ip"], f, p)
        world.step(1)
        for nm in OBJ:
            p1, q1 = pose(nm); p, q = prev[nm]; v[nm] = (p1 - p) / DT; prev[nm] = (p1, q1)
    R["nudge_achieved"] = disp(P0); mark("release")
    ev("drop lifted", json.dumps(R["nudge_achieved"]))
    return P0

def pull(name, rate, fmax):
    """equal and opposite forces +F n on body1 / -F n on body0 at the joint anchor (no net force or moment on the pair),
    F ramped at `rate` N/s up to fmax; n = DBG_PULL_DIR (world), default +x"""
    d = _mech(name); a, b = d["bodies"][:2]
    def _wp(path):
        g = world._physx.get_rigidbody_transformation(path)
        return np.array(g["position"], float) if g and g.get("ret_val") else np.array(world._stage.GetPrimAtPath(path).GetAttribute("xformOp:translate").Get() or (0, 0, 0), float)
    if os.environ.get("DBG_PULL_DIR", "") == "auto":   # from a's origin to b's origin (the mated offset), in the world
        n = _wp(b) - _wp(a)
    else:
        n = np.array([float(x) for x in os.environ.get("DBG_PULL_DIR", "1,0,0").split(",")])
    n /= np.linalg.norm(n)
    ipa = PhysicsSchemaTools.sdfPathToInt(a) if ST.GetPrimAtPath(a).HasAPI(UsdPhysics.RigidBodyAPI) else None
    ipb = PhysicsSchemaTools.sdfPathToInt(b)
    P0 = poses(); R["pull"] = {"mech": name, "a": a, "b": b, "dir": list(map(float, n)), "rate": rate, "fmax": fmax, "F": []}
    def bp(path):
        g = world._physx.get_rigidbody_transformation(path); return np.array(g["position"], float)
    for i in range(int(fmax / rate / DT)):
        f = rate * (i + 1) * DT; at = bp(b)
        PXS.apply_force_at_pos(SID, ipb, carb.Float3(*map(float, n * f)), carb.Float3(*map(float, at)), "Force")
        if ipa is not None:
            PXS.apply_force_at_pos(SID, ipa, carb.Float3(*map(float, -n * f)), carb.Float3(*map(float, at)), "Force")
        world.step(1)
        R["pull"]["F"].append([round(world.t, 5), round(f, 4), round(float(np.linalg.norm(bp(b) - at)) * 1000, 4)])
        st = world._s.mech.state(name) if world._s.mech is not None else None
        if st != R["pull"].get("state"):
            R["pull"]["state"] = st; R["pull"].setdefault("state_changes", []).append([round(world.t, 5), round(f, 3), st])
        if float(np.linalg.norm(bp(b) - at)) > 0.02 and i > 5:
            break
    mark("pull_end")
    return P0

def twist_test(name, rev_s, secs, tmax):
    """turn a screw about its axis (in its host's frame) at rev_s rev/s with a torque couple (integral speed servo, capped
    at tmax N m); logs turn, axial offset from rel_pose, torque and the runtime's state. + = right-handed about the axis."""
    d = _mech(name); a, b = d["bodies"][:2]
    axis = np.array(d["params"]["axis"], float); axis /= np.linalg.norm(axis); rp = np.array(d["params"]["rel_pose"]["p"], float)
    ipb = PhysicsSchemaTools.sdfPathToInt(b)
    def bp(path):
        g = world._physx.get_rigidbody_transformation(path); return np.array(g["position"], float), tuple(g["rotation"])
    def rot(q, v): return np.array(qmul(qmul(q, (v[0], v[1], v[2], 0.0)), conj(q))[:3])
    P0 = poses(); sgn = 1.0 if rev_s >= 0 else -1.0; w_t = abs(rev_s) * 2 * math.pi; integ = 0.0; prev = None; tw = 0.0
    R["twist"] = {"mech": name, "rev_s": rev_s, "tmax": tmax, "log": [], "state_changes": []}; st0 = None
    for i in range(int(secs / DT)):
        (pa, qa), (pb, qb) = bp(a), bp(b)
        rq = qmul(conj(qa), qb); w = 0.0
        if prev is not None:
            dq = qmul(rq, conj(prev)); dq = dq if dq[3] >= 0 else tuple(-x for x in dq)
            dtw = 2 * math.atan2(float(np.dot(dq[:3], axis)), dq[3]); tw += dtw; w = dtw / DT
        prev = rq
        integ = float(np.clip(integ + 0.02 * (w_t - sgn * w) * DT, 0.0, tmax))
        couple(ipb, rot(qa, axis) * sgn * integ, pb)
        axial = float(np.dot(rot(conj(qa), pb - pa) - rp, axis))
        st = world._s.mech.state(name) if world._s.mech is not None else None
        if st != st0:
            st0 = st; R["twist"]["state_changes"].append([round(world.t, 4), round(math.degrees(tw), 1), round(axial * 1000, 3), st])
        if i % 50 == 0:
            R["twist"]["log"].append([round(world.t, 3), round(math.degrees(tw), 1), round(axial * 1000, 3), round(sgn * integ, 4), st])
        if st == "loose" and i > 10:
            break
        world.step(1)
    mark("twist_end")
    return P0

def jpush(path, force, secs):
    """push one body (prim path) with a constant force along its own +X (world direction at the start) for secs"""
    ip = PhysicsSchemaTools.sdfPathToInt(path); P0 = poses()
    g = world._physx.get_rigidbody_transformation(path); q = tuple(g["rotation"])
    n = np.array(qmul(qmul(q, (1.0, 0.0, 0.0, 0.0)), conj(q))[:3])
    R["jpush"] = {"path": path, "force": force, "dir": list(map(float, n))}
    for i in range(int(secs / DT)):
        at = np.array(world._physx.get_rigidbody_transformation(path)["position"], float)
        PXS.apply_force_at_pos(SID, ip, carb.Float3(*map(float, n * force)), carb.Float3(*map(float, at)), "Force")
        world.step(1)
    mark("jpush_end")
    return P0

def nudge():
    G = np.array([0, 0, 9.81]); P0 = poses(); tgt = {}
    for nm, (p0, q0) in P0.items():
        u = rng.normal(size=3); u /= np.linalg.norm(u); d = rng.uniform(0.002, 0.005)
        ax = rng.normal(size=3); ax /= np.linalg.norm(ax); ang = math.radians(rng.uniform(2.0, 5.0))
        tgt[nm] = (p0 + u * d, qmul(qaxis(ax, ang), q0), round(d * 1000, 2), round(math.degrees(ang), 2))
    R["nudge_target"] = {nm: {"d_mm": t[2], "rot_deg": t[3]} for nm, t in tgt.items()}
    n_ramp, n_hold = int(0.2 / DT), int(0.2 / DT)
    prev = dict(P0); v = {nm: np.zeros(3) for nm in OBJ}; w = {nm: np.zeros(3) for nm in OBJ}; capped = {nm: 0 for nm in OBJ}
    for i in range(n_ramp + n_hold):
        s = min(1.0, (i + 1) / n_ramp)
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
            F(o["ip"], f, p); couple(o["ip"], tau, p)
        world.step(1)
        for nm in OBJ:
            p1, q1 = pose(nm); p, q = prev[nm]
            v[nm] = (p1 - p) / DT
            d2 = qmul(q1, conj(q)); d2 = d2 if d2[3] >= 0 else tuple(-x for x in d2); w[nm] = np.array(d2[:3]) * 2 / DT
            prev[nm] = (p1, q1)
    R["nudge_achieved"] = disp(P0); mark("release")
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
    mark("shake_on"); world.wait(SHAKE_S); mark("shake_off")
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
    mark("perturb")
    if DBG.startswith("drop:"):
        P0 = drop(float(DBG.split(":")[1]))
    elif DBG.startswith("twist:"):
        _, _n, _r, _sec, _tm = DBG.split(":"); P0 = twist_test(_n, float(_r), float(_sec), float(_tm))
    elif DBG.startswith("jpush:"):
        _, _pth, _f, _sec = DBG.split(":"); P0 = jpush(_pth, float(_f), float(_sec))
    elif DBG.startswith("pull:"):
        _, _n, _r, _fm = DBG.split(":"); P0 = pull(_n, float(_r), float(_fm))
    elif KIND == "n":
        P0 = nudge()
    elif KIND == "s":
        P0 = shake()
    elif KIND == "p":
        P0 = precision()
    else:
        P0 = poses()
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
    (OUT / "steplog.json").write_text(json.dumps(STEPLOG))
    log(R["verdict_line"])
