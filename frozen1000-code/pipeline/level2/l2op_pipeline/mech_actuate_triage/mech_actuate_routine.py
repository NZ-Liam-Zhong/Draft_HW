# Layer-1 mechanism actuation test (L2 pilot, coordinator 2026-11-17T01:06Z). A level2.py routine:
#   level2.py --bundle B --twin T --routine mech_actuate_routine.py --out O [--no-checks]
# For every manifest mechanism: apply its REAL operating action as a direct wrench on the moving body (twin values:
# break force, crack torque, press force, flip torque), then check: state changed as specified, HOLDS 2 s, reverses.
# Verdict per mechanism: WORKS / NO_CHANGE / DOESNT_HOLD / BREAKS / NOT_ACTUATABLE. Writes O/mech_actuate.json.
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

KP, KD = 150.0, 25.0   # w_n ~12 rad/s, ~critically damped (400/40 diverged: 019fd599 shield ended 688 mm off)
def servo(mov, target, f_cap, until, seconds=5.0, anch=None):
    """PD wrench driving mov's pose to target() = (p, q) (direct-wrench stand-in for a gripper placing it)"""
    pd = pd_load(mov, target, f_cap, anch)
    def each(i, t):
        if until():
            return True
        pd(i, t)
    return run(seconds, each) is not None

def pd_load(mov, target, f_cap, anch=None):
    """per-step PD wrench toward target() (also used to HOLD a freed part where it came off, like a hand would)"""
    m = mass(mov); lo, hi = world.bbox(mov); L = max(0.01, norm(sub(hi, lo)) / 2); I = m * L * L / 6  # low side: a high I estimate makes the PD unstable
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
        f = add(mul(sub(tp, p), m * KP), mul(v, -m * KD))
        f = add(f, (0, 0, 9.81 * m))   # carry its own weight like a holding hand would
        if norm(f) > f_cap:
            f = mul(f, f_cap / norm(f))
        force(mov, f)
        if anch:
            force(anch, mul(f, -1))
        tv = add(mul(w_err, I * KP), mul(w, -I * KD))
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
    fu = fb   # break force is per joint (PhysX breakForce on each)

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
    def do_close():
        ok = True; r_before = resid(); rt_before = rep(name); pre_gap = []; pre_cap2 = []
        diag = []
        for (mv, an), a, b, rel in movs:
            tf = target(a, rel); out_d = out_dir(mv, a, rel); p0m, p0a = pose(mv)[0], pose(a)[0]
            pre = lambda tf=tf, out_d=out_d: (add(tf()[0], mul(out_d, PRE_M)), tf()[1])
            def near(pre=pre, mv=mv):
                (p, q), (tp, tq) = pose(mv), pre(); dq = qmul(tq, conj(q))
                return norm(sub(tp, p)) < 0.003 and 2 * math.acos(min(1.0, abs(dq[3]))) < math.radians(4)
            servo(mv, pre, FX * max(3 * fu, 5.0), lambda: state(name) == joined or near(), 6.0 * TX, None)
            if state(name) != joined and 1000 * norm(sub(pose(mv)[0], pre()[0])) > 15:
                # did not come out at the normal cap: one firmer try (a hand peeling a strip off, max(10x break, 15 N))
                servo(mv, pre, FX * max(10 * fu, 15.0), lambda: state(name) == joined or near(), 6.0 * TX, None)
                pre_cap2.append(mv.rsplit("/", 1)[-1])
            pre_gap.append(rnd(1000 * norm(sub(pose(mv)[0], pre()[0])), 2))   # mm short of the 2 cm pre-pose (re-arm needs > release tol)
            if 1000 * norm(sub(pose(mv)[0], pre()[0])) > 15:   # still stuck: say what moved and what holds it
                diag.append({"body": mv.rsplit("/", 1)[-1], "mov_moved_mm": rnd(1000 * norm(sub(pose(mv)[0], p0m)), 2),
                             "anchor": a, "anchor_moved_mm": rnd(1000 * norm(sub(pose(a)[0], p0a)), 2),
                             "mov_facts": body_facts(mv), "anchor_facts": body_facts(a)})
            ok &= servo(mv, tf, FX * max(3 * fu, 5.0), lambda: state(name) == joined, 6.0 * TX, None)
        st = state(name)
        res = resid()
        r["phases"].append({"phase": "close", "action": "pose servo to 2 cm out, then onto mated pose (cap max(3x break, 5 N))",
                            "end": st, "ok": st == joined, "residual_before": r_before, "runtime_before": rt_before,
                            "pre_pose_gap_mm": pre_gap, "pre_firm_retry": pre_cap2, "stuck_diag": diag, "residual": res, "runtime": rep(name)})
        return st == joined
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
        if rb and max(rb) < 1000 * rl and arm and not any(arm):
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
            loads.append(pd_load(mv, tgt, max(3 * fu, 5.0)))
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
    def twist(sign, tmax, want, secs, label):
        hit = {}
        def each(i, t):
            s = state(name)
            if s in want:
                hit["t"] = tmax * min(1.0, t / 1.0); return True
            tq = sign * tmax * min(1.0, t / 1.0)
            torque(mv, axis(), tq); an and torque(an, axis(), -tq)
        run(secs, each)
        st = state(name)
        r["phases"].append({"phase": label, "sign": sign, "action": f"torque ramp ->{tmax:.3f} N m", "end": st,
                            "ok": st in want, "at_nm": rnd(hit.get("t", 0), 4), "runtime": rep(name)})
        return st in want
    if r["start"] == "seated":
        sign = None
        for s in (1, -1):
            if twist(s, 1.5 * tc * FX, ("threaded", "loose"), 2.0 * TX, "crack"):
                sign = s; break
        if sign is None:
            r["verdict"] = "NO_CHANGE"; return r
        if r["phases"][-1]["at_nm"] < 0.5 * tc:
            r["weak"] = True
        tl = max(1.5 * tf, 0.3 * tc) * FX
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
        for s in (1, -1):
            if twist(s, max(1.5 * tf, 0.3 * tc) * FX, ("seated",), 60.0 * TX, "seat"):
                ok = True; break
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
