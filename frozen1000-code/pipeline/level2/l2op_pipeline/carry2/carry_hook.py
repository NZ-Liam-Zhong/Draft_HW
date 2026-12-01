
# ---- l2op CARRY TEST (path feasibility; coordinator 2026-11-29T03:05Z option D) ----
# No grasp synthesis: the empty gripper goes (collision-checked) to a top-down pose just above the object (pad tips
# ~5 mm above its top), a PhysX FixedJoint palm<->object is authored at the CURRENT relative pose, the assembly
# (object voxels + gripper boxes) is carried along a collision-free planned path (planner_lib plan_transit / RRT),
# lowered to the goal pose, the joint is removed (release), the gripper retreats; level2.py then scores the CORE checks.
# Statuses re-use the planner vocabulary so fgrip's summary works: no_path(empty gripper) = attach pose unreachable,
# attach_failed, no_path = no collision-free carry path, slipped = object left the joint pose, placed.
from collections import Counter
_CJ = {}           # object name -> [(gripper path, joint prim path)]
_CJ_N = [0]


def _c_body(name):
    from pxr import UsdPhysics
    st = world._stage
    pr = st.GetPrimAtPath(obj_path(name))
    q = pr
    while q and str(q.GetPath()) != "/":
        if q.HasAPI(UsdPhysics.RigidBodyAPI):
            return str(q.GetPath())
        q = q.GetParent()
    from pxr import Usd
    for d in Usd.PrimRange(pr):
        if d.HasAPI(UsdPhysics.RigidBodyAPI):
            return str(d.GetPath())
    return None


def _c_soft(name):
    """The object's prim (or a descendant) is a deformable body (volume/surface deformable or particle cloth)."""
    from pxr import Usd
    pr = world._stage.GetPrimAtPath(obj_path(name))
    if not pr:
        return False
    for d in Usd.PrimRange(pr):
        if any(("Deformable" in x or "ParticleCloth" in x or "ParticleSet" in x) for x in d.GetAppliedSchemas()):
            return True
    return False


def _c_attach(gr, name):
    from pxr import UsdPhysics, Gf, Sdf
    body = _c_body(name)
    if body is None:
        return None, ("no rigid body prim: deformable object, NOT_RUN_SOFT (tool: no soft-body attach in the carry test)"
                      if _c_soft(name) else "no rigid body prim")
    palm = gr.path + "/palm"
    t0 = world._physx.get_rigidbody_transformation(palm)
    t1 = world._physx.get_rigidbody_transformation(body)
    if not (t0 and t0.get("ret_val") and t1 and t1.get("ret_val")):
        return None, "no PhysX pose for palm/body"
    pp, pq = tuple(t0["position"]), tuple(t0["rotation"])   # quat xyzw
    po, qo = tuple(t1["position"]), tuple(t1["rotation"])
    lp = Rm(pq).T @ (_np.asarray(po) - _np.asarray(pp))
    lq = qn(qmul(qinv(pq), qo))
    _CJ_N[0] += 1
    jp = f"{gr.path}/l2op_carry_joint_{_CJ_N[0]}"
    j = UsdPhysics.FixedJoint.Define(world._stage, jp)
    j.CreateBody0Rel().SetTargets([Sdf.Path(palm)])
    j.CreateBody1Rel().SetTargets([Sdf.Path(body)])
    j.CreateLocalPos0Attr(Gf.Vec3f(*[float(v) for v in lp]))
    j.CreateLocalRot0Attr(Gf.Quatf(float(lq[3]), float(lq[0]), float(lq[1]), float(lq[2])))
    j.CreateLocalPos1Attr(Gf.Vec3f(0.0, 0.0, 0.0))
    j.CreateLocalRot1Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
    _CJ.setdefault(name, []).append((gr.path, jp))
    return jp, body


def _c_detach(name, gpaths=None):
    keep, n = [], 0
    for gp, jp in _CJ.pop(name, []):
        if gpaths is None or gp in gpaths:
            world._stage.RemovePrim(jp)
            n += 1
        else:
            keep.append((gp, jp))
    if keep:
        _CJ[name] = keep
    return n


_release_lib = _release


def _release(car):
    # carry test: release = remove the fixed joint, then the planner's open / back-off / checked rise
    if _c_detach(car.name, {g.path for g in car.gs}):
        world.wait(0.3)
    return _release_lib(car)


