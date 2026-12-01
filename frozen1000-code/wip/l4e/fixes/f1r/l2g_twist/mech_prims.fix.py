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
                return P._res(world, t0, "no_engage", f"no clear path to a {kind} push pose at value {v:.4f}",
                              value=round(v, 4))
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


def screw_twist(g, world, screw, until, force=10.0, step_deg=15.0, max_turns=8.0, max_sim_s=150.0):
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
            slo, shi = world.bbox(h)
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
    need, ax, sgn = min(cands)
    if need > max_travel:
        return P._res(world, t0, "no_engage", f"{obj}: nearest edge of {sup.split('/')[-1]} is {need:.3f} m away")
    e = [0.0, 0.0, 0.0]
    e[ax] = float(sgn)
    e = tuple(e)
    guard = P._Guard(g, world)
    q = (0.0, 0.0, 0.0, 1.0) if ax == 0 else _G().yaw_quat(90.0)
    g.close(force=5, wait=0.3)
    moved, n = 0.0, 0
    while moved < need - 1e-4 and world.t - t0 < 60.0:
        pts = np.asarray(world.points(obj))
        lo, hi = pts.min(0), pts.max(0)
        ctr = 0.5 * (lo + hi)
        # finger on the back half (opposite the edge), 1/4 of the part's length from its centre
        back = [float(ctr[0]), float(ctr[1])]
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
        d = min(step, need - moved)
        p_ = g.target_pos
        g.move_to((p_[0] + e[0] * d, p_[1] + e[1] * d, p_[2]), q, speed=0.01)
        world.wait(0.1)
        pts2 = np.asarray(world.points(obj))
        c1 = 0.5 * (pts2.min(0) + pts2.max(0))
        follow = float((c1 - c0)[ax] * sgn)
        moved += max(0.0, follow)
        n += 1
        why = guard.check()
        if why:
            P._retreat(g, 0.04)
            return P._res(world, t0, "guard:" + why, f"sliding {obj} after {moved:.3f} m")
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
