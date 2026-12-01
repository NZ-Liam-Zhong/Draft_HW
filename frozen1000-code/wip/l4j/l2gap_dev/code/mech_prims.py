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
    """Panel geometry about the hinge: centre, radial unit (pivot -> centre, perpendicular to the axis), reach R,
    thickness direction t and half thickness, centre along the axis, half width along the axis. From the body's
    main collider (the flat collider child with the largest face, e.g. b972 flap_left/panel) when the body's own box
    is much thicker than it (tabs / dust flaps under the same body put the trailing face cm off the real panel,
    so every push pressed air), else from the body's box."""
    pb = _panel_box(world, body, axis, pivot)
    ext = _main_collider_extent(world, body)
    if ext is None or pb is None:
        return pb
    pc = _panel_box(world, body, axis, pivot, ext)
    if pc is not None and pc["half_t"] < 0.6 * pb["half_t"] and pc["R"] > 0.5 * pb["R"]:
        P = _P()
        pc["from"] = "main collider"
        pc["t_off"] = P._dot(P._sub(pc["ctr"], pivot), pc["t"])     # the panel's mid-plane off the pivot plane
        return pc
    return pb


_MAINCOL = {}


def _main_collider_extent(world, body):
    """(lo, hi) in the body frame of the body's collider prim with the largest face (two largest box dims)."""
    if body in _MAINCOL:
        return _MAINCOL[body]
    from pxr import Usd, UsdGeom, UsdPhysics
    bp = world._stage.GetPrimAtPath(world.paths.get(body, body))
    best = None
    if bp:
        cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.guide])
        for p in Usd.PrimRange(bp):
            if p != bp and p.HasAPI(UsdPhysics.RigidBodyAPI):
                continue
            if not p.HasAPI(UsdPhysics.CollisionAPI):
                continue
            r = cache.ComputeRelativeBound(p, bp).ComputeAlignedRange()
            lo, hi = tuple(r.GetMin()), tuple(r.GetMax())
            dims = sorted(h - l for l, h in zip(lo, hi))
            face = dims[1] * dims[2]
            if best is None or face > best[0]:
                best = (face, (lo, hi))
    _MAINCOL[body] = best[1] if best else None
    return _MAINCOL[body]


def _panel_box(world, body, axis, pivot, ext=None):
    P = _P()
    p, q = world.pose(body)
    lo, hi = ext if ext is not None else world.local_extent(body)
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
    w_ax = sum(abs(P._dot(axes[i], axis)) * half[i] for i in range(3))
    return {"ctr": ctr, "ru": ru, "R": R, "t": t, "half_t": half[k] * abs(P._dot(axes[k], t)) + 1e-4,
            "c_ax": P._dot(P._sub(ctr, pivot), axis), "body": body, "w_ax": w_ax}


def _panel_pts(world, body, axis, pivot):
    import numpy as np
    try:
        X = np.asarray(world.points(body), float)
    except Exception:  # noqa: BLE001
        return None
    if X.ndim != 2 or len(X) < 8:
        return None
    a = np.asarray(axis, float)
    a /= np.linalg.norm(a)
    V = X - np.asarray(pivot, float)
    along = V @ a
    Vr = V - np.outer(along, a)
    c = Vr.mean(0)
    if np.linalg.norm(c) < 1e-6:
        return None
    ru = c / np.linalg.norm(c)
    t = np.cross(a, ru)
    R = float((Vr @ ru).max())
    tt = Vr @ t
    half_t = float(np.ptp(tt)) / 2 + 1e-4
    ctr = np.asarray(pivot, float) + a * float(along.mean()) + c + t * float(tt.mean())
    return {"ctr": tuple(map(float, ctr)), "ru": tuple(map(float, ru)), "R": R, "t": tuple(map(float, t)),
            "half_t": half_t, "c_ax": float((along.min() + along.max()) / 2), "body": body,
            "w_ax": float(np.ptp(along)) / 2, "from": "points", "t_off": float((tt.min() + tt.max()) / 2)}