class _CCarry(Carry):
    """Carry-test assembly: as Carry, but the (kinematic) palm housing is checked 2 mm INFLATED (strict palm rule:
    a palm touch invalidates the run); object voxels and pads keep the planner's 2 mm shrink."""

    def clear(self, p, q, shrink=0.002, lift_z=None):
        R = Rm(q)
        for cl, hl in self.vox:
            c = R @ cl + _np.asarray(p)
            if lift_z is not None and c[2] - _np.abs(R @ hl).max() < lift_z:
                continue
            hit = world.overlap(tuple(c), tuple(_np.maximum(hl - shrink, 1e-3)), q, ignore=self.ign)
            if hit:
                self.last_hit = hit[0]
                return False
        for (tp, tq), w in zip(self.tcps(p, q), self.widths):
            for i, (c, hh, bq) in enumerate(gripper_boxes(tp, tq, w)):
                if lift_z is not None and c[2] - hh[2] < lift_z and i:
                    continue
                d = 0.002 if i == 0 else -0.002
                hit = world.overlap(c, tuple(max(1e-3, x + d) for x in hh), bq, ignore=self.ign)
                if hit:
                    self.last_hit = ("palm:" if i == 0 else "pad:") + hit[0]
                    return False
        return True

    def seg_clear(self, p0, p1, q, step=0.012, floor=None):
        return Carry.seg_clear(self, p0, p1, q, step=min(step, 0.012), floor=floor)

    def rot_clear(self, p, q0, q1, steps=10):
        # denser than the planner (10 steps): a swinging side-held gripper sweeps cm between samples
        (t0, _), (t1, _) = self.tcps(p, q0)[0], self.tcps(p, q1)[0]
        n = max(steps, math.ceil(qang(q0, q1) / 3.0), math.ceil(math.dist(t0, t1) / 0.01))
        return Carry.rot_clear(self, p, q0, q1, steps=n)


def _c_attach_poses(name):
    """Attach candidates: (tcp, quat, label, approach-back axis). Top-down over the AABB top (4 yaws), then side
    poses (fingers horizontal, 8 directions, jaw closing horizontally) at the object's mid height. Pad tips 5 mm off
    the object (tips are 15 mm past the TCP along the approach)."""
    P = world_points(name)
    lo, hi = P.min(0), P.max(0)
    c = (lo + hi) / 2
    ext = hi - lo
    oy = 0.0 if ext[0] >= ext[1] else 90.0
    out, gap = [], 0.005
    for dy in (0.0, 90.0, 45.0, 135.0):
        out.append(((float(c[0]), float(c[1]), float(hi[2]) + 0.015 + gap), yaw_quat(oy + dy), f"top{int(oy + dy)}", (0.0, 0.0, 1.0)))
    for ph in range(0, 360, 45):
        a_ = math.radians(ph)
        d = _np.array((math.cos(a_), math.sin(a_), 0.0))      # approach direction (towards the object)
        s = float(((P - c) @ d).min())                          # near face along d (negative)
        tp = c + d * (s - 0.015 - gap)
        Zg = -d
        Yg = _np.array((-d[1], d[0], 0.0))
        Xg = _np.cross(Yg, Zg)
        out.append((tuple(float(v) for v in tp), mat2q(_np.column_stack((Xg, Yg, Zg))), f"side{ph}", tuple(float(v) for v in -d)))
    return out


def _c_t():
    try:
        return round(float(world.t), 2)
    except Exception:  # noqa: BLE001
        return None


def _c_goal_vars(name, q0, goal, bx):
    out = []
    for exf, flf, drf in [(True, fl, dr) for dr in (0.0, 0.01, 0.02) for fl in (False, True)] + [(False, False, 0.0), (False, True, 0.0)]:
        p2, q2, dyaw, tilt_err = goal_object_pose(name, q0, goal, exact=exf, flip=flf, drop=drf)
        place = bx["pre"] if bx else (p2[0], p2[1], p2[2] + 0.003)
        out.append(((exf, flf, drf), p2, q2, tilt_err, place))
    return out


