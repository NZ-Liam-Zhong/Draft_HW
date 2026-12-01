"""Mechanism-aware contact primitives for the level2gap operator (2026-11-13, user-approved).

Contact only: floating grippers act through contact. No welds, no joint driving, no pose setting. The privileged
part is the PLANNING: joint axis, pivot, limits, screw axis / pitch / break torque come from the stage + manifest
(primitives._JointGeo, mech_runtime), so every step is aimed exactly.

hinge_arc(g, world, body, target, joint=None)
    Revolute body (lid, flap, door) to joint angle `target` (rad, PhysX joint coordinates). Every step (3 deg) the
    contact is recomputed on the panel's face that leads the motion, and the gripper pose is chosen from:
      (a) fingertip push: fingers along the motion tangent (palm behind the tips), rolled about the tangent;
      (b) side push: fingers pointing at the hinge line from beyond the panel's free edge, pushing with the outer
          face of the closed pads, so the palm stays OUTSIDE the panel (works for a flap lying open near the table,
          where (a) puts the palm into the table and a pinch puts the lower pad under the panel);
    at contact radii 85 / 70 / 55 % of the panel's reach. A pose is used only if the palm is clear of the WHOLE
    scene and the pads are clear of everything but the panel. Switching pose backs off along the tangent and
    travels collision-checked. Stops with no_engage (retryable) rather than touching with the palm.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _P():
    return sys.modules["primitives"]


def _G():
    return sys.modules["gripper"]


# -------------------------------------------------------------------------------------------------- hinge / lid
def _panel(world, body, axis, pivot):
    """Panel geometry about the hinge: centre, radial unit (pivot -> centre, perpendicular to the axis), reach R
    (largest radial distance of the body's box corners), thickness direction n and half thickness."""
    P = _P()
    p, q = world.pose(body)
    lo, hi = world.local_extent(body)
    half = [(h - l) / 2 for l, h in zip(lo, hi)]
    ctr = P._add(p, P._rot(q, tuple((l + h) / 2 for l, h in zip(lo, hi))))
    axes = [P._rot(q, e) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    rad = P._sub(ctr, pivot)
    rad = P._sub(rad, P._mul(axis, P._dot(rad, axis)))
    if math.sqrt(P._dot(rad, rad)) < 1e-6:
        return None
    ru = P._norm(rad)
    R = 0.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                c = P._add(ctr, P._add(P._mul(axes[0], sx * half[0]),
                                       P._add(P._mul(axes[1], sy * half[1]), P._mul(axes[2], sz * half[2]))))
                v = P._sub(c, pivot)
                v = P._sub(v, P._mul(axis, P._dot(v, axis)))
                R = max(R, P._dot(v, ru))
    # thickness: the box axis most aligned with the tangent direction
    t = P._norm(P._cross(axis, ru))
    k = max(range(3), key=lambda i: abs(P._dot(axes[i], t)))
    return {"ctr": ctr, "ru": ru, "R": R, "t": t, "half_t": half[k] * abs(P._dot(axes[k], t)) + 1e-4,
            "c_ax": P._dot(P._sub(ctr, pivot), axis), "body": body}


def _quat_cols(X, Y, Z):
    return _P()._quat_from_cols(X, Y, Z)


def _back_depth(world, body, pivot, axis, ru, t, r, half_t):
    """How far the panel's trailing face (the -t side) lies behind the mid-line at radius r: from the body's
    collision points within 1.5 cm of that radius (thin panels with tabs have a misleading box), else the box."""
    P = _P()
    try:
        pts = world.points(body)
    except Exception:  # noqa: BLE001
        return half_t
    best = None
    mid = P._add(pivot, P._mul(ru, r))
    for x in pts:
        v = P._sub(tuple(float(c) for c in x), pivot)
        rr = P._dot(v, ru)
        if abs(rr - r) > 0.015:
            continue
        d = -P._dot(P._sub(tuple(float(c) for c in x), mid), t)   # behind the mid-line along -t
        best = d if best is None else max(best, d)
    return half_t if best is None else max(0.0005, min(best, half_t))


def _push_poses(world, pan, axis, pivot, s_body, frac):
    """Candidate (tcp, quat, kind) poses pushing the panel along its motion tangent at radius frac*R."""
    P, G = _P(), _G()
    ru, R = pan["ru"], pan["R"]
    t = P._norm(P._mul(P._cross(axis, ru), s_body))            # motion direction of the panel at this side
    r = frac * R
    line = P._add(pivot, P._add(P._mul(axis, pan["c_ax"]), P._mul(ru, r)))   # on the mid-plane of the panel
    ht = _back_depth(world, pan.get("body"), P._add(pivot, P._mul(axis, pan["c_ax"])), axis, ru, t, r,
                     pan["half_t"]) if pan.get("body") else pan["half_t"]
    pan = dict(pan, half_t=ht)
    c = P._add(line, P._mul(t, -pan["half_t"]))                # contact on the trailing face, pushed along t
    out = []
    # (a) fingertip push: Z (back, palm side) = -t
    Z = P._mul(t, -1.0)
    for Y0 in (axis, ru, P._norm(P._add(axis, ru)), P._norm(P._sub(axis, ru))):
        Y = P._sub(Y0, P._mul(Z, P._dot(Y0, Z)))
        if math.sqrt(P._dot(Y, Y)) < 1e-6:
            continue
        Y = P._norm(Y)
        X = P._cross(Y, Z)
        q = _quat_cols(X, Y, Z)
        tcp = P._add(c, P._mul(Z, 0.015 + 0.001))
        out.append((tcp, q, "tip"))
    # (b) side push from beyond the free edge: fingers point at the hinge line (Z = +ru), jaw axis Y = t, the outer
    # face of the +Y pad (closed jaws: pad centres at +-PAD_HALF[1], outer faces at +-2*PAD_HALF[1]) touches c
    if frac >= 0.7:
        pad_out = 2 * G.PAD_HALF[1]
        Z = ru
        Y = t
        X = P._cross(Y, Z)
        q = _quat_cols(X, Y, Z)
        tip_r = R - 0.02                                         # fingertips 2 cm inside the free edge
        tips = P._add(pivot, P._add(P._mul(axis, pan["c_ax"]), P._mul(ru, tip_r)))
        tcp = P._add(tips, P._add(P._mul(Z, 0.015), P._mul(t, -(pan["half_t"] + pad_out + 0.001))))
        out.append((tcp, q, "side"))
    # (e) vertical side push: fingers point DOWN beside the panel (Z = world up, made perpendicular to t), jaw axis
    # Y = t, the outer face of the +Y pad pushes; palm stays above the panel. For panels moving roughly horizontally
    # (vertical hinge axis, e.g. a folding arm lying on a desk), where (a)/(b) put fingers or palm into the support
    up = (0.0, 0.0, 1.0)
    Z = P._sub(up, P._mul(t, P._dot(up, t)))
    if math.sqrt(P._dot(Z, Z)) > 0.5:
        Z = P._norm(Z)
        Y = t
        X = P._cross(Y, Z)
        q = _quat_cols(X, Y, Z)
        pad_out = 2 * G.PAD_HALF[1]
        tcp = P._add(line, P._add(P._mul(Z, 0.015 - 0.004), P._mul(t, -(pan["half_t"] + pad_out + 0.001))))
        out.append((tcp, q, "vert"))
    return out, t


_NEIGH = {}


def _neighbours(world, body):
    """Bodies jointed directly to `body` other than its own joint's parent (tabs / flaps hanging off a lid): the pads
    may touch them like the panel itself (they move with it)."""
    if body in _NEIGH:
        return _NEIGH[body]
    from pxr import UsdPhysics
    out = set()
    parents = set()
    for p in world._stage.Traverse():
        if not p.IsA(UsdPhysics.Joint) or str(p.GetPath()).startswith("/World/Doab"):
            continue
        J = UsdPhysics.Joint(p)
        b0 = [str(x) for x in J.GetBody0Rel().GetTargets()]
        b1 = [str(x) for x in J.GetBody1Rel().GetTargets()]
        if body in b1:
            parents.update(b0)
        if body in b0:
            out.update(b1)
    _NEIGH[body] = tuple(sorted(out - parents - {body}))
    return _NEIGH[body]


def _pose_ok(world, tcp, q, body):
    P = _P()
    return (P._clear(world, tcp, q, 0.0, (), palm_only=True)          # palm vs the WHOLE scene (panel included)
            and P._clear(world, tcp, q, 0.0, (body,) + _neighbours(world, body)))   # pads: panel + its tabs


def hinge_arc(g, world, body, target, joint=None, tol_deg=2.0, step_deg=3.0, speed=0.02, max_sim_s=90.0):
    P = _P()
    t0 = world.t
    prim, is1 = P._joint_of(world, body, ("PhysicsRevoluteJoint",))
    if prim is None:
        return P._res(world, t0, "no_engage", f"no revolute joint carries {body}")
    jg = P._JointGeo(world, prim, is1)
    guard = P._Guard(g, world)
    tol, step = math.radians(tol_deg), math.radians(step_deg)
    v0 = jg.value()
    if abs(target - v0) <= tol:
        return P._res(world, t0, "engaged", "already at target", value=round(v0, 4))
    s = 1.0 if target > v0 else -1.0
    s_body = s * jg.sign
    mov = jg.moving
    g.close(force=15, wait=0.4)
    cur = None            # (frac, kind) in use
    unreach = set()       # push poses (mm-rounded tcp) whose 3 cm pre-pose no collision-free travel reaches
    last_v, stall, n, switches = v0, 0, 0, 0
    while world.t - t0 < max_sim_s:
        v = jg.value()
        if abs(target - v) <= tol or (target - v) * s < 0:
            break
        axis, pivot = jg.axis_w()
        pan = _panel(world, mov, axis, pivot)
        if pan is None:
            return P._res(world, t0, "no_engage", "panel centre on the hinge line", value=round(v, 4))
        ang = s_body * min(step, abs(target - v))
        chosen = None
        order = [cur] if cur else []
        order += [(f, k) for f in (0.85, 0.7, 0.55) for k in ("tip", "side", "vert") if (f, k) != cur]
        for frac, kind in order:
            poses, tdir = _push_poses(world, pan, axis, pivot, s_body, frac)
            for tcp, q, kd in poses:
                if kd != kind:
                    continue
                # where this pose goes after the step: rotated about the hinge with the panel
                tcp2 = P._rot_about(tcp, axis, ang, pivot)
                q2 = P._qmul(P._aa(axis, ang), q)
                if (frac, kind) != cur and tuple(round(c, 3) for c in tcp) in unreach:
                    continue
                if _pose_ok(world, tcp, q, mov) and _pose_ok(world, tcp2, q2, mov):
                    chosen = (frac, kind, tcp, q, tcp2, q2, tdir)
                    break
            if chosen:
                break
        if chosen is None:
            if cur is not None:
                P._back_off(g, P._norm(P._cross(axis, pan["ru"])), 0.03)
            # (c) no push pose (panel closed against its base, or lying on the table): width pinch and carry
            r = hinge_pinch_carry(g, world, jg, target, tol, step, speed, max_sim_s, t0, guard)
            if r is not None:
                if r.get("blocked") and abs(r.get("value", v) - v) > 2 * step:
                    cur = None
                    continue                              # moved it: try pushing again from the new angle
                return r
            return P._res(world, t0, "no_engage", f"no palm-clear push pose or width pinch at value {v:.4f}",
                          value=round(v, 4), steps=n, switches=switches)
        frac, kind, tcp, q, tcp2, q2, tdir = chosen
        if (frac, kind) != cur:
            # (re)position: back off, travel collision-checked to 3 cm behind the contact, then in
            if cur is not None:
                P._back_off(g, tdir, 0.03)
                switches += 1
            pre = P._add(tcp, P._mul(tdir, -0.03))
            if not P._travel(g, world, pre, q, 0.0, (mov,)):
                # this pose is clear but unreachable (travel plans before it moves): try the next push pose, and the
                # width pinch once none is left, instead of giving up on the first one
                unreach.add(tuple(round(c, 3) for c in tcp))
                cur = None
                if len(unreach) > 60:
                    return P._res(world, t0, "no_engage", f"no clear path to a {kind} push pose at value {v:.4f}",
                                  value=round(v, 4))
                continue
            g.move_to(tcp, q, speed=0.03)
            cur = (frac, kind)
            # make contact: force-limited press along the push direction (the computed contact offset can stand off
            # the real surface: GX011176 pushed with 0.0 N pad force for every step)
            g.press(tdir, 3.0, max_travel=0.03, speed=0.01)
            g.stop()
        # step from where the gripper actually is (in contact), rotated with the panel about the hinge
        p_now, q_now = tuple(g.target_pos), tuple(g.target_quat)
        tcp2 = P._rot_about(p_now, axis, ang, pivot)
        q2 = P._qmul(P._aa(axis, ang), q_now)
        if not _pose_ok(world, tcp2, q2, mov):
            cur = None
            continue
        g.move_to(tcp2, q2, speed=speed)
        g.press(P._norm(P._cross(P._mul(axis, s_body), P._sub(tcp2, pivot))), 3.0, max_travel=0.01, speed=0.01)
        g.stop()
        n += 1
        why = guard.check()
        if why:
            P._back_off(g, tdir, 0.03)
            return P._res(world, t0, "guard:" + why, f"{kind} push at value {v:.4f}", value=round(jg.value(), 4))
        v2 = jg.value()
        if abs(v2 - last_v) < 0.2 * step:
            stall += 1
            if stall >= 4:
                P._back_off(g, tdir, 0.03)
                return P._res(world, t0, "stalled", f"joint stopped at {v2:.4f} (target {target:.4f})",
                              value=round(v2, 4), limits=jg.limits)
        else:
            stall = 0
        last_v = v2
    v = jg.value()
    p_, q_ = g.target_pos, g.target_quat          # back out along the gripper's own back axis (palm side)
    g.move_to(P._add(p_, P._rot(q_, (0, 0, 0.04))), q_, speed=0.05)
    ok = abs(target - v) <= tol or (target - v) * s < 0
    return P._res(world, t0, "engaged" if ok else "stalled", f"joint at {v:.4f} (target {target:.4f})",
                  value=round(v, 4), steps=n, switches=switches)


def _width_pinches(world, body, axis, pivot, pan):
    """Pinch grasps near the panel's free end with the jaws across the panel's WIDTH (the box axis most aligned with
    the hinge axis) and the fingers coming down onto the panel along its thickness direction (both signs): works
    when the panel lies closed against its base (an edge pinch would put the lower pad into the base)."""
    P, G = _P(), _G()
    p, q = world.pose(body)
    lo, hi = world.local_extent(body)
    half = [(h - l) / 2 for l, h in zip(lo, hi)]
    axes = [P._rot(q, e) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    kw = max(range(3), key=lambda i: abs(P._dot(axes[i], axis)))         # width axis (along the hinge)
    width = 2 * half[kw]
    if width > G.STROKE - 0.008:
        return []
    out = []
    tnorm = P._norm(P._cross(axis, pan["ru"]))                             # thickness direction (motion tangent)
    for frac in (0.92, 0.8, 0.65):
        r = frac * pan["R"]
        mid = P._add(pivot, P._add(P._mul(axis, pan["c_ax"]), P._mul(pan["ru"], r)))
        for sgn in (1.0, -1.0):
            Z = P._mul(tnorm, sgn)                                         # back axis: palm on this side
            Y = axes[kw]
            X = P._cross(Y, Z)
            qq = _quat_cols(X, Y, Z)
            for depth in (0.012, 0.008):                                    # pad tips this far past the mid-plane
                tips = P._add(mid, P._mul(Z, -depth))
                tcp = P._add(tips, P._mul(Z, 0.015))
                out.append((tcp, qq, min(G.STROKE, width + 0.016), width, frac, sgn))
    return out


def hinge_pinch_carry(g, world, jg, target, tol, step, speed, max_sim_s, t0, guard):
    """Width pinch at the free end, then carry it along the arc about the hinge (pose re-aimed with the panel every
    step); palm clear of the whole scene at every step. Returns a result dict, or None when no clear pinch exists."""
    P = _P()
    mov = jg.moving
    axis, pivot = jg.axis_w()
    pan = _panel(world, mov, axis, pivot)
    if pan is None:
        return None
    chosen = None
    for tcp, qq, w_open, width, frac, sgn in _width_pinches(world, mov, axis, pivot, pan):
        pre = P._add(tcp, P._rot(qq, (0, 0, 0.05)))
        if (P._clear(world, tcp, qq, w_open, (mov,)) and P._clear(world, tcp, qq, 0.0, (), palm_only=True)
                and P._sweep_clear(world, pre, qq, tcp, qq, w_open, (mov,))):
            chosen = (tcp, qq, w_open, pre)
            break
    if chosen is None:
        return None
    tcp, qq, w_open, pre = chosen
    g.open(width=w_open, wait=0.3)
    if not P._travel(g, world, pre, qq, w_open, (mov,)):
        return None
    g.move_to(tcp, qq, speed=0.03)
    if not P.grip(g, world, force=15.0):
        g.open(width=w_open, wait=0.3)
        P._retreat(g)
        return None
    s = 1.0 if target > jg.value() else -1.0
    s_body = s * jg.sign
    pB, qB = world.pose(mov)
    a_tcp = P._rot(P._conj(qB), P._sub(tcp, pB))
    a_q = P._qmul(P._conj(qB), qq)
    last_v, stall, n = jg.value(), 0, 0
    while world.t - t0 < max_sim_s:
        v = jg.value()
        if abs(target - v) <= tol or (target - v) * s < 0:
            break
        axis, pivot = jg.axis_w()
        pB, qB = world.pose(mov)
        c, cq = P._add(pB, P._rot(qB, a_tcp)), P._qmul(qB, a_q)
        ang = s_body * min(step, abs(target - v))
        c2, q2 = P._rot_about(c, axis, ang, pivot), P._qmul(P._aa(axis, ang), cq)
        if not P._clear(world, c2, q2, 0.0, (), palm_only=True):
            g.open(width=w_open, wait=0.3)
            P._retreat(g, 0.04)
            return P._res(world, t0, "stalled", f"pinch carry: palm would touch at {v:.4f}", value=round(v, 4),
                          mode="width_pinch", blocked=True)
        g.move_to(c2, q2, speed=speed)
        n += 1
        why = guard.check()
        if why:
            g.open(width=w_open, wait=0.3)
            P._retreat(g)
            return P._res(world, t0, "guard:" + why, f"pinch carry at {v:.4f}", value=round(jg.value(), 4))
        v2 = jg.value()
        stall = stall + 1 if abs(v2 - last_v) < 0.2 * step else 0
        if stall >= 4:
            g.open(width=w_open, wait=0.3)
            P._retreat(g)
            return P._res(world, t0, "stalled", f"pinch carry: joint stopped at {v2:.4f}", value=round(v2, 4),
                          mode="width_pinch")
        last_v = v2
    v = jg.value()
    g.open(width=w_open, wait=0.3)
    P._retreat(g)
    ok = abs(target - v) <= tol or (target - v) * s < 0
    return P._res(world, t0, "engaged" if ok else "stalled", f"pinch carry: joint at {v:.4f} (target {target:.4f})",
                  value=round(v, 4), mode="width_pinch", steps=n)


# -------------------------------------------------------------------------------------------------- screw / knob
TWIST_TILTS_DEG = (0.0, 3.0, 3.5, 4.0, 4.5, 5.0, 6.0, 8.0, 10.0)
TWIST_AZIMUTHS = 36              # 10 deg: the clear window can be narrow (019fd5fb screw_01: +-6 deg at 3.5-4.5 deg tilt)
TWIST_SINK_M = 0.0004           # the pads' plane is checked this far below its head contact (press compliance 0.2 mm
                                # seen + 0.2 mm clearance): nothing but the screw may stand above it, at any twist angle
TWIST_PAD_MARGIN = 0.0005       # lateral pad margin for that check
TWIST_FORCE_MAX = 25.0          # N; 019fd5fb: at 40 N the pads sink through the 0.1 g head and the finger hits the
                                # countertop (180 N, finger_force guard); 30 N was still clean
TWIST_FORCE_MAX_THREADED = 16.0  # N; fix3: a threaded head pressed with 25 N sank 1.7 mm through the soft gear
                                # and the pads reached the countertop (guard); 10-16.5 N was clean
TWIST_SEATED_GIVEUP = 8         # steps at TWIST_FORCE_MAX on a still-seated head -> needs_tool (crack torque too high)
TWIST_SWEEP_N = 24              # palm clearance samples over one full turn of the fingertip twist
TWIST_CHECK_STEPS = 4           # adapt the press every this many steps


def _twist_axis_ok(world, sc, geo, n, c, rise):
    """Closed pads, finger axis n, their tips plane through c + n*(rise - TWIST_SINK_M), turned about n through c in
    30 deg steps: True if nothing but the screw overlaps them at any angle (only the head carries the press)."""
    P, G = _P(), _G()
    Y0 = P._norm(P._cross(n, geo.e1))
    q0 = _quat_cols(P._cross(Y0, n), Y0, n)
    tcp0 = P._add(c, P._mul(n, 0.015 + rise - TWIST_SINK_M))
    half = (G.PAD_HALF[0] + TWIST_PAD_MARGIN, G.PAD_HALF[1] + TWIST_PAD_MARGIN, G.PAD_HALF[2])
    ign = ("/World/Doab", sc.b)
    for k in range(12):
        q = P._qmul(P._aa(n, k * math.pi / 6), q0)
        for sg in (1.0, -1.0):
            ctr = P._add(tcp0, P._rot(q, (0.0, sg * G.PAD_HALF[1], G.PAD_CENTER_Z)))
            if world.overlap(ctr, half, q, ignore=ign):
                return None
    return q0


def _twist_pose(world, sc, geo):
    """Finger axis for the fingertip twist: the screw axis if the closed pads (22 x 24 mm) clear the part at every
    twist angle; else the smallest tilt (TWIST_TILTS_DEG x TWIST_AZIMUTHS) whose pad plane, resting on the head's top edge,
    clears it all the way round (019fd5fb screw_01: the phone's rim wall 3 mm from the head stands 0.2 mm below the
    head top and took ~10 N of the 10 N press, the head ~0.1 N). Returns (n, q0, tilt_deg) or None."""
    P = _P()
    ax = geo.axis
    c = geo.head
    rc = geo.r * math.sqrt(2.0)           # head corner (square / hex hulls): the edge that touches a tilted plane
    for tdeg in TWIST_TILTS_DEG:
        t = math.radians(tdeg)
        azs = [0.0] if tdeg == 0.0 else [2 * math.pi * k / TWIST_AZIMUTHS for k in range(TWIST_AZIMUTHS)]
        for az in azs:
            d = P._add(P._mul(geo.e1, math.cos(az)), P._mul(geo.e2, math.sin(az)))
            n = P._norm(P._add(P._mul(ax, math.cos(t)), P._mul(d, math.sin(t))))
            rise = rc * math.sin(t)          # the head's corner stands this far above the plane through c
            q0 = _twist_axis_ok(world, sc, geo, n, c, rise)
            if q0 is not None:
                return n, q0, tdeg, rc
    return None


def _ang_about(qa, qb, ax):
    """Signed rotation (rad, -pi..pi) of qb relative to qa about world axis ax."""
    P = _P()
    d = P._qmul(qb, P._conj(qa))
    if d[3] < 0:
        d = tuple(-v for v in d)
    return 2 * math.atan2(P._dot(d[:3], ax), d[3])


def _twist_log(rec):
    fn = os.environ.get("MECH_TWIST_LOG")
    if fn:
        import json
        with open(fn, "a") as f:
            f.write(json.dumps(rec) + "\n")


_TWIST_NEEDS_TOOL = {}           # (id(world), screw) -> reason: a needs_tool verdict holds for the rest of the episode


def screw_twist(g, world, screw, until, force=10.0, step_deg=15.0, max_turns=8.0, max_sim_s=150.0):
    """Sticky needs_tool wrapper around _screw_twist: once the fingertip twist has said needs_tool for a screw, later
    calls in the same episode (template retries) do not twist it again -- 706f g0: t1 said needs_tool, the g0_tmpl1
    retry twisted the same screw again, the palm hit support_ring at 210 deg and the screw read loose."""
    key = (id(world), screw)
    if key in _TWIST_NEEDS_TOOL:
        sc = _P().find_screw(world, screw)
        return _P()._res(world, world.t, "needs_tool", f"fingertip twist: earlier in this episode: {_TWIST_NEEDS_TOOL[key]}",
                         state=sc.state, sticky=True)
    r = _screw_twist(g, world, screw, until, force=force, step_deg=step_deg, max_turns=max_turns, max_sim_s=max_sim_s)
    if r.get("status") == "needs_tool":
        _TWIST_NEEDS_TOOL[key] = str(r.get("reason", ""))[:200]
    return r


def _screw_twist(g, world, screw, until, force=10.0, step_deg=15.0, max_turns=8.0, max_sim_s=150.0):
    """Fingertip friction twist for heads that cannot be pinched (flush heads, 0.8 mm proud phone screws): the
    closed pads press on the head with a force-limited press (harness g.press, `force` N) and the gripper turns about
    the finger axis through the head-top centre in `step_deg` steps, re-pressing every step so the pads follow the head
    as it rises or sinks along the pitch. Direction from the target: loosening for threaded/loose, tightening for
    seated. Contact only (friction); the runtime cracks / unthreads / seats from the head's own motion.

    Only the head may carry the press (L2g 2026-11-14): the finger axis is tilted (a few degrees, away from what
    stands near the head's height) when flat pads would also rest on the part -- 019fd5fb screw_01: the phone rim
    0.2 mm below the head top took the whole press, the head ~0.1 N, and the twist dragged the phone instead. Every
    TWIST_CHECK_STEPS steps the head's turn relative to the part is measured: a seated head that has not cracked gets
    more press (to TWIST_FORCE_MAX: the crack needs ~break torque / head radius); a threaded head that does not follow
    the pads gets more press, one that turns but does not rise (pushed down through the thread) gets less.
    Validated 2026-11-13: 019fd5fb screw_08 seated -> threaded at 10 N within 10 deg, no guard violation."""
    P = _P()
    t0 = world.t
    sc = P.find_screw(world, screw)
    if sc.state == until:
        return P._res(world, t0, "engaged", f"already {until}", state=sc.state)
    geo = P._ScrewGeo(world, sc)
    ax = geo.axis
    ts = sc.tight_sign or -1.0
    sgn = ts if until == "seated" else -ts                     # twist sign about +axis
    guard = P._Guard(g, world)
    tp = _twist_pose(world, sc, geo)
    tilt = 0.0
    if tp is None:   # nothing clears all the way round: the old straight pose (pads may share the press)
        Z = ax
        Y0 = geo.e1
        q0 = _quat_cols(P._cross(Y0, Z), Y0, Z)
    else:
        Z, q0, tilt, _rc = tp
    tip0 = geo.head
    g.close(force=5, wait=0.4)
    if not P._travel(g, world, P._add(tip0, P._mul(Z, 0.015 + 0.03)), q0, 0.0, (sc.b, sc.a)):
        return P._res(world, t0, "no_engage", "no clear path above the head for a fingertip twist", state=sc.state)
    if not P._clear(world, P._add(tip0, P._mul(Z, 0.016)), q0, 0.0, (sc.b,), palm_only=True):
        return P._res(world, t0, "no_engage", "palm would touch the scene at the twist pose", state=sc.state)
    # the twist turns the whole hand about Z: the palm must clear the scene at every angle, not just the start
    # (706f g0 retry: start pose clear, palm hit support_ring at 210 deg). Blocked -> the hand cannot turn it.
    p_sw = P._add(tip0, P._mul(Z, 0.016))
    for k in range(1, TWIST_SWEEP_N):
        a_k = sgn * 2 * math.pi * k / TWIST_SWEEP_N
        if not P._clear(world, p_sw, P._qmul(P._aa(Z, a_k), q0), 0.0, (sc.b,), palm_only=True):
            return P._res(world, t0, "needs_tool", f"fingertip twist: palm would touch the scene at "
                          f"{math.degrees(a_k):.0f} deg of the turn (no palm-clear twist)", state=sc.state, tilt=tilt)
    g.move_to(P._add(tip0, P._mul(Z, 0.015 + 0.002)), q0, speed=0.02)
    ang, n = 0.0, 0
    states = [sc.state]
    step = math.radians(step_deg)
    F = float(force)
    qA0 = world.pose(sc.a)[1]
    qB_prev, qA_prev = world.pose(sc.b)[1], qA0
    rel_turn = 0.0                                             # head turn relative to the part, in the twist sense
    win_turn, win_ax0 = 0.0, float(sc.last.get("axial_m", 0.0) or 0.0)
    adapt = []
    at_cap = 0
    while world.t - t0 < max_sim_s and abs(ang) < max_turns * 2 * math.pi:
        if n and g.contact_force() > 1.2 * F:
            # the press regulator cannot back off past its start: a head that rose into the held pads (or a lower
            # press) would leave it over-pressing until its 4 s timeout every step -> start from a lighter touch
            g.move_to(P._add(g.target_pos, P._mul(Z, 0.0003)), g.target_quat, speed=0.004)
        g.press(P._mul(Z, -1.0), F, max_travel=0.004, speed=0.004)
        world.wait(0.1)
        rel = P._sub(g.target_pos, tip0)
        axial = P._dot(rel, Z)
        rel = P._sub(rel, P._mul(Z, axial))                    # lateral offset from the twist axis (keep it)
        ang += sgn * step
        q = P._qmul(P._aa(Z, ang), q0)
        p_new = P._add(tip0, P._add(P._mul(Z, axial), P._rot(P._aa(Z, sgn * step), rel)))
        g.move_to(p_new, q, speed=0.005)
        n += 1
        why = guard.check()
        if why:
            p_ = g.target_pos
            g.move_to(P._add(p_, P._mul(Z, 0.03)), g.target_quat, speed=0.02)
            return P._res(world, t0, "guard:" + why, f"fingertip twist at {math.degrees(ang):.0f} deg",
                          state=sc.state)
        qB, qA = world.pose(sc.b)[1], world.pose(sc.a)[1]
        d_rel = sgn * (_ang_about(qB_prev, qB, ax) - _ang_about(qA_prev, qA, ax))
        qB_prev, qA_prev = qB, qA
        rel_turn += d_rel
        win_turn += d_rel
        _twist_log({"n": n, "t": round(world.t, 3), "cmd_deg": round(math.degrees(ang), 1),
                    "rel_deg": round(math.degrees(rel_turn), 1), "part_deg": round(math.degrees(_ang_about(qA0, qA, ax)), 1),
                    "state": sc.state, "axial_mm": round(1000 * float(sc.last.get("axial_m", 0.0) or 0.0), 3),
                    "F": F, "F_now": round(g.contact_force(), 2), "tilt": tilt})
        if sc.state != states[-1]:
            states.append(sc.state)
            if states[-1] == "threaded" and states[-2] == "seated":
                F = min(float(force), TWIST_FORCE_MAX_THREADED)  # cracked: back to the working press
            win_turn, win_ax0 = 0.0, float(sc.last.get("axial_m", 0.0) or 0.0)
        if sc.state == until:
            break
        if sc.state == "seated" and until != "seated" and F >= TWIST_FORCE_MAX:
            at_cap += 1
            if at_cap >= TWIST_SEATED_GIVEUP:
                p_ = g.target_pos
                g.move_to(P._add(p_, P._mul(Z, 0.03)), g.target_quat, speed=0.02)
                return P._res(world, t0, "needs_tool",
                              f"fingertip twist: head still seated after {math.degrees(ang):.0f} deg, "
                              f"{at_cap} steps at {F:.0f} N (crack torque beyond fingertip friction)",
                              state=sc.state, steps=n, tilt=tilt, adapt=adapt[:12])
        if n % TWIST_CHECK_STEPS == 0:
            cmd = TWIST_CHECK_STEPS * step
            ax_now = float(sc.last.get("axial_m", 0.0) or 0.0)
            if sc.state == "seated" and until != "seated":
                F2 = min(TWIST_FORCE_MAX, F + 10.0)            # not cracked yet: press harder
            elif sc.state == "threaded" and win_turn < 0.3 * cmd:
                F2 = min(TWIST_FORCE_MAX_THREADED, F * 1.5)    # pads slip on the head
            elif sc.state == "threaded" and until != "seated" and \
                    (ax_now - win_ax0) < 0.3 * sc.pitch * win_turn / (2 * math.pi):
                F2 = max(3.0, F * 0.7)                         # turns but does not rise: pressed down the thread
            else:
                F2 = F
            if F2 != F:
                adapt.append((n, round(F2, 1)))
                F = F2
            win_turn, win_ax0 = 0.0, ax_now
        geo.update()
        tip0 = P._add(geo.line, P._mul(ax, geo.top))               # follow the head along the axis
    p_ = g.target_pos
    g.move_to(P._add(p_, P._mul(Z, 0.03)), g.target_quat, speed=0.02)
    ok = sc.state == until
    return P._res(world, t0, "engaged" if ok else "stalled",
                  f"fingertip twist {math.degrees(ang):.0f} deg (head {math.degrees(rel_turn):.0f} deg) at "
                  f"tilt {tilt:.0f} deg, press {force:.0f}->{F:.0f} N: states {states}",
                  state=sc.state, steps=n, adapt=adapt[:12])


# -------------------------------------------------------------------------------------------------- flat parts
def slide_to_edge(g, world, obj, overhang=0.015, force=8.0, step=0.01, max_travel=0.4):
    """Make a flat part (sheet, card, membrane) graspable: press a closed fingertip on it (force-limited g.press,
    friction) and drag it across its support until it overhangs the support's nearest edge by `overhang` m, then lift
    off. A person does this to pick up a card lying flat. Contact only. The support is the body under the part's
    centre (overlap query); its world AABB gives the edges. Follows the part each step (re-presses at its current
    back half); stops `stalled` if the part does not follow the finger."""
    import numpy as np
    P = _P()
    t0 = world.t
    path = world.paths.get(obj, obj)
    pts = np.asarray(world.points(obj))
    lo, hi = pts.min(0), pts.max(0)
    ctr = 0.5 * (lo + hi)
    hits = world.overlap((float(ctr[0]), float(ctr[1]), float(lo[2]) - 0.003), (0.004, 0.004, 0.002),
                         ignore=("/World/Doab", path))
    if not hits:
        return P._res(world, t0, "no_engage", f"{obj}: nothing under it to slide on")
    sup = hits[0]
    # the support's body/prim with the largest footprint among the hits (a desk, not a key cap)
    best = None
    for h in hits:
        try:
            slo, shi = world_aabb(world, h)       # the collider's own world bound (not its body's pose + self bound)
        except Exception:  # noqa: BLE001
            continue
        area = (shi[0] - slo[0]) * (shi[1] - slo[1])
        if best is None or area > best[0]:
            best = (area, h, slo, shi)
    if best is None:
        return P._res(world, t0, "no_engage", f"{obj}: support {sup} has no bounds")
    _, sup, slo, shi = best
    # nearest support edge from the part (xy): travel needed so the part's far side passes the edge by `overhang`
    cands = []
    for ax, sgn, edge in ((0, 1, shi[0]), (0, -1, slo[0]), (1, 1, shi[1]), (1, -1, slo[1])):
        far = hi[ax] if sgn > 0 else lo[ax]
        need = sgn * (edge - far) + overhang
        cands.append((need, ax, sgn))
    # only a FREE edge helps: nothing may continue the surface past it, where the overhang and the lower pad go
    # (019fea70: the table's y- edge abuts robot_mount at the same height; the membrane slid onto the mount, no pad
    # room). Probe the band 2..35 mm under the top, from the edge out to overhang + 2 cm, across the part's middle.
    # The edge counts as free when a 40 mm window of it inside the part's span is clear (019fea70 run5: the y- edge is
    # blocked by robot_mount only for x < 0.53, the part spans past it; probing the part's middle only rejected it and
    # sent the slide 0.35 m to the x+ edge, which used up the routine budget). The pinch aims at the drooping edge.
    ztop = float(shi[2])
    free = []
    for need_, ax_, sgn_ in cands:
        o_ = 1 - ax_
        edge_ = shi[ax_] if sgn_ > 0 else slo[ax_]
        for fr in (0.5, 0.3, 0.7, 0.15, 0.85):
            c_ = [0.0, 0.0, ztop - 0.0185]
            c_[ax_] = float(edge_) + sgn_ * (0.5 * (overhang + 0.02) + 0.002)
            c_[o_] = float(lo[o_] + fr * (hi[o_] - lo[o_]))
            h_ = [0.0, 0.0, 0.0165]
            h_[ax_] = 0.5 * (overhang + 0.02)
            h_[o_] = 0.02
            if not world.overlap(tuple(c_), tuple(h_), ignore=("/World/Doab", path)):
                free.append((need_, ax_, sgn_))
                break
    need, ax, sgn = min(free or cands)
    if need > max_travel:
        return P._res(world, t0, "no_engage", f"{obj}: nearest edge of {sup.split('/')[-1]} is {need:.3f} m away")
    e = [0.0, 0.0, 0.0]
    e[ax] = float(sgn)
    e = tuple(e)
    guard = P._Guard(g, world)
    q = (0.0, 0.0, 0.0, 1.0) if ax == 0 else _G().yaw_quat(90.0)
    g.close(force=5, wait=0.3)
    moved, n = 0.0, 0
    weak = 0
    lead0 = None
    # a thin sheet (film, membrane: < 3 mm thick) buckles when pushed from behind: drag it from its LEADING part
    # (tension carries the rest along) and, after one stalled long stroke, retry in short 1 cm strokes before giving
    # up (019fea70 released bundle: membrane pushed from the back half followed 6.0 mm of a 25 mm stroke).
    sheet = float(hi[2] - lo[2]) < 0.003
    edge_sel = float(shi[ax] if sgn > 0 else slo[ax])

    def _lead(p):
        # how far the sheet's leading edge has gone, measured ALONG the sheet: past the support edge a floppy sheet
        # droops, so its xy extent stops growing (019fea70 *_165f82dg: lead stalled 3 mm past the table edge at 168 of
        # 180 mm); count the drop below the support top as length too (97th percentile, in slide coordinates)
        s_ = sgn * (p[:, ax] - edge_sel)
        s_ = np.where(s_ > 0, s_ + np.clip(ztop - p[:, 2], 0.0, None), s_)
        return float(np.percentile(s_, 97))
    short = False
    t_cap = max(60.0, 30.0 + 1000.0 * need)   # ~1 mm/s on a sheet (019fea70 membrane: 62 mm in 60 s)
    while moved < need - 1e-4 and world.t - t0 < t_cap:
        pts = np.asarray(world.points(obj))
        lo, hi = pts.min(0), pts.max(0)
        ctr = 0.5 * (lo + hi)
        back = [float(ctr[0]), float(ctr[1])]
        if sheet:
            # finger 1/4 of the length (>= 3 cm) behind the leading edge
            lead = float(hi[ax] if sgn > 0 else lo[ax])
            back[ax] = lead - sgn * max(0.03, 0.25 * float(hi[ax] - lo[ax]))
        else:
            # finger on the back half (opposite the edge), 1/4 of the part's length from its centre
            back[ax] -= sgn * 0.25 * float(hi[ax] - lo[ax])
        top = float(pts[np.linalg.norm(pts[:, :2] - np.array(back), axis=1) < 0.01][:, 2].max()) if \
            (np.linalg.norm(pts[:, :2] - np.array(back), axis=1) < 0.01).any() else float(hi[2])
        tcp = (back[0], back[1], top + 0.015 + 0.004)
        if n == 0:
            if not P._travel(g, world, (tcp[0], tcp[1], tcp[2] + 0.04), q, 0.0, (path,)):
                return P._res(world, t0, "no_engage", f"{obj}: no clear path above the part")
        g.move_to(tcp, q, speed=0.02)
        g.press((0.0, 0.0, -1.0), float(force), max_travel=0.008, speed=0.004)
        world.wait(0.1)
        c0 = ctr.copy()
        # a stretching sheet's centre lags its leading edge: measure the edge that must reach the overhang
        # (97th/3rd percentile along the slide axis, robust to single points)
        l0 = _lead(pts) if sheet else float(np.percentile(pts[:, ax], 97 if sgn > 0 else 3))
        if lead0 is None:
            lead0 = l0
        # longer drags while the edge is far (each re-press costs ~2 s of sim time), 1 cm near it
        d = min(step * (2.5 if (need - moved > 0.06 and not short) else 1.0), need - moved)
        if sheet:
            # a sheet creeps ~half the finger travel near the edge: never drag it less than 1 cm (the lead is
            # measured, so overshooting the finger is harmless; 019fea70: a 7 mm last stroke moved it 1.6 mm)
            d = max(d, step)
        p_ = g.target_pos
        g.move_to((p_[0] + e[0] * d, p_[1] + e[1] * d, p_[2]), q, speed=0.01)
        world.wait(0.1)
        pts2 = np.asarray(world.points(obj))
        c1 = 0.5 * (pts2.min(0) + pts2.max(0))
        if sheet:
            l1 = _lead(pts2)
            follow = l1 - l0
            moved = max(moved, l1 - lead0)
            print(f"[routine] slide_to_edge {obj}: stroke {n} {d * 1000:.0f} mm, lead {follow * 1000:.1f} mm, "
                  f"centre {float((c1 - c0)[ax] * sgn) * 1000:.1f} mm, total {moved * 1000:.1f} mm", flush=True)
        else:
            follow = float((c1 - c0)[ax] * sgn)
            moved += max(0.0, follow)
        n += 1
        why = guard.check()
        if why:
            P._retreat(g, 0.04)
            return P._res(world, t0, "guard:" + why, f"sliding {obj} after {moved:.3f} m")
        if follow < 0.3 * d and sheet and not short and d > step + 1e-6:
            short = True
            print(f"[routine] slide_to_edge {obj}: sheet followed {follow * 1000:.1f} mm of {d * 1000:.0f}, "
                  f"retrying in {step * 1000:.0f} mm strokes", flush=True)
            p_ = g.target_pos
            g.move_to((p_[0], p_[1], p_[2] + 0.01), q, speed=0.02)
            continue
        weak = weak + 1 if follow < 0.3 * d else 0
        if sheet and 0 < weak < 3:
            # a sheet creeps unevenly: give up only after 3 weak strokes in a row (also when the long-stroke phase
            # ended by distance, not by a stall: 019fea70 stalled at 175 of 180 mm on one weak stroke)
            p_ = g.target_pos
            g.move_to((p_[0], p_[1], p_[2] + 0.01), q, speed=0.02)
            continue
        if follow < 0.3 * d:
            p_ = g.target_pos
            g.move_to((p_[0], p_[1], p_[2] + 0.03), q, speed=0.02)
            return P._res(world, t0, "stalled", f"{obj} does not follow the finger (moved {follow * 1000:.1f} mm of "
                          f"{d * 1000:.0f}); slid {moved:.3f} of {need:.3f} m", moved=round(moved, 4))
        p_ = g.target_pos
        g.move_to((p_[0], p_[1], p_[2] + 0.01), q, speed=0.02)    # lift off before re-placing the finger
    p_ = g.target_pos
    g.move_to((p_[0], p_[1], p_[2] + 0.04), q, speed=0.03)
    ok = moved >= need - 0.003
    return P._res(world, t0, "engaged" if ok else "stalled",
                  f"slid {obj} {moved:.3f} m toward the {['x', 'y'][ax]}{'+' if sgn > 0 else '-'} edge of "
                  f"{sup.split('/')[-1]} (overhang target {overhang:.3f} m)", moved=round(moved, 4), steps=n)


def slide_to(g, world, obj, target, within, force=8.0, step=0.01, margin=0.012):
    """Bring a flat part lying on its support (sheet, film, membrane, card) to within `within` m (centre to centre,
    xy) of `target` by dragging it across the support with a closed fingertip: force-limited press (harness g.press,
    friction) on the part's LEADING quarter (a thin sheet buckles when pushed from behind; tension carries the rest),
    strokes along the straight line to a goal centre, lift off, re-place, repeat. A person slides a sheet of film
    across a desk this way instead of lifting it. Contact only; the part never leaves its support.
    The goal centre is the clear spot (the part's footprint, current yaw, probed just above the support top; nothing
    else may be there) nearest the part with centre distance <= within - margin to the target; the straight sweep
    to it must be clear as well (019fea70: membrane 0.49 m from keyboard_base, check <= 0.18; slide_to_edge + edge
    pinch stalled at the table edge where the film droops)."""
    import math
    import numpy as np
    P = _P()
    t0 = world.t
    path = world.paths.get(obj, obj)
    pts = np.asarray(world.points(obj))
    lo, hi = pts.min(0), pts.max(0)
    if float(hi[2] - lo[2]) > 0.01:
        return P._res(world, t0, "no_engage", f"{obj}: not lying flat (z spread {float(hi[2] - lo[2]) * 1000:.1f} mm)")
    tlo, thi = _pts_box(world, target)
    tc = 0.5 * (np.array(tlo[:2]) + np.array(thi[:2]))
    c0 = 0.5 * (lo[:2] + hi[:2])
    half = 0.5 * (hi[:2] - lo[:2]) + 0.004
    zp = float(hi[2]) + 0.0045     # probe band 1.5..7.5 mm above the part's top: the support itself is not hit
    ign = ("/World/Doab", path)

    def _clear(c):
        return not world.overlap((float(c[0]), float(c[1]), zp), (float(half[0]), float(half[1]), 0.003), ignore=ign)

    r_goal = float(within) - float(margin)
    if float(np.linalg.norm(c0 - tc)) <= r_goal:
        return P._res(world, t0, "engaged", f"{obj} already within {within:.3f} m of {target}", moved=0.0)
    best = None
    for rr in np.linspace(0.0, r_goal, 7):
        for a in np.radians(np.arange(0.0, 360.0, 10.0)):
            c = tc + rr * np.array([math.cos(a), math.sin(a)])
            dist = float(np.linalg.norm(c - c0))
            if best is not None and dist >= best[0]:
                continue
            if not _clear(c):
                continue
            n_ = max(2, int(dist / 0.03))
            if all(_clear(c0 + (c - c0) * k / n_) for k in range(1, n_)):
                best = (dist, c)
    if best is None:
        return P._res(world, t0, "no_engage", f"{obj}: no clear spot within {within:.3f} m of {target} reachable by a "
                      f"straight slide")
    need, goal = best
    u = (goal - c0) / max(need, 1e-9)
    vlat = np.array([-u[1], u[0]])
    yaw = math.degrees(math.atan2(u[1], u[0]))
    q = _G().yaw_quat(yaw)
    print(f"[routine] slide_to {obj}: centre {np.round(c0, 4).tolist()} -> goal {np.round(goal, 4).tolist()} "
          f"({need * 1000:.0f} mm, yaw {yaw:.0f} deg), {target} centre {np.round(tc, 4).tolist()}", flush=True)
    guard = P._Guard(g, world)
    g.close(force=5, wait=0.3)
    n, weak = 0, 0
    t_cap = max(60.0, 30.0 + 1000.0 * need)
    ok = False
    retarget = 0
    while world.t - t0 < t_cap:
        pts = np.asarray(world.points(obj))
        lo, hi = pts.min(0), pts.max(0)
        c = 0.5 * (lo[:2] + hi[:2])
        if float(np.linalg.norm(c - tc)) <= r_goal:
            ok = True
            break
        # closed loop: re-aim every stroke at the goal from the MEASURED centre (019fea70: the film drifted
        # sideways while dragged along a fixed line, reached the goal along the line but ended 0.203 m off)
        rem = float(np.linalg.norm(goal - c))
        if rem <= 0.004:
            # at the goal but still out (the sheet changed shape): step the goal toward the target, if clear
            dt_ = float(np.linalg.norm(tc - c))
            ng = c + (tc - c) * min(1.0, (dt_ - r_goal + 0.004) / max(dt_, 1e-9))
            n_ = max(2, int(float(np.linalg.norm(ng - c)) / 0.03))
            if retarget >= 3 or not _clear(ng) or not all(_clear(c + (ng - c) * k / n_) for k in range(1, n_)):
                break
            retarget += 1
            goal = ng
            rem = float(np.linalg.norm(goal - c))
            print(f"[routine] slide_to {obj}: retarget {retarget}: goal {np.round(goal, 4).tolist()} "
                  f"({rem * 1000:.0f} mm)", flush=True)
        u = (goal - c) / max(rem, 1e-9)
        vlat = np.array([-u[1], u[0]])
        s = pts[:, :2] @ u
        w = pts[:, :2] @ vlat
        lead = float(np.percentile(s, 97))
        span = float(np.percentile(s, 97) - np.percentile(s, 3))
        sf = lead - max(0.03, 0.25 * span)
        wf = float(np.median(w))
        back = sf * u + wf * vlat
        near = np.linalg.norm(pts[:, :2] - back, axis=1) < 0.01
        top = float(pts[near][:, 2].max()) if near.any() else float(hi[2])
        tcp = (float(back[0]), float(back[1]), top + 0.015 + 0.004)
        if n == 0:
            if not P._travel(g, world, (tcp[0], tcp[1], tcp[2] + 0.04), q, 0.0, (path,)):
                return P._res(world, t0, "no_engage", f"{obj}: no clear path above the part")
        g.move_to(tcp, q, speed=0.02)
        g.press((0.0, 0.0, -1.0), float(force), max_travel=0.008, speed=0.004)
        world.wait(0.1)
        d = max(step, min(step * 2.5, rem))
        p_ = g.target_pos
        g.move_to((p_[0] + u[0] * d, p_[1] + u[1] * d, p_[2]), q, speed=0.01)
        world.wait(0.1)
        pts2 = np.asarray(world.points(obj))
        c2 = 0.5 * (pts2.min(0)[:2] + pts2.max(0)[:2])
        follow = float(np.dot(c2 - c, u))
        print(f"[routine] slide_to {obj}: stroke {n} {d * 1000:.0f} mm, centre {follow * 1000:.1f} mm, "
              f"side {float(np.dot(c2 - c, vlat)) * 1000:.1f} mm, to goal {float(np.linalg.norm(goal - c2)) * 1000:.0f} "
              f"mm, to {target} {float(np.linalg.norm(c2 - tc)):.3f} m", flush=True)
        n += 1
        why = guard.check()
        if why:
            P._retreat(g, 0.04)
            return P._res(world, t0, "guard:" + why, f"sliding {obj} toward {target} after {n} strokes")
        weak = weak + 1 if follow < 0.3 * d else 0
        p_ = g.target_pos
        g.move_to((p_[0], p_[1], p_[2] + 0.01), q, speed=0.02)    # lift off before re-placing the finger
        if weak >= 3:
            break
    p_ = g.target_pos
    g.move_to((p_[0], p_[1], p_[2] + 0.04), q, speed=0.03)
    pts = np.asarray(world.points(obj))
    c = 0.5 * (pts.min(0)[:2] + pts.max(0)[:2])
    dfin = float(np.linalg.norm(c - tc))
    ok = ok or dfin <= float(within) - 0.004
    return P._res(world, t0, "engaged" if ok else "stalled",
                  f"slid {obj} to {dfin:.3f} m of {target} (within {within:.3f}; {n} strokes"
                  f"{', stalled: does not follow the finger' if weak >= 3 else ''})", moved=round(dfin, 4), steps=n)

# ---- helpers for fence_scoop (from the edge_push lineage d5456995/efdae8dc; L2g port 2026-11-14)
def world_aabb(world, path):
    """World AABB of any prim (a collider prim's own transform and scale included). world.bbox(<collider path>)
    combines the collider's self-relative bound with its BODY pose, which drops the collider's local offset/scale
    (019fea70: the desk's extent came out wrong)."""
    from pxr import Usd, UsdGeom
    prim = world._stage.GetPrimAtPath(world.paths.get(path, path))
    cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.guide])
    r = cache.ComputeWorldBound(prim).ComputeAlignedRange()
    return tuple(r.GetMin()), tuple(r.GetMax())


# -------------------------------------------------------------------------------------------------- edge push
def _support_under(world, path, lo, hi):
    """Largest-footprint collider under the part's centre (desk, counter), with its world AABB, or None."""
    ctr = (0.5 * (lo[0] + hi[0]), 0.5 * (lo[1] + hi[1]))
    hits = world.overlap((ctr[0], ctr[1], float(lo[2]) - 0.003), (0.004, 0.004, 0.002), ignore=("/World/Doab", path))
    best = None
    for h in hits or ():
        try:
            slo, shi = world_aabb(world, h)
        except Exception:  # noqa: BLE001
            continue
        area = (shi[0] - slo[0]) * (shi[1] - slo[1])
        if best is None or area > best[0]:
            best = (area, h, slo, shi)
    return best


def _pts_box(world, obj):
    """Current simulated world AABB of a part from its collision points (lo, hi)."""
    import numpy as np
    pts = np.asarray(world.points(obj))
    return tuple(float(v) for v in pts.min(0)), tuple(float(v) for v in pts.max(0))




# -------------------------------------------------------------------------------------------------- fence scoop
# Thin rigid shard lying flat in a cluster (EM1-0114 fragment_01: 23 x 18 x 1.8 mm, 0.3 g): no top-down grasp (the
# lower pad would be in the table) and no room for an edge push. One gripper, both pads used:
#   A (left pad)  = the FENCE: stood upright beside the shard on the side with free room, its outer bottom corner on
#                   the table, its inner face `gap` beyond the shard's leading point;
#   B (right pad) = the PRESSER: its inner bottom edge pressed on the shard's top (force-regulated, ~f_press N).
# The gripper is rolled by beta (~2-4 deg) so A reaches the table while B sits 1.8 mm higher on the shard. Step 2 is
# the jaw closing itself: per 0.4 mm step the width shrinks and the TCP moves so A stays put and B drags the shard by
# friction (pad-shard mu 0.75 > shard-table 0.46) into the fence. Then the gripper turns about the shard's trailing
# bottom edge so the fence face lifts the leading end (tip-up against the fence; palm-clearance limited); a lift test
# shows whether that tilted A-end-face / B-top hold carries the part. Fallback (end_pinch): jaws at table height closed
# across the shard's length (fence pad as one jaw, pads may touch the table), lifted. Contact only, palm clear of the
# scene (checked with the harness margins), pads may touch only the shard and the table.
_FS_DIRS = (("-x", (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0)), ("+x", (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
            ("-y", (0.0, -1.0, 0.0), (1.0, 0.0, 0.0)), ("+y", (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)))
_TIP = 0.015          # TCP -> pad tip along the finger (PAD_HALF[2] - PAD_CENTER_Z)


def _fs_pose(e, l, lat, s_A, s_B, z_B, z_A):
    """Gripper (TCP, quat, width, roll deg) with A's inner bottom edge at s_A (along e), A's outer bottom corner at
    height z_A and B's inner bottom edge at (s_B, z_B); lateral coordinate `lat` along l. A = left finger (+Y)."""
    import numpy as np
    G = _G()
    th2 = 2 * G.PAD_HALF[1]
    H, D = z_B - z_A, s_A - s_B
    b = math.atan2(H, D + th2)
    for _ in range(12):
        w = D / math.cos(b)
        b = math.asin(max(-0.9, min(0.9, H / (w + th2))))
    w = D / math.cos(b)
    E, Z = np.asarray(e, float), np.array((0.0, 0.0, 1.0))
    u = math.cos(b) * E - math.sin(b) * Z
    n = math.sin(b) * E + math.cos(b) * Z
    q = _P()._quat_from_cols(tuple(np.cross(u, n)), tuple(u), tuple(n))
    T = s_B * E + lat * np.asarray(l, float) + z_B * Z + 0.5 * w * u + _TIP * n
    return tuple(float(v) for v in T), q, float(w), math.degrees(b)


def _pads(T, q, w):
    G = _G()
    return [(G._add(T, G._rot(q, (0.0, s * (w / 2 + G.PAD_HALF[1]), G.PAD_CENTER_Z))), tuple(G.PAD_HALF), q)
            for s in (1.0, -1.0)]


def _pads_free(world, T, q, w, ignore):
    """Exact pad boxes (no margins) clear of the scene except `ignore` (the shard, the table)."""
    for c, h, qq in _pads(T, q, w):
        if world.overlap(c, h, qq, ignore=("/World/Doab",) + tuple(ignore)):
            return False
    return True


def _pads_zmin(T, q, w):
    G = _G()
    z = 1e9
    for c, h, qq in _pads(T, q, w):
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    z = min(z, G._add(c, G._rot(qq, (sx * h[0], sy * h[1], sz * h[2])))[2])
    return z


def _fs_state(world, obj, e, l, dense=False):
    """Shard points, their coordinates along e / l, and its tilt (deg, plate normal from vertical). dense: the hull
    vertices plus points on all their chords (inside the convex hull), so a lateral window of the part finds its
    real boundary there, not just the vertices that happen to fall inside it."""
    import numpy as np
    pts = np.asarray(world.points(obj), float)
    c = pts.mean(0)
    _, _, vt = np.linalg.svd(pts - c, full_matrices=False)
    tilt = math.degrees(math.acos(min(1.0, abs(float(vt[2][2])))))
    if dense and len(pts) <= 200:
        i, j = np.triu_indices(len(pts), 1)
        A, B = pts[i], pts[j]
        pts = np.vstack([pts] + [A + t * (B - A) for t in (0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875)])
    return pts, pts @ np.asarray(e, float), pts @ np.asarray(l, float), tilt


def _fforce(world, g, side):
    fm = getattr(world._s, "finger_mon", None)
    lf = (getattr(fm, "last_forces", None) or {}) if fm is not None else {}
    return float(lf.get(f"{g.path}/finger_{side}", 0.0))


def _fs_plan(world, obj, path, sup, z_tab, top, gap, side, a_clear):
    """First fence/presser placement whose palm (harness margins) and pads (exact) are clear, with a clear vertical
    approach. Sides by the straightness of the shard's leading edge (lateral span within 3 mm of its leading point)."""
    import numpy as np
    P, G = _P(), _G()
    why = []
    dirs = []
    for name, e, l in _FS_DIRS:
        if side not in (None, "", "auto") and name != side:
            continue
        pts, s, lt, _ = _fs_state(world, obj, e, l, dense=True)
        lead = s >= s.max() - 0.003
        dirs.append((-float(np.ptp(lt[lead])) if lead.sum() > 1 else 0.0, name, e, l, s, lt))
    dirs.sort(key=lambda d: d[0])
    halfw = G.PAD_HALF[0] - 0.001
    for _st, name, e, l, s, lt in dirs:
        e_L = float(s.max())
        mid = 0.5 * float(lt.min() + lt.max())
        s_A = e_L + gap
        z_A = z_tab + a_clear
        nfail = {}
        for off in (0.0, 0.003, -0.003, 0.006, -0.006, 0.009, -0.009, 0.012, -0.012):
            lat = mid + off
            win = np.abs(lt - lat) <= halfw
            if win.sum() < 2 or float(s[win].max()) < e_L - 0.004:
                nfail["window"] = nfail.get("window", 0) + 1
                continue
            for inset in (0.007, 0.010, 0.004):
                s_B = float(s[win].min()) + inset
                if s_A - s_B < 0.006:
                    continue
                ok = True
                for dz in (0.002, -0.0008):
                    T, q, w, b = _fs_pose(e, l, lat, s_A, s_B, top + dz, z_A)
                    if not P._clear(world, T, q, w, (), palm_only=True):
                        nfail["palm"] = nfail.get("palm", 0) + 1
                        ok = False
                        break
                    if not _pads_free(world, T, q, w, (path, sup)) or _pads_zmin(T, q, w) < z_tab - 1e-4:
                        nfail["pads"] = nfail.get("pads", 0) + 1
                        ok = False
                        break
                if not ok:
                    continue
                T, q, w, b = _fs_pose(e, l, lat, s_A, s_B, top + 0.002, z_A)
                for h in (0.01, 0.025, 0.05):
                    Th = (T[0], T[1], T[2] + h)
                    if not (P._clear(world, Th, q, w, (), palm_only=True) and _pads_free(world, Th, q, w, (sup,))):
                        nfail["approach"] = nfail.get("approach", 0) + 1
                        ok = False
                        break
                if ok:
                    return dict(side=name, e=e, l=l, lat=lat, off=off, s_A=s_A, s_B=s_B, z_A=z_A, inset=inset,
                                w=w, beta=b), why
        why.append(f"{name}: {nfail}")
    return None, why


def _end_pinch(g, world, obj, path, sup, z_tab, prefer, force, lift, a_clear):
    """Jaws at table height across the shard's length (pads touching only table and shard), closed without pad creep
    and lifted `lift`. Returns (ok, info)."""
    import numpy as np
    P, G = _P(), _G()
    order = [d for d in _FS_DIRS if d[0] == prefer] + [d for d in _FS_DIRS if d[0] != prefer]
    halfw = G.PAD_HALF[0] - 0.001
    tried = []
    for name, e, l in order:
        pts, s, lt, _ = _fs_state(world, obj, e, l, dense=True)
        smax, smin = float(s.max()), float(s.min())
        L = smax - smin
        mid = 0.5 * float(lt.min() + lt.max())
        E, Lv, Z = np.asarray(e, float), np.asarray(l, float), np.array((0.0, 0.0, 1.0))
        q = P._quat_from_cols(tuple(np.cross(E, Z)), tuple(E), tuple(Z))
        w_open = L + 0.006
        for off in (0.0, 0.003, -0.003, 0.006, -0.006, 0.009, -0.009, 0.012, -0.012):
            lat = mid + off
            win = np.abs(lt - lat) <= halfw
            if win.sum() < 2:
                continue
            T = tuple(float(v) for v in 0.5 * (smax + smin) * E + lat * Lv + (z_tab + a_clear + _TIP) * Z)
            if not (P._clear(world, T, q, w_open, (), palm_only=True) and _pads_free(world, T, q, w_open, (sup,))):
                tried.append(f"{name}{off * 1000:+.0f}")
                continue
            ok = True
            for h in (0.01, 0.025, 0.05):
                Th = (T[0], T[1], T[2] + h)
                if not (P._clear(world, Th, q, w_open, (), palm_only=True) and _pads_free(world, Th, q, w_open, ())):
                    ok = False
                    break
            if not ok:
                tried.append(f"{name}{off * 1000:+.0f}^")
                continue
            g.open(width=w_open, wait=0.3)
            if not P._travel(g, world, (T[0], T[1], T[2] + 0.05), q, w_open, ignore=(path,)):
                tried.append(f"{name}{off * 1000:+.0f}:travel")
                continue
            g.move_to((T[0], T[1], T[2] + 0.008), q, speed=0.03)
            g.move_to(T, q, speed=0.008)
            world.wait(0.1)
            cs0 = getattr(G, "CLOSE_SPEED", None)
            if cs0:
                G.CLOSE_SPEED = min(cs0, 0.05)
            try:
                wc = P.grip(g, world, force=float(force))
            finally:
                if cs0:
                    G.CLOSE_SPEED = cs0
            if wc < 0.5 * L:
                g.open(width=w_open, wait=0.3)
                g.move_to((T[0], T[1], T[2] + 0.04), q, speed=0.03)
                return False, f"end pinch {name}: contact width {wc * 1000:.1f} mm of {L * 1000:.1f} (closed past it)"
            z0 = float(np.asarray(world.points(obj))[:, 2].min())
            g.move_to((T[0], T[1], T[2] + float(lift)), q, speed=0.015)
            world.wait(0.4)
            dz = float(np.asarray(world.points(obj))[:, 2].min()) - z0
            info = dict(side=name, lat_off=round(off, 4), contact_width=round(wc, 4), length=round(L, 4),
                        lift_dz=round(dz, 4), width=round(g.width(), 4))
            return dz > 0.6 * float(lift), info
    return False, f"end pinch: no clear pose ({tried[:12]})"


def fence_scoop(g, world, obj, side="auto", gap=0.003, a_clear=0.0003, f_press=1.0, tilt_max=36.0, lift=0.03,
                force=6.0, tilt_lift=True, end_pinch=True):
    """Fence-scoop a thin rigid shard lying flat (see the block comment above). Returns P._res(...) with
    status engaged and held=True when the part is off the table in gripper g's jaws (mode tilt_hold / end_pinch)."""
    import numpy as np
    P, G = _P(), _G()
    t0 = world.t
    path = world.paths.get(obj, obj)
    lo, hi = _pts_box(world, obj)
    best = _support_under(world, path, lo, hi)
    if best is None:
        return P._res(world, t0, "no_engage", f"{obj}: nothing under it")
    _, sup, slo, shi = best
    z_tab, top = float(lo[2]), float(hi[2])
    plan, why = _fs_plan(world, obj, path, sup, z_tab, top, float(gap), side, float(a_clear))
    info = {"thickness_mm": round((top - z_tab) * 1000, 2)}
    if plan is None:
        return P._res(world, t0, "no_engage", f"{obj}: no clear fence/presser placement: {why}", **info)
    e, l, lat, s_A, z_A = plan["e"], plan["l"], plan["lat"], plan["s_A"], plan["z_A"]
    info.update(side=plan["side"], lat_off_mm=round(plan["off"] * 1000, 1), roll_deg=round(plan["beta"], 2),
                w0_mm=round(plan["w"] * 1000, 1))
    guard = P._Guard(g, world)

    def pose(sb, zb):
        return _fs_pose(e, l, lat, s_A, sb, zb, z_A)

    # 1. fence + presser in place
    s_B = plan["s_B"]
    T, q, w, b = pose(s_B, top + 0.002)
    g.open(width=w, wait=0.3)
    if not P._travel(g, world, (T[0], T[1], T[2] + 0.05), q, w, ignore=(path,)):
        return P._res(world, t0, "no_engage", f"{obj}: no clear path above the fence pose", **info)
    g.move_to((T[0], T[1], T[2] + 0.01), q, speed=0.03)
    g.move_to(T, q, speed=0.008)
    world.wait(0.1)
    why_g = guard.check()
    if why_g:
        P._retreat(g, 0.04)
        return P._res(world, t0, "guard:" + why_g, "placing fence/presser", **info)
    dz = 0.002
    while dz > -0.0008 and _fforce(world, g, "right") < 0.5 * f_press:
        dz -= 0.0001
        T, q, w, b = pose(s_B, top + dz)
        g.move_to(T, q, speed=0.004)
        world.wait(0.03)
    info["press_n"] = round(_fforce(world, g, "right"), 2)
    info["press_dz_mm"] = round(dz * 1000, 2)
    # 2. jaw-closing drag into the fence (A held in place, B moves 0.4 mm per step, press force regulated)
    pts, s, lt, tilt = _fs_state(world, obj, e, l)
    prev = float(s.max())
    info["lead_gap0_mm"] = round((s_A - prev) * 1000, 2)
    trace, hist = [], []
    travel, contact_at, stalled = 0.0, None, False
    ds = 0.0004
    while travel < float(gap) + 0.008:
        F = _fforce(world, g, "right")
        if F > 3.0 * f_press:
            dz = min(dz + 0.0001, 0.0015)
        elif F < 0.3 * f_press:
            dz = max(dz - 0.00005, -0.0008)
        travel += ds
        T, q, w, b = pose(s_B + travel, top + dz)
        g.move_to(T, q, speed=0.006, wait=False)
        g.open(width=w, wait=0.08)
        g.wait_done()
        world.wait(0.02)
        pts, s, lt, tilt = _fs_state(world, obj, e, l)
        lead = float(s.max())
        hist.append((ds, lead - prev))
        prev = lead
        trace.append((round(travel * 1000, 1), round((lead - s_A) * 1000, 2), round(tilt, 1), round(F, 2)))
        why_g = guard.check()
        if why_g:
            P._retreat(g, 0.04)
            return P._res(world, t0, "guard:" + why_g, f"dragging {obj} into the fence (trace {trace[-5:]})", **info)
        if contact_at is None and lead >= s_A - 0.0006:
            contact_at = travel
        if contact_at is not None and travel - contact_at >= 0.0016:
            break
        if contact_at is None and len(hist) >= 5:
            dd = sum(h[0] for h in hist[-5:])
            ff = sum(h[1] for h in hist[-5:])
            if ff < 0.25 * dd:
                stalled = True
                break
    info["drag_trace"] = trace[::2][-14:]
    info["fence_contact"] = contact_at is not None
    info["tilt_after_drag_deg"] = round(tilt, 1)
    # 3. tip up against the fence: turn the gripper about the shard's trailing bottom edge (leading end rises)
    best_tilt, tt = tilt, []
    if contact_at is not None and not stalled and tilt_max > 0:
        E, Lv, Z = np.asarray(e, float), np.asarray(l, float), np.array((0.0, 0.0, 1.0))
        pts, s, lt, tilt = _fs_state(world, obj, e, l, dense=True)
        win = np.abs(lt - lat) <= G.PAD_HALF[0]
        s_T = float(s[win].min()) if win.any() else float(s.min())
        pivot = tuple(float(v) for v in s_T * E + lat * Lv + z_tab * Z)
        k = tuple(float(v) for v in np.cross(E, Z))
        T0, q0, w0 = tuple(g.target_pos), tuple(g.target_quat), w
        stop = "tilt_max"
        for thd in range(2, int(tilt_max) + 1, 2):
            a = math.radians(thd)
            T1 = P._rot_about(T0, k, a, pivot)
            q1 = G._qmul(P._aa(k, a), q0)
            if not P._clear(world, T1, q1, w0, (), palm_only=True):
                stop = f"palm clearance at {thd} deg"
                break
            if not _pads_free(world, T1, q1, w0, (path, sup)) or _pads_zmin(T1, q1, w0) < z_tab - 2e-4:
                stop = f"pad clearance at {thd} deg"
                break
            g.move_to(T1, q1, speed=0.004)
            world.wait(0.1)
            pts, s, lt, tilt = _fs_state(world, obj, e, l)
            zl = float(pts[:, 2].max() - z_tab)
            tt.append((thd, round(tilt, 1), round(zl * 1000, 1), round(_fforce(world, g, "left"), 2),
                       round(_fforce(world, g, "right"), 2)))
            best_tilt = max(best_tilt, tilt)
            why_g = guard.check()
            if why_g:
                P._retreat(g, 0.04)
                return P._res(world, t0, "guard:" + why_g, f"tilting {obj} (trace {tt[-4:]})", **info)
            if tilt < thd - 12.0:
                stop = f"shard lags the gripper ({tilt:.1f} of {thd} deg): slipping"
                break
        info["tilt_stop"] = stop
        info["tilt_trace"] = tt[::2]
    info["tilt_max_deg"] = round(best_tilt, 1)
    # 4a. does the tilted A-end-face / B-top hold carry it?
    if tilt_lift and best_tilt >= 8.0:
        z0 = float(np.asarray(world.points(obj))[:, 2].min())
        Tt, qt = tuple(g.target_pos), tuple(g.target_quat)
        wl = g.width()
        if all(P._clear(world, (Tt[0], Tt[1], Tt[2] + f * float(lift)), qt, wl, (), palm_only=True)
               and _pads_free(world, (Tt[0], Tt[1], Tt[2] + f * float(lift)), qt, wl, (path, sup))
               for f in (0.25, 0.5, 0.75, 1.0)):
            g.move_to((Tt[0], Tt[1], Tt[2] + float(lift)), qt, speed=0.01)
            world.wait(0.4)
            dzo = float(np.asarray(world.points(obj))[:, 2].min()) - z0
            info["tilt_lift_dz"] = round(dzo, 4)
            if dzo > 0.6 * float(lift):
                info["mode"] = "tilt_hold"
                return P._res(world, t0, "engaged", f"{obj}: tipped {best_tilt:.0f} deg against the fence pad and "
                              f"lifted {dzo:.3f} m", held=True, lift_dz=round(dzo, 4), width=round(g.width(), 4),
                              **info)
    # leave the shard: open a little and rise
    g.open(width=min(G.STROKE, g.width() + 0.008), wait=0.3)
    p_ = g.target_pos
    g.move_to((p_[0], p_[1], p_[2] + 0.04), g.target_quat, speed=0.02)
    world.wait(0.5)
    why_g = guard.check()
    if why_g:
        return P._res(world, t0, "guard:" + why_g, f"leaving {obj}", **info)
    if stalled:
        info["drag"] = "stalled (presser slips on the shard before the fence)"
    # 4b. fallback: jaws across the shard's length at table height (the fence side first)
    if end_pinch:
        ok, ep = _end_pinch(g, world, obj, path, sup, z_tab, plan["side"], force, lift, a_clear)
        info["end_pinch"] = ep
        why_g = guard.check()
        if why_g:
            return P._res(world, t0, "guard:" + why_g, f"end pinch {obj}", **info)
        if ok:
            info["mode"] = "end_pinch"
            return P._res(world, t0, "engaged", f"{obj}: tilt {best_tilt:.0f} deg did not hold; end pinch lifted it "
                          f"{ep['lift_dz']:.3f} m", held=True, lift_dz=ep["lift_dz"], width=round(g.width(), 4), **info)
    return P._res(world, t0, "stalled", f"{obj}: fence scoop did not lift it (tilt {best_tilt:.0f} deg)", **info)


# -------------------------------------------------------------------------------------------------- plug / unplug
# 2026-11-15 l2a (coordinator decision 06:51Z). A connector (rss.plug: wall adapter, charger in a power strip) seats
# only when it is lined up on its socket's insert_axis (pos_tol 2 mm sideways, rot_tol 0.05 rad, then within
# pos_tol of home). A pick-and-place that lets go near the socket drops it (0e4b68eb g1: fell 22 cm, palm guard).
# plug_in keeps the planner's grasp through the insertion: pick-and-place to a pre-insert pose PLUG_PRE out along
# the axis (exact mated orientation), then push the held part along the axis in PLUG_STEP steps, re-aiming the PART
# (not the gripper) onto the axis each step, until the runtime reports the joined state; then the planner release.
# plug_out grips the seated part and pulls it out along the axis until the runtime reports it free.
# Contact only: the part moves only with the pads; the runtime's own mechanism joint does the seating.
PLUG_PRE = 0.03      # pre-insert stand-off along the axis [m]
PLUG_STEP = 0.002    # push step [m]
PLUG_OVER = 0.0015   # push at most this far past home [m] (seated faces stand 1-1.5 mm off the socket face)
PLUG_BIAS = 0.006    # max lateral re-aim of the commanded pose [m]
PLUG_ROT = 0.20      # max rotational re-aim [rad]
PLUG_GRIP_N = 4.0    # grip per finger while pushing: pad friction (2 x 4 N x mu) stays under the plug's break force,
                     # so the socket's joint can pull the part the last <=2 mm to its mated pose through the pads
                     # (at the full grip the joint forms 2 mm off and PhysX breaks it at once; seen 0e4b68eb g1/g2)


def _plug_geo(world, name):
    """Plug mechanism `name`: (mech def, unit, mated position, mated quat, insert axis in world (pointing OUT))."""
    P = _P()
    m = P._mech_def(world, name)
    u = m["units"][0]
    pa, qa = world.pose(u.a)
    tp = P._add(pa, P._rot(qa, tuple(u.rel["p"])))
    tq = P._qmul(qa, tuple(u.rel["q"]))
    ax = None
    for d in (world._s.manifest.get("mechanisms") or []):
        if d.get("name") == name:
            pr = d.get("params") or {}
            ax = pr.get("insert_axis") or pr.get("axis")
    if ax is None:
        raise ValueError(f"plug {name}: no insert_axis in the manifest")
    return m, u, tp, tq, P._norm(P._rot(qa, tuple(float(v) for v in ax)))


def _qerr(a, b):
    d = abs(sum(x * y for x, y in zip(a, b)))
    return 2.0 * math.acos(min(1.0, d))


def _body_obj(world, b):
    n = next((k for k, p in world.paths.items() if p == b), None)
    return n or next((k for k, p in world.paths.items() if b.startswith(p + "/")), b)


def _plug_push(op, car, name, obj, pre):
    """Push the held part `obj` from the pre-insert pose along the axis until `name` is joined. -> info dict."""
    P, world, ns = _P(), op.world, op.ns
    rt = P._runtime(world)
    joined = P._mech_def(world, name)["joined"]
    log, carry_to, obj_offset = ns["log"], ns["carry_to"], ns["obj_offset"]
    guard = P._Guard(car.gs[0], world)
    info = {"plugged": False, "tries": 0}
    bias, qcmd = (0.0, 0.0, 0.0), None
    for attempt in range(2):
        info["tries"] = attempt + 1
        _m, _u, tp, tq, axw = _plug_geo(world, name)
        qcmd = qcmd or tq
        s = pre
        carry_to(car, P._add(P._add(tp, P._mul(axw, s)), bias), qcmd, 0.015)
        world.wait(0.3)
        for gr in car.gs:      # lighter grip for the push (see PLUG_GRIP_N); the planner sets its force on every close
            gr.close(wait=0.3, force=min(PLUG_GRIP_N, getattr(gr, "max_force", PLUG_GRIP_N)))
        rel0 = obj_offset(obj, car)
        jam = False
        while True:
            pb, qb = world.pose(obj)
            _m, _u, tp, tq, axw = _plug_geo(world, name)
            e = P._sub(pb, tp)
            lat = P._sub(e, P._mul(axw, P._dot(e, axw)))
            nl, rerr = math.sqrt(P._dot(lat, lat)), _qerr(qb, tq)
            if s == pre:
                info.setdefault("pre_align", []).append({"lat_mm": round(nl * 1000, 2), "rot_rad": round(rerr, 3)})
            # re-aim the PART: commanded pose minus the part's sideways / angular error (it pivots in the grasp)
            if nl > 0.0005:
                b2 = P._sub(bias, lat)
                nb = math.sqrt(P._dot(b2, b2))
                bias = b2 if nb <= PLUG_BIAS else P._mul(b2, PLUG_BIAS / nb)
            if rerr > 0.015:
                q2 = P._qmul(P._qmul(tq, P._conj(qb)), qcmd)
                n2 = math.sqrt(sum(x * x for x in q2))
                q2 = tuple(x / n2 for x in q2)
                if _qerr(q2, tq) <= PLUG_ROT:
                    qcmd = q2
            if rt.state(name) == joined or s <= -PLUG_OVER + 1e-9:
                break
            s = max(-PLUG_OVER, s - PLUG_STEP)
            carry_to(car, P._add(P._add(tp, P._mul(axw, s)), bias), qcmd, 0.01)
            world.wait(0.1)
            why = guard.check()
            if why:
                info["guard"] = why
                carry_to(car, P._add(P._add(tp, P._mul(axw, pre)), bias), qcmd, 0.01)
                return info
            if rt.state(name) == joined:
                break
            if obj_offset(obj, car) - rel0 > 0.004:     # the part stopped while the pads went on: blocked
                jam = True
                break
        pb, qb = world.pose(obj)
        e = P._sub(pb, tp)
        info.setdefault("end", []).append({"ax_mm": round(P._dot(e, axw) * 1000, 2), "rot_rad": round(_qerr(qb, tq), 3),
                                           "lat_mm": round(math.sqrt(max(0.0, P._dot(e, e) - P._dot(e, axw) ** 2)) * 1000, 2),
                                           "jam": jam, "s_mm": round(s * 1000, 1)})
        if rt.state(name) == joined:
            settle = []
            for _k in range(3):         # the joint pulls the part home through the light grip
                world.wait(0.1)
                pb, qb = world.pose(obj)
                _m, _u, tp, tq, axw = _plug_geo(world, name)
                e = P._sub(pb, tp)
                settle.append(round(math.sqrt(P._dot(e, e)) * 1000, 2))
            info["settle_mm"] = settle
            info["plugged"] = rt.state(name) == joined
            log(f"plug_in {name}: {joined} after {attempt + 1} push(es); {info}")
            return info
        log(f"plug_in {name}: push {attempt + 1} ended without {joined}: {info['end'][-1]}; backing out to re-aim")
        carry_to(car, P._add(P._add(tp, P._mul(axw, pre)), bias), qcmd, 0.01)
        world.wait(0.2)
    return info


def plug_in(op, name, g=0, pre=PLUG_PRE, grip_mode="hold", margin_level=1, skip_grasps=0):
    """Seat a connector in its socket: planner pick-and-place to PLUG_PRE out along the insert axis in the mated
    orientation, grasps chosen so the gripper is also clear at the mated pose and half-way in; then push along the
    axis (part re-aimed every 2 mm) until the runtime reports it joined, then the planner's checked release."""
    P, world, ns = _P(), op.world, op.ns
    t0 = world.t
    rt = P._runtime(world)
    m, u, tp, tq, axw = _plug_geo(world, name)
    joined = m["joined"]
    if rt.state(name) == joined:
        return P._res(world, t0, "engaged", f"already {joined}")
    obj = _body_obj(world, u.b)
    pre_p = P._add(tp, P._mul(axw, pre))
    goal = [float(v) for v in pre_p] + [float(v) for v in tq]
    orig = {k: ns[k] for k in ("grasp_ok", "goal_object_pose", "_release")}
    memo, st = {}, {"armed": True, "info": None}

    def gop(nm, q_now, gl, exact=False, flip=False, drop=0.0):
        if nm == obj:       # the mated orientation exactly: no 180 deg flip, no yaw-only, no drop
            return orig["goal_object_pose"](nm, q_now, gl, exact=True, flip=False, drop=0.0)
        return orig["goal_object_pose"](nm, q_now, gl, exact=exact, flip=flip, drop=drop)

    def gok(c, ign, goal_info, nm):
        ok, r = orig["grasp_ok"](c, ign, goal_info, nm)
        if not ok or nm != obj:
            return ok, r
        key = (c["kind"], round(float(c["yaw"]), 2), tuple(round(float(x), 4) for x in c["tcp"]), round(float(c["w_open"]), 4))
        if key not in memo:
            memo[key] = (True, "")
            _m, _u, mp, mq, ax = _plug_geo(world, name)
            for s_ in (0.0, 0.5 * pre):     # gripper clear (and its retreat) at home and half-way in
                p = P._add(mp, P._mul(ax, s_))
                ok2, r2 = orig["grasp_ok"](c, ign, ((p[0], p[1], p[2] - 0.006), mq), nm)
                if not ok2:
                    memo[key] = (False, "plug_" + r2)
                    break
        return memo[key]

    def rel(car):
        if st["armed"] and getattr(car, "name", None) == obj:
            _m, _u, mp, mq, ax = _plug_geo(world, name)
            if math.dist(world.pose(obj)[0], P._add(mp, P._mul(ax, pre))) < 0.04:
                st["armed"] = False
                try:
                    st["info"] = _plug_push(op, car, name, obj, pre)
                except Exception as exc:  # noqa: BLE001
                    st["info"] = {"error": f"{type(exc).__name__}: {exc}"}
                    ns["log"](f"plug_in {name}: push error {st['info']['error']}")
        return orig["_release"](car)

    ns["grasp_ok"], ns["goal_object_pose"], ns["_release"] = gok, gop, rel
    try:
        pr = op._pick_place(obj, goal, None, grip_mode, int(margin_level), int(skip_grasps), 3, True)
    finally:
        ns.update(orig)
    world.wait(0.5)
    state = rt.state(name)
    info = st["info"] or {"push": "never reached the pre-insert pose"}
    ok = state == joined
    if not ok and info.get("guard"):
        return P._res(world, t0, "guard:" + info["guard"], f"pushing {obj} into its socket", push=info)
    return P._res(world, t0, "engaged" if ok else "stalled",
                  f"{name} {state}; {obj} placed {pre * 1000:.0f} mm out on the axis ({pr.get('status')}), push {info}",
                  push=info)


PLUG_OUT_TIP = 0.003   # pad head-room to the socket housing, along the approach (m)


def plug_out(op, name, g=0, pull=0.04, force=25.0):
    """Unseat a connector: grip the seated part with a planner grasp that is also clear at the pulled-out pose,
    pull it out along the insert axis in 2 mm steps until the runtime reports it free, then on to `pull` m.
    The part stays HELD (place.carry_held puts it down); -> engaged when free."""
    P, world, ns = _P(), op.world, op.ns
    t0 = world.t
    rt = P._runtime(world)
    sk = (getattr(rt, "sticks", None) or {}).get(name)
    if sk is not None and getattr(sk, "axis", None) is not None and getattr(sk, "sheet", None):
        return _plug_out_soft(op, name, sk, g=g)        # a soft part (film strip): pinch it, pull past break_force
    m, u, tp, tq, axw = _plug_geo(world, name)
    joined, free = m["joined"], m["free"]
    if rt.state(name) != joined:
        return P._res(world, t0, "engaged", f"already {rt.state(name)}")
    obj = _body_obj(world, u.b)
    gr = op._g(g)
    log = ns["log"]
    po, qo = world.pose(obj)
    out_p = P._add(po, P._mul(axw, pull))
    ign = ("/World/Doab", ns["obj_path"](obj))
    tried = []
    for c in ns["grasp_candidates"](obj):
        ok, r = ns["grasp_ok"](c, ign, ((out_p[0], out_p[1], out_p[2] - 0.006), qo), obj)
        if not ok:
            continue
        # a seated connector sits flush in its housing: the pads must keep head-room to it, both deeper along the
        # approach and sideways (EM1-1129 g0: a top grasp 0.3 mm over the power strip drove a finger into it, 60 N)
        if not all(P._clear(world, P._add(c["tcp"], P._mul(c["approach"], -d)), c["q"], c["w_open"] + 0.004, ign)
                   for d in (0.0, PLUG_OUT_TIP)):
            continue
        tried.append(c)
        if len(tried) > 3:
            break
        if not ns["free_gripper_to"](gr, c["tcp"], c["q"], c["w_open"], ign, c["approach"]):
            continue
        gr.move_to(tuple(c["tcp"]), tuple(c["q"]), speed=0.03)
        world.run_until_done([gr])
        guard = P._Guard(gr, world)
        try:
            gr.close(wait=False, force=force, mode="hold")
        except TypeError:
            gr.close(wait=False, force=force)
        world.run_until_done([gr])
        world.wait(0.3)
        p_g, q_g = world.pose(obj)
        Rm, qmul, qinv, qn = ns["Rm"], ns["qmul"], ns["qinv"], ns["qn"]
        import numpy as _np
        tcp, tqq = gr.tcp()
        rels = [(tuple(Rm(q_g).T @ (_np.asarray(tcp) - _np.asarray(p_g))), qn(qmul(qinv(q_g), tqq)))]
        car = ns["Carry"](obj, [gr], rels, [max(gr.width(), 0.0)])
        s, freed = 0.0, False
        while s < pull - 1e-9:
            s = min(pull, s + 0.002)
            ns["carry_to"](car, P._add(p_g, P._mul(axw, s)), q_g, 0.01)
            world.wait(0.05)
            why = guard.check()
            if why:
                return P._res(world, t0, "guard:" + why, f"pulling {obj} out of its socket")
            if rt.state(name) == free and not freed:
                freed = True
                log(f"plug_out {name}: {free} after {s * 1000:.0f} mm")
            if not freed and ns["obj_offset"](obj, car) > 0.006:
                break                           # the pads slide off the part: it holds harder than the grip
        if freed and gr.holding(min_width=0.0015):
            return P._res(world, t0, "engaged", f"{name} {free}; {obj} held {s * 1000:.0f} mm out along the axis",
                          held=True)
        log(f"plug_out {name}: grasp {c['kind']} yaw {c['yaw']:.0f} did not pull it out (state {rt.state(name)})")
        gr.open(width=min(0.085, gr.width() + 0.02))
        world.wait(0.3)
        back = tuple(float(v) * 0.05 for v in ns["Rm"](gr.target_quat)[:, 2])
        op._safe_move(gr, back, speed=0.025)        # collision-checked back-out, then up
        op._safe_move(gr, (0.0, 0.0, 0.10), speed=0.05)
        if rt.state(name) == free:
            return P._res(world, t0, "stalled", f"{name} {free} but the part slipped out of the grasp")
    return P._res(world, t0, "no_engage", f"{obj}: no grasp clear at the pulled-out pose with a free approach "
                  f"({len(tried)} tried)")


# -------------------------------------------------------------------------------------------- plug_out (soft part)
SOFT_PULL_MAX = 0.16     # pull at most this far along the axis (m; f7c's rig: 2.03 N break after <= 160 mm over 8 s)
SOFT_PULL_STEP = 0.002   # pull step (m)
SOFT_PULL_V = 0.02       # pull speed (m/s)
SOFT_PULL_ON = 0.015     # keep pulling this far after the runtime reports free (m), so the patch is not re-seated
SOFT_TIP_Z = 0.0012      # pad tips this far above the film's support while gathering the strip (m)
SOFT_TOUCH_N = 1.5       # pad-tip touch-down force on the film's support before gathering the strip (N)
SOFT_PINCH_N = 20.0      # close force per finger on the gathered strip (su8: 12 N let the strip slide out at 1.8 of 2.0 N)


def _aabb(boxes, m=0.0):
    """World AABB (lo, hi) of _boxes() boxes, grown by m."""
    P = _P()
    lo, hi = [9.0] * 3, [-9.0] * 3
    for c, h, q in boxes:
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    p = P._add(c, P._rot(q, (sx * h[0], sy * h[1], sz * h[2])))
                    lo = [min(a, b) for a, b in zip(lo, p)]
                    hi = [max(a, b) for a, b in zip(hi, p)]
    return [a - m for a in lo], [b + m for b in hi]


def _aabb_meet(a, b):
    return all(a[0][i] <= b[1][i] and b[0][i] <= a[1][i] for i in range(3))


def _boxes_meet(abs_, tcp, q, w):
    """True when any of the per-box AABBs abs_ meets any box AABB of a gripper at tcp/q/w."""
    P = _P()
    return any(_aabb_meet(a, _aabb([b])) for b in P._boxes(tcp, q, w) for a in abs_)


SOFT_PIN_FORCE = 8.0    # N, closed fingertips down on the rigid part (friction holds it against the ~2 N film break)


def _collider_top(world, op_obj, xy, z_hi, z_lo, half=0.002):
    """su16 (019ff06f g3 su15: world.bbox() includes the visual meshes; laser_pickup's top read 0.7662 but its collider
    box ends at 0.7620, so the pin pressed 6 mm into air): highest z (m) at xy where a small probe box overlaps the
    part's COLLIDERS (scene query), or None when nothing of the part lies under xy. 0.5 mm scan, 0.1 mm refine."""
    def _hit(z):
        return any(str(b) == op_obj or str(b).startswith(op_obj + "/")
                   for b in world.overlap((float(xy[0]), float(xy[1]), z), (half, half, 0.00025), (0.0, 0.0, 0.0, 1.0)))
    z = z_hi
    while z >= z_lo:
        if _hit(z):
            a, b = z, z + 0.0005
            while b - a > 0.0001:
                m = 0.5 * (a + b)
                a, b = (m, b) if _hit(m) else (a, m)
            return a - 0.00025                                # probe bottom face = surface
        z -= 0.0005
    return None


def _pin_lift(op, sup, op_obj, rise=0.04):
    """su17 (019ff06f g3 su15/su16: after a rejected pin press, op._safe_move swept from the regulated press TARGET
    (up to 6 mm under the real tcp, inside the part) -> blocked -> the gripper stayed pressed with its clamp active and
    the next pin attempt started from there: 11 kN / CUDA error 700 in both runs). Rise straight up from the ACTUAL tcp:
    the first 5 mm may touch only the part it rests on, the rest of the column is collision-checked as usual (palm +
    pads vs the scene). move_to ends the press regulator. Returns True when lifted."""
    P, world = _P(), op.world
    p0 = tuple(float(v) for v in sup.tcp()[0])
    q0 = tuple(sup.target_quat)
    w = sup.width()
    p5 = P._add(p0, (0.0, 0.0, 0.005))
    p1 = P._add(p0, (0.0, 0.0, rise))
    if not (P._sweep_clear(world, p0, q0, p5, q0, w, ignore=(op_obj,)) and P._sweep_clear(world, p5, q0, p1, q0, w)):
        return False
    sup.move_to(p1, q0, speed=0.03)
    world.run_until_done([sup])
    return True


def _soft_pin_support(op, sup, obj, sheet, h, yaw0, cands, ign_s, pg=None):
    """No support grasp fits beside the strip pinch (019ff06f g3: laser_pickup 32x24x12 mm, every grasp's palm meets
    the pinch gripper 30-80 mm out): pin the part instead, as bag_open_insert pins a bag. The other gripper, fingers
    closed, presses its pad tips down on the part's top at the end away from the strip (force-limited, SOFT_PIN_FORCE,
    regulated until its next move), jaws across the strip so the palm's narrow side faces the pinch. The pinch spot is
    the first one whose gripper (at the pinch and 8 cm above it) stays clear of the pin gripper's boxes. Every pose is
    collision-checked; the pad tips may touch only the part. Returns that pinch spot, or None (pin not placed)."""
    import numpy as np
    P, world, ns = _P(), op.world, op.ns
    log = ns["log"]
    lo, hi = (np.asarray(v, float) for v in world.bbox(obj))
    cb = 0.5 * (lo + hi)
    hx = np.array([float(h[0]), float(h[1])])
    ext = float(abs(hx[0]) * (hi[0] - lo[0]) + abs(hx[1]) * (hi[1] - lo[1]))   # part length along the strip
    op_obj = ns["obj_path"](obj)
    why = {"pose": 0, "pinch": 0, "path": 0, "force": 0}
    _oS = np.asarray(world.pose(obj)[0], float)                  # su15: part pose at entry (stale geometry check)
    # su8 (019ff06f g3 su7: all 6 upright pin poses met the pinch gripper; the strip is pinchable only 30-50 mm out,
    # it runs under drive_cover_box_00 beyond): the pin gripper may also lean back about its jaw axis, away from the
    # pinch, so its palm (7 cm above the tips) sits behind the part. Tips stay 2 mm over the part's far-end top.
    jw = (-float(hx[1]), float(hx[0]), 0.0)                       # horizontal, across the strip
    # su17: the planner's overlap checks ignore /World/Doab (both grippers): test the pin poses against the pinch
    # gripper's CURRENT boxes explicitly; skip pin spots already tried (back 0.5*ext-8 mm == 0.25*ext for a 32 mm part)
    pg_bs = ([_aabb([b], 0.005) for b in P._boxes(tuple(float(v) for v in pg.tcp()[0]), tuple(pg.target_quat), pg.width())]
             if pg is not None else [])
    seen = set()
    for back in (max(0.5 * ext - 0.008, 0.0), 0.25 * ext, 0.0):
      xy = cb[:2] - hx * back
      for tilt in (0.0, 20.0, 35.0):
        ht = math.radians(tilt) / 2                               # rotate +Z toward -h: axis = -jaw
        qt = (-jw[0] * math.sin(ht), -jw[1] * math.sin(ht), 0.0, math.cos(ht))
        for dy in (0.0, 90.0):
            q = P._qmul(qt, ns["yaw_quat"](yaw0 + dy))
            if tilt == 0.0 and dy == 0.0:
                top = _collider_top(world, op_obj, xy, float(hi[2]) + 0.002, float(lo[2]))
                log(f"DIAGP pin spot {np.round(xy, 4).tolist()}: collider top {top} (bbox top {float(hi[2]):.4f})")
            if top is None:
                why["no_top"] = why.get("no_top", 0) + 1
                continue
            _key = (round(float(xy[0]), 4), round(float(xy[1]), 4), tilt, dy)
            if _key in seen:
                continue
            seen.add(_key)
            tip = (float(xy[0]), float(xy[1]), top + 0.002)          # tips 2 mm over the part's collider top
            tcp = P._add(tip, P._rot(q, (0.0, 0.0, 0.015)))
            # su12 (019ff06f g3 su9-su11: leaning 35 deg, the pads' lower corner sat ~4 mm INSIDE the part at the
            # pose, 504 N before the press began -> finger_force guard): put the LOWEST pad corner 2 mm over the top
            # su13 (su12: the lowest corner of a leaning pad hung past the part's far end -> the press met air
            # (0.5-4 N) or the top EDGE (18.8 N, part slid 26 mm with the pull): put the lowest pad point (centroid of
            # the corners within 0.5 mm of the lowest) over the pin spot on the part's TOP face, 2 mm above it
            cs = [P._add(c, P._rot(bq, (sx * bh[0], sy * bh[1], sz * bh[2])))
                  for c, bh, bq in P._boxes(tcp, q, 0.0)[1:] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
            zl = min(c[2] for c in cs)
            low = np.mean([c for c in cs if c[2] < zl + 0.0005], axis=0)
            tcp = P._add(tcp, (float(xy[0] - low[0]), float(xy[1] - low[1]), top + 0.002 - zl))
            pre = P._add(tcp, (0, 0, 0.03))
            if not (P._clear(world, tcp, q, 0.0, ign_s) and P._clear(world, pre, q, 0.0, ign_s[:1] + (sheet,))
                    and P._clear(world, tcp, q, 0.0, ign_s[:1] + (sheet,), palm_only=True)):
                why["pose"] += 1
                continue
            bs = [_aabb([b], 0.005) for b in P._boxes(tcp, q, 0.0)] + [_aabb([b], 0.005) for b in P._boxes(pre, q, 0.0)]
            if pg_bs and (any(_aabb_meet(a, b) for a in bs for b in pg_bs)):
                why["other_gripper"] = why.get("other_gripper", 0) + 1
                continue
            pk = next((k for k in cands if not _boxes_meet(bs, k[1], k[2], k[3]) and
                       not _boxes_meet(bs, P._add(k[1], (0, 0, 0.08)), k[2], k[3])), None)
            if pk is None:
                why["pinch"] += 1
                continue
            sup.close(force=15.0, wait=0.3)
            if not ns["free_gripper_to"](sup, pre, q, 0.0, ign_s[:1] + (sheet,)):
                why["path"] += 1
                continue
            _o0 = np.asarray(world.pose(obj)[0], float)
            if np.linalg.norm(_o0 - _oS) > 0.003:
                # su15 (019ff06f g3 su14: the first press shoved the part 21 mm; the next pose, planned on the stale
                # bbox, pressed on the table behind it and was accepted -> the free part followed the strip 109 mm)
                log(f"plug_out: {obj} moved {np.linalg.norm(_o0 - _oS) * 1000:.1f} mm during the pin search; "
                    "geometry is stale, no pin this try")
                return "moved"
            sup.move_to(tcp, q, speed=0.02)
            world.run_until_done([sup])
            F0 = float(sup.contact_force())
            _o1 = np.asarray(world.pose(obj)[0], float)
            if F0 > 0.5 * SOFT_PIN_FORCE:                          # already pushing before the press: back off
                why["force"] += 1
                log(f"plug_out: pin pose on {obj} already in contact ({F0:.1f} N, lean {tilt:.0f} deg); lifting")
                if not _pin_lift(op, sup, op_obj):
                    log(f"plug_out: pin gripper cannot rise clear of {obj}; no pin this try")
                    return "stuck"
                continue
            # su15: tips start 2 mm over the top; travel at most 6 mm (su14: 7.4 mm, pads wedged past the top and
            # shoved the part 21 mm)
            F = sup.press((0.0, 0.0, -1.0), SOFT_PIN_FORCE, max_travel=0.006, speed=0.003)
            # su18 (019ff06f g3 su16/su17: pads on the part, part still, tcp 3.1 mm down, but press() returned the
            # LAST step's pad force, 0.0, while the regulator had met its band -> pin rejected as 'force'): the
            # one-step contact impulse jitters on a corner contact; judge the pin on the mean pad force over 0.3 s
            # of the still-active clamp
            if F is not None:
                _fs = []
                for _k in range(max(1, round(0.3 / float(getattr(getattr(world, "_s", None), "dt", 1.0 / 60))))):
                    world.step(1)
                    _fs.append(float(sup.contact_force()))
                log(f"DIAGP3 pin hold force over 0.3 s: mean {np.mean(_fs):.2f} median {np.median(_fs):.2f} "
                    f"max {np.max(_fs):.2f} N (press returned {F})")
                F = float(np.mean(_fs))
            # su14 (019ff06f g3 su13: press travelled 7.4 mm, not ~2, ended at 80.9 N and the part had moved 27 mm
            # before the pull began): the pin counts only if its pads rest on the part and the part stayed put
            _o2 = np.asarray(world.pose(obj)[0], float)
            _tp = tuple(float(v) for v in sup.tcp()[0])
            _pads = sorted(set(sum((world.overlap(c, tuple(x + 0.001 for x in hh), qq) for c, hh, qq
                                    in P._boxes(_tp, q, 0.0)[1:]), [])))
            log(f"DIAGP pin lean {tilt:.0f} yaw +{dy:.0f}: part moved {np.linalg.norm(_o1 - _o0) * 1000:.1f} mm on approach, "
                f"{np.linalg.norm(_o2 - _o1) * 1000:.1f} mm in the press (F {F}, F0 {F0:.2f}); tcp dz {(_tp[2] - tcp[2]) * 1000:.1f} mm; "
                f"part top {top:.4f} (bbox {float(hi[2]):.4f} -> {float(world.bbox(obj)[1][2]):.4f}); pads touch {_pads}")
            _fm = getattr(getattr(world, "_s", None), "finger_mon", None)
            _lf = {k.rsplit("/", 1)[-1]: round(v, 2) for k, v in ((getattr(_fm, "last_forces", None) or {}) if _fm else {}).items()
                   if k.startswith(str(getattr(sup, "path", "")))}
            _pc, _ph, _pq = P._boxes(_tp, q, 0.0)[0]
            log(f"DIAGP2 sup forces {_lf}; palm box touches {sorted(set(world.overlap(_pc, _ph, _pq)))}; "
                f"pinch gripper tcp {np.round(pg.tcp()[0], 4).tolist() if pg is not None else None}; "
                f"pin tcp target {np.round(tcp, 4).tolist()} actual {np.round(_tp, 4).tolist()}")
            _on = any(str(b) == op_obj or str(b).startswith(op_obj + "/") for b in _pads)
            _deep = (_tp[2] - tcp[2]) < -0.0055                    # past the top (lowest pad point 2 mm over it)
            if F is not None and (np.linalg.norm(_o2 - _o0) > 0.003 or not _on or _deep):
                _k = "moved" if np.linalg.norm(_o2 - _o0) > 0.003 else ("deep" if _deep else "off_part")
                why[_k] = why.get(_k, 0) + 1
                log(f"plug_out: pin on {obj} not on the part or the part moved; lifting")
                if not _pin_lift(op, sup, op_obj):
                    log(f"plug_out: pin gripper cannot rise clear of {obj}; no pin this try")
                    return "stuck"
                continue
            if F is None or F < 0.7 * SOFT_PIN_FORCE:
                why["force"] += 1
                log(f"plug_out: pin on {obj} reached {F} N only; lifting")
                if not _pin_lift(op, sup, op_obj):
                    log(f"plug_out: pin gripper cannot rise clear of {obj}; no pin this try")
                    return "stuck"
                continue
            sup._l2a_pin = True
            log(f"plug_out: no grasp fits, {obj} pinned with {F:.1f} N at {np.round(tcp, 4).tolist()} "
                f"({back * 1000:.0f} mm back from its centre, yaw +{dy:.0f}, leaning back {tilt:.0f} deg); "
                f"strip pinch {pk[0] * 1000:.0f} mm out")
            return pk
    log(f"plug_out: no pin on {obj} either ({why})")
    return None


def _plug_out_soft(op, name, sk, g=0):
    """Unplug a plug whose part is a SOFT film (runtime _SoftJoin: a patch of film nodes held on the rigid part, freed
    when the film's pull on it passes break_force). The other gripper holds the rigid part still (a planner grasp, so
    the pull does not just drag it); this gripper straddles the strip next to the connector with its pad tips just
    above the film's support and closes force-limited, gathering the strip between the pads; then it pulls along the
    insert axis (out) in SOFT_PULL_STEP steps, up to SOFT_PULL_MAX, until the runtime reports the free state. Contact
    only: the break is the runtime's force law, nothing is moved or freed by hand. -> engaged when free."""
    import numpy as np
    P, world, ns = _P(), op.world, op.ns
    t0 = world.t
    rt = P._runtime(world)
    log = ns["log"]
    joined, free = sk.joined_state, sk.free_state
    if rt.state(name) != joined:
        return P._res(world, t0, "engaged", f"already {rt.state(name)}")
    _sk, sheet, body, pts = _stick_geo(world, name)
    obj = _body_obj(world, body)
    pb, qb = world.pose(obj)
    anc = np.asarray(P._add(pb, P._rot(qb, tuple(float(v) for v in np.asarray(sk.local, float).mean(0)))))
    ax = np.asarray(P._rot(qb, tuple(float(v) for v in sk.axis)))
    if float(((pts - anc) @ ax).mean()) < 0:
        ax = -ax                                         # out = the side the film lies on
    if abs(ax[2]) > 0.5:
        return P._res(world, t0, "no_engage", f"{name}: soft plug axis {np.round(ax, 2).tolist()} not near horizontal "
                      "(top-down strip pinch only)")
    h = np.array([ax[0], ax[1], 0.0]); h /= max(np.linalg.norm(h), 1e-9)
    jaw = np.array([-h[1], h[0], 0.0])
    yaw0 = math.degrees(math.atan2(-jaw[0], jaw[1]))      # yaw_quat: fingers open along the rotated Y
    gr = op._g(g)
    others = [x for x in op.grippers if x is not gr]
    sup = others[0] if others else None
    ign = ("/World/Doab", sheet, ns["obj_path"](obj))
    s_all = (pts - anc) @ h
    # pinch candidates: out along the strip, pads straddling its cross-section there. Up to 140 mm out: when no grasp
    # fits, the pin gripper on the part's far end needs ~9 cm of palm room between it and the pinch (019ff06f g3 su6:
    # all six pin poses met the pinch gripper at 30-80 mm); nearer spots still come first.
    cands = []
    for s0 in np.arange(0.03, 0.141, 0.005):
        sl = pts[np.abs(s_all - s0) <= _G().PAD_HALF[0] + 0.003]
        if len(sl) < 3:
            continue
        cj = sl @ jaw
        wo = float(cj.max() - cj.min()) + 0.012
        if wo > 0.084:
            continue
        zsup = float(sl[:, 2].min()) - 0.0009             # film half thickness + rest offset
        c = anc + s0 * h
        c = c + jaw * (0.5 * (cj.max() + cj.min()) - float(c @ jaw))
        tcp = (float(c[0]), float(c[1]), zsup + SOFT_TIP_Z + 0.015)
        for dy in (0.0, 10.0, -10.0, 20.0, -20.0):
            q = ns["yaw_quat"](yaw0 + dy)
            if P._clear(world, tcp, q, wo, ign) and P._clear(world, P._add(tcp, (0, 0, 0.03)), q, wo, ign):
                # palm room: the palm also clear 8 mm further each way (019ff06f g3 run2: palm on drive_chassis_box_03
                # while the pads gathered the strip 35 mm out); spots with room first, the others only as a fallback
                room = all(P._clear(world, P._add(tcp, tuple(float(v) for v in 0.008 * sg * e)), q, wo, ign, palm_only=True)
                           for e in (h, jaw) for sg in (1.0, -1.0))
                cands.append((float(s0), tcp, q, wo, zsup, room))
                break
    cands = [k[:5] for k in sorted(cands, key=lambda k: (not k[5], k[0]))]
    if not cands:
        return P._res(world, t0, "no_engage", f"{name}: no clear straddle of the strip {sheet} 30-140 mm out")
    log(f"plug_out {name} (soft {sheet}): anchor {np.round(anc, 4).tolist()} out {np.round(ax, 3).tolist()}, "
        f"{len(cands)} strip pinch spots {[round(k[0] * 1000) for k in cands]} mm, support {'gripper' if sup is not None else 'none'}")
    # support: the other gripper holds the rigid part where it lies, its boxes clear of a pinch spot's boxes
    sup_c, pinch = None, None
    if sup is not None:
        po, qo = world.pose(obj)
        ign_s = ("/World/Doab", ns["obj_path"](obj), sheet)
        n_ok, n_why = 0, {"pinch_conflict": 0, "no_path": 0, "not_held": 0}
        for c in ns["grasp_candidates"](obj):
            ok, _r = ns["grasp_ok"](c, ign_s, (po, qo), obj)
            if not ok:
                continue
            n_ok += 1
            # box by box (each gripper box's AABB, +5 mm), not one AABB round the whole gripper: a tilted support
            # grasp's single AABB spans the strip (019ff06f g3 su4: 89 clear grasps, none accepted)
            bs = [_aabb([b], 0.005) for b in P._boxes(c["tcp"], c["q"], c["w_open"])]
            pk = next((k for k in cands if not _boxes_meet(bs, k[1], k[2], k[3]) and
                       not _boxes_meet(bs, P._add(k[1], (0, 0, 0.08)), k[2], k[3])), None)
            if pk is None:
                n_why["pinch_conflict"] += 1
                continue
            if not ns["free_gripper_to"](sup, c["tcp"], c["q"], c["w_open"], ign_s, c["approach"]):
                n_why["no_path"] += 1
                continue
            sup.move_to(tuple(c["tcp"]), tuple(c["q"]), speed=0.03)
            world.run_until_done([sup])
            try:
                sup.close(wait=False, force=15.0, mode="hold")
            except TypeError:
                sup.close(wait=False, force=15.0)
            world.run_until_done([sup])
            world.wait(0.3)
            if sup.holding(min_width=0.002):
                sup_c, pinch = c, pk
                break
            n_why["not_held"] += 1
            sup.open(width=c["w_open"])
            world.wait(0.3)
            op._safe_move(sup, (0.0, 0.0, 0.08), speed=0.05)
        if sup_c is None:
            log(f"plug_out {name}: no support grasp on {obj} clear of the strip pinch ({n_ok} clear grasps; {n_why})")
            pinned = _soft_pin_support(op, sup, obj, sheet, h, yaw0, cands, ign_s, pg=gr)
            # su15: the part must be held or pinned; pulling the strip of a free part only drags it (su14 t2: the
            # part followed the pull 160 mm). A pin that moved the part leaves stale geometry: fail this try.
            if pinned is None or isinstance(pinned, str):
                try:
                    if getattr(sup, "_reg", None) is not None:
                        _pin_lift(op, sup, ns["obj_path"](obj))
                except Exception:
                    pass
                return P._res(world, t0, "no_engage", f"{name}: {obj} neither held nor pinned "
                              f"({'the pin search moved it' if pinned else 'no clear support grasp or pin'})")
            pinch = pinned
        else:
            log(f"plug_out {name}: support grasp on {obj} held ({n_why} skipped first)")
    if pinch is None:
        pinch = cands[0]                                  # no second gripper / no support grasp: pinch alone
    s0, tcp, q, wo, zsup = pinch
    pin_on = sup is not None and sup_c is None and getattr(sup, "_l2a_pin", False)
    gsup = P._Guard(sup, world) if (sup_c is not None or pin_on) else None
    above = P._add(tcp, (0, 0, 0.03))
    if not ns["free_gripper_to"](gr, above, q, wo, ign):
        return P._res(world, t0, "no_path", f"{name}: no clear path above the strip pinch {s0 * 1000:.0f} mm out")
    gr.open(width=wo, wait=0.3)
    guard = P._Guard(gr, world)
    gr.move_to(tcp, q, speed=0.02)
    world.run_until_done([gr])
    # force-limited touch-down: the film lies ~1 mm thick on its support, so pads closing even 1.2 mm above the
    # support pass over it (019ff06f g3: width 0.0, strip never between the pads). Tips down onto the support
    # (<= SOFT_TOUCH_N, <= 4 mm), then 0.3 mm back up so the pads slide across it and gather the strip.
    gr.press((0.0, 0.0, -1.0), SOFT_TOUCH_N, max_travel=0.004, speed=0.004)
    gr.stop()
    tz = float(gr.target_pos[2])
    gr.move_to((float(gr.target_pos[0]), float(gr.target_pos[1]), tz + 0.0003), q, speed=0.005)
    world.run_until_done([gr])
    _Gm = sys.modules.get("gripper")
    _cs0 = getattr(_Gm, "CLOSE_SPEED", None)
    if _cs0:
        _Gm.CLOSE_SPEED = min(_cs0, 0.06)
    try:
        gr.close(force=SOFT_PINCH_N, wait=0.8, mode="hold")
    finally:
        if _cs0:
            _Gm.CLOSE_SPEED = _cs0
    world.wait(0.3)
    log(f"plug_out {name}: strip pinch {s0 * 1000:.0f} mm out, open {wo * 1000:.0f} mm, tips "
        f"{(tcp[2] - 0.015 - zsup) * 1000:.1f} mm over the support, touch-down {(tcp[2] - tz) * 1000:.1f} mm lower "
        f"-> width {gr.width() * 1000:.1f} mm")
    for gd in (guard, gsup):
        why = gd.check() if gd is not None else None
        if why:
            return P._res(world, t0, "guard:" + why, f"gathering the strip of {name}")
    if gr.width() > 0.006:
        # su15 (019ff06f g3 su14 t2: pads closed 24 mm wide on the part itself, not the ~1 mm strip, and dragged it)
        _w = gr.width()
        gr.open(width=wo, wait=0.3)
        op._safe_move(gr, (0.0, 0.0, 0.06), speed=0.04)
        if sup_c is not None:
            sup.open(width=sup_c["w_open"], wait=0.3)
            op._safe_move(sup, (0.0, 0.0, 0.06), speed=0.04)
        elif pin_on:
            sup._l2a_pin = False
            _pin_lift(op, sup, ns["obj_path"](obj), 0.06)
        return P._res(world, t0, "no_engage", f"{name}: pads closed {_w * 1000:.1f} mm wide at the strip pinch "
                      f"{s0 * 1000:.0f} mm out (not the strip)")
    p0 = P._add(tuple(gr.target_pos), (0.0, 0.0, 0.002))   # tips 2 mm up off the support for the pull
    gr.move_to(p0, q, speed=0.01)
    world.run_until_done([gr])
    s, freed, s_free = 0.0, False, None
    # pull direction: along the axis; where that is blocked (019ff06f g3: the ribbon runs on under the drive cover, the
    # pads met it 22-28 mm out) tilted up away from the support, 15 deg at a time up to straight up. The runtime's break law
    # is the film's pull magnitude on the patch (a peel up counts), so a rising pull still loads the join.
    dirs = []
    for a_deg in range(0, 91, 15):
        a_ = math.radians(a_deg)
        dirs.append((a_deg, tuple(float(v) for v in (h * math.cos(a_) + np.array([0.0, 0.0, 1.0]) * math.sin(a_)))))
    p, tilt = tuple(p0), 0
    while s < SOFT_PULL_MAX - 1e-9:
        nxt = None
        for a_deg, dv in dirs:
            if a_deg < tilt:
                continue   # never back down towards the obstacle once tilted
            pn = P._add(p, P._mul(dv, SOFT_PULL_STEP))
            if P._clear(world, pn, q, gr.width(), ign) and P._clear(world, P._add(pn, P._mul(dv, 0.004)), q, gr.width(), ign):
                nxt = (a_deg, pn)
                break
        if nxt is None:
            pb_ = P._add(p, P._mul(dirs[0][1], SOFT_PULL_STEP))
            log(f"plug_out {name}: pull blocked at {s * 1000:.0f} mm ({P._hits(world, pb_, q, gr.width(), ign)[:3]})")
            break
        if nxt[0] != tilt:
            log(f"plug_out {name}: pull tilted {nxt[0]} deg up at {s * 1000:.0f} mm")
            tilt = nxt[0]
        s = min(SOFT_PULL_MAX, s + SOFT_PULL_STEP)
        p = nxt[1]
        gr.move_to(p, q, speed=SOFT_PULL_V)
        world.run_until_done([gr])
        if int(round(s * 1000)) % 20 == 0:
            try:
                _pts = _stick_geo(world, name)[3]
                _tip = np.asarray(P._add(tuple(gr.target_pos), (0.0, 0.0, -0.015)))
                _pb = world.pose(obj)[0]
                log(f"DIAGS pull {s * 1000:.0f} mm: film nearest the pad tips {np.linalg.norm(_pts - _tip, axis=1).min() * 1000:.1f} mm, "
                    f"body moved {np.linalg.norm(np.subtract(_pb, pb)) * 1000:.1f} mm, width {gr.width() * 1000:.1f} mm, "
                    f"force {(getattr(sk, 'last', {}) or {}).get('force_n')}; body d(h,z) "
                    f"{float(np.subtract(_pb, pb)[:2] @ h[:2]) * 1000:.1f},{float(_pb[2] - pb[2]) * 1000:.1f} mm; "
                    f"pin F {getattr(sup, 'contact_force', lambda: None)() if sup is not None else None}")
            except Exception as e:
                log(f"DIAGS err {e!r}")
        for gd in (guard, gsup):
            why = gd.check() if gd is not None else None
            if why:
                return P._res(world, t0, "guard:" + why, f"pulling the strip of {name} ({s * 1000:.0f} mm)")
        if rt.state(name) == free and not freed:
            freed, s_free = True, s
            log(f"plug_out {name}: {free} after {s * 1000:.0f} mm (peak {getattr(sk, 'peak_force', 0.0):.2f} N)")
        if freed and s >= s_free + SOFT_PULL_ON:
            break
        if not freed and gr.width() < 0.0005:
            # thin film between the pads squeezes below 0.5 mm while still held (su8: 0.5-0.6 mm at 60 mm, force still rising)
            _w = gr.width()
            try:
                _pts = _stick_geo(world, name)[3]
                _tip = np.asarray(P._add(tuple(gr.target_pos), (0.0, 0.0, -0.015)))
                _dn = float(np.linalg.norm(_pts - _tip, axis=1).min())
            except Exception:
                _dn = 0.0
            # su9: width 0.10 mm at 60 mm with the film 2.5 mm from the tips and force still rising (1.76 N) = film
            # squeezed thin, still held. Slipped only once no film is left near the pads.
            if _dn > 0.006:
                log(f"plug_out {name}: strip slipped out of the pads at {s * 1000:.0f} mm (width {_w * 1000:.2f} mm, film {_dn * 1000:.1f} mm from the tips)")
                break
    last = dict(getattr(sk, "last", {}) or {})
    gr.open(width=wo, wait=0.3)
    op._safe_move(gr, (0.0, 0.0, 0.06), speed=0.04)
    if sup_c is not None:
        sup.open(width=sup_c["w_open"], wait=0.3)
        op._safe_move(sup, (0.0, 0.0, 0.06), speed=0.04)
    elif pin_on:                                          # the move ends the press clamp; straight back up
        sup._l2a_pin = False
        _pin_lift(op, sup, ns["obj_path"](obj), 0.06)
    world.wait(0.5)
    st = rt.state(name)
    if st == free:
        return P._res(world, t0, "engaged", f"{name} {free}: strip pulled {s * 1000:.0f} mm along the axis "
                      f"(free at {(s_free or s) * 1000:.0f} mm, peak {getattr(sk, 'peak_force', 0.0):.2f} N)")
    return P._res(world, t0, "no_engage", f"{name} still {st} after a {s * 1000:.0f} mm strip pull "
                  f"(peak {getattr(sk, 'peak_force', 0.0):.2f} N of {sk.brk} N; {last})")


# -------------------------------------------------------------------------------------------------- stick (lay)
STICK_CLEAR = 0.0015   # place the body this far above the sheet's top, then press it down (m)


def _stick_geo(world, name):
    """(stick runtime object, sheet path, body path, sheet points Nx3) for a stick mechanism."""
    import numpy as np
    rt = _P()._runtime(world)
    sk = rt.sticks.get(name)
    if sk is None:
        raise KeyError(f"no stick mechanism {name!r}")
    sheet, body = str(sk.sheet), str(sk.body)
    pts = None
    for nm in (_body_obj(world, sheet), sheet.split("/")[-1], sheet):
        try:
            pts = np.asarray(world.points(nm), float).reshape(-1, 3)
            break
        except Exception:  # noqa: BLE001
            continue
    if pts is None or not len(pts):
        raise KeyError(f"stick {name}: no points for sheet {sheet}")
    return sk, sheet, body, pts


def stick_lay(op, name, g=0, force=5.0, presses=3, grip_mode="hold", margin_level=1, skip_grasps=0):
    """Stick a free sheet (label / tape lying flat) onto its body (stick mechanism, joined state 'stuck', restick):
    the planner picks the BODY and sets it down flat on the sheet (body centred over the sheet, its underside
    STICK_CLEAR above the sheet's top, current orientation kept), then the closed fingertips press the body's top
    down force-limited (harness press, ``force`` N) over the sheet's long axis until the runtime bonds the sheet's
    nodes to the body's surface. Contact only: the sheet is never held, it is pressed between body and support."""
    import numpy as np
    P, world, ns = _P(), op.world, op.ns
    t0 = world.t
    rt = P._runtime(world)
    sk, sheet, body, S = _stick_geo(world, name)
    joined = sk.joined_state
    if rt.state(name) == joined:
        return P._res(world, t0, "engaged", f"already {joined}")
    if not getattr(sk, "restick", False):
        return P._res(world, t0, "no_engage", f"stick {name}: no restick (a peeled bond cannot re-form)")
    if float(np.ptp(S[:, 2])) > 0.006:
        return P._res(world, t0, "no_engage", f"stick {name}: sheet not lying flat (z spread {np.ptp(S[:, 2]) * 1000:.1f} mm)")
    obj = _body_obj(world, body)
    q_now = tuple(float(v) for v in world.pose(body)[1])
    L = np.asarray(ns["local_points"](obj), float)
    Lw = L @ np.asarray(ns["Rm"](q_now)).T
    sc = S.mean(0)
    top = float(S[:, 2].max())
    gp = (float(sc[0] - Lw[:, 0].mean()), float(sc[1] - Lw[:, 1].mean()), float(top + STICK_CLEAR - Lw[:, 2].min()))
    # sheet footprint in the body's frame vs the body's underside footprint (log only)
    Rb = np.asarray(ns["Rm"](q_now))
    Sb = (S - np.asarray(gp)) @ Rb
    cover = bool(np.all(Sb[:, :2].min(0) >= L[:, :2].min(0) - 1e-3) and np.all(Sb[:, :2].max(0) <= L[:, :2].max(0) + 1e-3))
    ns["log"](f"stick_lay {name}: sheet {sheet} c {np.round(sc, 4).tolist()} top {top:.4f}; body {obj} goal {np.round(gp, 4).tolist()} covers_sheet {cover}")
    goal = list(gp) + list(q_now)
    orig = {k: ns[k] for k in ("goal_object_pose",)}

    def gop(nm, q, gl, exact=False, flip=False, drop=0.0):
        if nm == obj:     # flat, as it is now: no flip, no drop
            return orig["goal_object_pose"](nm, q, gl, exact=True, flip=False, drop=0.0)
        return orig["goal_object_pose"](nm, q, gl, exact=exact, flip=flip, drop=drop)

    ns["goal_object_pose"] = gop
    try:
        pr = op._pick_place(obj, goal, None, grip_mode, int(margin_level), int(skip_grasps), 3, True)
    finally:
        ns.update(orig)
    world.wait(0.5)
    rep = sk.report()
    ns["log"](f"stick_lay {name}: placed ({pr.get('status')}), body at {np.round(world.pose(body)[0], 4).tolist()}, "
              f"state {rt.state(name)}, nearest {getattr(sk, 'last', {}).get('nearest_surface_m')}, bonds {rep.get('bonds')}")
    if rt.state(name) == joined:
        return P._res(world, t0, "engaged", f"{name} {joined} after placing {obj} on the sheet", bonds=rep.get("bonds"))
    # force-limited fingertip presses on the body's top, over the sheet's long axis
    gr = op._g(g)
    guard = P._Guard(gr, world)
    S2 = _stick_geo(world, name)[3]
    c2 = S2.mean(0)
    u, s_, vt = np.linalg.svd(S2[:, :2] - c2[:2], full_matrices=False)
    ax = vt[0]
    half = float(np.abs((S2[:, :2] - c2[:2]) @ ax).max())
    offs = [0.0, 0.5 * half, -0.5 * half][:max(1, int(presses))]
    gr.close(force=5.0, wait=0.3)
    qd = gr.tcp()[1]
    info = []
    for o in offs:
        x, y = float(c2[0] + ax[0] * o), float(c2[1] + ax[1] * o)
        Pb = np.asarray(world.points(obj), float)
        near = Pb[np.hypot(Pb[:, 0] - x, Pb[:, 1] - y) < 0.01]
        zt = float((near if len(near) else Pb)[:, 2].max())
        above = (x, y, zt + 0.075)          # tips ~15 mm under the TCP: start ~6 cm above the top
        if not P._travel(gr, world, above, tuple(qd), 0.0, ignore=(), speed=0.15):
            info.append({"at": [round(x, 4), round(y, 4)], "skip": "no clear path above the press point"})
            continue
        # come down slowly to tips ~12 mm over the top (TCP ~27 mm), then a short force-limited press whose
        # travel fits the press timeout (st3: 8 cm at 1 cm/s never reached the body within 4 s -> F 0)
        gr.move_to((x, y, zt + 0.027), speed=0.03)
        why = guard.check()
        if why:
            return P._res(world, t0, "guard:" + why, f"descending to press {obj} onto {sheet}", presses=info)
        F = gr.press((0.0, 0.0, -1.0), float(force), max_travel=0.03, speed=0.01, timeout=4.5)
        world.wait(0.4)
        gr.stop()
        why = guard.check()
        p2 = gr.tcp()[0]
        gr.move_to((p2[0], p2[1], zt + 0.075), speed=0.05)
        info.append({"at": [round(x, 4), round(y, 4)], "F": round(float(F or 0.0), 2), "state": rt.state(name),
                     "bonds": sk.report().get("bonds")})
        if why:
            return P._res(world, t0, "guard:" + why, f"pressing {obj} onto {sheet}", presses=info)
        if rt.state(name) == joined:
            break
    st = rt.state(name)
    ok = st == joined
    return P._res(world, t0, "engaged" if ok else "stalled",
                  f"{name} {st}; {obj} placed on the sheet ({pr.get('status')}), presses {info}", presses=info)


# ---- edge_push (d5456995 lineage; L2h port 2026-11-14)
def _cen_inside(world, obj, ax, sgn, edge):
    """How far the part's point centroid is still inside the support edge along +-ax (m; < 0 = past the edge)."""
    import numpy as np
    pts = np.asarray(world.points(obj))
    return float(sgn * (edge - float(pts[:, ax].mean())))


def _edge_along(world, path, x, y, ztop, ax, sgn, reach=0.6, step=0.004):
    """Where the support surface under (x, y) really ends along +-axis `ax` (round / oval tops: the AABB edge is not
    the edge): probe 2 mm under the top surface every `step` m until nothing is there. None if it never ends."""
    p = [float(x), float(y)]
    d = 0.0
    while d < reach:
        d += step
        q = list(p)
        q[ax] += sgn * d
        if not world.overlap((q[0], q[1], float(ztop) - 0.002), (0.0015, 0.0015, 0.001), ignore=("/World/Doab", path)):
            return q[ax] - sgn * step / 2
    return None


def _back_off(g, world, ax, sgn, dist=0.008):
    """Leave a pushed part without dragging it: slide the fingertips back along the push axis, then rise."""
    P = _P()
    p_ = list(g.target_pos)
    p_[ax] -= sgn * dist
    g.move_to(tuple(p_), g.target_quat, speed=0.01)
    world.wait(0.1)
    P._retreat(g, 0.06)


def edge_push(g, world, obj, overhang=0.03, speed=0.012, step=0.01, strokes=8, max_travel=0.45):
    """Make a rigid flat part (plate, panel, fragment, card >= 1.2 mm thick) lying on a high-friction support graspable:
    put the closed fingertips on the support BEHIND the part (opposite the support's nearest edge) and push the part
    horizontally by its side face until it overhangs that edge by `overhang` m (capped at 40 % of its length so it
    does not tip off). A person shoves a plate to the table edge to get a hand under it. Contact only: the push force
    goes through the closed pads along their width axis (not the finger slide). Re-aims every stroke from the part's
    current AABB (it may turn). Palm must stay clear of the whole scene; pads may touch only the part."""
    P = _P()
    t0 = world.t
    path = world.paths.get(obj, obj)
    lo, hi = _pts_box(world, obj)
    th = float(hi[2] - lo[2])
    if th < 0.0012:
        return P._res(world, t0, "no_engage", f"{obj}: {th * 1000:.1f} mm thick, no side face to push (slide_to_edge)")
    best = _support_under(world, path, lo, hi)
    if best is None:
        return P._res(world, t0, "no_engage", f"{obj}: nothing under it to push on")
    _, sup, slo, shi = best
    top = float(lo[2])
    cands = []
    for ax, sgn, edge in ((0, 1, shi[0]), (0, -1, slo[0]), (1, 1, shi[1]), (1, -1, slo[1])):
        far = hi[ax] if sgn > 0 else lo[ax]
        L = float(hi[ax] - lo[ax])
        ov = min(overhang, 0.2 * L)
        cands.append((sgn * (edge - far) + ov, ax, sgn, ov))
    cands.sort()
    guard = P._Guard(g, world)
    g.close(force=5, wait=0.3)
    tip = min(0.006, max(0.0006, 0.35 * th))          # pad tips this far above the support top (0.6 mm for a chip)
    why_not = []
    trace = []
    # the real edge along each direction from the part's centre (probe), not the support's AABB
    cx, cy = 0.5 * (lo[0] + hi[0]), 0.5 * (lo[1] + hi[1])
    real = []
    for _need, ax, sgn, ov in cands:
        e_ = _edge_along(world, path, cx, cy, top, ax, sgn)
        if e_ is None:
            continue
        far = hi[ax] if sgn > 0 else lo[ax]
        real.append((sgn * (e_ - far) + ov, ax, sgn, ov, e_))
    real.sort()
    for need, ax, sgn, ov, edge_real in real[:2]:     # nearest real edge, then the next one
        if need > max_travel:
            why_not.append(f"edge {['x', 'y'][ax]}{'+' if sgn > 0 else '-'} {need:.3f} m away")
            break
        q = (0.0, 0.0, 0.0, 1.0) if ax == 0 else _G().yaw_quat(90.0)
        moved = 0.0
        for k in range(int(strokes)):
            lo, hi = _pts_box(world, obj)
            far = hi[ax] if sgn > 0 else lo[ax]
            edge = edge_real
            rem = sgn * (edge - far) + ov
            Lax = float(hi[ax] - lo[ax])
            if rem <= 0.002:
                world.wait(0.3)                                   # hold the fingertips on it while it settles
                _back_off(g, world, ax, sgn)
                world.wait(0.5)
                lo2, hi2 = _pts_box(world, obj)
                if lo2[2] < top - 0.005:
                    return P._res(world, t0, "stalled", f"{obj}: fell off the {['x', 'y'][ax]}{'+' if sgn > 0 else '-'}"
                                  f" edge of {sup.split('/')[-1]} after the push (trace {trace[-6:]})", moved=round(moved, 4))
                far2 = hi2[ax] if sgn > 0 else lo2[ax]
                return P._res(world, t0, "engaged", f"pushed {obj} {moved:.3f} m; overhangs the {['x', 'y'][ax]}"
                              f"{'+' if sgn > 0 else '-'} edge of {sup.split('/')[-1]} by {sgn * (far2 - edge):.3f} m",
                              moved=round(moved, 4), axis=ax, sign=sgn, support=sup)
            back = lo[ax] if sgn > 0 else hi[ax]
            o = 1 - ax
            mid = 0.5 * (lo[o] + hi[o])
            span = 0.5 * (hi[o] - lo[o])
            pose = None
            gap_used = 0.02
            for off in (0.0, 0.3, -0.3, 0.6, -0.6):
                for gap in (0.012, 0.02):
                    for tz in (tip, min(th * 0.7, tip + 0.004)):
                        tcp = [0.0, 0.0, top + tz + 0.015]
                        tcp[ax] = back - sgn * (_G().PAD_HALF[0] + gap)
                        tcp[o] = mid + off * span
                        tcp = tuple(float(v) for v in tcp)
                        if P._clear(world, tcp, q, 0.0, ()) and P._clear(world, (tcp[0], tcp[1], tcp[2] + 0.06), q, 0.0, ()):
                            pose = tcp
                            gap_used = gap
                            break
                    if pose:
                        break
                if pose:
                    break
            if pose is None:
                why_not.append(f"{['x', 'y'][ax]}{'+' if sgn > 0 else '-'}: no clear fingertip pose behind it (stroke {k})")
                P._retreat(g, 0.06)
                break
            above = (pose[0], pose[1], pose[2] + 0.06)
            if not P._travel(g, world, above, q, 0.0, ()):
                why_not.append(f"{['x', 'y'][ax]}{'+' if sgn > 0 else '-'}: no path to the push pose")
                break
            g.move_to(pose, q, speed=0.02)
            world.wait(0.1)
            why = guard.check()
            if why:
                P._retreat(g, 0.06)
                return P._res(world, t0, "guard:" + why, f"placing behind {obj}")
            stalls = 0
            # the pads start gap_used behind the part's back face: the stroke covers that gap plus the remaining push
            # (+8 mm), else the last strokes near the edge end before the part has moved (EM1-0114 g9 stopped 6 mm short)
            stroke = min(0.06 + gap_used, rem + gap_used + 0.008)
            done = 0.0
            hist = []
            while done < stroke:
                c0 = _pts_box(world, obj)
                far0 = c0[1][ax] if sgn > 0 else c0[0][ax]
                rem0 = sgn * (edge - far0) + ov
                near = rem0 < 0.03
                d = min(step, stroke - done, max(0.001, 0.4 * rem0) if near else step)   # creep near the edge
                p_ = list(g.target_pos)
                p_[ax] += sgn * d
                g.move_to(tuple(p_), q, speed=float(speed) * (0.5 if near else 1.0))
                world.wait(0.1 if near else 0.05)
                done += d
                c1 = _pts_box(world, obj)
                fol = sgn * (0.5 * (c1[0][ax] + c1[1][ax]) - 0.5 * (c0[0][ax] + c0[1][ax]))
                moved += max(0.0, fol)
                why = guard.check()
                if why:
                    P._retreat(g, 0.06)
                    return P._res(world, t0, "guard:" + why, f"pushing {obj} after {moved:.3f} m", moved=round(moved, 4))
                trace.append(round(sgn * (edge - (c1[1][ax] if sgn > 0 else c1[0][ax])), 4))
                # stall = the part followed < 30 % of the last >= 8 mm of fingertip travel after the pads reached it
                # (per-step test was noise-bound for the 1-2 mm creep steps near the edge)
                hist.append((d, fol))
                wd = wf = 0.0
                for dd, ff in reversed(hist):
                    wd += dd
                    wf += ff
                    if wd >= 0.008:
                        break
                if done > gap_used + 0.008 and wd >= 0.008 and wf < 0.3 * wd:
                    stalls += 1
                    if stalls >= 2:
                        break
                else:
                    stalls = 0
                far = c1[1][ax] if sgn > 0 else c1[0][ax]
                if sgn * (edge - far) + ov <= 0.002:
                    break
            if stalls >= 2:
                P._retreat(g, 0.06)
                why_not.append(f"{['x', 'y'][ax]}{'+' if sgn > 0 else '-'}: part does not move (pushed {moved:.3f} m; "
                               f"edge-far trace {trace[-6:]}, overhang target {ov:.3f})")
                break                                  # pinned (stuck on something): try the other edge
            world.wait(0.3)
            _back_off(g, world, ax, sgn)
    lo, hi = _pts_box(world, obj)
    return P._res(world, t0, "stalled", f"{obj}: could not push it over an edge of {sup.split('/')[-1]}: "
                  + "; ".join(why_not or ["strokes used up"]))