def _unwrap_joint(jg):
    """PhysX reports a revolute joint near +-pi on the other branch (c03a lid: -3.1416 with limits [0, pi]): map
    the value into the limits by +-2 pi so the push direction is right."""
    raw = jg.value
    lim = getattr(jg, "limits", None) or (None, None)
    lo, hi = (lim[0], lim[1]) if len(lim) == 2 else (None, None)
    if lo is None or hi is None:
        return jg

    def val():
        v = raw()
        if not (lo - 0.3 <= v <= hi + 0.3):
            for k in (1.0, -1.0):
                if lo - 0.3 <= v + k * 2 * math.pi <= hi + 0.3:
                    return v + k * 2 * math.pi
        return v
    jg.value = val
    return jg


def _qalign(q, ref):
    """q in the hemisphere of ref (q and -q are the same rotation; an interpolating move between them spins)."""
    if ref is None:
        return tuple(q)
    if sum(a * b for a, b in zip(q, ref)) < 0:
        return tuple(-x for x in q)
    return tuple(q)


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
    t_body = P._norm(P._cross(axis, ru))                       # the panel's own +t (t_off is measured along it)
    line = P._add(P._add(pivot, P._add(P._mul(axis, pan["c_ax"]), P._mul(ru, r))),
                  P._mul(t_body, pan.get("t_off", 0.0)))         # on the mid-plane of the panel
    ht = _back_depth(world, pan.get("body"), P._add(P._add(pivot, P._mul(axis, pan["c_ax"])),
                                                    P._mul(t_body, pan.get("t_off", 0.0))), axis, ru, t, r,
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
        tips = P._add(P._add(pivot, P._add(P._mul(axis, pan["c_ax"]), P._mul(ru, tip_r))),
                      P._mul(t_body, pan.get("t_off", 0.0)))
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
    # (d) scoop from the panel's side edge: fingers along the hinge axis, entering under / behind the panel from
    # beyond its side edge (palm outside the panel, 70 mm out along the axis); the closed pads' +X face (X = t) pushes
    # the trailing face. For a flap folded flat (lying open near the table, or flat against the box) where the
    # trailing face points down / into the box: the pads slide into the wedge gap near the hinge, the palm stays out.
    for side in (1.0, -1.0):
        Z = P._mul(axis, side)
        X = t
        Y = P._cross(Z, X)
        q = _quat_cols(X, Y, Z)
        inset = min(0.025, max(0.008, pan.get("w_ax", 0.03) - 0.005))
        tips = P._add(c, P._mul(axis, side * (pan.get("w_ax", 0.03) - inset) - P._dot(P._sub(c, line), axis)))
        tcp = P._add(tips, P._add(P._mul(Z, 0.015), P._mul(t, -(G.PAD_HALF[0] + 0.001))))
        out.append((tcp, q, "scoop"))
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
    jg = _unwrap_joint(P._JointGeo(world, prim, is1))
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
    bad = set()
    flipped = False
    q_cmd = None

    def _bo(gr, push_dir, dist):
        # back off from where the gripper IS, keeping the commanded orientation: after g.stop() the harness's
        # target quaternion can come back sign-flipped and a move to it spins the gripper (b972: palm hit the flap)
        p = gr.tcp()[0]
        q = _qalign(tuple(gr.target_quat), q_cmd)
        gr.move_to(P._add(p, P._mul(push_dir, -dist)), q, speed=0.05)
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
        order += [(f, "scoop") for f in (0.85, 0.7, 0.55, 0.4, 0.25) if (f, "scoop") != cur]
        order = [o for o in order if o not in bad]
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
                _bo(g, P._norm(P._cross(axis, pan["ru"])), 0.03)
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
                _bo(g, tdir, 0.03)
                switches += 1
            pre = P._add(tcp, P._mul(tdir, -0.03))
            if kind == "scoop":     # slide in from beyond the side edge along the fingers (the wedge under the panel)
                pre = P._add(tcp, P._rot(q, (0.0, 0.0, 0.045)))
            if not P._travel(g, world, pre, q, 0.0, (mov,)):
                bad.add((frac, kind))                   # unreachable now: try the next pose family
                cur = None
                if len(bad) > 12:
                    return P._res(world, t0, "no_engage", f"no clear path to a push pose at value {v:.4f}",
                                  value=round(v, 4))
                continue
            g.move_to(tcp, q, speed=0.03)
            q_cmd = tuple(q)
            cur = (frac, kind)
            # make contact: force-limited press along the push direction (the computed contact offset can stand off
            # the real surface: GX011176 pushed with 0.0 N pad force for every step)
            g.press(tdir, 3.0, max_travel=0.03 + 2 * pan["half_t"], speed=0.01)
            f_c = g.contact_force()
            g.stop()
            if f_c < 0.3:
                # pressed air (the box overstates the panel: b972 cardboard flap, box 4.7 cm thick): do not step
                # blind (the palm met the flap's edge), try the next pose family
                _bo(g, tdir, 0.03 + 2 * pan["half_t"])
                bad.add((frac, kind))
                cur = None
                if len(bad) > 12:
                    return P._res(world, t0, "no_engage", f"no push pose touches the panel at value {v:.4f}",
                                  value=round(v, 4))
                continue
        # step from where the gripper actually is (in contact), rotated with the panel about the hinge
        p_now, q_now = tuple(g.target_pos), _qalign(tuple(g.target_quat), q_cmd)
        tcp2 = P._rot_about(p_now, axis, ang, pivot)
        q2 = P._qmul(P._aa(axis, ang), q_now)
        if not _pose_ok(world, tcp2, q2, mov):
            cur = None
            continue
        g.move_to(tcp2, q2, speed=speed)
        q_cmd = tuple(q2)
        g.press(P._norm(P._cross(P._mul(axis, s_body), P._sub(tcp2, pivot))), 3.0, max_travel=0.01, speed=0.01)
        f_step = g.contact_force()
        g.stop()
        n += 1
        why = guard.check()
        if why:
            _bo(g, tdir, 0.03)
            return P._res(world, t0, "guard:" + why, f"{kind} push at value {v:.4f}", value=round(jg.value(), 4))
        v2 = jg.value()
        if (v2 - last_v) * s < -0.3 * step and not flipped and f_step > 0.3:
            # the joint turned the other way than the push (its PhysX angle runs against the axis we derived:
            # b972 flap_left went 2.93 -> 2.967 while pushed to close): flip the push sense once and re-plan
            flipped = True
            s_body = -s_body
            _bo(g, tdir, 0.03)
            cur, stall, last_v = None, 0, v2
            bad = set()
            continue
        if abs(v2 - last_v) < 0.2 * step:
            stall += 1
            if stall >= 4:
                _bo(g, tdir, 0.03)
                return P._res(world, t0, "stalled", f"joint stopped at {v2:.4f} (target {target:.4f})",
                              value=round(v2, 4), limits=jg.limits)
        else:
            stall = 0
        last_v = v2
    v = jg.value()
    p_, q_ = g.target_pos, _qalign(tuple(g.target_quat), q_cmd)   # back out along the gripper's back axis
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


# -------------------------------------------------------------------------------------------------- film bags
def world_aabb(world, path):
    """World AABB of any prim (a collider prim's own transform and scale included). world.bbox(<collider path>)
    combines the collider's self-relative bound with its BODY pose, which drops the collider's local offset/scale
    (019fea70: the desk's extent came out wrong)."""
    from pxr import Usd, UsdGeom
    prim = world._stage.GetPrimAtPath(world.paths.get(path, path))
    cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.guide])
    r = cache.ComputeWorldBound(prim).ComputeAlignedRange()
    return tuple(r.GetMin()), tuple(r.GetMax())