def _carry_pp(step, attempts=3, _keep_margin=False):
    _M[:] = MARGINS[0]
    name, goal = step["object"], step["goal"]
    if not resolve_name(name):
        status(object=name, status="no_grasp", detail="object not found on the stage")
        return False
    settle(name)
    if goal is None:
        goal, why_ = None, "no check"
        for chk in step.get("derive") or []:
            try:
                goal, why_ = derive_goal(name, chk)
            except Exception as exc:  # noqa: BLE001
                goal, why_ = None, f"derive error {type(exc).__name__}: {exc}"
            if goal:
                break
        if goal is None:
            status(object=name, status="no_path", detail=f"no Level 1 goal pose; {why_}")
            return False
        step["goal"] = goal
        status(object=name, status="derived_goal", goal=[round(v, 4) for v in goal])
    gr = grippers[0]
    W_C = 0.03
    if len(grippers) > 1 and not _IDLE_UP:   # the second (handover) gripper waits out of every carry path
        _IDLE_UP.append(1)
        _PARKZ.append(max(g_.target_pos[2] for g_ in grippers) + 0.5)
        for g_ in grippers[1:]:
            _c_park(g_)
    _bx = _BAGX.get(name)
    p0, q0 = world.pose(name)
    ign_o = ("/World/Doab", obj_path(name))
    objc = _CCarry(name, [], [], [])          # object voxels only (goal-pose clearance of the object itself)
    gv = _c_goal_vars(name, q0, goal, _bx)
    obj_ok = [g for g in gv if objc.clear(g[4], g[2])]
    if not obj_ok:
        status(object=name, status="no_path", t=_c_t(), detail=f"carry: object does not fit at its goal pose (hits {objc.last_hit})")
        return False
    # screen attach candidates: gripper clear at the start (object itself counts) AND at some goal variant
    cands, rej = [], Counter()
    for tp, tq, lab, back in _c_attach_poses(name):
        if hits_gripper(tp, tq, W_C, ("/World/Doab",), 0.002):
            rej["start"] += 1
            continue
        rp = tuple(Rm(q0).T @ (_np.asarray(tp) - _np.asarray(p0)))
        rq = qn(qmul(qinv(q0), tq))
        pcar = _CCarry(name, [gr], [(rp, rq)], [W_C])
        okv = [g for g in obj_ok if pcar.clear(g[4], g[2])]
        if not okv:
            rej["goal"] += 1
            continue
        cands.append((tp, tq, lab, back, okv))
    if not cands:
        if len(grippers) > 1:
            r_ = _c_handover(name, goal, obj_ok, _bx, W_C)
            if r_ is True or r_ is False:
                return r_
            hdet = f"; two-gripper handover: {r_}"
        else:
            hdet = "; one gripper, no handover"
        status(object=name, status="no_path", t=_c_t(),
               detail=f"carry attach: no gripper pose clear at both start and goal ({dict(rej)}; object fits at goal in {len(obj_ok)}/{len(gv)} variants){hdet} -- no empty gripper path")
        return False
    tried = 0
    last = "no attach candidate reachable by an empty gripper"
    for tp, tq, lab, back, okv in cands:
        if tried >= attempts:
            break
        if not free_gripper_to(gr, tp, tq, W_C, ("/World/Doab",), back):
            last = f"{lab}: no clear path for an empty gripper to the attach pose"
            continue
        tried += 1
        world.wait(0.2)
        g_ = _c_grab(gr, name, lab, W_C)
        if g_ is None:
            return False
        car, p_g, q_g = g_
        p_h, q_h = world.pose(name)
        rid = _fg_riders(car, p_h, q_h, name)
        if rid:
            log("carry: riding along (ignored in its collision checks):", rid[:6])
        r_ = _c_deliver(car, name, goal, p_h, q_h, okv, lab, _bx)
        if r_ is True or r_ is False:
            return r_
        last = r_
        # put it back where it was, release, try the next attach pose
        carry_to(car, (p_g[0], p_g[1], p_g[2] + 0.002), q_g, SPEED_TOUCH)
        _release(car)
        world.wait(0.3)
    if tried == 0:
        last = last + " (empty gripper)"
    status(object=name, status="no_path", t=_c_t(), detail=f"carry ({tried} attach poses tried): {last}")
    return False


def _c_deliver(car, name, goal, p_h, q_h, okv, lab, _bx):
    """Plan + carry + lower + release. -> True (placed) / False (failed, reported) / str (no plan: caller puts back)."""
    plan, fails = None, []
    for var, p2, q2, tilt_err, place in [g for g in _c_goal_vars(name, q_h, goal, _bx)
                                          if any(g[0] == o[0] for o in okv)]:
        if not car.clear(place, q2):
            fails.append(("goal_pose_blocked", var, car.last_hit))
            continue
        wps, how, H = plan_transit(car, p_h, q_h, place, q2)
        if wps is None:
            fails.append(("no_transit", var, car.last_hit))
            continue
        plan = (p2, q2, tilt_err, place, wps, how, H, var)
        break
    if plan is None:
        log(f"carry: {lab}: no plan:", fails[:8])
        return f"{lab}: no collision-free path for gripper+object to the goal: {dict(Counter(f[0] for f in fails))}; last hit {fails[-1][2] if fails else None}"
    p2, q2, tilt_err, place, wps, how, H, var = plan
    log(f"carry: {name} attach {lab} path {how} H {H} variant {var} waypoints {[tuple(round(v, 3) for v in w[0]) for w in wps]}")
    status(object=name, status="carry_path", t=_c_t(), pose=lab, path=how, variant=list(var), n_wp=len(wps))
    pf, qf = p_h, q_h
    for wp, wq in wps:
        sp = SPEED_CARRY if math.dist(pf, wp) > 0.05 else SPEED_SLOW
        carry_to(car, wp, wq, sp, pf, qf)
        pf, qf = wp, wq
        off = obj_offset(name, car)
        if off > 0.01:
            _release(car)
            status(object=name, status="slipped", t=_c_t(), detail=f"carry: object {off:.3f} m off the joint pose in transit (pushed by the scene)")
            return False
    if _bx:
        return _bag_insert(car, name, pf, qf, q2, _bx)
    above = (place[0], place[1], place[2] + 0.05)
    if math.dist(pf, above) > 1e-4:
        carry_to(car, above, q2, SPEED_SLOW, pf, qf)
    rel0 = obj_offset(name, car)
    z = above[2]
    while z > place[2] + 1e-6:
        z = max(place[2], z - 0.004)
        carry_to(car, (place[0], place[1], z), q2, SPEED_TOUCH)
        if obj_offset(name, car) - rel0 > 0.002:
            log(f"carry: contact {z - place[2]:.4f} m above the place height")
            break
    world.wait(0.2)
    pb, qb = world.pose(name)
    status(object=name, status="carry_release", t=_c_t())
    _release(car)
    world.wait(1.0)
    pa, qa = world.pose(name)
    status(object=name, status="placed", t=_c_t(), mode="carry", pose=lab, xy_err=round(math.dist(pa[:2], p2[:2]), 4),
           dz=round(pa[2] - p2[2], 4), settle_after_release_mm=round(math.dist(pa, pb) * 1000, 1),
           tilt_err_deg=round(tilt_err, 1), path=how, variant=list(var), grippers=len(car.gs), handover=_HOV.get(name))
    return True


