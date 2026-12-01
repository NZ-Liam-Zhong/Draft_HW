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
def screw_twist(g, world, screw, until, force=10.0, step_deg=15.0, max_turns=8.0, max_sim_s=150.0):
    """Fingertip friction twist for heads that cannot be pinched (flush heads, 0.8 mm proud phone screws): the
    closed pads press axially on the head centre with a force-limited press (harness g.press, `force` N) and the
    gripper turns about the manifest screw axis in `step_deg` steps, re-pressing every step so the pads follow the
    head as it rises or sinks along the pitch. Direction from the target: loosening for threaded/loose, tightening
    for seated. Contact only (friction); the runtime cracks / unthreads / seats from the head's own motion.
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
    Z = ax
    Y0 = geo.e1
    q0 = _quat_cols(P._cross(Y0, Z), Y0, Z)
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
    while world.t - t0 < max_sim_s and abs(ang) < max_turns * 2 * math.pi:
        g.press(P._mul(Z, -1.0), float(force), max_travel=0.004, speed=0.004)
        world.wait(0.1)
        rel = P._sub(g.target_pos, tip0)
        rel = P._sub(rel, P._mul(ax, P._dot(rel, ax)))           # lateral offset from the axis line (keep it)
        axial = P._dot(P._sub(g.target_pos, tip0), ax)
        ang += sgn * step
        q = P._qmul(P._aa(ax, ang), q0)
        p_new = P._add(tip0, P._add(P._mul(ax, axial), P._rot(P._aa(ax, sgn * step), rel)))
        g.move_to(p_new, q, speed=0.005)
        n += 1
        why = guard.check()
        if why:
            p_ = g.target_pos
            g.move_to(P._add(p_, P._mul(Z, 0.03)), g.target_quat, speed=0.02)
            return P._res(world, t0, "guard:" + why, f"fingertip twist at {math.degrees(ang):.0f} deg",
                          state=sc.state)
        if sc.state != states[-1]:
            states.append(sc.state)
        if sc.state == until:
            break
        geo.update()
        tip0 = P._add(geo.line, P._mul(ax, geo.top))               # follow the head along the axis
    p_ = g.target_pos
    g.move_to(P._add(p_, P._mul(Z, 0.03)), g.target_quat, speed=0.02)
    ok = sc.state == until
    return P._res(world, t0, "engaged" if ok else "stalled",
                  f"fingertip twist {math.degrees(ang):.0f} deg at {force:.0f} N: states {states}",
                  state=sc.state, steps=n)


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
    t_cap = max(60.0, 30.0 + 1000.0 * need)   # ~1 mm/s on a sheet (019fea70 membrane: 62 mm in 60 s)
    while moved < need - 1e-4 and world.t - t0 < t_cap:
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
        # longer drags while the edge is far (each re-press costs ~2 s of sim time), 1 cm near it
        d = min(step * (2.5 if need - moved > 0.06 else 1.0), need - moved)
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
        ov = min(overhang, 0.4 * L)          # docstring: at most 40 % of its length (COM stays on the support)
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
