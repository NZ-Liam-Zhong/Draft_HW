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
    if os.environ.get("L2G_PRECRACK") == "1" and sc.state == "seated":   # TEST ONLY: break the weld like tf_diag
        from pxr import UsdPhysics
        for j in sc.j_seated:
            UsdPhysics.Joint(sc.stage.GetPrimAtPath(j)).GetJointEnabledAttr().Set(False)
            P._runtime(world).joint_broken(j)
        world.wait(0.3)
        _twist_log({"ev": "precrack", "state": sc.state, "axial_mm": 1000 * float(sc.last.get("axial_m", 0.0) or 0.0)})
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