def _c_grab(gr, name, lab, W_C):
    """FixedJoint attach at the current pose + 3 cm lift check -> (car, p_g, q_g), or None (reported)."""
    p_a, _ = world.pose(name)
    jp, body = _c_attach(gr, name)
    if jp is None:
        status(object=name, status="attach_failed", t=_c_t(), detail=f"carry attach: {body}")
        _escape_up(gr, ("/World/Doab",), soft=(obj_path(name),))
        return None
    world.wait(0.2)
    ttp, ttq = gr.tcp()
    p_g, q_g = world.pose(name)
    rels = [(tuple(Rm(q_g).T @ (_np.asarray(ttp) - _np.asarray(p_g))), qn(qmul(qinv(q_g), ttq)))]
    car = _CCarry(name, [gr], rels, [W_C])
    gr.ang_speed = 0.6
    lift = (p_g[0], p_g[1], p_g[2] + 0.03)
    lift_ok = car.seg_clear(p_g, lift, q_g, floor=car.aabb(p_g, q_g)[0][2] + 0.002)
    carry_to(car, lift, q_g, SPEED_TOUCH)
    world.wait(0.2)
    dz = world.pose(name)[0][2] - p_g[2]
    status(object=name, status="carry_attached", t=_c_t(), body=body, pose=lab, lift_checked=bool(lift_ok),
           moved_before_attach_mm=round(math.dist(p_a, p_g) * 1000, 2), lift_dz=round(dz, 4))
    if abs(dz - 0.03) > 0.01:
        _release(car)
        att_j = attachments(name)
        if att_j:
            status(object=name, status="attached", t=_c_t(), joint="/".join(att_j[0][0].rsplit("/", 2)[-2:]),
                   detail=f"carry lift {dz:.4f} m; held by joints {att_j[:4]}")
        else:
            status(object=name, status="attach_failed", t=_c_t(), detail=f"carry attach: fixed joint did not lift the object (dz {dz:.4f} m)")
        return None
    return car, p_g, q_g


_HOV = {}
_PARKZ = []


def _c_park(g):
    """Idle gripper -> straight up to the idle height (0.5 m above the level2 park poses), when that rise is clear.
    Gripper bodies are not in the planner's collision checks, so an idle gripper must stay out of the carry paths."""
    if not _PARKZ:
        return False
    p, q = tuple(g.target_pos), tuple(g.target_quat)
    up = (p[0], p[1], max(p[2], _PARKZ[0]))
    if math.dist(p, up) < 1e-3:
        return True
    if _Free(max(g.width(), 0.0), ("/World/Doab",)).seg_clear(p, up, q):
        g.move_to(up, q, speed=0.3)
        return True
    log("carry: idle gripper rise blocked at", [round(v, 3) for v in p])
    return False


def _obb_sep(a, b):
    """Separating-axis test for two oriented boxes (centre, half, quat xyzw): True when they do not overlap."""
    Ra, Rb = Rm(a[2]), Rm(b[2])
    ha, hb = _np.asarray(a[1], float), _np.asarray(b[1], float)
    d = _np.asarray(b[0], float) - _np.asarray(a[0], float)
    axes = [Ra[:, i] for i in range(3)] + [Rb[:, i] for i in range(3)] + \
        [_np.cross(Ra[:, i], Rb[:, j]) for i in range(3) for j in range(3)]
    for L in axes:
        n = float(_np.linalg.norm(L))
        if n < 1e-9:
            continue
        L = L / n
        ra = sum(ha[i] * abs(float(Ra[:, i] @ L)) for i in range(3))
        rb = sum(hb[i] * abs(float(Rb[:, i] @ L)) for i in range(3))
        if abs(float(d @ L)) > ra + rb:
            return True
    return False


