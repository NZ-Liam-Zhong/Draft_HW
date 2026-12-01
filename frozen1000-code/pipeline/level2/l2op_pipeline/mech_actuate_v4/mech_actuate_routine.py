# Layer-1 mechanism actuation test (L2 pilot, coordinator 2026-11-17T01:06Z). A level2.py routine:
#   level2.py --bundle B --twin T --routine mech_actuate_routine.py --out O [--no-checks]
# For every manifest mechanism: apply its REAL operating action as a direct wrench on the moving body (twin values:
# break force, crack torque, press force, flip torque), then check: state changed as specified, HOLDS 2 s, reverses.
# Verdict per mechanism: WORKS / NO_CHANGE / DOESNT_HOLD / BREAKS / NOT_ACTUATABLE. Writes O/mech_actuate.json.
# v4 (f7c diag 2026-11-18T22:08Z): screws turn at hand speed (MACT_HAND_REV_S, default 2 rev/s; 0 = old free torque) with the
#   bolt's true axial inertia; direction rule + about the manifest axis loosens (crack/unthread +1 first, seat -1 first);
#   seals: the close/hold servo drives the tab with a drag mass so the force reaches its cap at the pre-pose distance.
# v4.9 (s532, coordinator GO 2026-11-20T06:02Z): unthread overspeed/stall (drv49 c795c9 leg_thread_1: 6.3 rev in 60 s, spike 86
#   rev/s, still threaded; leg_thread_2 wall timeouts). (a) twist cap counts the exporter's thread drive damping at hand speed:
#   cap = max(1.5 tf, 0.3 tc, 1.5 (tf + c_turn * w_hand)) with c_turn = params.isaac.turn_damping_nm_s_per_deg (= tf per rev/s;
#   at 2 rev/s the thread alone resists 2 tf + tf); (b) the hand grips the bolt: during a drive phase the bolt's
#   physxRigidBody:maxAngularVelocity = MACT_GRIP_W_X (2) x hand speed, restored after (0 = off); (c) phase trace every 0.5 s
#   (t, w rev/s, turn rev, cap, axial/tilt) + overspeed_steps (> 2x hand speed) so the next read does not guess.
# v4.8 (s506): HandDrive targetVelocity sign: drv47 showed every drive phase turning the bolt AGAINST the commanded sign (turn_rev
#   opposite to sign 9/9; 019fe5ee/019fe636 seat -1 unthreaded+ejected the screw in 1-4 s). MACT_DRIVE_SIGN (default -1) flips it;
#   phases log turn_dir_ok.
# v4.7 (user DECISION A 2026-11-19T21:45Z): non-crack twist phases (unthread / reseat / seat) turn the bolt through an IMPLICIT
#   PhysX velocity drive (D6 joint anchor->bolt, all 6 DOFs free, rotX drive target +-HAND_REV_S, maxForce = the same ramped
#   torque cap, collisions between the pair kept) that exists only during the phase = a hand gripping and turning at hand speed.
#   Replaces the v4.4 explicit governor (stick-slip one-step runaway at I 1e-9 kg m2). MACT_TWIST_DRIVE=0 = old governor.
# Env: MACT_ONLY=name1,name2 (subset), MACT_HOLD_S (2.0), per-MECHANISM budget MACT_MECH_SIM_S (240 sim s) and
# MACT_MECH_WALL_S (1200 wall s): a mechanism over budget gets verdict NOT_RUN timeout=true and the next one starts.
import json, math, os, sys, time
from pathlib import Path

def _arg(k, d=None):
    v = sys.argv
    return v[v.index(k) + 1] if k in v and v.index(k) + 1 < len(v) else d

BUNDLE, OUT = Path(_arg("--bundle")), Path(_arg("--out", "."))
MAN = json.loads((BUNDLE / "manifest.json").read_text())
HOLD = float(os.environ.get("MACT_HOLD_S", "2.0"))
ONLY = [s for s in os.environ.get("MACT_ONLY", "").split(",") if s]
MECH_SIM_S = float(os.environ.get("MACT_MECH_SIM_S", "240"))
MECH_WALL_S = float(os.environ.get("MACT_MECH_WALL_S", "1200"))
# UNSURE triage ladder (coordinator 2026-11-18T21:20Z), TOOL-only knobs; defaults = the all-scene run exactly:
# MACT_FORCE_X scales every action cap (open/peel pull, servo caps, crack/seat torque, press force, flip torque);
# MACT_TIME_X scales action durations and the hold; MACT_PREPOSE_M = close pre-pose distance (0.02).
FX = float(os.environ.get("MACT_FORCE_X", "1"))
TX = float(os.environ.get("MACT_TIME_X", "1"))
PRE_M = float(os.environ.get("MACT_PREPOSE_M", "0.02"))
SWEEP = os.environ.get("MACT_SEAL_SWEEP", "1") == "1"   # v4.5: zipper-sweep close for multi-unit seals
ROT_RATE = float(os.environ.get("MACT_ROT_RATE", "1.5"))   # v4.6: sweep-close orientation target ramps from the unit's pose at this rate (rad/s); 0 = off
HAND_REV_S = float(os.environ.get("MACT_HAND_REV_S", "2"))
GRIP_W_X = float(os.environ.get("MACT_GRIP_W_X", "2"))   # v4.9: bolt max angular velocity during a drive phase, x hand speed; 0 = off
CAP_DAMP = os.environ.get("MACT_TWIST_CAP_DAMP", "1") == "1"   # v4.9: twist cap includes the exported thread damping at hand speed
DRIVE_SIGN = float(os.environ.get("MACT_DRIVE_SIGN", "-1"))   # v4.8: PhysX D6 drive targetVelocity is body0 relative to body1 -> -1 maps the routine sign onto the bolt
TWIST_DRIVE = os.environ.get("MACT_TWIST_DRIVE", "1") == "1"   # v4.7: implicit velocity drive for twist phases   # v4: hand-speed limit on free-running threads (rev/s); 0 = off
HOLD = HOLD * TX
class MechBudget(Exception):
    """this mechanism used up its own sim/wall budget (per mechanism, not per scene)"""
_BUD = {"t0": None, "w0": None}
from pxr import UsdPhysics
import carb
from pxr import UsdUtils, PhysicsSchemaTools
ST = world._stage
DT = world._s.dt
PXS = world._s.sim   # IPhysxSimulation (apply_force_at_pos lives here, not on IPhysx)
def _stage_id():
    try:
        import omni.usd
        ctx = omni.usd.get_context()
        if ctx.get_stage() is not None and ctx.get_stage().GetRootLayer() == ST.GetRootLayer():
            return ctx.get_stage_id()
    except Exception:  # noqa: BLE001
        pass
    return UsdUtils.StageCache.Get().Insert(ST).ToLongInt()
SID = _stage_id()
_PINT = {}
def _pint(path):
    if path not in _PINT:
        _PINT[path] = PhysicsSchemaTools.sdfPathToInt(path)
    return _PINT[path]

# ---------- small math (quat xyzw) ----------
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw*bx + ax*bw + ay*bz - az*by, aw*by - ax*bz + ay*bw + az*bx, aw*bz + ax*by - ay*bx + az*bw, aw*bw - ax*bx - ay*by - az*bz)
def conj(q): return (-q[0], -q[1], -q[2], q[3])
def rot(q, v): return qmul(qmul(q, (v[0], v[1], v[2], 0.0)), conj(q))[:3]
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def add(a, b): return tuple(x + y for x, y in zip(a, b))
def mul(a, s): return tuple(x * s for x in a)
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def cross(a, b): return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])
def norm(a): return math.sqrt(dot(a, a))
def slerp(q0, q1, u):
    """v4.6: shortest-arc quaternion interpolation, hemisphere fixed once from q0 (no flip near 180 deg)"""
    d = dot(q0, q1)
    if d < 0:
        q1, d = mul(q1, -1), -d
    if d > 0.9995:
        q = add(q0, mul(sub(q1, q0), u)); return mul(q, 1 / norm(q))
    th = math.acos(min(1.0, d)); s0 = math.sin((1 - u) * th) / math.sin(th); s1 = math.sin(u * th) / math.sin(th)
    return add(mul(q0, s0), mul(q1, s1))
def qang(q0, q1): return 2 * math.acos(min(1.0, abs(dot(q0, q1))))
def unit(a):
    n = norm(a); return tuple(x / n for x in a) if n > 1e-12 else (0.0, 0.0, 1.0)
