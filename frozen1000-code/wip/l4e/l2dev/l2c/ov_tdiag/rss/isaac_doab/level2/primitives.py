"""Mechanism primitives for the level-2 floating gripper (contact only, deterministic, parameters from the manifest).

Call them from routine.py (or planner.py) instead of improvising contact-heavy steps:

    import sys; sys.path.insert(0, "/home/test/rss/isaac_doab/level2"); import primitives as P
    r = P.screw_in(g, world, "thread_12")              # threaded -> seated
    r = P.screw_out(g, world, "seat_screw_right_thread")  # seated -> cracked -> loose, lifted and set aside
    r = P.snap(g, world, "box_latch_1")                 # hinge/press the part onto its seat until snapped
    r = P.hinge(g, world, "lid", target_angle=0.0)      # push a jointed body along its arc (rad, joint coords)
    r = P.slide(g, world, "drawer", target=0.10)        # push a prismatic body along its axis (m, joint coords)
    r = P.press(g, world, "electric_driver_button")     # button / latch press along its axis
    log(r)   # {'status': 'engaged'|'no_engage'|'stalled'|'guard:<reason>', 'reason': ..., ...}

Every primitive takes (gripper handle, world, mechanism-or-body name, ...) and returns a dict with ``status``
(engaged / no_engage / stalled / needs_tool / guard:<reason>), ``reason`` (one line), ``ok`` (status == engaged), ``t`` (sim
seconds used) and primitive-specific numbers. Nothing is hand-tuned per scene: screw axis, pitch, seat pose, thread
length and the triggers come from the scene's ``manifest.json`` mechanisms (via ``world.mechanisms``); grasp poses are
chosen by PhysX overlap queries so the palm never touches the scene (strict palm rule) and the fingers only touch the
part being worked. Guards (palm contact, finger force/closing-speed violations) are checked after every stroke; a
primitive stops, backs off and returns ``guard:<reason>`` as soon as the harness records a violation.
"""
from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gripper as G  # noqa: E402

# ----------------------------------------------------------------------------------------------- small vector math
_qmul, _rot = G._qmul, G._rot


def _conj(q):
    return (-q[0], -q[1], -q[2], q[3])


def _add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _mul(a, s):
    return tuple(x * s for x in a)


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    n = math.sqrt(_dot(a, a)) or 1.0
    return tuple(x / n for x in a)


def _aa(axis, ang):
    axis = _norm(axis)
    s = math.sin(ang / 2)
    return (axis[0] * s, axis[1] * s, axis[2] * s, math.cos(ang / 2))


def _rot_about(p, axis, ang, pivot):
    return _add(pivot, _rot(_aa(axis, ang), _sub(p, pivot)))