def _grip_apart(tp1, tq1, tp2, tq2, w, m=0.01):
    A = [(c, tuple(x + m for x in h), q) for c, h, q in gripper_boxes(tp1, tq1, w)]
    return all(_obb_sep(x, y) for x in A for y in gripper_boxes(tp2, tq2, w))


def _c_handover(name, goal, obj_ok, _bx, W_C):
    """Two-gripper regrasp in free space when no single attach pose is clear at both the start and the goal:
    gripper 0 attaches where the start is clear, lifts the object straight up to a free handover height, gripper 1
    attaches where the goal is clear (boxes of the two grippers >= 1 cm apart), gripper 0 lets go and leaves,
    gripper 1 delivers. -> True/False (reported) or a reason string (nothing moved / object put back)."""
    g0, g1 = grippers[0], grippers[1]
    p0, q0 = world.pose(name)
    ign_o = ("/World/Doab", obj_path(name))
    poses = _c_attach_poses(name)
    A = [x for x in poses if not hits_gripper(x[0], x[1], W_C, ("/World/Doab",), 0.002)]
    B = []
    for tp, tq, lab, back in poses:
        rp = tuple(Rm(q0).T @ (_np.asarray(tp) - _np.asarray(p0)))
        rq = qn(qmul(qinv(q0), tq))
        okv = [g for g in obj_ok if _CCarry(name, [g1], [(rp, rq)], [W_C]).clear(g[4], g[2])]
        if okv:
            B.append((tp, tq, lab, back, rp, rq, okv))
    if not A:
        return "no attach pose clear at the start"
    if not B:
        return "no attach pose clear at the goal (object fits, gripper does not)"
    last, tried = "no start/goal attach pair >= 1 cm apart", 0
    for tpA, tqA, labA, backA in A:
        pairs = [b for b in B if _grip_apart(tpA, tqA, b[0], b[1], W_C)]
        if not pairs:
            continue
        if tried >= 2:
            break
        if not free_gripper_to(g0, tpA, tqA, W_C, ("/World/Doab",), backA):
            last = f"{labA}: no clear path for an empty gripper to the attach pose"
            continue
        tried += 1
        world.wait(0.2)
        g_ = _c_grab(g0, name, labA, W_C)
        if g_ is None:
            return False
        car0, p_g, q_g = g_
        p_h, q_h = world.pose(name)
        _fg_riders(car0, p_h, q_h, name)
        hp = None
        for dz in (0.15, 0.25, 0.35, 0.5):
            ph = (p_h[0], p_h[1], p_h[2] + dz)
            if not car0.seg_clear(p_h, ph, q_h):
                continue
            tpA_h, tqA_h = car0.tcps(ph, q_h)[0]
            for b in pairs:
                tpB, tqB = tf(ph, q_h, b[4]), qn(qmul(q_h, b[5]))
                preB = tuple(_np.asarray(tpB) + 0.08 * _np.asarray(b[3]))
                if hits_gripper(tpB, tqB, W_C, ign_o, 0.002) or hits_gripper(preB, tqB, W_C, ign_o, 0.002):
                    continue
                if not (_grip_apart(tpA_h, tqA_h, tpB, tqB, W_C) and _grip_apart(tpA_h, tqA_h, preB, tqB, W_C)):
                    continue
                hp = (ph, b, tpB, tqB)
                break
            if hp:
                break
        if not hp:
            last = f"{labA}: no free handover point above the start"
            carry_to(car0, (p_g[0], p_g[1], p_g[2] + 0.002), q_g, SPEED_TOUCH)
            _release(car0)
            world.wait(0.3)
            continue
        ph, b, tpB, tqB = hp
        carry_to(car0, ph, q_h, SPEED_SLOW, p_h, q_h)
        world.wait(0.2)
        if not free_gripper_to(g1, tpB, tqB, W_C, ign_o, b[3]):
            last = f"{labA}->{b[2]}: no clear path for gripper 1 to the handover pose"
            carry_to(car0, p_h, q_h, SPEED_SLOW, ph, q_h)
            carry_to(car0, (p_g[0], p_g[1], p_g[2] + 0.002), q_g, SPEED_TOUCH)
            _release(car0)
            world.wait(0.3)
            continue
        world.wait(0.2)
        jp, body = _c_attach(g1, name)
        if jp is None:
            status(object=name, status="attach_failed", t=_c_t(), detail=f"carry handover attach: {body}")
            return False
        world.wait(0.2)
        _c_detach(name, {g0.path})
        world.wait(0.3)
        ta, tqa = g0.tcp()
        g0.move_to(tuple(_np.asarray(ta) + 0.08 * _np.asarray(backA)), speed=SPEED_SLOW)
        _escape_up(g0, ("/World/Doab",), soft=(obj_path(name),))
        _c_park(g0)
        p_x, q_x = world.pose(name)
        drop = math.dist(p_x, ph)
        t1, tq1 = g1.tcp()
        car1 = _CCarry(name, [g1], [(tuple(Rm(q_x).T @ (_np.asarray(t1) - _np.asarray(p_x))), qn(qmul(qinv(q_x), tq1)))], [W_C])
        g1.ang_speed = 0.6
        _HOV[name] = f"{labA}->{b[2]} at +{ph[2] - p_h[2]:.2f} m"
        status(object=name, status="carry_handover", t=_c_t(), start_pose=labA, goal_pose=b[2],
               height_m=round(ph[2] - p_h[2], 3), object_moved_mm=round(drop * 1000, 1))
        r_ = _c_deliver(car1, name, goal, p_x, q_x, b[6], b[2], _bx)
        _c_park(g1)
        if r_ is True or r_ is False:
            return r_
        status(object=name, status="no_path", t=_c_t(), detail=f"carry handover {labA}->{b[2]}: {r_}")
        _release(car1)
        return False
    return last if tried == 0 else f"{tried} handover tries: {last}"