def _bag_tris(world, bag, n_pts):
    """Triangles of the bag's simulated surface (omniphysics:restTriVtxIndices, else a triangle Mesh), indexed like
    world.points(bag) when the vertex counts agree."""
    import numpy as np
    from pxr import Usd, UsdGeom
    root = world._stage.GetPrimAtPath(world.paths.get(bag, bag))
    best = None
    for p in Usd.PrimRange(root):
        a = p.GetAttribute("omniphysics:restTriVtxIndices")
        if a and a.HasAuthoredValue():
            t = np.array([tuple(v) for v in a.Get()], int).reshape(-1, 3)
            if t.size and t.max() < n_pts:
                return t, str(p.GetPath())
        if best is None and p.IsA(UsdGeom.Mesh):
            m = UsdGeom.Mesh(p)
            c = np.array(m.GetFaceVertexCountsAttr().Get() or [], int)
            idx = np.array(m.GetFaceVertexIndicesAttr().Get() or [], int)
            if c.size and (c == 3).all() and idx.max() < n_pts and len(m.GetPointsAttr().Get() or []) == n_pts:
                best = (idx.reshape(-1, 3), str(p.GetPath()))
    return best if best else (None, None)


def _bag_mesh_own(world, bag):
    """(points, triangles) of the bag's surface mesh from the stage itself (its own points attribute: the authored
    / last-written shape), for bags whose evaluator point set is a resampling (26d5 work_bag: 400 points)."""
    import numpy as np
    from pxr import Usd, UsdGeom
    root = world._stage.GetPrimAtPath(world.paths.get(bag, bag))
    for p in Usd.PrimRange(root):
        if not p.IsA(UsdGeom.Mesh):
            continue
        m = UsdGeom.Mesh(p)
        pts = m.GetPointsAttr().Get()
        if not pts:
            continue
        P = np.array([tuple(v) for v in pts], float)
        a = p.GetAttribute("omniphysics:restTriVtxIndices")
        if a and a.HasAuthoredValue():
            t = np.array([tuple(v) for v in a.Get()], int).reshape(-1, 3)
        else:
            c = np.array(m.GetFaceVertexCountsAttr().Get() or [], int)
            idx = np.array(m.GetFaceVertexIndicesAttr().Get() or [], int)
            if not c.size or not (c == 3).all():
                continue
            t = idx.reshape(-1, 3)
        if t.size and t.max() < len(P):
            X = UsdGeom.Xformable(p).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
            W = np.array([tuple(X.Transform(tuple(map(float, v)))) for v in P], float)
            return W, t
    return None, None