def perp(u):
    t = (1.0, 0.0, 0.0) if abs(u[0]) < 0.9 else (0.0, 1.0, 0.0)
    return unit(cross(u, t))
def rnd(v, k=4): return [round(x, k) for x in v] if isinstance(v, (list, tuple)) else round(v, k)

# ---------- bodies ----------
def dynamic(path):
    p = ST.GetPrimAtPath(path)
    if not p or not p.HasAPI(UsdPhysics.RigidBodyAPI):
        return False
    k = UsdPhysics.RigidBodyAPI(p).GetKinematicEnabledAttr().Get()
    return not bool(k)
def mass(path):
    p = ST.GetPrimAtPath(path)
    m = UsdPhysics.MassAPI(p).GetMassAttr().Get() if p and p.HasAPI(UsdPhysics.MassAPI) else None
    return float(m) if m and m > 0 else 0.1
def axial_inertia(path, ax_w):
    """v4: moment of inertia about world axis ax_w from the exported MassAPI (diagonalInertia in principalAxes, body frame);
    fallback: solid cylinder about the axis, radius = half the smallest bbox extent (logged as 'bbox')"""
    p = ST.GetPrimAtPath(path)
    try:
        if p and p.HasAPI(UsdPhysics.MassAPI):
            mp = UsdPhysics.MassAPI(p); di = mp.GetDiagonalInertiaAttr().Get(); pa = mp.GetPrincipalAxesAttr().Get()
            if di is not None and sum(float(x) for x in di) > 0:
                qp = (0.0, 0.0, 0.0, 1.0) if pa is None else (float(pa.GetImaginary()[0]), float(pa.GetImaginary()[1]), float(pa.GetImaginary()[2]), float(pa.GetReal()))
                qb = pose(path)[1]; qw = qmul(qb, qp); u = rot(conj(qw), ax_w)   # axis in the principal frame
                return float(sum(float(di[k]) * u[k] * u[k] for k in range(3))), "massapi"
    except Exception as e:  # noqa: BLE001
        log("MACT axial_inertia massapi read failed", path, e)
    lo, hi = world.bbox(path); r_ = max(1e-3, min(hi[k] - lo[k] for k in range(3)) / 2)
    return 0.5 * mass(path) * r_ * r_, "bbox"
def pose(path): return world.pose(path)
def force(path, f, at=None):
    if at is None:
        at = pose(path)[0]
    PXS.apply_force_at_pos(SID, _pint(path), carb.Float3(*f), carb.Float3(*at), "Force")
def torque(path, axis, t, r=0.01):
    """pure couple t (N m) about world axis through the body origin"""
    c = pose(path)[0]; u = perp(axis); fdir = cross(axis, u); f = t / (2 * r)
    force(path, mul(fdir, f), add(c, mul(u, r)))
    force(path, mul(fdir, -f), sub(c, mul(u, r)))
def _qfromto(u, v):
    """shortest-arc quaternion (x,y,z,w) rotating unit u onto unit v"""
    c = dot(u, v)
    if c < -0.999999:
        ax = unit(perp(u)); return (ax[0], ax[1], ax[2], 0.0)
    x = cross(u, v); q = (x[0], x[1], x[2], 1.0 + c); n = norm(q)
    return tuple(k / n for k in q)
class HandDrive:
    """v4.7: implicit PhysX velocity drive (hand at hand speed) between anchor `an` and bolt `mv` about the screw axis.
    A generic UsdPhysics.Joint (no limits -> all 6 DOFs free, so the thread alone sets the bolt's path) with a rotX
    (twist) DriveAPI: stiffness 0, damping = cap / (10 % of the target speed), targetVelocity = sign * HAND_REV_S
    (deg/s), maxForce = the phase's ramped torque cap. collisionEnabled True (the pair keeps its contacts), excluded
    from articulations, jointEnabled only while a twist phase runs (on() / off()). The solver applies the torque
    implicitly, so a thread that slips cannot turn one step of held torque into a runaway (stick-slip)."""
    n = 0
    def __init__(self, an, mv, ax_w):
        from pxr import Gf, UsdGeom, Usd
        HandDrive.n += 1
        self.path = f"/World/Doab/mact_hand_drive_{HandDrive.n}"
        j = UsdPhysics.Joint.Define(ST, self.path); p = j.GetPrim()
        pb, qb = pose(mv); qj = _qfromto((1.0, 0.0, 0.0), unit(ax_w))
        def gq(q): return Gf.Quatf(float(q[3]), Gf.Vec3f(float(q[0]), float(q[1]), float(q[2])))
        def l2w_inv(path): return UsdGeom.Xformable(ST.GetPrimAtPath(path)).ComputeLocalToWorldTransform(Usd.TimeCode.Default()).GetInverse()
        self.body0 = an if (an and ST.GetPrimAtPath(an) and ST.GetPrimAtPath(an).HasAPI(UsdPhysics.RigidBodyAPI)) else None
        if self.body0:
            pa, qa = pose(self.body0)
            j.CreateBody0Rel().SetTargets([self.body0])
            j.CreateLocalPos0Attr().Set(Gf.Vec3f(l2w_inv(self.body0).Transform(Gf.Vec3d(*pb))))
            j.CreateLocalRot0Attr().Set(gq(qmul(conj(qa), qj)))
        else:   # anchor static / not a rigid body: world frame
            j.CreateLocalPos0Attr().Set(Gf.Vec3f(*pb)); j.CreateLocalRot0Attr().Set(gq(qj))
        j.CreateBody1Rel().SetTargets([mv])
        j.CreateLocalPos1Attr().Set(Gf.Vec3f(l2w_inv(mv).Transform(Gf.Vec3d(*pb))))
        j.CreateLocalRot1Attr().Set(gq(qmul(conj(qb), qj)))
        j.CreateCollisionEnabledAttr().Set(True); j.CreateExcludeFromArticulationAttr().Set(True)
        j.CreateJointEnabledAttr().Set(False)
        self.j = j; self.drv = UsdPhysics.DriveAPI.Apply(p, "rotX")
        self.drv.CreateTypeAttr().Set("force"); self.drv.CreateStiffnessAttr().Set(0.0)
        self.drv.CreateDampingAttr().Set(0.0); self.drv.CreateTargetVelocityAttr().Set(0.0); self.drv.CreateMaxForceAttr().Set(0.0)
        self._mf = 0.0; self.mv = mv; self._wclamp = None
    def grip(self, on):
        """v4.9: the gripping hand does not let the bolt spin past GRIP_W_X x hand speed (PhysX body max angular velocity)."""
        if GRIP_W_X <= 0:
            return
        from pxr import PhysxSchema
        pr = ST.GetPrimAtPath(self.mv); api = PhysxSchema.PhysxRigidBodyAPI.Apply(pr); at = api.GetMaxAngularVelocityAttr()
        if on:
            self._wclamp = (at.Get() if at and at.HasAuthoredValue() else None)
            api.CreateMaxAngularVelocityAttr().Set(float(GRIP_W_X * HAND_REV_S * 360.0))   # deg/s
        else:
            if self._wclamp is None:
                at.Clear() if at else None
            else:
                at.Set(self._wclamp)
    def on(self, sign, cap):
        w_deg = HAND_REV_S * 360.0
        self.drv.GetDampingAttr().Set(float(cap / (0.1 * w_deg))); self.drv.GetTargetVelocityAttr().Set(float(DRIVE_SIGN * sign * w_deg))   # v4.8 (s506 drv47: 9/9 drive phases turned against sign)
        self.drv.GetMaxForceAttr().Set(0.0); self._mf = 0.0; self.j.GetJointEnabledAttr().Set(True); self.grip(True)
    def cap(self, c):
        if abs(c - self._mf) > 0.02 * max(abs(c), 1e-12):   # write only on a >2 % change (USD write per step is slow)
            self.drv.GetMaxForceAttr().Set(float(c)); self._mf = c
    def off(self):
        self.j.GetJointEnabledAttr().Set(False); self.drv.GetMaxForceAttr().Set(0.0); self.drv.GetTargetVelocityAttr().Set(0.0); self.grip(False)
def state(name):
    try:
        return world.mechanism_state(name)
    except Exception as e:  # noqa: BLE001
        return f"?{type(e).__name__}"