_pp_lib = _carry_pp


# ---- carry v2 (l2op s1386; coordinator 2026-11-29T05:11Z) ----
# (1) GUARD collision set. level2's strict palm guard flags any overlap of the palm housing inflated 1 mm. The planner's
#     exact-box fallback (inflation 0) and its last margin (0.5 mm) let paths inside that band (de811901 release
#     escape grazing /root/Static/shelf_top, 0 mm penetration), and the scene robot-arm links (dynamic articulation
#     links: they sag/sway after planning) were treated like loose neighbours (pads may graze 3 mm). Now every planner
#     check keeps the palm >= HARD_PALM from static/kinematic bodies and palm AND pads >= ROBOT_CLR from scene robot
#     links (articulations under /root/Robots whose path names an arm/robot/link and that hold no task object).
import re as _cre, os as _cos, time as _ctime
HARD_PALM, ROBOT_CLR = 0.0025, 0.010
_ROB_RE = _cre.compile(r"(?i)(arm|robot|yam|franka|panda|ur[0-9]|kinova|gripper|hand|link)")
_ROB_CACHE, _TASK_ROOTS, _HAS_ROBOT = {}, [], []


def _task_roots():
    if not _TASK_ROOTS:
        rs = set()
        for st_ in PLAN["steps"]:
            n_ = st_.get("object")
            try:
                if n_ and resolve_name(n_):
                    rs.add(str(obj_path(n_)))
            except Exception:  # noqa: BLE001
                pass
        _TASK_ROOTS.append(rs)
    return _TASK_ROOTS[0]


def _is_robot(path):
    r = _ROB_CACHE.get(path)
    if r is None:
        pa = str(path).split("/")
        r = False
        if len(pa) > 4 and pa[1] == "root" and pa[2] == "Robots" and _ROB_RE.search("/".join(pa[3:])):
            root = "/".join(pa[:4])
            r = (not any(t == root or t.startswith(root + "/") for t in _task_roots())) and world.is_dynamic_collider(path)
        _ROB_CACHE[path] = r
    return r


def _has_robot():
    if not _HAS_ROBOT:
        pr = world._stage.GetPrimAtPath("/root/Robots")
        _HAS_ROBOT.append(bool(pr) and any(_ROB_RE.search(c.GetName()) for c in pr.GetChildren()))
    return _HAS_ROBOT[0]


def _hard_hits(boxes, ignore, palm_infl):
    """Robot links within ROBOT_CLR of any box; static/kinematic bodies within HARD_PALM of the palm (boxes[0])
    when the caller's own palm inflation was smaller."""
    hs = set()
    if palm_infl < HARD_PALM:
        c, h, q = boxes[0]
        hs.update(x for x in world.overlap(c, tuple(v + HARD_PALM for v in h), q, ignore=ignore)
                  if not world.is_dynamic_collider(x))
    if _has_robot():
        for c, h, q in boxes:
            hs.update(x for x in world.overlap(c, tuple(v + ROBOT_CLR for v in h), q, ignore=ignore) if _is_robot(x))
    return hs


_hits_lib = hits_gripper


def hits_gripper(tp, tq, w, ignore, infl=None, pin=False):
    hs = set(_hits_lib(tp, tq, w, ignore, infl, pin))
    if not hs:
        hs = _hard_hits(gripper_boxes(tp, tq, w), ignore, _M[0] if infl is None else infl)
    return sorted(hs)