def _quat_from_cols(X, Y, Z):
    m00, m01, m02 = X[0], Y[0], Z[0]
    m10, m11, m12 = X[1], Y[1], Z[1]
    m20, m21, m22 = X[2], Y[2], Z[2]
    tr = m00 + m11 + m22
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        q = ((m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s, 0.25 * s)
    elif m00 > m11 and m00 > m22:
        s = math.sqrt(1.0 + m00 - m11 - m22) * 2
        q = (0.25 * s, (m01 + m10) / s, (m02 + m20) / s, (m21 - m12) / s)
    elif m11 > m22:
        s = math.sqrt(1.0 + m11 - m00 - m22) * 2
        q = ((m01 + m10) / s, 0.25 * s, (m12 + m21) / s, (m02 - m20) / s)
    else:
        s = math.sqrt(1.0 + m22 - m00 - m11) * 2
        q = ((m02 + m20) / s, (m12 + m21) / s, 0.25 * s, (m10 - m01) / s)
    return G.qnorm(q)


def _perp_basis(a):
    a = _norm(a)
    h = (1.0, 0.0, 0.0) if abs(a[0]) < 0.9 else (0.0, 1.0, 0.0)
    e1 = _norm(_cross(a, h))
    return e1, _cross(a, e1)


def _twist(q_new, q_old, axis):
    """Signed rotation (rad) from q_old to q_new about the world ``axis``."""
    dq = _qmul(q_new, _conj(q_old))
    if dq[3] < 0:
        dq = tuple(-v for v in dq)
    return 2 * math.atan2(_dot(dq[:3], axis), dq[3])


# ----------------------------------------------------------------------------------------------- results and guards
def _res(world, t0, status, reason, **kw):
    out = {"status": status, "reason": reason, "ok": status == "engaged", "t": round(world.t - t0, 2)}
    out.update(kw)
    return out


class _Guard:
    """Watches what the harness records: palm contacts of this gripper, finger force / closing-speed violations."""

    def __init__(self, g, world):
        self.g, self.world = g, world
        fm = getattr(world._s, "finger_mon", None)
        self.fm = fm
        self.n_v = len(fm.violations) if fm else 0
        self.n_pv = len(fm.palm_violations) if fm else 0
        self.palm0 = g.palm_stats.get("steps", 0)

    def check(self):
        if self.g.palm_stats.get("steps", 0) > self.palm0:
            b = list(self.g.palm_stats.get("bodies", {}))[:3]
            return "palm_contact " + ",".join(x.split("/")[-1] for x in b)
        if self.fm is not None and len(self.fm.violations) > self.n_v:
            v = self.fm.violations[self.n_v]
            return f"{v.get('type')} {str(v.get('body', '')).split('/')[-1]}"
        return None


# ----------------------------------------------------------------------------------------------- clearance queries
PALM_MARGIN = 0.004
PAD_MARGIN = 0.0015
MIN_GRIP_DEPTH = 0.0018   # less head than this between the pads -> needs_tool (reka 1.5 mm slid off; GX 1.9 mm at 30 deg tilt worked)
PAD_TIP_MARGIN = 0.0003   # along the finger: lets the tips work 1 mm above a surface


def _boxes(tcp, q, width):
    """(center, half, quat) of the palm housing and both pads at jaw opening ``width``."""
    out = [(_add(tcp, _rot(q, (0, 0, G.PALM_CENTER_Z))), tuple(h + PALM_MARGIN for h in G.PALM_HALF), q)]
    for sgn in (1.0, -1.0):
        c = _add(tcp, _rot(q, (0, sgn * (width / 2 + G.PAD_HALF[1]), G.PAD_CENTER_Z)))
        out.append((c, (G.PAD_HALF[0] + PAD_MARGIN, G.PAD_HALF[1] + PAD_MARGIN, G.PAD_HALF[2] + PAD_TIP_MARGIN), q))
    return out


def _clear(world, tcp, q, width, ignore=(), palm_only=False):
    ign = ("/World/Doab",) + tuple(ignore)
    bx = _boxes(tcp, q, width)
    for c, h, qq in (bx[:1] if palm_only else bx):
        if world.overlap(c, h, qq, ignore=ign):
            return False
    return True


def _hits(world, tcp, q, width, ignore=()):
    ign = ("/World/Doab",) + tuple(ignore)
    out = []
    for c, h, qq in _boxes(tcp, q, width):
        out += world.overlap(c, h, qq, ignore=ign)
    return sorted(set(out))


def _sweep_clear(world, p0, q0, p1, q1, width, ignore=(), step=0.02):
    L = math.dist(p0, p1)
    if L > 0.15:   # long transits: coarser samples (the boxes are inflated by the margins anyway)
        step = max(step, 0.04)
    n = max(1, int(L / step + 0.999), int(G.qangle(q0, q1) / 0.15 + 0.999))
    # endpoints first (cheap rejects), then the inside
    order = [n, 0] + list(range(1, n))
    for k in order:
        u = k / n
        if not _clear(world, tuple(a + u * (b - a) for a, b in zip(p0, p1)), G.slerp(q0, q1, u), width, ignore):
            return False
    return True


def _travel(g, world, pos, quat, width, ignore=(), speed=0.15):
    """Move to (pos, quat) without the palm or pads meeting the scene: straight if clear, else up-over-down, else via
    a staging point beside the target at its own height (reached from above), e.g. to get under a part."""
    p0, q0 = g.target_pos, g.target_quat
    if _sweep_clear(world, p0, q0, pos, quat, width, ignore):
        g.move_to(pos, quat, speed=speed)
        return True
    zhi = max(p0[2], pos[2]) + 0.12
    chains = []
    for dz in (0.0, 0.15):
        chains.append([((p0[0], p0[1], zhi + dz), q0), ((pos[0], pos[1], zhi + dz), quat), (pos, quat)])
    for L in (0.2, 0.4):
        for k in range(8):
            ang = 2 * math.pi * k / 8
            W = (pos[0] + L * math.cos(ang), pos[1] + L * math.sin(ang), pos[2])
            chains.append([((p0[0], p0[1], zhi), q0), ((W[0], W[1], zhi), quat), (W, quat), (pos, quat)])
    for ch in chains:
        if len(ch) == 4 and not _clear(world, ch[2][0], ch[2][1], width, ignore):
            continue
        prev, ok = (p0, q0), True
        for wp in ch:
            if not _sweep_clear(world, prev[0], prev[1], wp[0], wp[1], width, ignore):
                ok = False
                break
            prev = wp
        if ok:
            for wp in ch:
                g.move_to(wp[0], wp[1], speed=speed)
            return True
    return False


def _retreat(g, dist=0.06, speed=0.1):
    p, q = g.target_pos, g.target_quat
    g.move_to(_add(p, _rot(q, (0, 0, dist))), q, speed=speed)


# ----------------------------------------------------------------------------------------------- mechanism lookup
def _runtime(world):
    rt = getattr(world, "mechanisms", None)
    if rt is None:
        raise RuntimeError("no mechanism runtime (scene manifest has no mechanisms?)")
    return rt


def find_screw(world, name):
    """Screw runtime object by mechanism name or by the screw body's name."""
    rt = _runtime(world)
    if name in rt.screws:
        return rt.screws[name]
    for sc in rt.screws.values():
        if sc.b.split("/")[-1] == name or sc.b == name:
            return sc
    raise KeyError(f"no screw mechanism {name!r}; screws: {sorted(rt.screws)}")


def mechanisms(world):
    """{name: (type, state)} of every mechanism the runtime tracks."""
    rt = _runtime(world)
    out = {n: ("screw", sc.state) for n, sc in rt.screws.items()}
    for n, m in rt.mechs.items():
        out[n] = (m["type"], rt.state(n))
    return out


# ----------------------------------------------------------------------------------------------- screw geometry
class _ScrewGeo:
    """Screw head frame from the live poses + the manifest (axis points OUT of the hole: +axial = unscrewing)."""

    def __init__(self, world, sc):
        self.world, self.sc = world, sc
        self.update()

    def update(self):
        w, sc = self.world, self.sc
        pa, qa = w.pose(sc.a)
        pb, qb = w.pose(sc.b)
        self.pb, self.qb = pb, qb
        self.axis = _norm(_rot(qa, tuple(sc.axis)))
        lo, hi = w.local_extent(sc.b)
        ab = _rot(_conj(qb), self.axis)
        corners = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        proj = [_dot(c, ab) for c in corners]
        self.top, self.bot = max(proj), min(proj)
        half = [(h - l) / 2 for l, h in zip(lo, hi)]
        k = max(range(3), key=lambda i: abs(ab[i]))
        if abs(ab[k]) > 0.95:
            self.r = max(half[i] for i in range(3) if i != k)
        else:
            self.r = 0.7 * max(half)
        ctr = tuple((l + h) / 2 for l, h in zip(lo, hi))
        cperp = _sub(ctr, _mul(ab, _dot(ctr, ab)))
        self.line = _add(pb, _rot(qb, cperp))           # a point on the screw axis
        self.head = _add(self.line, _mul(self.axis, self.top))   # outer end of the screw (head top), on the axis
        self.length = self.top - self.bot
        self.e1, self.e2 = _perp_basis(self.axis)
        return self

    def pose(self, phi, theta, d, dax=0.0):
        """Gripper TCP pose: jaw axis at azimuth phi about the screw axis, fingers tilted theta from the axis (about the
        jaw axis), pad tips centred on the axis d below the head top, shifted dax along the axis."""
        j = _add(_mul(self.e1, math.cos(phi)), _mul(self.e2, math.sin(phi)))
        Z = _norm(_rot(_aa(j, theta), self.axis))         # palm side (gripper +Z) = out of the hole, tilted
        X = _cross(j, Z)
        q = _quat_from_cols(X, j, Z)
        tips = _add(self.head, _mul(self.axis, dax - d))
        tcp = _add(tips, _mul(Z, 0.015))
        return tcp, q


def grip(g, world, force=15.0, max_in=0.003, timeout=0.6):
    """Close on an object WITHOUT letting the pads creep through it. The harness close() keeps squeezing with
    ``force``; on light exported bodies (depenetration-capped) the pads then sink in and can pass right through a
    small head or a thin link (seen as close() ending at width ~0). Here the jaws close at the normal ramp until they
    stop on the object, then are held by position at contact width - 2*delta (delta = force/K, at most ``max_in``),
    so the squeeze is ~force but the pads can never go deeper than delta. Returns the contact width (0 if nothing)."""
    g.close(force=force, wait=False)
    dt = world._s.dt
    prev, wc, slow = g.width(), None, 0
    for i in range(int(timeout / dt)):
        world.step(1)
        w = g.width()
        if i > 2 and prev - w < 0.3 * G.CLOSE_SPEED * dt * 2:
            slow += 1
            if slow >= 2:
                wc = w
                break
        else:
            slow = 0
        prev = w
    if wc is None or wc < 0.0015:
        g.open(width=0.0, wait=0.05)
        return 0.0
    delta = min(force / G.DRIVE_K, max_in)
    g.open(width=max(0.0, wc - 2 * delta), wait=0.25)
    return wc


def _plan_screw_grasp(world, geo, direction, stroke_deg, ignore):
    """Search azimuth / tilt / grasp depth for a grasp whose palm and pads stay clear of the scene over a whole stroke
    (closed on the head), the regrasp swing back (slightly open) and the approach (open)."""
    w_grip = 2 * geo.r + 0.001
    w_reg = min(G.STROKE, 2 * geo.r + 0.008)
    w_open = min(G.STROKE, 2 * geo.r + 0.02)
    dmax = min(geo.length * 0.8, 0.012)
    ds = [dmax - k * 0.0005 for k in range(int((dmax - 0.001) / 0.0005) + 1)] or [0.001]
    strokes = [math.radians(s) for s in (stroke_deg, 30.0, 20.0) if s <= stroke_deg]
    for theta_deg in (0, 15, 30, 45, 55, 65, 75, 90):
        th = math.radians(theta_deg)
        for S in strokes:
            for k in range(24):
                phi = math.radians(15.0 * k)
                angs = [phi + direction * S * u for u in (0.0, 0.25, 0.5, 0.75, 1.0)]
                # palm first (cheap reject), at the mid grasp depth
                dm = ds[len(ds) // 2]
                if not all(_clear(world, *geo.pose(a, th, dm), w_grip, ignore, palm_only=True) for a in angs):
                    continue
                for d in ds:
                    ok = all(_clear(world, *geo.pose(a, th, d), w_grip, ignore) for a in angs)
                    ok = ok and all(_clear(world, *geo.pose(a, th, d), w_reg, ignore) for a in angs[::2])
                    if not ok:
                        continue
                    tcp, q = geo.pose(phi, th, d)
                    pre = _add(tcp, _rot(q, (0, 0, 0.05)))
                    if not (_clear(world, tcp, q, w_open, ignore) and _sweep_clear(world, pre, q, tcp, q, w_open, ignore)):
                        continue
                    return {"phi": phi, "theta": th, "d": d, "stroke": S, "w_grip": w_grip, "w_reg": w_reg,
                            "w_open": w_open}
    return None


def _screw_state(sc):
    return sc.state, dict(sc.last)


def _turn_screw(g, world, sc, mode, stroke_deg=40.0, force=15.0, max_force=40.0, max_cycles=None, push=0.0002,
                tight_sign=None, max_sim_s=None, until=None):
    """mode 'in': turn the tightening way until seated. mode 'out': loosening way until loose (unthreaded), or until
    ``until`` (e.g. 'threaded' = just crack it)."""
    t0 = world.t
    guard = _Guard(g, world)
    geo = _ScrewGeo(world, sc)
    ts = tight_sign if tight_sign is not None else (sc.tight_sign or -1.0)   # right-hand thread: tighten = -twist
    sgn = ts if mode == "in" else -ts
    ignore = (sc.b,)
    plan = _plan_screw_grasp(world, geo, sgn, stroke_deg, ignore)
    if plan is None:
        # what blocks the straight grasp (for the report): palm and pads at the shallowest depth
        tcp, q = geo.pose(0.0, 0.0, 0.0015)
        blk = [h.split("/")[-2] if h.count("/") > 2 else h for h in _hits(world, tcp, q, 2 * geo.r + 0.001, ignore)]
        exposed = None
        try:
            pa, qa = world.pose(sc.a)
            seat = _add(pa, _rot(qa, tuple(sc.rel["p"])))
            exposed = round((_dot(_sub(geo.head, seat), geo.axis)) * 1000, 1)
        except Exception:  # noqa: BLE001
            pass
        return _res(world, t0, "no_engage", "no palm-clear grasp found around the head (all azimuths/tilts); "
                    f"straight grasp blocked by {sorted(set(blk))[:4]}", head=[round(v, 4) for v in geo.head],
                    r=round(geo.r, 4), head_above_seat_mm=exposed, state=sc.state)
    want = until or ("seated" if mode == "in" else "loose")
    st0, last0 = _screw_state(sc)
    if st0 == want:
        return _res(world, t0, "engaged", f"already {want}", state=st0, plan=_plan_info(plan))
    if mode == "in" and st0 == "loose" and (last0.get("lateral_m", 1) > 0.004 or last0.get("tilt_deg", 90) > 8):
        return _res(world, t0, "no_engage", "screw is loose and off its axis (lateral "
                    f"{last0.get('lateral_m', 0) * 1000:.1f} mm, tilt {last0.get('tilt_deg', 0):.1f} deg): "
                    "pick-and-place it onto the hole first, then screw_in", state=st0)
    if mode == "out" and st0 not in ("seated", "threaded"):
        return _res(world, t0, "no_engage", f"state {st0}", state=st0)
    S, th, d = plan["stroke"], plan["theta"], plan["d"]
    phi0 = plan["phi"]
    if max_cycles is None:
        rev = (abs(last0.get("axial_m", sc.tl)) + (sc.tl if mode == "out" else 0.0)) / max(sc.pitch, 1e-5)
        max_cycles = int(rev * 2 * math.pi / (0.5 * S)) + 12
    # approach: open, above along the gripper axis, then in
    tcp, q = geo.pose(phi0, th, d)
    pre = _add(tcp, _rot(q, (0, 0, 0.05)))
    if plan["d"] < MIN_GRIP_DEPTH:
        return _res(world, t0, "needs_tool", f"only {plan['d'] * 1000:.1f} mm of the head can be pinched "
                    f"(< {MIN_GRIP_DEPTH * 1000:.1f} mm): the pads slide off or wedge it axially; use a driver tool",
                    plan=_plan_info(plan), state=st0)
    # approach with the jaws already at the regrasp width (opening/closing next to the head nudges it)
    w_app = plan["w_reg"] if _sweep_clear(world, pre, q, tcp, q, plan["w_reg"], ignore) else plan["w_open"]
    g.open(width=w_app, wait=0.3)
    if not _travel(g, world, pre, q, w_app, ignore):
        return _res(world, t0, "no_engage", "no clear path to the pre-grasp pose", plan=_plan_info(plan))
    g.move_to(tcp, q, speed=0.02)
    if w_app != plan["w_reg"]:
        g.open(width=plan["w_reg"], wait=0.3)
    pa_start = world.pose(sc.a)[0]
    if sc.state != st0:
        hist0 = f"{sc.name} went {st0} -> {sc.state} during the approach (before any grip)"
        log_ = getattr(world, "_prim_notes", None)
        if log_ is not None:
            log_.append(hist0)
    why = guard.check()
    if why:
        _retreat(g)
        return _res(world, t0, "guard:" + why, "on approach", plan=_plan_info(plan))
    if mode == "in" and sc.state == "loose":
        r = _thread_on(g, world, sc, geo, plan, force, guard, t0)
        if r is not None:
            return r
    turned, slips, flipped, cyc, wrong = 0.0, 0, False, 0, 0
    hist = []
    f = force
    nseg = max(2, int(math.degrees(S) / 8 + 0.5))
    while cyc < max_cycles:
        if max_sim_s and world.t - t0 > max_sim_s:
            break
        cyc += 1
        geo.update()
        st, last = _screw_state(sc)
        ax0 = last.get("axial_m", 0.0)
        # the head comes down as it threads in: keep the pad tips clear of the part (shallower grip if needed)
        while d > MIN_GRIP_DEPTH and not all(_clear(world, *geo.pose(phi0 + sgn * S * u, th, d), plan["w_grip"], ignore)
                                            for u in (0.0, 0.5, 1.0)):
            d -= 0.0005
        tcp, q = geo.pose(phi0, th, d)
        g.move_to(tcp, q, speed=0.02)
        if not grip(g, world, force=f, max_in=min(0.003, 0.3 * geo.r)):
            hist.append({"cyc": cyc + 1, "miss": True})
        qb0 = world.pose(sc.b)[1]
        # stroke: rotate about the screw axis, following the thread (pitch) and pushing lightly when screwing in
        for k in range(1, nseg + 1):
            a = sgn * S * k / nseg
            lead = (-1 if mode == "in" else 1) * sc.pitch * abs(a) / (2 * math.pi)
            if mode == "in":
                lead -= push * k / nseg
            if st == "seated" and mode == "out":
                lead = 0.0
            p, qq = geo.pose(phi0 + a, th, d, dax=lead)
            g.move_to(p, qq, speed=0.02)
            if sc.state == want:
                break
        world.wait(0.1)
        tw = _twist(world.pose(sc.b)[1], qb0, geo.axis) * sgn       # + = turned the way we drive
        turned += max(0.0, tw)
        st1, last1 = _screw_state(sc)
        ax1 = last1.get("axial_m", 0.0)
        hist.append({"cyc": cyc, "force": f, "twist_deg": round(math.degrees(tw), 1), "state": st1,
                     "axial_mm": round(ax1 * 1000, 3)})
        why = guard.check()
        if st1 == want or why:
            break
        if math.dist(world.pose(sc.a)[0], pa_start) > 0.01:
            g.open(width=plan["w_reg"], wait=0.3)
            _retreat(g)
            return _res(world, t0, "stalled", f"the part holding the screw moved {math.dist(world.pose(sc.a)[0], pa_start) * 1000:.0f} mm "
                        "(hold it with a second gripper)", cycles=cyc, history=hist[-6:], plan=_plan_info(plan), state=st1)
        # wrong thread hand? two strokes in a row that turned the head but moved it the wrong way along the axis by
        # about the pitch (a bigger jump is the part moving, not the thread)
        if st == "threaded" and st1 == "threaded" and tw > math.radians(20) and not flipped:
            exp = (-1 if mode == "in" else 1) * sc.pitch * tw / (2 * math.pi)
            dax_ = ax1 - ax0
            wrong_way = dax_ * exp < 0 and 0.3 * abs(exp) < abs(dax_) < 3 * abs(exp)
            wrong = wrong + 1 if wrong_way else 0
            if wrong >= 2:
                sgn, flipped = -sgn, True
                hist[-1]["flip"] = True
        # slip: the head did not follow the stroke -> squeeze harder (capped below the finger-force guard)
        if tw < 0.3 * S:
            slips += 1
            if f < max_force:
                f = min(max_force, f + 10.0)
                slips = 0
            elif slips >= 3:
                g.open(width=plan["w_reg"], wait=0.3)
                _retreat(g)
                return _res(world, t0, "stalled", f"head slips in the grip at {f:.0f} N per finger "
                            f"(state {st1}, axial {ax1 * 1000:.2f} mm)", cycles=cyc, turned_deg=round(math.degrees(turned)),
                            history=hist[-6:], plan=_plan_info(plan), state=st1)
        # regrasp: open a little, swing back
        g.open(width=plan["w_reg"], wait=0.3)
        geo.update()
        p, qq = geo.pose(phi0, th, d)
        mid = geo.pose(phi0 + sgn * S / 2, th, d)
        g.move_to(_add(mid[0], _rot(mid[1], (0, 0, 0.002))), mid[1], speed=0.03)
        g.move_to(p, qq, speed=0.03)
    st1, last1 = _screw_state(sc)
    why = guard.check()
    info = dict(cycles=cyc, turned_deg=round(math.degrees(turned)), state=st1, axial_mm=round(last1.get("axial_m", 0) * 1000, 3),
                history=hist[-6:], plan=_plan_info(plan))
    if why:
        g.open(width=plan["w_reg"], wait=0.3)
        _retreat(g)
        return _res(world, t0, "guard:" + why, f"after {cyc} strokes", **info)
    if st1 == want:
        if mode == "in" or until not in (None, "loose"):   # let go (screw_out keeps holding to lift it out)
            g.open(width=plan["w_reg"], wait=0.3)
            _retreat(g)
        return _res(world, t0, "engaged", f"{sc.name} {want} after {cyc} strokes", **info)
    g.open(width=plan["w_reg"], wait=0.3)
    _retreat(g)
    return _res(world, t0, "stalled", f"not {want} after {cyc} strokes (state {st1})", **info)


def _thread_on(g, world, sc, geo, plan, force, guard, t0):
    """Loose screw near its axis: grip it, centre it on the seat axis and carry it along the axis to the thread start
    (thread_len out) until the runtime reports threaded. Returns None on success (gripper re-opened to w_reg)."""
    if not grip(g, world, force=force, max_in=min(0.003, 0.3 * geo.r)):
        return _res(world, t0, "no_engage", "could not pinch the loose screw's head", plan=_plan_info(plan))
    pa, qa = world.pose(sc.a)
    seat = _add(pa, _rot(qa, tuple(sc.rel["p"])))
    pb = world.pose(sc.b)[0]
    off = _sub(pb, seat)
    ax = _dot(off, geo.axis)
    lat = _sub(off, _mul(geo.axis, ax))
    p0, q0 = g.target_pos, g.target_quat
    stops = []
    if not getattr(sc, "armed", True) or abs(ax - sc.tl) < sc.th_release + 0.001:
        stops.append(sc.tl + sc.th_release + 0.002)          # re-arm the thread trigger first
    stops.append(sc.tl + 0.0015)
    stops += [sc.tl - k * 0.0005 for k in range(0, 5)]      # then down into the entry window
    for a_t in stops:
        tgt = _add(_sub(p0, lat), _mul(geo.axis, a_t - ax))
        g.move_to(tgt, q0, speed=0.01)
        world.wait(0.1)
        why = guard.check()
        if why:
            g.open(width=plan["w_reg"], wait=0.3)
            _retreat(g)
            return _res(world, t0, "guard:" + why, "carrying the screw to the thread start", state=sc.state)
        if sc.state == "threaded":
            break
    world.wait(0.3)
    if sc.state != "threaded":
        g.open(width=plan["w_reg"], wait=0.3)
        _retreat(g)
        return _res(world, t0, "no_engage", f"thread did not catch at the thread start ({dict(sc.last)})",
                    state=sc.state)
    jump = math.dist(world.pose(sc.b)[0], _add(seat, _add(_mul(geo.axis, sc.tl), (0, 0, 0))))
    if jump > 0.006:
        g.open(width=plan["w_reg"], wait=0.3)
        _retreat(g)
        return _res(world, t0, "stalled", f"thread caught but the screw jumped {jump * 1000:.0f} mm "
                    "(runtime re-enabled threaded joints at a stale carrier pose)", state=sc.state)
    g.open(width=plan["w_reg"], wait=0.3)
    return None


def _plan_info(p):
    if not p:
        return None
    return {"phi_deg": round(math.degrees(p["phi"]), 1), "tilt_deg": round(math.degrees(p["theta"]), 1),
            "grip_depth_mm": round(p["d"] * 1000, 1), "stroke_deg": round(math.degrees(p["stroke"]), 1)}


def screw_in(g, world, screw, seat=None, **kw):
    """Turn a threaded screw/bolt/nut in until the runtime reports ``seated``.

    The screw must be on its thread (state ``threaded``); a loose screw first needs a pick-and-place to the hole mouth
    (axis-aligned, at thread_len_m out). Grips the head with the jaws across the axis (tilting the hand about the jaw
    axis only when a straight approach would put the palm into the scene), turns ``stroke_deg`` per stroke following
    the pitch with a light axial push, regrasps, repeats; squeezes harder (to ``max_force``) when the head slips.
    ``seat`` is accepted for symmetry (the seat comes from the manifest's rel_pose).
    kw: stroke_deg=40, force=15, max_force=40, push=0.0002 (m), tight_sign=None (manifest/-1 = right-hand), max_cycles.
    """
    sc = find_screw(world, screw)
    return _turn_screw(g, world, sc, "in", **kw)


def screw_out(g, world, screw, place=None, lift=0.04, until=None, **kw):
    """Turn a seated/threaded screw the loosening way until it cracks and unthreads (state ``loose``), then lift it out
    along its axis and set it down beside the part (``place`` = (x, y, z) of the drop point, else found automatically).
    Works on nuts too (the jaws pinch the flats like a wrench). Returns engaged once the screw is loose and released."""
    t0 = world.t
    sc = find_screw(world, screw)
    r = _turn_screw(g, world, sc, "out", until=until, **kw)
    if r["status"] != "engaged" or until not in (None, "loose"):
        if until not in (None, "loose"):
            g.open(width=min(G.STROKE, 2 * _ScrewGeo(world, sc).r + 0.008), wait=0.3)
            _retreat(g)
        return r
    geo = _ScrewGeo(world, sc)
    held = g.holding()
    p, q = g.target_pos, g.target_quat
    g.move_to(_add(p, _mul(geo.axis, lift)), q, speed=0.03)
    pb = world.pose(sc.b)[0]
    if not held or math.dist(pb, geo.pb) > 0.03 and not g.holding():
        r["reason"] += "; not held after unthreading (left where it fell)"
        g.open(wait=0.3)
        _retreat(g, 0.05)
        r["t"] = round(world.t - t0, 2)
        return r
    drop = place or _find_drop(world, sc, g)
    if drop is None:
        r["reason"] += "; lifted out, no free drop spot found (still held)"
        r["t"] = round(world.t - t0, 2)
        return r
    tcp = g.tcp()[0]
    off = _sub(tcp, world.pose(sc.b)[0])
    tgt = _add(drop, off)
    up = (tcp[0], tcp[1], max(tcp[2], tgt[2]) + 0.08)
    g.move_to(up, q, speed=0.08)
    g.move_to((tgt[0], tgt[1], up[2]), q, speed=0.1)
    g.move_to(tgt, q, speed=0.04)
    g.open(width=min(G.STROKE, 2 * geo.r + 0.02), wait=0.4)
    _retreat(g, 0.06)
    r["placed"] = [round(v, 4) for v in world.pose(sc.b)[0]]
    r["reason"] += "; lifted out and set aside"
    r["t"] = round(world.t - t0, 2)
    return r


def _find_drop(world, sc, g):
    """A free spot 8-25 cm from the screw's part, on whatever surface is below (found by overlap probing)."""
    pa = world.pose(sc.a)[0]
    lo, hi = world.bbox(sc.b)
    half = tuple(max(0.004, (h - l) / 2 + 0.003) for l, h in zip(lo, hi))
    alo, ahi = world.bbox(sc.a)
    for rad in (0.0, 0.05, 0.1):
        for k in range(12):
            ang = 2 * math.pi * k / 12
            ex = (ahi[0] - alo[0]) / 2 + 0.06 + rad
            ey = (ahi[1] - alo[1]) / 2 + 0.06 + rad
            x, y = pa[0] + ex * math.cos(ang), pa[1] + ey * math.sin(ang)
            z = max(hi[2], ahi[2]) + 0.05
            if world.overlap((x, y, z), (0.05, 0.05, 0.05)):
                continue
            zz = z
            while zz > 0.0 and not world.overlap((x, y, zz - half[2]), half, ignore=("/World/Doab", sc.b)):
                zz -= 0.004
            if zz <= 0.0:
                continue
            return (x, y, zz + 0.006 + half[2] - (hi[2] - lo[2]) / 2 + (world.pose(sc.b)[0][2] - (lo[2] + hi[2]) / 2))
    return None


# ----------------------------------------------------------------------------------------------- jointed bodies
def _joint_of(world, body, kinds=("PhysicsRevoluteJoint", "PhysicsPrismaticJoint")):
    """The stage joint (revolute/prismatic) that carries ``body`` (name or path) -> (prim, body_is_1)."""
    from pxr import UsdPhysics
    path = world.paths.get(body, body)
    best = None
    for p in world._stage.Traverse():
        if p.GetTypeName() not in kinds or str(p.GetPath()).startswith("/World/Doab"):
            continue
        J = UsdPhysics.Joint(p)
        if J.GetJointEnabledAttr().Get() is False:
            continue
        b0 = [str(x) for x in J.GetBody0Rel().GetTargets()]
        b1 = [str(x) for x in J.GetBody1Rel().GetTargets()]
        if path in b1:
            return p, True
        if path in b0 and best is None:
            best = (p, False)
    return best if best else (None, None)


class _JointGeo:
    def __init__(self, world, prim, body_is_1):
        from pxr import UsdPhysics
        self.world, self.prim = world, prim
        J = UsdPhysics.Joint(prim)
        b0 = [str(x) for x in J.GetBody0Rel().GetTargets()]
        b1 = [str(x) for x in J.GetBody1Rel().GetTargets()]
        self.b0 = b0[0] if b0 else None
        self.b1 = b1[0] if b1 else None
        self.moving = self.b1 if body_is_1 else self.b0
        self.kind = "revolute" if prim.GetTypeName() == "PhysicsRevoluteJoint" else "prismatic"
        ax = prim.GetAttribute("physics:axis").Get() or "X"
        self.local_axis = {"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[str(ax)]
        p0 = J.GetLocalPos0Attr().Get()
        r0 = J.GetLocalRot0Attr().Get()
        p1 = J.GetLocalPos1Attr().Get()
        r1 = J.GetLocalRot1Attr().Get()
        self.lp0 = tuple(p0) if p0 is not None else (0, 0, 0)
        self.lp1 = tuple(p1) if p1 is not None else (0, 0, 0)
        self.lr0 = (*r0.GetImaginary(), r0.GetReal()) if r0 is not None else (0, 0, 0, 1)
        self.lr1 = (*r1.GetImaginary(), r1.GetReal()) if r1 is not None else (0, 0, 0, 1)
        self.sign = 1.0 if body_is_1 else -1.0
        lo = prim.GetAttribute("physics:lowerLimit").Get() if prim.GetAttribute("physics:lowerLimit") else None
        hi = prim.GetAttribute("physics:upperLimit").Get() if prim.GetAttribute("physics:upperLimit") else None
        k = math.radians(1) if self.kind == "revolute" else 1.0
        self.limits = (lo * k if lo is not None and abs(lo) < 1e6 else None,
                       hi * k if hi is not None and abs(hi) < 1e6 else None)

    def _frame(self, body, lp, lr):
        if body is None:
            return lp, lr
        p, q = self.world.pose(body)
        return _add(p, _rot(q, lp)), _qmul(q, lr)

    def frames(self):
        return self._frame(self.b0, self.lp0, self.lr0), self._frame(self.b1, self.lp1, self.lr1)

    def axis_w(self):
        (p0, q0), _ = self.frames()
        return _norm(_rot(q0, self.local_axis)), p0

    def value(self):
        """Joint position (rad or m) as PhysX defines it (body1 frame relative to body0 frame)."""
        (p0, q0), (p1, q1) = self.frames()
        ax = _rot(q0, self.local_axis)
        if self.kind == "revolute":
            return _twist(q1, q0, ax)
        return _dot(_sub(p1, p0), ax)


def _push_point(world, body, push_dir, pivot=None, axis=None):
    """Point on the body's (oriented) bounding box that a fingertip pushing along ``push_dir`` meets: the far end from
    a hinge (when pivot/axis are given), on the face whose outward normal is -push_dir."""
    p, q = world.pose(body)
    lo, hi = world.local_extent(body)
    ctr = _add(p, _rot(q, tuple((l + h) / 2 for l, h in zip(lo, hi))))
    half = [(h - l) / 2 for l, h in zip(lo, hi)]
    axes = [_rot(q, e) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]

    def ext(u):
        return sum(abs(_dot(u, a)) * h for a, h in zip(axes, half))
    base = ctr
    if pivot is not None:
        rad = _sub(ctr, pivot)
        rad = _sub(rad, _mul(axis, _dot(rad, axis)))
        u = _norm(rad)
        base = _add(ctr, _mul(u, 0.8 * ext(u)))
    n = _mul(push_dir, -1.0)
    return _add(base, _mul(n, ext(n))), ext(n)


def _fingertip_pose(contact, push_dir, side_hint, back=0.002):
    """Closed-gripper pose whose fingertips touch ``contact`` pushing along ``push_dir`` (fingers point along it)."""
    Z = _norm(_mul(push_dir, -1.0))
    Y = _sub(side_hint, _mul(Z, _dot(side_hint, Z)))
    if math.sqrt(_dot(Y, Y)) < 1e-6:
        Y = _perp_basis(Z)[0]
    Y = _norm(Y)
    X = _cross(Y, Z)
    q = _quat_from_cols(X, Y, Z)
    tcp = _add(contact, _mul(Z, 0.015 + back))
    return tcp, q


def hinge(g, world, body, target_angle, tol_deg=2.0, step_deg=3.0, speed=0.02, max_sim_s=60.0):
    """Swing a revolute-jointed ``body`` (name or path) to ``target_angle`` (rad, the joint's own coordinate) by
    pushing its far edge with the closed fingertips, following the arc. Push direction is chosen per side so the
    fingertips push (never pull); the palm stays behind the fingertips."""
    t0 = world.t
    prim, is1 = _joint_of(world, body, ("PhysicsRevoluteJoint",))
    if prim is None:
        return _res(world, t0, "no_engage", f"no revolute joint carries {body}")
    jg = _JointGeo(world, prim, is1)
    return _drive_joint(g, world, jg, target_angle, math.radians(tol_deg), math.radians(step_deg), speed, max_sim_s, t0)


def slide(g, world, body, target, tol=0.003, step=0.005, speed=0.02, max_sim_s=60.0):
    """Push a prismatic-jointed ``body`` to joint position ``target`` (m) with the closed fingertips."""
    t0 = world.t
    prim, is1 = _joint_of(world, body, ("PhysicsPrismaticJoint",))
    if prim is None:
        return _res(world, t0, "no_engage", f"no prismatic joint carries {body}")
    jg = _JointGeo(world, prim, is1)
    return _drive_joint(g, world, jg, target, tol, step, speed, max_sim_s, t0)


def _drive_joint(g, world, jg, target, tol, step, speed, max_sim_s, t0):
    guard = _Guard(g, world)
    v0 = jg.value()
    err = target - v0
    if abs(err) <= tol:
        return _res(world, t0, "engaged", "already at target", value=round(v0, 4))
    s = 1.0 if err > 0 else -1.0
    axis, pivot = jg.axis_w()
    body = jg.moving
    # moving body1 by +value: revolute -> rotation +about axis; prismatic -> translation +along axis.
    # If the moving body is body0 the motion is the inverse.
    s_body = s * jg.sign
    pb = world.pose(body)[0]
    if jg.kind == "revolute":
        rad = _sub(pb, pivot)
        rad = _sub(rad, _mul(axis, _dot(rad, axis)))
        lo, hi = world.local_extent(body)
        p_, q_ = world.pose(body)
        ctr = _add(p_, _rot(q_, tuple((l + h) / 2 for l, h in zip(lo, hi))))
        rad = _sub(ctr, pivot)
        rad = _sub(rad, _mul(axis, _dot(rad, axis)))
        tdir = _norm(_cross(_mul(axis, s_body), rad))
        contact, _ = _push_point(world, body, tdir, pivot, axis)
    else:
        tdir = _mul(axis, s_body)
        contact, _ = _push_point(world, body, tdir)
    side = axis if jg.kind == "revolute" else _perp_basis(tdir)[0]
    # body-frame anchor of the contact (follows the body as it moves)
    pB, qB = world.pose(body)
    anchor = _rot(_conj(qB), _sub(contact, pB))
    ign = (body,)
    g.close(force=15, wait=0.4)
    tcp, q = _fingertip_pose(contact, tdir, side, back=0.012)
    pre = _add(tcp, _mul(tdir, -0.04))
    if not _clear(world, tcp, q, 0.0, ign):
        # try the other jaw orientation
        side = _cross(tdir, side)
        tcp, q = _fingertip_pose(contact, tdir, side, back=0.012)
        pre = _add(tcp, _mul(tdir, -0.04))
    if not (_clear(world, tcp, q, 0.0, ign) and _travel(g, world, pre, q, 0.0, ign)):
        r = _pinch_drive(g, world, jg, target, tol, step, speed, max_sim_s, t0, guard)
        if r is not None:
            if r.get("blocked") and abs(r["value"] - v0) > 2 * step and world.t - t0 < max_sim_s:
                r2 = _drive_joint(g, world, jg, target, tol, step, speed, max_sim_s - (world.t - t0), world.t)
                r2["reason"] = f"pinch carry to {r['value']:.3f}, then: " + r2["reason"]
                r2["t"] = round(world.t - t0, 2)
                return r2
            return r
        return _res(world, t0, "no_engage", "push face blocked and no clear pinch grasp on the far edge",
                    value=round(v0, 4))
    g.move_to(tcp, q, speed=0.03)
    last_v, stall = jg.value(), 0
    lead = 0.0
    n = 0
    while world.t - t0 < max_sim_s:
        n += 1
        v = jg.value()
        if abs(target - v) <= tol or (target - v) * s < 0:
            break
        pB, qB = world.pose(body)
        c = _add(pB, _rot(qB, anchor))
        # advance the fingertips one step past where the contact point is now
        if jg.kind == "revolute":
            ang = s_body * min(step, abs(target - v))
            c2 = _rot_about(c, axis, ang, pivot)
            d2 = _norm(_cross(_mul(axis, s_body), _sub(c2, pivot)))
        else:
            c2 = _add(c, _mul(tdir, min(step, abs(target - v))))
            d2 = tdir
        tcp, q = _fingertip_pose(c2, d2, side, back=-0.001)
        g.move_to(tcp, q, speed=speed)
        why = guard.check()
        if why:
            _back_off(g, d2)
            return _res(world, t0, "guard:" + why, f"pushing at value {v:.4f}", value=round(jg.value(), 4))
        v2 = jg.value()
        if abs(v2 - last_v) < 0.2 * step:
            stall += 1
            if stall >= 4:
                _back_off(g, d2)
                return _res(world, t0, "stalled", f"joint stopped moving at {v2:.4f} (target {target:.4f})",
                            value=round(v2, 4), limits=jg.limits)
        else:
            stall = 0
        last_v = v2
    v = jg.value()
    _back_off(g, tdir)
    st = "engaged" if abs(target - v) <= tol or (target - v) * s < 0 else "stalled"
    return _res(world, t0, st, f"joint at {v:.4f} (target {target:.4f})", value=round(v, 4), steps=n)


def _pinch_candidates(world, body, prefer=None):
    """Pinch grasps on a body's edges: jaws across its thinnest local dimension, fingers pointing in from the edge.
    Yields (tcp, quat, w_open, thickness, u) for edge directions u (perpendicular to the thin axis), the ones
    closest to ``prefer`` (a world direction) first."""
    p, q = world.pose(body)
    lo, hi = world.local_extent(body)
    half = [(h - l) / 2 for l, h in zip(lo, hi)]
    ctr = _add(p, _rot(q, tuple((l + h) / 2 for l, h in zip(lo, hi))))
    axes = [_rot(q, e) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    k = min(range(3), key=lambda i: half[i])
    thin, th = axes[k], 2 * half[k]
    if th > G.STROKE - 0.01:
        return
    o = [i for i in range(3) if i != k]
    dirs = []
    for j in range(16):
        a = 2 * math.pi * j / 16
        dirs.append(_norm(_add(_mul(axes[o[0]], math.cos(a)), _mul(axes[o[1]], math.sin(a)))))
    if prefer is not None:
        pr = _norm(_sub(prefer, _mul(thin, _dot(prefer, thin))))
        dirs.sort(key=lambda u: -_dot(u, pr))
    w_open = min(G.STROKE, th + 0.02)
    for u in dirs:
        ext = sum(abs(_dot(u, a)) * h for a, h in zip(axes, half))
        edge = _add(ctr, _mul(u, ext))
        for depth in (0.015, 0.010, 0.006):
            for Y in (thin, _mul(thin, -1.0)):
                X = _cross(Y, u)
                qq = _quat_from_cols(X, Y, u)
                tcp = _add(edge, _mul(u, 0.015 - depth))
                yield tcp, qq, w_open, th, u


def hold(g, world, body, away_from=None, force=15.0):
    """Pinch ``body`` at an edge and keep it there (the gripper stays closed and still) so another gripper can work
    on it, e.g. hold the seat while a screw is turned. ``away_from``: a world point; the edge farthest from it is
    preferred. Release with g.open() and a retreat. Returns engaged when holding."""
    t0 = world.t
    path = world.paths.get(body, body)
    pc = world.pose(path)[0]
    prefer = _sub(pc, away_from) if away_from is not None else None
    tries = 0
    for tcp, qq, th, u in _body_grasps(world, path, far_from=away_from):
        w_open = min(G.STROKE, th + 0.02)
        if not (_clear(world, tcp, qq, w_open, (path,)) and _clear(world, tcp, qq, th + 0.002, (path,))):
            continue
        tries += 1
        if tries > 4:
            break
        pre = _add(tcp, _mul(u, 0.06))
        if not _sweep_clear(world, pre, qq, tcp, qq, w_open, (path,)):
            continue
        g.open(width=w_open, wait=0.3)
        if not _travel(g, world, pre, qq, w_open, (path,)):
            continue
        g.move_to(tcp, qq, speed=0.03)
        if grip(g, world, force=force):
            return _res(world, t0, "engaged", f"holding {path.split('/')[-1]} ({th * 1000:.0f} mm thick edge)",
                        width=round(g.width(), 4))
        g.open(width=w_open, wait=0.3)
        g.move_to(pre, qq, speed=0.05)
    return _res(world, t0, "no_engage", f"no clear pinch on an edge of {path.split('/')[-1]}")


def _body_grasps(world, body, far_from=None):
    """Parallel-jaw grasps on a box-like body: every local axis narrower than the stroke can be the jaw axis; the
    fingers come in along any direction u perpendicular to it (16 per axis), the tips 6-15 mm past the face, the grasp
    point shifted toward the end farthest from ``far_from`` (e.g. a hinge pivot) for leverage."""
    p, q = world.pose(body)
    lo, hi = world.local_extent(body)
    half = [(h - l) / 2 for l, h in zip(lo, hi)]
    ctr = _add(p, _rot(q, tuple((l + h) / 2 for l, h in zip(lo, hi))))
    axes = [_rot(q, e) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]

    def ext(u):
        return sum(abs(_dot(u, a_)) * h for a_, h in zip(axes, half))
    out = []
    for k in sorted(range(3), key=lambda i: half[i]):
        if 2 * half[k] > G.STROKE - 0.01:
            continue
        jaw = axes[k]
        o = [i for i in range(3) if i != k]
        for j in range(16):
            ang = 2 * math.pi * j / 16
            u = _norm(_add(_mul(axes[o[0]], math.cos(ang)), _mul(axes[o[1]], math.sin(ang))))
            face = _add(ctr, _mul(u, ext(u)))
            if far_from is not None:
                r = _sub(ctr, far_from)
                r = _sub(r, _mul(u, _dot(r, u)))
                r = _sub(r, _mul(jaw, _dot(r, jaw)))
                if math.sqrt(_dot(r, r)) > 1e-4:
                    rn = _norm(r)
                    face = _add(face, _mul(rn, max(0.0, ext(rn) - 0.012)))
            for depth in (0.010, 0.006, 0.015):
                for Y in (jaw, _mul(jaw, -1.0)):
                    X = _cross(Y, u)
                    qq = _quat_from_cols(X, Y, u)
                    out.append((_add(face, _mul(u, 0.015 - depth)), qq, 2 * half[k], u))
    return out


def clamp(g, world, body, force=20.0, away_from=None, min_dist=0.08, max_travel=0.012):
    """Hold ``body`` down with the closed fingertips pressing straight down on its top with ~``force`` N (harness
    g.press: force-limited, keeps regulating until the next move_to/stop). Picks a free spot on the top face, at least
    ``min_dist`` from ``away_from`` (e.g. the screw another gripper works on). Release: g.stop(); g.move_to(up)."""
    t0 = world.t
    if not hasattr(g, "press"):
        return _res(world, t0, "no_engage", "this harness has no force-limited press (g.press)")
    path = world.paths.get(body, body)
    lo, hi = world.bbox(path)
    c = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
    pts = []
    for i in range(7):
        for j in range(7):
            x = lo[0] + 0.015 + (hi[0] - lo[0] - 0.03) * i / 6
            y = lo[1] + 0.015 + (hi[1] - lo[1] - 0.03) * j / 6
            if away_from is not None and math.hypot(x - away_from[0], y - away_from[1]) < min_dist:
                continue
            pts.append((math.hypot(x - c[0], y - c[1]), x, y))
    q = (0.0, 0.0, 0.0, 1.0)
    for _, x, y in sorted(pts):
        z = hi[2] + 0.01
        hit = None
        while z > lo[2]:
            h = world.overlap((x, y, z), (0.004, 0.004, 0.001))
            if h:
                hit = h
                break
            z -= 0.001
        if not hit or not any(x_.startswith(path) for x_ in hit):
            continue          # something else is on top here
        tcp = (x, y, z + 0.001 + 0.015 + 0.003)
        if not _clear(world, tcp, q, 0.0, (path,)):
            continue
        pre = (x, y, tcp[2] + 0.06)
        if not _sweep_clear(world, pre, q, tcp, q, 0.0, (path,)):
            continue
        g.close(wait=0.3)
        if not _travel(g, world, pre, q, 0.0, (path,)):
            continue
        g.move_to(tcp, q, speed=0.02)
        F = g.press((0.0, 0.0, -1.0), force, max_travel=max_travel)
        st = "engaged" if F >= 0.5 * force else "stalled"
        return _res(world, t0, st, f"pressing {path.split('/')[-1]} at ({x:.3f}, {y:.3f}) with {F:.1f} N",
                    force_n=round(F, 2), point=[round(x, 4), round(y, 4), round(z, 4)])
    return _res(world, t0, "no_engage", f"no free spot on top of {path.split('/')[-1]}")


def _pinch_drive(g, world, jg, target, tol, step, speed, max_sim_s, t0, guard):
    """Pinch the body (see _body_grasps) and carry it along the joint path (pulls as well as pushes). Stops, releases
    and reports when the carried gripper's next pose would hit the scene (e.g. a lid flipping over its hinge)."""
    body = jg.moving
    axis, pivot = jg.axis_w()
    ign = (body,)
    best = None
    for tcp, qq, th, u in _body_grasps(world, body, far_from=pivot if jg.kind == "revolute" else None):
        w_open = min(G.STROKE, th + 0.02)
        if (_clear(world, tcp, qq, w_open, ign) and _clear(world, tcp, qq, th + 0.002, ign)
                and _sweep_clear(world, _add(tcp, _mul(u, 0.05)), qq, tcp, qq, w_open, ign)):
            best = (tcp, qq, th, u)
            break
    if best is None:
        return None
    tcp, qq, th, u = best
    w_open = min(G.STROKE, th + 0.02)
    g.open(width=w_open, wait=0.3)
    if not _travel(g, world, _add(tcp, _mul(u, 0.05)), qq, w_open, ign):
        return None
    g.move_to(tcp, qq, speed=0.03)
    if not grip(g, world, force=15.0):
        g.open(width=w_open, wait=0.3)
        _retreat(g)
        return None
    s = 1.0 if target > jg.value() else -1.0
    s_body = s * jg.sign
    last_v, stall, n = jg.value(), 0, 0
    pB, qB = world.pose(body)
    a_tcp = _rot(_conj(qB), _sub(tcp, pB))
    a_q = _qmul(_conj(qB), qq)
    while world.t - t0 < max_sim_s:
        n += 1
        v = jg.value()
        if abs(target - v) <= tol or (target - v) * s < 0:
            break
        # where the grasp frame is on the body now, advanced one step along the joint path
        pB, qB = world.pose(body)
        c, cq = _add(pB, _rot(qB, a_tcp)), _qmul(qB, a_q)
        if jg.kind == "revolute":
            ang = s_body * min(step, abs(target - v))
            c2, q2 = _rot_about(c, axis, ang, pivot), _qmul(_aa(axis, ang), cq)
        else:
            c2, q2 = _add(c, _mul(axis, s_body * min(step, abs(target - v)))), cq
        if not _clear(world, c2, q2, th + 0.002, ign):
            g.open(width=w_open, wait=0.3)
            _retreat(g, 0.04)
            return _res(world, t0, "stalled", f"pinch carry blocked at {v:.4f} (regrasp needed)",
                        value=round(jg.value(), 4), mode="pinch", blocked=True)
        g.move_to(c2, q2, speed=speed)
        why = guard.check()
        if why:
            g.open(width=w_open, wait=0.3)
            _retreat(g)
            return _res(world, t0, "guard:" + why, f"pinch-driving at {v:.4f}", value=round(jg.value(), 4), mode="pinch")
        v2 = jg.value()
        stall = stall + 1 if abs(v2 - last_v) < 0.2 * step else 0
        if stall >= 4:
            g.open(width=w_open, wait=0.3)
            _retreat(g)
            return _res(world, t0, "stalled", f"joint stopped at {v2:.4f} (target {target:.4f}), slipping out of the pinch?",
                        value=round(v2, 4), mode="pinch")
        last_v = v2
    v = jg.value()
    g.open(width=w_open, wait=0.3)
    _retreat(g)
    ok = abs(target - v) <= tol or (target - v) * s < 0
    return _res(world, t0, "engaged" if ok else "stalled", f"joint at {v:.4f} (target {target:.4f})",
                value=round(v, 4), mode="pinch", steps=n)


def _back_off(g, push_dir, dist=0.04):
    p, q = g.target_pos, g.target_quat
    g.move_to(_add(p, _mul(push_dir, -dist)), q, speed=0.05)


# ----------------------------------------------------------------------------------------------- snap / press
def _mech_def(world, name):
    rt = _runtime(world)
    m = rt.mechs.get(name)
    if m is None:
        raise KeyError(f"no mechanism {name!r}; have {sorted(rt.mechs)}")
    return m


_PDIAG = {}


def _press_pose_search(g, world, b, d, contact, back=0.01, clear_excl=None, first_side=None, tilts=(0.0,)):
    """Closed-fingertip press pose on part b along d: the gripper's roll about d (the housing is long along its jaw
    axis) and the contact spot on b's face (centre, then +-30 % of the face) whose press pose and 4 cm pre-pose are
    clear of the scene and reachable (_travel, which moves the gripper there). `tilts` (deg): the fingers may also
    lean down from d by these angles (gripper body above, e.g. a part lying on the table pushed sideways along it);
    the fingertip still sits on the contact and moves along d. Returns (side, contact offset, finger axis) or None."""
    e1, e2 = _perp_basis(d)
    _PDIAG.clear(); _PDIAG.update(poses=[], d=[round(x, 3) for x in d], contact=[round(x, 3) for x in contact], b=str(b),
                                  ext=[[round(float(v), 4) for v in x] for x in world.local_extent(b)])
    p, q = world.pose(b)
    lo, hi = world.local_extent(b)
    half = [(h - l) / 2 for l, h in zip(lo, hi)]
    axes = [_rot(q, e) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]

    def ext(u):
        return sum(abs(_dot(u, ax)) * h for ax, h in zip(axes, half))
    offs = [(0.0, 0.0)] + [(s1 * 0.3, s2 * 0.3) for s1, s2 in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    tried = 0
    dn = _sub((0.0, 0.0, -1.0), _mul(d, -d[2]))
    dn_len = math.sqrt(_dot(dn, dn))
    for o1, o2, tilt in [(o1, o2, t) for t in tilts for (o1, o2) in offs]:
        if tilt and dn_len < 1e-3:
            continue
        tr = math.radians(tilt)
        fa = _norm(_add(_mul(d, math.cos(tr)), _mul(dn, math.sin(tr) / dn_len))) if tilt else d
        c_off = _add(_mul(e1, o1 * ext(e1)), _mul(e2, o2 * ext(e2)))
        cp = _add(contact, c_off)
        for k in range(12):
            ang = math.radians(15.0 * k)
            side = _add(_mul(e1, math.cos(ang)), _mul(e2, math.sin(ang)))
            if k == 0 and o1 == o2 == 0.0 and first_side is not None:
                side = first_side
            tcp, qq = _fingertip_pose(cp, fa, side, back=0.0)
            tcp = _add(tcp, _mul(d, -back))
            pre = _add(tcp, _mul(fa, -0.04))
            first = (o1, o2, k, tilt) == (0.0, 0.0, 0, tilts[0])   # the original pose: tried exactly as before (pre-pose travel only)
            if len(_PDIAG["poses"]) < 24 and k % 3 == 0 and o1 == o2 == 0.0:
                _PDIAG["poses"].append([tilt, 15 * k, [h.split("/")[-1] for h in _hits(world, tcp, qq, 0.0, clear_excl or (b,))],
                                        [h.split("/")[-1] for h in _hits(world, pre, qq, 0.0, (b,))]])
            if not first and not (_clear(world, tcp, qq, 0.0, clear_excl or (b,)) and _clear(world, pre, qq, 0.0, (b,))):
                continue
            tried += 1
            if tried > 8:
                return None
            if _travel(g, world, pre, qq, 0.0, (b,)):
                return side, c_off, fa
    return None


def snap(g, world, name, seat=None, max_sim_s=60.0, press_depth=0.004):
    """Bring the mechanism's part onto its mated pose and press until the runtime reports it joined (snapped/closed).

    The mated pose is the manifest rel_pose of body b in body a's frame. A part on a hinge is swung there first
    (hinge primitive); then the fingertips press it along the remaining offset (or along -approach of its face) in
    steps up to ``press_depth`` past the mated pose. A free part must already sit within a few mm of its seat
    (place it with the pick-and-place planner first)."""
    t0 = world.t
    m = _mech_def(world, name)
    rt = _runtime(world)
    joined = m["joined"]
    if rt.state(name) == joined:
        return _res(world, t0, "engaged", f"already {joined}")
    u = m["units"][0]
    a, b = u.a, u.b
    guard = _Guard(g, world)

    def target_pose():
        pa, qa = world.pose(a)
        return _add(pa, _rot(qa, tuple(u.rel["p"]))), _qmul(qa, tuple(u.rel["q"]))
    prim, is1 = _joint_of(world, b, ("PhysicsRevoluteJoint",))
    info = {}
    if prim is not None:
        jg = _JointGeo(world, prim, is1)
        # joint value at the mated pose: current value + the twist still missing about the hinge axis
        axis, _ = jg.axis_w()
        tp, tq = target_pose()
        miss = _twist(tq, world.pose(b)[1], axis) * jg.sign
        tgt = jg.value() + miss
        r = _drive_joint(g, world, jg, tgt, math.radians(1.0), math.radians(3.0), 0.02, max_sim_s / 2, world.t)
        info["hinge"] = {k: r[k] for k in ("status", "reason")}
        if rt.state(name) == joined:
            return _res(world, t0, "engaged", f"{name} {joined} after the hinge swing", **info)
        if r["status"].startswith("guard"):
            return _res(world, t0, r["status"], "during hinge swing: " + r["reason"], **info)
    # press along the remaining offset
    for it in range(12):
        if rt.state(name) == joined:
            break
        tp, tq = target_pose()
        pb, qb = world.pose(b)
        off = _sub(tp, pb)
        dist = math.sqrt(_dot(off, off))
        if dist > 0.03:
            return _res(world, t0, "no_engage", f"part is {dist * 1000:.0f} mm from its seat: place it first", **info)
        d = _norm(off) if dist > 5e-4 else _norm(_rot(world.pose(a)[1], (0, 0, -1)))
        contact, _ = _push_point(world, b, d)
        if it == 0:
            g.close(force=15, wait=0.3)
            sel = _press_pose_search(g, world, b, d, contact, tilts=(0.0, 25.0, 45.0, 60.0) if abs(d[2]) < 0.8 else (0.0,))
            if sel is None:
                return _res(world, t0, "no_engage", "no clear path to the press pose", pdiag=dict(_PDIAG), **info)
            side, c_off, fa = sel
            info["press_pose"] = {"roll_deg": int(round(math.degrees(math.atan2(_dot(side, _perp_basis(d)[1]),
                                                                            _dot(side, _perp_basis(d)[0]))))),
                                  "off_mm": round(1000 * math.sqrt(_dot(c_off, c_off)), 1),
                                  "tilt_deg": round(math.degrees(math.acos(max(-1.0, min(1.0, _dot(fa, d))))))}
        contact = _add(contact, c_off)
        tcp_c, q = _fingertip_pose(contact, fa, side, back=0.0)
        tcp = _add(tcp_c, _mul(d, -0.01))
        if it == 0:
            g.move_to(tcp, q, speed=0.03)
        push = min(dist + press_depth, 0.012)
        tcp2 = _add(tcp_c, _mul(d, push))
        g.move_to(tcp2, q, speed=0.01)
        world.wait(0.2)
        why = guard.check()
        if why:
            _back_off(g, d)
            return _res(world, t0, "guard:" + why, "pressing", **info)
        g.move_to(tcp, q, speed=0.02)
    ok = rt.state(name) == joined
    tp, tq = target_pose()
    pb, qb = world.pose(b)
    _back_off(g, _norm(_sub(tp, g.tcp()[0])) if math.dist(tp, g.tcp()[0]) > 1e-6 else (0, 0, -1))
    return _res(world, t0, "engaged" if ok else "stalled",
                f"{name} {rt.state(name)}; offset {math.dist(tp, pb) * 1000:.1f} mm", **info)


def press(g, world, name, hold_s=0.3, max_sim_s=20.0):
    """Press a button / trigger mechanism along its manifest axis with the closed fingertips until it reports its
    pressed (to_state of its first trigger) state, hold ``hold_s``, release. Also usable for a push latch."""
    t0 = world.t
    rt = _runtime(world)
    d = None
    for md in (world._s.manifest.get("mechanisms") or []):
        if md.get("name") == name:
            d = md
    if d is None:
        return _res(world, t0, "no_engage", f"no mechanism {name}")
    pr = d.get("params") or {}
    trig = d.get("triggers") or {}
    first = next(iter(trig.values()), {})
    want = first.get("to_state", "pressed")
    a, b = d["bodies"][0], d["bodies"][-1]
    qa = world.pose(a)[1]
    axis = _norm(_rot(qa, tuple(pr.get("axis") or (0, 0, -1))))
    depth = float(pr.get("travel_m") or pr.get("throw") or 0.003)
    guard = _Guard(g, world)
    contact, _ = _push_point(world, b, axis)
    side = _perp_basis(axis)[0]
    tcp, q = _fingertip_pose(contact, axis, side, back=0.008)
    g.close(force=15, wait=0.3)
    if not _clear(world, tcp, q, 0.0, (b, a)):
        side = _cross(axis, side)
        tcp, q = _fingertip_pose(contact, axis, side, back=0.008)
    sel = _press_pose_search(g, world, b, axis, contact, back=0.008, clear_excl=(b, a), first_side=side)
    if sel is None:
        return _res(world, t0, "no_engage", "no clear path to the button")
    side, c_off, _fa = sel
    contact = _add(contact, c_off)
    tcp, q = _fingertip_pose(contact, axis, side, back=0.008)
    g.move_to(tcp, q, speed=0.03)
    got = False
    for k in range(1, 6):
        tcp2, _ = _fingertip_pose(contact, axis, side, back=-depth * (0.6 + 0.3 * k))
        g.move_to(tcp2, q, speed=0.01)
        world.wait(0.1)
        st = _mech_state(world, name)
        if st == want:
            got = True
            break
        why = guard.check()
        if why:
            _back_off(g, axis)
            return _res(world, t0, "guard:" + why, "pressing")
    if got:
        world.wait(hold_s)
    g.move_to(tcp, q, speed=0.02)
    _back_off(g, axis)
    return _res(world, t0, "engaged" if got else "stalled", f"{name} {'reached ' + want if got else 'not ' + want}")


def _mech_state(world, name):
    try:
        st = world.mechanism_state(name)
        if st is not None:
            return st
    except Exception:  # noqa: BLE001
        pass
    sc = getattr(world, "scene", None)
    if sc is not None and hasattr(sc, "device_state"):
        try:
            return sc.device_state(name)
        except Exception:  # noqa: BLE001
            return None
    return None


# ----------------------------------------------------------------------------------------------- planner hook
def run(step, world=None, grippers=None, log=None, **kw):
    """planner.py hook: step = {"kind": "mechanism", "check": {...,"args": {"a": <mechanism>}}, "goal_state": ...}.
    Picks the primitive from the mechanism type and the goal state; returns True when it reports engaged and the
    mechanism is in the goal state. The full result dict is logged ("PRIMITIVE {...}") and kept in run.last."""
    import json as _json
    g = grippers[0]
    chk = step.get("check") or {}
    args = chk.get("args") or {}
    name = args.get("a") or args.get("mechanism") or args.get("name")
    goal = step.get("goal_state") or chk.get("value")
    rt = _runtime(world)
    try:
        if name in rt.screws or any(sc.b.split("/")[-1] == name for sc in rt.screws.values()):
            if goal == "seated":
                r = screw_in(g, world, name, **kw)
            elif goal == "threaded":
                sc = find_screw(world, name)
                r = (screw_out(g, world, name, until="threaded", **kw) if sc.state == "seated" else
                     _res(world, world.t, "no_engage", f"{name} is {sc.state}; threaded from loose needs placing"))
            else:
                r = screw_out(g, world, name, **kw)
        elif name in rt.mechs:
            m = rt.mechs[name]
            if goal == m["joined"]:
                r = snap(g, world, name, **kw)
            else:
                r = _res(world, world.t, "no_engage", f"{m['type']} {name}: opening/unsnapping is not a primitive yet")
        else:
            r = press(g, world, name, **kw)
    except Exception as exc:  # noqa: BLE001
        r = {"status": "no_engage", "reason": f"{type(exc).__name__}: {exc}", "ok": False}
    run.last = r
    if log:
        log("PRIMITIVE", _json.dumps(r, default=str))
    st = _mech_state(world, name)
    return bool(r.get("ok")) and (goal is None or st is None or st == goal)


run.last = None


# ----------------------------------------------------------------------------------------------- bag opening (notes)
BAG_OPENING_NOTE = """Bag opening (not built): two grippers, each pinching one lip of the mouth (jaws across the film,
approach from above the seal line along the bag's outward normal), the seal mechanism's per-point rel_pose gives the
lip pairs (bottom_i/top_i bodies). Pull the two lips apart along the line between the pinch points at <= 0.05 m/s;
the seal units break at hold_n_per_m and the runtime reports 'open'. Watch the deformable palm monitor (1 mm)."""