def body_facts(path):
    """diag: what holds a body (kinematic, rigid ancestor, joints / attachments that name it)"""
    p = ST.GetPrimAtPath(path); f = {"path": path, "dynamic": dynamic(path), "mass": rnd(mass(path), 4)}
    anc = []; q = p.GetParent() if p else None
    while q and q.IsValid() and str(q.GetPath()) != "/":
        if q.HasAPI(UsdPhysics.RigidBodyAPI) or q.HasAPI(UsdPhysics.ArticulationRootAPI):
            anc.append(str(q.GetPath()))
        q = q.GetParent()
    f["rigid_ancestors"] = anc; links = []
    for x in ST.Traverse():
        if x.IsA(UsdPhysics.Joint):
            j = UsdPhysics.Joint(x); b = [str(t) for r in (j.GetBody0Rel(), j.GetBody1Rel()) for t in r.GetTargets()]
            if path in b:
                links.append({"joint": str(x.GetPath()), "type": x.GetTypeName(), "bodies": b,
                              "enabled": j.GetJointEnabledAttr().Get()})
        elif "ttachment" in x.GetTypeName():
            tg = [str(t) for r in x.GetRelationships() for t in r.GetTargets()]
            if path in tg:
                links.append({"attachment": str(x.GetPath()), "type": x.GetTypeName(), "targets": tg})
        if len(links) >= 8:
            break
    f["links"] = links
    return f
def rep(name):
    """runtime's own view of the mechanism (gap, armed, has_trigger, last events) for the phase log"""
    try:
        mr = world.mechanisms
        r = dict(((mr.report() or {}).get("mechanisms") or {}).get(name) or {})
        if name in getattr(mr, "mechs", {}):
            m = mr.mechs[name]; r["has_trigger"] = m.get("has_trigger")
            r["units_armed"] = [getattr(u, "armed", None) for u in m["units"]]
        for k in ("events",):
            if isinstance(r.get(k), list):
                r[k] = r[k][-3:]
        return json.loads(json.dumps(r, default=str))
    except Exception as e:  # noqa: BLE001
        return {"error": f"{type(e).__name__}: {e}"}

def units_left(name):
    """joined units the runtime reports for a multi-unit mechanism (None if unknown)"""
    try:
        return (((world.mechanisms.report() or {}).get("mechanisms") or {}).get(name) or {}).get("units_joined")
    except Exception:  # noqa: BLE001
        return None

def run(seconds, each=None):
    """step `seconds`; each(i, t) applies loads before every physics step; returns early if it returns True"""
    n = max(1, round(seconds / DT))
    for i in range(n):
        if _BUD["t0"] is not None and (world.t - _BUD["t0"] > MECH_SIM_S or time.time() - _BUD["w0"] > MECH_WALL_S):
            raise MechBudget(f"mechanism budget used: sim {world.t - _BUD['t0']:.1f}/{MECH_SIM_S:.0f} s, "
                             f"wall {time.time() - _BUD['w0']:.0f}/{MECH_WALL_S:.0f} s")
        if each and each(i, i * DT):
            return i * DT
        world.step(1)
    return None

def ramp_pull(name, mov, anch, dirn, f_max, t_ramp, want):
    """ramp a pull 0 -> f_max on mov along dirn (and -dirn on a dynamic anchor); stop when state == want"""
    hit = {}
    def each(i, t):
        if state(name) == want:
            hit["f"] = f_max * min(1.0, t / t_ramp); return True
        f = f_max * min(1.0, t / t_ramp)
        force(mov, mul(dirn, f))
        if anch:
            force(anch, mul(dirn, -f))
    run(t_ramp + 1.0, each)
    return hit.get("f"), state(name)

def hold(name, want, seconds=HOLD, load=None):
    """state must stay `want` for `seconds` (optional constant load(i,t)); returns (ok, first other state, t)"""
    bad = {}
    def each(i, t):
        if load:
            load(i, t)
        s = state(name)
        if s != want:
            bad["s"], bad["t"] = s, t; return True
    run(seconds, each)
    return (not bad), bad.get("s"), bad.get("t")

BLOWUP_M = 0.5   # v4.2: a servoed part > 0.5 m from where the servo started = numerical blow-up, not a result
DRAG_VMAX = float(os.environ.get("MACT_DRAG_VMAX", "0.05"))   # v4.2: drag servo speed governor (m/s); hand-like 5 cm/s
DRAG_WMAX = 6.0   # rad/s
DRAG_SLEW = float(os.environ.get("MACT_DRAG_SLEW", "20.0"))   # v4.2: N/s drive build-up
BLOWUPS = []
KP, KD = 150.0, 25.0   # w_n ~12 rad/s, ~critically damped (400/40 diverged: 019fd599 shield ended 688 mm off)
def servo(mov, target, f_cap, until, seconds=5.0, anch=None, m_drag=None):
    """PD wrench driving mov's pose to target() = (p, q) (direct-wrench stand-in for a gripper placing it)"""
    pd = pd_load(mov, target, f_cap, anch, m_drag)
    p0 = pose(mov)[0]
    def each(i, t):
        if until():
            return True
        if norm(sub(pose(mov)[0], p0)) > BLOWUP_M:   # v4.2: the part (and what it drags) flew off: stop driving, report
            BLOWUPS.append({"body": mov.rsplit("/", 1)[-1], "t": rnd(t, 3), "moved_m": rnd(norm(sub(pose(mov)[0], p0)), 3)})
            blew.append(1); return True
        pd(i, t)
    blew = []
    return run(seconds, each) is not None and not blew

def pd_load(mov, target, f_cap, anch=None, m_drag=None):
    """per-step PD wrench toward target() (also used to HOLD a freed part where it came off, like a hand would).
    m_drag (v4, seals): the translational PD acts on max(own mass, m_drag) = the mass the part drags (a 2 g seal tab pulls
    its film): with own mass only, 2 cm out gave 6 mN and the tab never moved. Damping is bounded by 0.5 m/dt (stable
    for the body's own mass)."""
    m = mass(mov); me = max(m, m_drag or 0.0); cd = min(me * KD, 0.5 * m / DT); lo, hi = world.bbox(mov); L = max(0.01, norm(sub(hi, lo)) / 2); I = m * L * L / 6  # low side: a high I estimate makes the PD unstable
    prev = {}
    def each(i, t):
        (p, q), (tp, tq) = pose(mov), target()
        v = mul(sub(p, prev["p"]), 1 / DT) if "p" in prev else (0, 0, 0)
        dq = qmul(tq, conj(q)); dq = dq if dq[3] >= 0 else mul(dq, -1)
        w_err = mul(dq[:3], 2.0)
        w = (0, 0, 0)
        if "q" in prev:
            d2 = qmul(q, conj(prev["q"])); d2 = d2 if d2[3] >= 0 else mul(d2, -1); w = mul(d2[:3], 2 / DT)
        prev["p"], prev["q"] = p, q
        f = add(mul(sub(tp, p), me * KP), mul(v, -cd))
        if m_drag:
            # v4.2 drag force ramp + speed governor (hand peeling a strip): the drive force builds up at DRAG_SLEW N/s
            # until the tab moves, halves whenever the tab is faster than hand speed (then brake only). Before: the drag
            # gain (me >> own mass) put the full cap on a 2 g tab in one step -> strips + film flung 100-700 m
            # (45867f bag_seal_3, de811901 seal_1; residual 10-12 mm / 28-124 deg)
            vf = prev.get("vf", (0, 0, 0)); vf = add(vf, mul(sub(v, vf), min(1.0, DT / 0.05))); prev["vf"] = vf   # 50 ms low-pass: tab jitter must not trip it
            if norm(vf) > DRAG_VMAX:
                prev["fm"] = 0.8 * prev.get("fm", 0.0); f = mul(v, -cd)
            else:
                prev["fm"] = min(f_cap, prev.get("fm", 0.0) + DRAG_SLEW * DT)
                if norm(f) > prev["fm"]:
                    f = mul(f, prev["fm"] / norm(f))
        g = (0, 0, 9.81 * m); f = add(f, g)   # carry its own weight like a holding hand would
        if norm(f) > f_cap:
            f = mul(f, f_cap / norm(f))
        force(mov, f)
        if anch:
            force(anch, mul(sub(f, g), -1))   # v4.3: the other hand holds the anchor against the drive (not the weight)
        # v4.5 (s436 seal re-closes: strips 13-59 deg off, 'not home'): the orientation PD also acts on the dragged inertia
        # (me/m x own; damping bounded by 0.5 I/dt as for the translation), torque cap f_cap*L as before
        Ie = min(I * me / m, I / (KP * DT * DT)) if m_drag else I   # dt*w_n <= 1 (explicit step stable; 5000x diverged)
        tv = add(mul(w_err, Ie * KP), mul(w, -min(Ie * KD, 0.5 * I / DT)))
        if m_drag and norm(w) > DRAG_WMAX:
            tv = mul(w, -I * KD)
        tn = norm(tv)
        if tn > 1e-9:
            torque(mov, mul(tv, 1 / tn), min(tn, f_cap * L))
    return each