def _seal_strips(world):
    """{seal name: [top_k world positions]} for every seal mechanism with strip bodies."""
    import numpy as np
    out = {}
    root = world._stage.GetPrimAtPath("/root/Mechanisms")
    if not root:
        return out
    for ch in root.GetChildren():
        tops = []
        for k in range(64):
            if not world._stage.GetPrimAtPath(f"{ch.GetPath()}/top_{k}"):
                break
            try:
                tops.append(np.asarray(world.pose(f"{ch.GetPath()}/top_{k}")[0], float))
            except Exception:  # noqa: BLE001
                break
        if tops:
            out[ch.GetName()] = tops
    return out


def bag_mouth(world, bag):
    """Mouth of a film pouch from its simulated surface: the boundary loop of the triangle mesh (an open pouch has
    exactly one = its mouth). Returns the mouth centre M (on the bottom layer), inward unit d (xy, mouth -> closed
    end), lateral unit perp, mouth width, bag length along d, bottom-layer z at the mouth, the top layer's height
    there, and the nearest seal mechanism (strips within 4 cm of the mouth). Falls back to the highest film when the
    mesh topology is not available ('from' says which)."""
    import numpy as np
    B = np.asarray(world.points(bag), float)
    C = B.mean(0)
    tri, mpath = _bag_tris(world, bag, len(B))
    src = "boundary loop"
    if tri is None:
        W, t2 = _bag_mesh_own(world, bag)
        if W is not None:
            B, tri, mpath = W, t2, "stage mesh points"
            C = B.mean(0)
            src = "boundary loop (stage mesh points)"
    loop = None
    if tri is not None:
        from collections import defaultdict
        ec = defaultdict(int)
        for a, b, c in tri:
            for u, v in ((a, b), (b, c), (c, a)):
                ec[(min(u, v), max(u, v))] += 1
        adj = defaultdict(list)
        for (u, v), k in ec.items():
            if k == 1:
                adj[u].append(v)
                adj[v].append(u)
        seen, loops = set(), []
        for s in adj:
            if s in seen:
                continue
            comp, st = [], [s]
            seen.add(s)
            while st:
                x = st.pop()
                comp.append(x)
                for y in adj[x]:
                    if y not in seen:
                        seen.add(y)
                        st.append(y)
            loops.append(comp)
        loops.sort(key=len, reverse=True)
        # a pouch: one loop that does not run around the whole rim (its extent along some axis is much shorter
        # than the bag's); a flat sheet's single loop is its whole rim
        if loops:
            L = B[loops[0]]
            ext_b = np.ptp(B[:, :2], 0)
            ext_l = np.ptp(L[:, :2], 0)
            if len(loops) == 1:            # an open pouch has exactly one boundary loop: its mouth
                loop = loops[0]
            elif len(loops) >= 1 and (ext_l < 0.6 * ext_b).any():
                loop = loops[0]
    if loop is None:
        src = ("highest 5% of the film (no mouth loop: " + ("no triangle topology for %d points" % len(B) if tri is None
               else "%d boundary loops, largest %d pts" % (len(loops), len(loops[0]) if loops else 0)) + ")")
        Mb = B[B[:, 2] >= np.percentile(B[:, 2], 95)]
    else:
        Mb = B[loop]
    M = Mb.mean(0)
    d = (C - M)[:2]
    if np.linalg.norm(d) < 1e-3:
        raise RuntimeError(f"bag {bag}: mouth direction undefined ({src})")
    d /= np.linalg.norm(d)
    perp = np.array([-d[1], d[0]])
    width = float(np.ptp((Mb[:, :2] - M[:2]) @ perp))
    length = float(((B[:, :2] - M[:2]) @ d).max())
    near = B[np.linalg.norm(B[:, :2] - M[:2], axis=1) < 0.03]
    z_bot = float(np.percentile(near[:, 2], 10)) if len(near) else float(B[:, 2].min())
    z_top = float(np.percentile(Mb[:, 2], 90))
    seal, sdist, strips = None, None, None
    for nm, tops in _seal_strips(world).items():
        T = np.array(tops)
        dist = float(np.min(np.linalg.norm(T[:, :2] - M[:2], axis=1)))
        if dist < 0.04 and (sdist is None or dist < sdist):
            seal, sdist, strips = nm, dist, T
    return {"from": src, "mesh": mpath, "M": np.array([M[0], M[1], z_bot]), "d": d, "perp": perp, "width": width,
            "length": length, "z_bot": z_bot, "z_top": z_top, "n_mouth_pts": int(len(Mb)), "seal": seal,
            "seal_dist": sdist, "strips": strips, "centre": C}