_cclear_v1 = _CCarry.clear


def _cclear_v2(self, p, q, shrink=0.002, lift_z=None):
    if not _cclear_v1(self, p, q, shrink, lift_z):
        return False
    for (tp, tq), w in zip(self.tcps(p, q), self.widths):
        hs = _hard_hits(gripper_boxes(tp, tq, w), self.ign, 0.002)
        if hs:
            self.last_hit = ("robot:" if any(_is_robot(x) for x in hs) else "palm:") + sorted(hs)[0]
            return False
    return True


_CCarry.clear = _cclear_v2

# (2) per-object budget: an object gets at most CARRY_OBJ_WALL wall s / CARRY_OBJ_SIM sim s (fgrip.py: 2x its fair
#     share of the run budget), so one slow object cannot starve the rest. On expiry: joint removed, grippers leave,
#     status budget_object (fgrip: NOT_RUN, TOOL budget), the run goes on. Every object logs obj_window (t0, t1) for
#     the guard attribution in fgrip.py.
_OBJ_WALL = float(_cos.environ.get("CARRY_OBJ_WALL", "0") or 0)
_OBJ_SIM = float(_cos.environ.get("CARRY_OBJ_SIM", "0") or 0)
_carry_pp_core = _carry_pp


def _carry_pp(step, attempts=3, _keep_margin=False):
    name, sim = step.get("object"), world._s
    G = sim.deadline
    t0, w0 = float(sim.t), _ctime.time()
    if G is not None:
        sim.deadline = (min(G[0], t0 + _OBJ_SIM) if _OBJ_SIM > 0 else G[0],
                        min(G[1], w0 + _OBJ_WALL) if _OBJ_WALL > 0 else G[1])
    try:
        return _carry_pp_core(step, attempts, _keep_margin)
    except BaseException as e:  # noqa: BLE001
        if type(e).__name__ != "BudgetExceeded" or G is None or sim.t > G[0] or _ctime.time() > G[1]:
            raise
        sim.deadline = G
        status(object=name, status="budget_object", t=_c_t(),
               detail=f"per-object budget ({_OBJ_WALL:.0f} s wall / {_OBJ_SIM:.0f} s sim) used up after "
                      f"{_ctime.time() - w0:.0f} s wall / {sim.t - t0:.1f} s sim")
        _c_detach(name)
        world.wait(0.3)
        for g_ in grippers:
            try:
                _escape_up(g_, ("/World/Doab",), soft=(obj_path(name),))
            except Exception:  # noqa: BLE001
                pass
        return False
    finally:
        if G is not None and sim.deadline is not None:
            sim.deadline = G
        status(object=name, status="obj_window", t0=round(t0, 3), t1=_c_t())


_pp_lib = _carry_pp


# ---- s1447 (coordinator 11-29 20:29Z): a task body HELD BY A JOINT is operated, not lifted ----
# If the step's object is the moving body of a revolute/prismatic stage joint, the pick_place step becomes a joint step:
# the joint is driven (fgrip_joint_hook.joint_step: fingertip hinge_arc / slide, contact only) to the joint value at which
# the body reaches its goal pose (rotation about / travel along the joint axis), then the CORE checks decide as usual.
# A body that is welded to <world> by a FixedJoint (and has no revolute/prismatic joint) is reported as SCENE
# ('free object jointed to <world>') without an attach attempt.
_pp_v2_core = _carry_pp


def _q_mul(a, b):   # xyzw
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def _joint_goal_value(jg, name, goal):
    """joint value at which <name> reaches the goal pose (projection on the joint dof) -> (target, residual mm)."""
    import primitives as _P2
    axis, pivot = jg.axis_w()
    p0, q0 = world.pose(name)
    v0 = jg.value()
    if jg.kind == "revolute":
        qg = tuple(float(x) for x in goal[3:7])
        qr = _q_mul(qg, (-q0[0], -q0[1], -q0[2], q0[3]))        # goal * inv(now), world frame
        if qr[3] < 0:
            qr = tuple(-x for x in qr)
        s = sum(qr[i] * axis[i] for i in range(3))
        ang = 2.0 * math.atan2(s, qr[3])
        res = math.dist(_P2._rot_about(tuple(p0), axis, ang, pivot), tuple(goal[:3]))
        return v0 + jg.sign * ang, res
    d = sum((float(goal[i]) - p0[i]) * axis[i] for i in range(3))
    res = math.dist(_P2._add(tuple(p0), _P2._mul(axis, d)), tuple(goal[:3]))
    return v0 + jg.sign * d, res