def pick_mov(a, b):
    """moving body (dynamic, prefer b) and anchor (the other one if dynamic, else None)"""
    if dynamic(b):
        return b, (a if dynamic(a) else None)
    if dynamic(a):
        return a, None
    return None, None

# ---------- per type ----------
def joint_like(d):
    """snap / plug / seal / joint-type mechanisms: units with rel_pose (seal: per point)"""
    name, typ = d["name"], d["type"]
    br, pr = d.get("break") or {}, d.get("params") or {}
    trig = next(iter((d.get("triggers") or {}).values()), {}) or {}
    joined, free = br.get("from_state") or trig.get("to_state"), br.get("to_state") or trig.get("from_state")
    fb = br.get("force")
    units = []
    if pr.get("points"):
        units = [(pt["bodies"][0], pt["bodies"][1], pt["rel_pose"]) for pt in pr["points"]]
    elif len(d.get("bodies") or []) == 2:
        rel = pr.get("rel_pose")
        if rel is None and pr.get("mated") and len(pr["mated"]) == 7:
            rel = {"p": pr["mated"][:3], "q": pr["mated"][3:]}
        if rel:
            units = [(d["bodies"][0], d["bodies"][1], rel)]
    if not units:
        return {"verdict": "NOT_ACTUATABLE", "why": "no bodies + rel_pose"}
    movs = [(pick_mov(a, b), a, b, rel) for a, b, rel in units]
    if any(m[0][0] is None for m in movs):
        return {"verdict": "NOT_ACTUATABLE", "why": "no dynamic body to load"}
    if not fb:
        return {"verdict": "NOT_ACTUATABLE", "why": "no break force in manifest (cannot open by its own value)"}
    r = {"joined": joined, "free": free, "break_force_n": fb, "start": state(name), "phases": []}
    fu = fb
    SEAL = typ == "seal"
    def mdrag(cap):   # v4: seal tab drags its film -> force reaches the cap at the pre-pose distance
        return cap / (KP * PRE_M) if SEAL else None
    if SEAL:
        r["drag_servo"] = True   # break force is per joint (PhysX breakForce on each)

    def target(a, rel):
        def f():
            pa, qa = pose(a)
            return add(pa, rot(qa, rel["p"])), qmul(qa, tuple(rel["q"]))
        return f
    OUTD = {}   # mv -> direction it came off on the last open, in a's frame
    def out_dir(mv, a, rel):
        """the side a part comes off / goes in: the way it came off on its last open; else a plug along its insert
        axis (the side it is on); else straight up"""
        if mv in OUTD:
            return unit(rot(pose(a)[1], OUTD[mv]))
        ax = pr.get("insert_axis")
        if ax and len(units) == 1:
            pa, qa = pose(a); w = unit(rot(qa, ax)); tp0 = target(a, rel)()[0]
            return w if dot(w, sub(pose(mv)[0], tp0)) >= 0 else mul(w, -1)
        return (0.0, 0.0, 1.0)
    def pull_dir(a, b, rel):
        ax = pr.get("insert_axis")
        if ax and len(units) == 1:   # plug: out along the insert axis, in a's frame
            pa, qa = pose(a); return unit(mul(rot(qa, ax), -1)) if dot(rot(qa, ax), sub(pose(b)[0], pa)) < 0 else unit(rot(qa, ax))
        d0 = sub(pose(b)[0], pose(a)[0])
        if norm(d0) < 1e-4:
            pa, qa = pose(a); return unit(rot(qa, rel["p"])) if norm(rel["p"]) > 1e-6 else (0, 0, 1)
        return unit(d0)
    PLUG = bool(pr.get("insert_axis")) and len(units) == 1
    def opened(final, up=None, ramp=2.0):
        up = (not PLUG) if up is None else up   # loads go the way do_open pulls first
        def ld(i, t):
            for (mv, an), a, b, rel in movs:
                dn = (0.0, 0.0, 1.0) if up else pull_dir(a, b, rel); f = final * min(1.0, t / ramp)
                force(mv, mul(dn, f)); an and force(an, mul(dn, -f))
        return ld
    def do_open():
        fmax = 2.0 * fu * FX
        for k, up in enumerate((False,) if PLUG else (True, False)):
            # snaps/seals: straight up first (the way the close servo brings it in), then along the body line;
            # a plug only along its insert axis. Between tries: 0.5 s unloaded.
            if k:
                run(0.5)
            hit = {}
            dn0 = [rnd(((0.0, 0.0, 1.0) if up else pull_dir(a, b, rel)), 3) for (mv, an), a, b, rel in movs]
            def each(i, t):
                # multi-unit (seal points): the runtime reads free when ANY unit breaks, but the joined rest pulls the
                # broken one back in -> keep pulling until every unit has let go
                if state(name) == free:
                    hit.setdefault("f1", fmax * min(1.0, t / 2.0))
                    if len(units) == 1 or units_left(name) == 0:
                        hit["f"] = fmax * min(1.0, t / 2.0); return True
                opened(fmax, up)(i, t)
            run(3.0 * TX, each)
            st = state(name)
            ph = {"phase": "open", "action": f"pull ramp 0->{fmax:.2f} N per unit (2x break)", "dir": dn0,
                  "dir_mode": "up" if up else "line", "end": st, "at_n": rnd(hit.get("f", 0), 3)}
            if len(units) > 1:
                ph["first_unit_at_n"] = rnd(hit.get("f1", 0), 3); ph["units_left"] = units_left(name)
            ph["ok"] = st == free and (len(units) == 1 or units_left(name) == 0)
            ph["runtime"] = rep(name)
            if ph["ok"] and hit.get("f", fmax) < 0.5 * fu:
                ph["weak"] = True
                if k:
                    ph["weak_after_blocked_try"] = True   # loaded by the first try: not judged as weak
                    ph["weak"] = False
            r["phases"].append(ph)
            if ph["ok"]:
                for (mv, an), a, b, rel in movs:
                    d = sub(pose(mv)[0], target(a, rel)()[0])
                    if norm(d) > 1e-4:
                        OUTD[mv] = unit(rot(conj(pose(a)[1]), d))
                ph["came_off_dir"] = [rnd(unit(rot(pose(a)[1], OUTD[mv])), 3) for (mv, an), a, b, rel in movs if mv in OUTD]
                return True
        return False
    def resid():
        """each moving part's offset from its mated pose (dp mm, dr deg): a joined unit that drifts > release tol
        has lost its PhysX joint even if the runtime still reads it joined"""
        res = []
        for (mv, an), a, b, rel in movs:
            (p, q), (tp, tq) = pose(mv), target(a, rel)()
            dq = qmul(tq, conj(q)); res.append({"body": mv.rsplit("/", 1)[-1], "dp_mm": rnd(1000 * norm(sub(tp, p)), 2),
                                                "dr_deg": rnd(math.degrees(2 * math.acos(min(1.0, abs(dq[3])))), 2)})
        return res
    MULTI = len(movs) > 1   # v4.1: multi-unit (seal strips, multi-point snaps): the mechanism reads joined as soon as ONE unit
    #   forms, so a global 'joined' stop left units 2..n never pulled out / never driven home (GX011136 smoke: top_1/2 moved 0 mm)
    def at_mated(mv, tf):
        (p, q), (tp, tq) = pose(mv), tf(); dq = qmul(tq, conj(q))
        return norm(sub(tp, p)) < 0.001 and 2 * math.acos(min(1.0, abs(dq[3]))) < math.radians(3)
    def do_close():
        ok = True; r_before = resid(); rt_before = rep(name); pre_gap = []; pre_cap2 = []; BLOWUPS.clear()
        diag = []; anc_drift = []
        if SEAL and MULTI and SWEEP:
            return sweep_close(r_before, rt_before)
        for (mv, an), a, b, rel in movs:
            tf = target(a, rel); out_d = out_dir(mv, a, rel); p0m, p0a = pose(mv)[0], pose(a)[0]
            pre = lambda tf=tf, out_d=out_d: (add(tf()[0], mul(out_d, PRE_M)), tf()[1])
            def near(pre=pre, mv=mv):
                (p, q), (tp, tq) = pose(mv), pre(); dq = qmul(tq, conj(q))
                return norm(sub(tp, p)) < 0.003 and 2 * math.acos(min(1.0, abs(dq[3]))) < math.radians(4)
            servo(mv, pre, FX * max(3 * fu, 5.0), lambda: (not MULTI and state(name) == joined) or near(), 6.0 * TX, an if SEAL else None, mdrag(FX * max(3 * fu, 5.0)))
            if (MULTI or state(name) != joined) and 1000 * norm(sub(pose(mv)[0], pre()[0])) > 15:
                # did not come out at the normal cap: one firmer try (a hand peeling a strip off, max(10x break, 15 N))
                servo(mv, pre, FX * max(10 * fu, 15.0), lambda: (not MULTI and state(name) == joined) or near(), 6.0 * TX, an if SEAL else None, mdrag(FX * max(10 * fu, 15.0)))
                pre_cap2.append(mv.rsplit("/", 1)[-1])
            pre_gap.append(rnd(1000 * norm(sub(pose(mv)[0], pre()[0])), 2))   # mm short of the 2 cm pre-pose (re-arm needs > release tol)
            anc_drift.append(rnd(1000 * norm(sub(pose(a)[0], p0a)), 2))   # v4.3: anchor drift during pull-out (bag dragged along?)
            if 1000 * norm(sub(pose(mv)[0], pre()[0])) > 15:   # still stuck: say what moved and what holds it
                diag.append({"body": mv.rsplit("/", 1)[-1], "mov_moved_mm": rnd(1000 * norm(sub(pose(mv)[0], p0m)), 2),
                             "anchor": a, "anchor_moved_mm": rnd(1000 * norm(sub(pose(a)[0], p0a)), 2),
                             "mov_facts": body_facts(mv), "anchor_facts": body_facts(a)})
            ok &= servo(mv, tf, FX * max(3 * fu, 5.0), (lambda mv=mv, tf=tf: at_mated(mv, tf)) if MULTI else (lambda: state(name) == joined), 6.0 * TX, an if SEAL else None, mdrag(FX * max(3 * fu, 5.0)))
        st = state(name)
        res = resid()
        r["phases"].append({"phase": "close", "action": "pose servo to 2 cm out, then onto mated pose (cap max(3x break, 5 N))",
                            "end": st, "ok": st == joined, "residual_before": r_before, "runtime_before": rt_before,
                            "pre_pose_gap_mm": pre_gap, "anchor_drift_mm": anc_drift, "anchor_held": bool(SEAL), "pre_firm_retry": pre_cap2, "stuck_diag": diag, "residual": res, "runtime": rep(name),
                            "blowups": list(BLOWUPS)})
        return st == joined
    def sweep_close(r_before, rt_before):
        """v4.5 zipper sweep (multi-unit seals; s436: per-unit servo pulled out / re-seated one unit at a time and broke the
        neighbour it had just formed, dp 30 mm): all units out to the pre-pose TOGETHER (one hand per unit), then close
        unit by unit along the strip while every unit already closed stays held on its mated pose, like a finger running
        along a zipper. Same caps as the per-unit servo (max(3x break, 5 N), firmer retry max(10x, 15 N))."""
        cap = FX * max(3 * fu, 5.0); BLOWUPS.clear()
        tfs = [target(a, rel) for (mv, an), a, b, rel in movs]
        pres = [(lambda tf=tf, od=out_dir(mv, a, rel): (add(tf()[0], mul(od, PRE_M)), tf()[1])) for tf, ((mv, an), a, b, rel) in zip(tfs, movs)]
        p0 = [pose(mv)[0] for (mv, an), a, b, rel in movs]; p0a = [pose(a)[0] for (mv, an), a, b, rel in movs]
        def near(k):
            (p, q), (tp, tq) = pose(movs[k][0][0]), pres[k](); dq = qmul(tq, conj(q))
            return norm(sub(tp, p)) < 0.003 and 2 * math.acos(min(1.0, abs(dq[3]))) < math.radians(4)
        def blown():
            for k, ((mv, an), a, b, rel) in enumerate(movs):
                if norm(sub(pose(mv)[0], p0[k])) > BLOWUP_M:
                    BLOWUPS.append({"body": mv.rsplit("/", 1)[-1], "moved_m": rnd(norm(sub(pose(mv)[0], p0[k])), 3)}); return True
            return False
        def drive(tgts, c, until, secs):
            lds = [pd_load(mv, tg, c, an, mdrag(c)) for ((mv, an), a, b, rel), tg in zip(movs, tgts)]
            def each(i, t):
                if until() or blown():
                    return True
        clk = {"t": 0.0}
        def ramp(k, tg, q0):
            # v4.6 (s484 seal45: goal-state strips start flipped 85-180 deg; the PD on the full error stalled 20-174 deg off):
            # the orientation target moves from the unit's current pose to the goal at ROT_RATE rad/s along one fixed arc,
            # like a hand turning the strip over; position target unchanged
            def f():
                p, q = tg(); a = qang(q0, q)
                return p, (q if ROT_RATE <= 0 or a < 1e-6 else slerp(q0, q, min(1.0, clk["t"] * ROT_RATE / a)))
            return f
        def drive(tgts, c, until, secs):
            clk["t"] = 0.0
            tgts = [ramp(k, tg, pose(movs[k][0][0])[1]) for k, tg in enumerate(tgts)]
            if ROT_RATE > 0:
                secs = secs + max(qang(pose(movs[k][0][0])[1], tg()[1]) for k, tg in enumerate(tgts)) / ROT_RATE
            lds = [pd_load(mv, tg, c, an, mdrag(c)) for ((mv, an), a, b, rel), tg in zip(movs, tgts)]
            def each(i, t):
                clk["t"] = t
                if until() or blown():
                    return True
                for ld in lds:
                    ld(i, t)
            run(secs, each)
        drive(pres, cap, lambda: all(near(k) for k in range(len(movs))), 6.0 * TX)
        gap = lambda k: 1000 * norm(sub(pose(movs[k][0][0])[0], pres[k]()[0]))
        pre_cap2 = []
        if not BLOWUPS and any(gap(k) > 15 for k in range(len(movs))):
            drive(pres, FX * max(10 * fu, 15.0), lambda: all(near(k) for k in range(len(movs))), 6.0 * TX)
            pre_cap2 = [movs[k][0][0].rsplit("/", 1)[-1] for k in range(len(movs)) if gap(k) > 15]
        pre_gap = [rnd(gap(k), 2) for k in range(len(movs))]
        anc_drift = [rnd(1000 * norm(sub(pose(a)[0], p0a[k])), 2) for k, ((mv, an), a, b, rel) in enumerate(movs)]
        pre_dr = [rnd(math.degrees(qang(pose(movs[k][0][0])[1], pres[k]()[1])), 1) for k in range(len(movs))]
        # zipper order: along the strip (largest spread axis of the mated poses), from one end
        mp = [tf()[0] for tf in tfs]; c0 = tuple(sum(x[j] for x in mp) / len(mp) for j in range(3))
        ax = max(((1, 0, 0), (0, 1, 0), (0, 0, 1)), key=lambda e: max(dot(sub(x, c0), e) for x in mp) - min(dot(sub(x, c0), e) for x in mp))
        order = sorted(range(len(movs)), key=lambda k: dot(sub(mp[k], c0), ax))
        mated_t = []
        for n, k in enumerate(order):
            if BLOWUPS:
                break
            tg = [tfs[j] if (j in order[:n + 1]) else pres[j] for j in range(len(movs))]
            drive(tg, cap, lambda k=k: at_mated(movs[k][0][0], tfs[k]), 6.0 * TX)
            mated_t.append({"body": movs[k][0][0].rsplit("/", 1)[-1], "at_mated": at_mated(movs[k][0][0], tfs[k])})
        # all held home for 0.5 s, then let go (the joints, not the hand, must hold from here)
        if not BLOWUPS:
            drive(tfs, cap, lambda: False, 0.5)
        st = state(name); res = resid(); ul = units_left(name); ok = st == joined and (ul is None or ul == len(units))
        r["phases"].append({"phase": "close", "action": "zipper sweep: all units to 2 cm out together, then home one by one along the strip, closed ones held (cap max(3x break, 5 N))",
                            "end": st, "ok": ok, "units_joined": ul, "residual_before": r_before, "runtime_before": rt_before,
                            "pre_pose_gap_mm": pre_gap, "pre_pose_dr_deg": pre_dr, "rot_rate": ROT_RATE, "anchor_drift_mm": anc_drift, "anchor_held": True, "pre_firm_retry": pre_cap2, "sweep": mated_t,
                            "residual": res, "runtime": rep(name), "blowups": list(BLOWUPS)})
        return ok
    def do_hold(want, label, load=None, settle=True):
        r0 = resid(); mx = {}
        def ld(i, t):
            load and load(i, t)
            if i % 10 == 0:
                for e in resid():
                    mx[e["body"]] = max(mx.get(e["body"], 0.0), e["dp_mm"])
        # a load ramps in 0.5 s, then is held at full value for HOLD s; then 0.5 s unloaded so a joint that let go
        # at the end of the hold is caught here (not credited to the next phase)
        ok, s, t = hold(name, want, HOLD + (0.5 if load else 0.0), ld)
        if ok and load and settle:
            ok, s, t = hold(name, want, 0.5, lambda i, t: [mx.__setitem__(e["body"], max(mx.get(e["body"], 0.0), e["dp_mm"])) for e in resid()] if i % 10 == 0 else None)
        r["phases"].append({"phase": label, "end": state(name), "ok": ok, "resid_before": r0, "resid_after": resid(),
                            "dp_max_mm": mx, "runtime": rep(name), **({"lost_to": s, "t": rnd(t, 3)} if not ok else {})})
        return ok

    def close_why():
        """why the last close did not form: servo never got the part out, and/or it sits open inside the runtime's
        close tolerance without ever having been release tol apart (a built-open unit is not armed)"""
        ph = next((x for x in reversed(r["phases"]) if x.get("phase") == "close"), None)
        if not ph:
            return None
        pt = float(trig.get("pos_tol_m") or 0.003); rl = float(trig.get("release_pos_tol_m") or 2 * pt)
        w = []
        pg = ph.get("pre_pose_gap_mm") or []
        if pg and min(pg) > 15:
            w.append(f"servo did not move it out (stopped {min(pg):.1f}-{max(pg):.1f} mm short of the 2 cm pre-pose, cap up to {max(10 * fu, 15.0):.1f} N)")
        rb = [e["dp_mm"] for e in ph.get("residual_before") or []]
        arm = (ph.get("runtime_before") or {}).get("units_armed") or []
        if ph.get("blowups"):
            w.append("TOOL: servo blow-up (" + ", ".join(f"{b['body']} {b['moved_m']} m" for b in ph["blowups"]) + "), not a scene result")
        arm2 = (ph.get("runtime") or {}).get("units_armed") or []
        if arm2 and all(arm2) and ph.get("end") != ph.get("want", "closed"):
            rs = [e["dp_mm"] for e in ph.get("residual") or []]
            w.append(f"pulled out + re-armed (all units), but not driven home (residual {min(rs):.1f}-{max(rs):.1f} mm)" if rs else "re-armed, not driven home")
        elif rb and max(rb) < 1000 * rl and arm and not any(arm):
            w.append(f"starts open only {min(rb):.1f}-{max(rb):.1f} mm off mated (close tol {1000 * pt:.0f} mm, re-arm {1000 * rl:.0f} mm): runtime never arms it")
        return "; ".join(w) or None

    seq = []
    if r["start"] == joined:
        if not do_hold(joined, "hold_joined_gravity"):
            r["verdict"] = "BREAKS"; return r
        if not do_hold(joined, "hold_joined_0.5x", opened(0.5 * fu, ramp=0.5)):
            r["verdict"] = "BREAKS"; return r
        if not do_open():
            r["verdict"] = "NO_CHANGE"; return r
        loads = []
        for (mv, an), a, b, rel in movs:
            # a hand takes the freed part clearly off (1.5 cm out from its mated pose, the side it comes off) and
            # holds it there; just past the runtime's release distance it can drop straight back in and re-form
            tf = target(a, rel); od = out_dir(mv, a, rel)
            tgt = lambda tf=tf, od=od: (add(tf()[0], mul(od, 0.015)), tf()[1])
            loads.append(pd_load(mv, tgt, max(3 * fu, 5.0), None, mdrag(max(3 * fu, 5.0))))
        # carry ALL freed parts out at the same time (one hand per part): servoing them one after another left the
        # other units of a multi-unit seal unloaded for 1.5 s each, they dropped back and re-formed (d69 seal_03/04)
        run(1.5, lambda i, t: [ld(i, t) for ld in loads] and None)
        # no unloaded settle here: the hand keeps holding the freed part out; let go on top of its socket it drops
        # back into the runtime's capture zone and re-forms, which is not the free state failing to hold
        if not do_hold(free, "hold_free", lambda i, t: [ld(i, t) for ld in loads], settle=False):
            r["verdict"] = "DOESNT_HOLD"; return r
        rev = do_close()
        if rev and not do_hold(joined, "hold_reformed_0.5x", opened(0.5 * fu, ramp=0.5)):
            rev = False; r["why"] = "re-formed, but lets go under 0.5x its break force"
    else:
        if not do_close():
            r["verdict"] = "NO_CHANGE"; cw = close_why(); cw and r.__setitem__("why", cw); return r
        if not do_hold(joined, "hold_joined_gravity"):
            r["verdict"] = "DOESNT_HOLD"; return r
        if not do_hold(joined, "hold_joined_0.5x", opened(0.5 * fu, ramp=0.5)):
            r["verdict"] = "BREAKS"; return r
        rev = do_open()
        if not rev:
            r["why"] = "closes and holds, but does not open at 2x its break force"
    r["reverses"] = bool(rev)
    weak = any(p.get("weak") for p in r["phases"])
    r["verdict"] = "BREAKS" if weak else "WORKS"
    if weak:
        r["why"] = "opened below 0.5x its break force"
    return r