class HeldItem:
    """The item's box rigidly attached to the gripper TCP (as gripped now): its world OBB at any TCP pose."""

    def __init__(self, world, g, item):
        P = _P()
        self.world = world
        lo, hi = world.local_extent(item)
        self.c_loc = tuple((a + b) / 2 for a, b in zip(lo, hi))
        self.half = tuple((b - a) / 2 for a, b in zip(lo, hi))
        pb, qb = world.pose(item)
        pt, qt = g.tcp()
        qi = P._conj(qt)
        self.rel_p = P._rot(qi, P._sub(pb, pt))
        self.rel_q = P._qmul(qi, qb)

    def obb(self, tcp, q, margin=0.001):
        P = _P()
        pb = P._add(tcp, P._rot(q, self.rel_p))
        qb = P._qmul(q, self.rel_q)
        return P._add(pb, P._rot(qb, self.c_loc)), tuple(h + margin for h in self.half), qb

    def corners(self, tcp, q):
        P = _P()
        c, h, qb = self.obb(tcp, q, 0.0)
        return [P._add(c, P._rot(qb, (sx * h[0], sy * h[1], sz * h[2])))
                for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]

    def clear(self, tcp, q, ignore):
        c, h, qb = self.obb(tcp, q)
        return not self.world.overlap(c, h, qb, ignore=("/World/Doab",) + tuple(ignore))

    def hits(self, tcp, q, ignore):
        c, h, qb = self.obb(tcp, q)
        return self.world.overlap(c, h, qb, ignore=("/World/Doab",) + tuple(ignore))