def _joint_derive(jg, name, chk):
    """distance check (a=<name>, b=<body>[, b_offset]) -> joint value whose predicted body origin meets it, or None."""
    import primitives as _P2
    ar = chk.get("args") or {}
    b, op, thr = ar.get("b"), chk.get("op"), chk.get("value")
    if chk.get("measure") != "distance" or not isinstance(b, str) or thr is None or op not in ("<", "<=", ">", ">="):
        return None
    pb, qb = world.pose(b)
    tb = _P2._add(tuple(pb), _P2._rot(tuple(qb), tuple(ar.get("b_offset") or (0.0, 0.0, 0.0))))
    axis, pivot = jg.axis_w()
    p0, _q0 = world.pose(name)
    v0 = jg.value()
    lo, hi = jg.limits
    span = (math.pi if jg.kind == "revolute" else 0.3)
    lo = v0 - span if lo is None else lo
    hi = v0 + span if hi is None else hi
    best = None
    for k in range(121):
        v = lo + (hi - lo) * k / 120.0
        d = jg.sign * (v - v0)
        pp = _P2._rot_about(tuple(p0), axis, d, pivot) if jg.kind == "revolute" else _P2._add(tuple(p0), _P2._mul(axis, d))
        dist = math.dist(pp, tb)
        ok = dist <= thr if op in ("<", "<=") else dist >= thr
        key = (not ok, dist if op in ("<", "<=") else abs(v - v0))
        if best is None or key < best[0]:
            best = (key, v, dist, ok)
    status(object=name, status="joint_derived", t=_c_t(), target=round(best[1], 4), pred_dist=round(best[2], 4), meets=best[3])
    return best[1] if best[3] else None


def _world_welded(name):
    from pxr import UsdPhysics
    out = []
    for jp, other in attachments(name):
        pr = world._stage.GetPrimAtPath(jp)
        if other == "<world>" and pr and pr.IsA(UsdPhysics.FixedJoint):
            out.append(jp)
    return out


def _carry_pp(step, attempts=3, _keep_margin=False):
    name = step.get("object")
    try:
        import primitives as _P2
        prim, is1 = _P2._joint_of(world, world.paths.get(name, name)) if name and resolve_name(name) else (None, None)
    except Exception as e:  # noqa: BLE001
        log(f"joint-held check {name}: {type(e).__name__}: {e}")
        prim, is1 = None, None
    if prim is None:
        try:
            ww = _world_welded(name) if name and resolve_name(name) else []
        except Exception:  # noqa: BLE001
            ww = []
        if ww:
            status(object=name, status="attached", t=_c_t(), joint=ww[0],
                   detail=f"free object jointed to <world> by fixed joint {ww[0]} (SCENE: should be loose); not attached")
            return False
        return _pp_v2_core(step, attempts, _keep_margin)
    jg = _P2._JointGeo(world, prim, is1)
    if not (is1 or jg.b1 is None):   # the object is the PARENT of a hinge/slide (e.g. a cabinet with a door): carry as usual
        return _pp_v2_core(step, attempts, _keep_margin)
    goal = step.get("goal")
    tgt = None
    if goal is None:   # no goal pose: the joint value (within limits) at which the body's predicted pose meets its distance check
        for chk in step.get("derive") or []:
            try:
                tgt = _joint_derive(jg, name, chk)
            except Exception as e:  # noqa: BLE001
                log(f"joint derive {name}: {type(e).__name__}: {e}")
            if tgt is not None:
                break
    if goal is None and tgt is None:
        status(object=name, status="joint_op_failed", t=_c_t(), joint=prim.GetName(),
               detail=f"held by {jg.kind} joint {prim.GetPath()}: no goal pose to derive a joint target")
        return False
    v0 = jg.value()
    res = float("nan")
    if tgt is None:
        tgt, res = _joint_goal_value(jg, name, goal)
    status(object=name, status="joint_held_body", t=_c_t(), joint=str(prim.GetPath()), kind=jg.kind,
           value=round(v0, 4), target=round(tgt, 4), goal_residual_mm=round(res * 1000, 1),
           detail="operated as a joint step toward the goal pose (not lifted)")
    ok = joint_step({"kind": "joint", "check_index": step.get("check_index"), "object": name, "joint": prim.GetName(),
                     "op": "==", "value": tgt, "phase": "post"})
    v1 = jg.value()
    if ok or abs(v1 - tgt) < (0.035 if jg.kind == "revolute" else 0.003):
        status(object=name, status="placed", t=_c_t(), via="joint", value=round(v1, 4), target=round(tgt, 4))
        return True
    status(object=name, status="joint_op_failed", t=_c_t(), joint=prim.GetName(), value=round(v1, 4), target=round(tgt, 4),
           detail=f"{jg.kind} joint {prim.GetName()} reached {v1:.3f} of target {tgt:.3f} (start {v0:.3f})")
    return False


_pp_lib = _carry_pp