def twist_cap(tf, tc, pr):
    """v4.9: hand torque for unthread/reseat/seat. The exporter models thread friction as a damping drive on threaded_turn
    (c_turn N m s/deg, = tf per rev/s), so at hand speed the thread resists tf + c_turn * w_hand; cap = 1.5x that, at least
    the v4 cap max(1.5 tf, 0.3 tc)."""
    base = max(1.5 * tf, 0.3 * tc)
    c = float(((pr or {}).get("isaac") or {}).get("turn_damping_nm_s_per_deg") or 0.0)
    if not CAP_DAMP or HAND_REV_S <= 0:
        return base
    return max(base, 1.5 * (tf + c * HAND_REV_S * 360.0))

def screw(d):
    name = d["name"]; a, b = d["bodies"]; pr = d.get("params") or {}; tr = d.get("triggers") or {}
    mv, an = pick_mov(a, b)
    if mv != b:
        return {"verdict": "NOT_ACTUATABLE", "why": "bolt body not dynamic"}
    tc = float((tr.get("crack") or {}).get("torque_nm") or (d.get("break") or {}).get("torque") or 0)
    tf = float(pr.get("thread_friction_nm") or 0.0)
    if tc <= 0:
        return {"verdict": "NOT_ACTUATABLE", "why": "no crack torque_nm"}
    ax_l = unit(pr.get("axis") or (0, 0, 1))
    r = {"crack_torque_nm": tc, "thread_friction_nm": tf, "start": state(name), "phases": []}
    def axis(): return unit(rot(pose(a)[1], ax_l))
    W_HAND = HAND_REV_S * 2 * math.pi
    I_ax, I_src = axial_inertia(mv, axis())
    r["hand_rev_s"] = HAND_REV_S; r["axial_inertia"] = {"kgm2": I_ax, "source": I_src}
    hd = {}
    def twist(sign, tmax, want, secs, label):
        hit = {}; prev = {"wmax": 0.0}
        use_drv = TWIST_DRIVE and W_HAND > 0 and label != "crack"
        if use_drv:
            if "d" not in hd:
                hd["d"] = HandDrive(an if an != mv else None, mv, axis())
                r["hand_drive"] = {"joint": hd["d"].path, "body0": hd["d"].body0 or "world", "drive": "rotX velocity, implicit"}
            hd["d"].on(sign, tmax)
        def each(i, t):
            s = state(name)
            if s in want:
                hit["t"] = tmax * min(1.0, t / 1.0); return True
            tq = sign * tmax * min(1.0, t / 1.0)
            q = qmul(conj(pose(a)[1]), pose(mv)[1]); w = 0.0
            if "q" in prev:
                dq = qmul(q, conj(prev["q"])); dq = dq if dq[3] >= 0 else mul(dq, -1)
                w = 2 * math.atan2(dot(dq[:3], ax_l), dq[3]) / DT
            prev["q"] = q; prev["wmax"] = max(prev["wmax"], abs(w))
            prev["turn"] = prev.get("turn", 0.0) + w * DT   # v4.7: net turn of the phase (rev in the result)
            if W_HAND > 0 and abs(w) > 2 * W_HAND:
                prev["os"] = prev.get("os", 0) + 1; prev.setdefault("os_t", round(t, 3))   # v4.9 overspeed steps
            if use_drv and t >= prev.get("tn", 0.0):   # v4.9 trace every 0.5 s
                prev["tn"] = t + 0.5; rr = rep(name)
                prev.setdefault("trace", []).append([round(t, 2), round(w / (2 * math.pi), 2), round(prev["turn"] / (2 * math.pi), 2),
                    round(abs(tq), 4), rr.get("axial_m"), rr.get("tilt_deg"), rr.get("state")])
            if use_drv:   # v4.7: the solver turns it (implicit); only the cap ramps (same ramp as the explicit torque)
                hd["d"].cap(abs(tq)); return False
            if W_HAND > 0 and label != "crack":
                # v4 (f7c): a hand turns a free-running thread at most W_HAND (an exported thread follows only up to ~18 deg
                # per physics step; the free torque spun bolts at ~155 rev/s and the gear ran backwards). Thread-friction
                # feed-forward + velocity servo on the bolt's TRUE axial inertia (gain 0.5 I/dt: stable), capped at the ramp
                # torque. The crack is a stalled twist (the weld holds the bolt), unchanged.
                # v4.4 (tri3 2e7a69 / 019fe5ee): the tf feed-forward ran away wherever PhysX resists less than the twin's tf
                # (I 1.2e-9: 250 rev/s; I 1e-7: 12 rev/s) and stalled where it resists more (reseat 0.2 rev/s). Governor instead:
                # the held torque ii grows by W_HAND*I/dt per step (one step can add at most W_HAND) while the bolt turns
                # slower than W_HAND/2, halves when it overspeeds; P term as before; capped at the ramp torque.
                sw = sign * w; ii = prev.get("ii", 0.0)
                ii = ii * 0.5 if sw > W_HAND else (min(abs(tq), ii + W_HAND * I_ax / DT) if sw < 0.5 * W_HAND else ii)
                prev["ii"] = ii; prev["iimax"] = max(prev.get("iimax", 0.0), ii)
                want_tq = sign * ii + 0.5 * I_ax / DT * (sign * W_HAND - w)
                tq = max(-abs(tq), min(abs(tq), want_tq))
            torque(mv, axis(), tq); an and torque(an, axis(), -tq)
        try:
            run(secs, each)
        finally:
            use_drv and hd["d"].off()
        st = state(name)
        r["phases"].append({"phase": label, "sign": sign, "action": (f"implicit velocity drive {HAND_REV_S:g} rev/s, cap ramp ->{tmax:.3f} N m" if use_drv else
                            f"torque ramp ->{tmax:.3f} N m" + (f", hand speed <= {HAND_REV_S:g} rev/s" if W_HAND > 0 and label != "crack" else "")),
                            "end": st, "ok": st in want, "at_nm": rnd(hit.get("t", 0), 4), "wmax_rev_s": rnd(prev["wmax"] / (2 * math.pi), 2), "held_nm": rnd(prev.get("iimax", 0.0), 5), "turn_rev": rnd(prev.get("turn", 0.0) / (2 * math.pi), 2), "turn_dir_ok": (None if not use_drv or abs(prev.get("turn", 0.0)) < 0.2 else bool(sign * prev.get("turn", 0.0) > 0)),
                            "overspeed_steps": prev.get("os", 0), "overspeed_t0": prev.get("os_t"), "grip_w_rev_s": (GRIP_W_X * HAND_REV_S if use_drv and GRIP_W_X > 0 else None), "trace": prev.get("trace", [])[:240],
                            "runtime": rep(name)})
        return st in want
    if r["start"] == "seated":
        sign = None
        for s in (1, -1):   # v4 rule: + about the manifest (out-of-hole) axis loosens
            if twist(s, 1.5 * tc * FX, ("threaded", "loose"), 2.0 * TX, "crack"):
                sign = s; break
        if sign is None:
            r["verdict"] = "NO_CHANGE"; return r
        if r["phases"][-1]["at_nm"] < 0.5 * tc:
            r["weak"] = True
        if sign != 1:
            r["sign_against_rule"] = True
        tl = twist_cap(tf, tc, pr) * FX
        r["twist_cap_nm"] = rnd(tl, 4)
        twist(sign, tl, ("loose",), 60.0, "unthread")
        ok, s, t = hold(name, state(name), HOLD)
        r["phases"].append({"phase": "hold_open", "end": state(name), "ok": ok, **({"lost_to": s} if not ok else {})})
        if not ok:
            r["verdict"] = "DOESNT_HOLD"; return r
        if state(name) == "threaded":   # re-seat: turn back in
            r["reverses"] = twist(-sign, tl, ("seated",), 60.0, "reseat")
        else:
            r["reverses"] = None   # loose -> re-thread needs placing the bolt on the axis (contact column)
        r["verdict"] = "BREAKS" if r.get("weak") else "WORKS"
    elif r["start"] == "threaded":
        ok = False
        for s in (-1, 1):   # v4 rule: - about the manifest (out-of-hole) axis tightens
            if twist(s, twist_cap(tf, tc, pr) * FX, ("seated",), 60.0 * TX, "seat"):
                ok = True; s != -1 and r.__setitem__("sign_against_rule", True); break
        r["verdict"] = "WORKS" if ok else "NO_CHANGE"
    else:
        r["verdict"] = "NOT_ACTUATABLE"; r["why"] = "starts loose: needs placing on the axis (contact column)"
    return r