def _assembly_clear(world, g, held, tcp, q, ign):
    P = _P()
    return P._clear(world, tcp, q, g.width(), ign) and held.clear(tcp, q, ign)


def _assembly_hits(world, g, held, tcp, q, ign):
    P = _P()
    return sorted(set(P._hits(world, tcp, q, g.width(), ign)) | set(held.hits(tcp, q, ign)))


def _seg_clear(world, g, held, a, b, ign, step=0.01):
    """(clear, first blocked sample (pos, hits)) along a straight TCP segment a=(p,q) -> b=(p,q)."""
    G = _G()
    n = max(1, int(math.dist(a[0], b[0]) / step + 0.999), int(G.qangle(a[1], b[1]) / 0.1 + 0.999))
    for k in range(n + 1):
        u = k / n
        p = tuple(x + u * (y - x) for x, y in zip(a[0], b[0]))
        q = G.slerp(a[1], b[1], u)
        if not _assembly_clear(world, g, held, p, q, ign):
            return False, (tuple(round(v, 4) for v in p), [h.split("/")[-1] for h in
                                                            _assembly_hits(world, g, held, p, q, ign)][:4])
    return True, None


def plan_bag_entry(world, g, held, mouth, ign, clearance=0.003, inside=0.012, tilts=(0, 15, 30, 45),
                   yaw_step=15):
    """Plan how the held item goes into the pouch: a yaw of the whole gripper+item about world z (smallest lateral
    width across the mouth, item fitting the bag length), then an entry line that ends with the item level on the
    bottom film `clearance` above it, its trailing face `inside` m past the mouth. The entry comes in level from
    outside the mouth if that is clear, else nose-down at the first clear tilt from `tilts` (deg) over a wall or a
    neighbour, pivoting level at the mouth. Every segment is checked with the gripper boxes AND the item's box
    (bag, item ignored). Returns a dict with the waypoint list or the first blockage per option."""
    import numpy as np
    P, G = _P(), _G()
    d3 = np.array([mouth["d"][0], mouth["d"][1], 0.0])
    perp3 = np.array([mouth["perp"][0], mouth["perp"][1], 0.0])
    M = np.asarray(mouth["M"], float)
    pt0, qt0 = g.tcp()
    pt0 = np.asarray(pt0, float)
    best = None
    for k in range(0, 360, yaw_step):
        qz = P._aa((0, 0, 1), math.radians(k))
        q = P._qmul(qz, qt0)
        cs = np.array(held.corners(tuple(pt0), q))
        lat = float(np.ptp(cs @ perp3))
        lng = float(np.ptp(cs @ d3))
        # fingers' lateral reach too (pads at the current width)
        bx = P._boxes(tuple(pt0), q, g.width())
        fl = []
        for c, h, qq in bx[1:]:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        fl.append(np.asarray(P._add(c, P._rot(qq, (sx * h[0], sy * h[1], sz * h[2])))))
        flat = float(np.ptp(np.concatenate([cs, np.array(fl)]) @ perp3))
        score = max(lat, flat) + (10.0 if lng > mouth["length"] - 0.01 else 0.0)
        if best is None or score < best[0]:
            best = (score, k, q, lat, flat, lng)
    _, yaw, q_lvl, lat, flat, lng = best
    out = {"yaw_deg": yaw, "lateral_m": round(max(lat, flat), 4), "item_lateral_m": round(lat, 4),
           "mouth_width_m": round(mouth["width"], 4), "item_len_m": round(lng, 4), "options": []}
    # final pose: item bottom at z_bot + clearance, trailing face `inside` past the mouth (or as deep as fits)
    cs = np.array(held.corners(tuple(pt0), q_lvl))
    zmin = float(cs[:, 2].min())
    s_min = float(((cs - pt0) @ d3).min())
    s_max = float(((cs - pt0) @ d3).max())
    depth_trail = min(inside, max(0.0, mouth["length"] - 0.006 - (s_max - s_min)))
    lat_off = float(((cs - pt0) @ perp3).mean())             # item centre beside the TCP, across the mouth
    tcp_f = M + d3 * (depth_trail - s_min) - perp3 * lat_off
    tcp_f[2] = float(pt0[2]) + (mouth["z_bot"] + clearance - zmin)
    nose_off = s_max          # TCP -> nose along d
    # level entry start: nose 2 cm outside the mouth
    for tilt in tilts:
        th = math.radians(tilt)
        axis = tuple(np.cross(d3, (0.0, 0.0, -1.0)))
        if tilt == 0:
            start = M + d3 * (-0.02 - nose_off) - perp3 * lat_off
            start[2] = tcp_f[2]
            wps = [(tuple(start + np.array([0, 0, 0.06])), q_lvl), (tuple(start), q_lvl), (tuple(tcp_f), q_lvl)]
        else:
            qt = P._qmul(P._aa(axis, th), q_lvl)
            # nose (lowest leading point) of the tilted assembly relative to the TCP
            cs_t = np.array(held.corners((0.0, 0.0, 0.0), qt))
            lead = cs_t[np.argmax(cs_t @ d3 - 0.3 * cs_t[:, 2])]
            entry = M + d3 * 0.005
            entry[2] = mouth["z_bot"] + clearance
            u = d3 * math.cos(th) - np.array([0, 0, 1.0]) * math.sin(th)
            lat_t = float((cs_t @ perp3).mean())
            tcp_e = entry - lead + perp3 * (float(lead @ perp3) - lat_t)   # nose at the entry point, tilted
            tcp_s = tcp_e - u * (s_max - s_min + 0.03)
            # pivot level about the nose while moving 1 cm in, then slide to the final pose
            nose_l = cs[np.argmax((cs - pt0) @ d3)] - pt0
            tcp_lv = entry + d3 * 0.01 - nose_l + perp3 * (float(nose_l @ perp3) - lat_off)
            tcp_lv[2] = tcp_f[2]
            wps = [(tuple(tcp_s + np.array([0, 0, 0.06])), qt), (tuple(tcp_s), qt), (tuple(tcp_e), qt),
                   (tuple(tcp_lv), q_lvl), (tuple(tcp_f), q_lvl)]
        ok, blk = True, None
        # the first leg (from wherever the gripper is, above) is travelled by the caller's collision-checked travel
        for a, b in zip(wps[:-1], wps[1:]):
            ok, blk = _seg_clear(world, g, held, a, b, ign)
            if not ok:
                break
        out["options"].append({"tilt": tilt, "ok": ok, "blocked_at": blk})
        if ok:
            out.update({"tilt": tilt, "waypoints": [(tuple(round(float(x), 5) for x in p), tuple(q)) for p, q in wps],
                        "final": tuple(float(x) for x in tcp_f), "q_level": q_lvl})
            return out
    return out