def rel_disp(a, b, rel, ax_l):
    pa, qa = pose(a); pb = pose(b)[0]
    return dot(sub(rot(conj(qa), sub(pb, pa)), rel["p"]), ax_l)
def rel_angle(a, b, rel, ax_l):
    qa, qb = pose(a)[1], pose(b)[1]
    rq = qmul(conj(tuple(rel["q"])), qmul(conj(qa), qb))
    return 2 * math.atan2(dot(rq[:3], ax_l), rq[3])

def button(d):
    pr = d.get("params") or {}; a, b = d["bodies"]; tr = d.get("triggers") or {}
    mv, an = pick_mov(a, b)
    if not mv:
        return {"verdict": "NOT_ACTUATABLE", "why": "no dynamic cap"}
    ax_l = unit(pr.get("axis") or (0, 0, 1)); rel = pr.get("rel_pose")
    depth = float((tr.get("press") or {}).get("depth_m") or pr.get("trigger_m") or 0.003)
    rel_m = float((tr.get("release") or {}).get("depth_m") or pr.get("release_m") or depth / 2)
    fp = float(pr.get("press_force_n") or 10.0)
    if not rel:
        return {"verdict": "NOT_ACTUATABLE", "why": "no rel_pose"}
    x0 = rel_disp(a, b, rel, ax_l)
    r = {"press_force_n": fp, "depth_m": depth, "x0": rnd(x0, 5), "phases": []}
    best = None
    for s in (-1, 1):
        def ld(i, t, s=s):
            f = 1.5 * fp * FX * min(1.0, t / 0.5); w = unit(rot(pose(a)[1], ax_l))
            force(mv, mul(w, s * f)); an and force(an, mul(w, -s * f))
        run(1.5 * TX, ld)
        x = rel_disp(a, b, rel, ax_l) - x0
        run(HOLD)   # release, spring returns
        xr = rel_disp(a, b, rel, ax_l) - x0
        r["phases"].append({"phase": "press", "sign": s, "travel_m": rnd(x, 5), "after_release_m": rnd(xr, 5)})
        if abs(x) >= depth:
            best = (s, x, xr); break
    if not best:
        r["verdict"] = "NO_CHANGE"; r["why"] = f"travel < depth {depth} at 1.5x press force"; return r
    latch = bool(pr.get("latch"))
    back = abs(best[2]) <= rel_m
    r["reverses"] = back
    r["verdict"] = "WORKS" if (back or latch) else "DOESNT_HOLD"
    if not back and not latch:
        r["why"] = "did not spring back past the release depth"
    return r

def switch(d):
    pr = d.get("params") or {}; a, b = d["bodies"]; tr = d.get("triggers") or {}
    mv, an = pick_mov(a, b)
    if not mv:
        return {"verdict": "NOT_ACTUATABLE", "why": "no dynamic rocker"}
    ax_l = unit(pr.get("axis") or (0, 0, 1)); rel = pr.get("rel_pose")
    t = next(iter(tr.values()), {}) or {}
    c, h = float(t.get("centre_rad", 0)), float(t.get("hysteresis_rad", 0))
    on, off = float(pr.get("on_rad", 2 * c)), float(pr.get("off_rad", 0.0))
    tf = float(pr.get("flip_torque_nm") or 0.05)
    piv = pr.get("pivot")
    def ang(): return rel_angle(a, b, rel, ax_l)
    def side(x): return "on" if (x - c) * (on - off) > h else ("off" if (x - c) * (on - off) < -h else "mid")
    r = {"flip_torque_nm": tf, "start_rad": rnd(ang(), 4), "phases": []}
    def flip(sign, want, label):
        def ld(i, tt):
            q = 1.5 * tf * FX * min(1.0, tt / 0.5); w = unit(rot(pose(a)[1], ax_l))
            torque(mv, w, sign * q); an and torque(an, w, -sign * q)
        run(1.5, ld)
        x1 = ang(); run(HOLD); x2 = ang()
        ph = {"phase": label, "sign": sign, "rad_loaded": rnd(x1, 4), "rad_after_hold": rnd(x2, 4),
              "side": side(x2), "ok": side(x2) == want}
        r["phases"].append(ph); return ph["ok"]
    start = side(ang()); want = "off" if start == "on" else "on"
    s = 1 if (on - off) > 0 else -1
    s = s if want == "on" else -s
    if not flip(s, want, "flip"):
        x = r["phases"][-1]["rad_loaded"]
        r["verdict"] = "DOESNT_HOLD" if side(x) == want else "NO_CHANGE"; return r
    r["reverses"] = flip(-s, start if start != "mid" else ("off" if want == "on" else "on"), "flip_back")
    r["verdict"] = "WORKS"
    return r

def stick(d):
    name = d["name"]; a, b = (d.get("bodies") or [None, None])[:2]
    mv, an = pick_mov(a, b) if a and b else (None, None)
    br = d.get("break") or {}; trig = d.get("triggers") or {}
    if not mv:
        return {"verdict": "NOT_ACTUATABLE", "why": "no rigid body to pull (deformable-only)"}
    joined = br.get("from_state") or (d.get("initial_state")); free = br.get("to_state")
    hn = float((d.get("params") or {}).get("hold_n_per_m") or (d.get("params") or {}).get("soft", {}).get("hold_n_per_m") or 1.0)
    fmax = float(br.get("force") or max(2.0, min(30.0, hn * 0.05 * 3)))
    r = {"start": state(name), "pull_max_n": rnd(fmax, 3), "phases": []}
    if r["start"] != joined:
        r["verdict"] = "NOT_ACTUATABLE"; r["why"] = f"starts {r['start']}"; return r
    ok, s, t = hold(name, joined, HOLD)
    r["phases"].append({"phase": "hold_joined_gravity", "ok": ok})
    if not ok:
        r["verdict"] = "BREAKS"; return r
    dn = unit(sub(pose(mv)[0], pose(an or a)[0])) if (an or dynamic(a)) else (0, 0, 1)
    f, st = ramp_pull(name, mv, an, dn, fmax * FX, 3.0 * TX, free)
    r["phases"].append({"phase": "peel", "end": st, "at_n": rnd(f or 0, 3), "ok": st == free})
    if st != free:
        r["verdict"] = "NO_CHANGE"; return r
    ok, s, t = hold(name, free, HOLD)
    r["phases"].append({"phase": "hold_free", "ok": ok})
    r["reverses"] = None if not (d.get("params") or {}).get("restick") else "contact column"
    r["verdict"] = "WORKS" if ok else "DOESNT_HOLD"
    return r

TYPES = {"snap": joint_like, "plug": joint_like, "seal": joint_like, "join": None, "screw": screw,
         "button": button, "switch": switch, "stick": stick}
res = {"bundle": str(BUNDLE), "hold_s": HOLD, "triage": {"force_x": FX, "time_x": TX, "prepose_m": PRE_M, "scene_variant": os.environ.get("MACT_SCENE_VARIANT", "")}, "mech_budget": {"sim_s": MECH_SIM_S, "wall_s": MECH_WALL_S}, "mechanisms": {}, "unsupported_runtime": {}}
rt = world.mechanisms
if rt is not None:
    res["unsupported_runtime"] = dict(rt.unsupported)
try:
    g.move_to((g.tcp()[0], g.tcp()[1], g.tcp()[2] + 0.3), speed=0.5)   # gripper out of the way (wrench column)
except Exception as e:  # noqa: BLE001
    log("gripper park failed", e)
# expected state of each mechanism at load: the --start-state file's 'mechanisms' (goal run), else the manifest's
# initial_state. Snapshot BEFORE any test so a mechanism that already let go during setup/settle is caught
# (later mechanisms are tested after earlier ones ran, so their own start state is not 'at load').
EXPECT = {d.get("name"): d.get("initial_state") for d in MAN.get("mechanisms") or []}
_ss = _arg("--start-state")
if _ss:
    try:
        EXPECT.update((json.loads(Path(_ss).read_text()).get("mechanisms") or {}))
    except Exception as e:  # noqa: BLE001
        log("MACT start-state read failed", e)
AT_LOAD = {d.get("name"): state(d.get("name")) for d in MAN.get("mechanisms") or []}
res["at_load"] = {"t": round(world.t, 3), "expected": EXPECT, "state": AT_LOAD}
for d in MAN.get("mechanisms") or []:
    name, typ = d.get("name"), d.get("type")
    if ONLY and name not in ONLY:
        continue
    t0 = world.t
    _BUD["t0"], _BUD["w0"] = world.t, time.time()
    try:
        if typ == "latch":
            r = {"verdict": "NOT_ACTUATABLE", "why": "driven by its button (see button verdict)",
                 "button": ((d.get("params") or {}).get("source") or {}).get("button"), "state": state(name)}
        elif typ == "join" or (d.get("params") or {}).get("soft", {}).get("attachment"):
            r = stick(d)
        elif TYPES.get(typ):
            r = TYPES[typ](d)
        else:
            r = {"verdict": "NOT_ACTUATABLE", "why": f"type {typ} has no actuation test"}
    except MechBudget as e:
        r = {"verdict": "NOT_RUN", "timeout": True, "why": str(e)}
    except Exception as e:  # noqa: BLE001
        r = {"verdict": "NOT_ACTUATABLE", "why": f"error {type(e).__name__}: {e}"}
    _BUD["t0"] = None
    r.update({"type": typ, "wall_s": round(time.time() - _BUD["w0"], 1), "sim_s": round(world.t - t0, 2), "column": "wrench", "runtime_end": rep(name)})
    ex, al = EXPECT.get(name), AT_LOAD.get(name)
    if ex and al and ex != al and not str(al).startswith("?") and r["verdict"] != "NOT_RUN":
        # it was loaded in state `ex` but the runtime already read `al` before any test load was applied
        r["verdict_test"] = r["verdict"]; r["verdict"] = "DOESNT_HOLD"
        r["why"] = (f"loaded {ex}, already {al} at t={res['at_load']['t']} s before any load (setup/settle)"
                    + (f"; test from there: {r['verdict_test']}" + (f" ({r['why']})" if r.get('why') else "")))
    res["mechanisms"][name] = r
    log(f"MACT {name} {typ} {r['verdict']} {r.get('why', '')}".rstrip())
    (OUT / "mech_actuate.json").write_text(json.dumps(res, indent=1))
cnt = {}
for r in res["mechanisms"].values():
    cnt[r["verdict"]] = cnt.get(r["verdict"], 0) + 1
res["counts"] = cnt
(OUT / "mech_actuate.json").write_text(json.dumps(res, indent=1))
log("MACT counts", json.dumps(cnt))
