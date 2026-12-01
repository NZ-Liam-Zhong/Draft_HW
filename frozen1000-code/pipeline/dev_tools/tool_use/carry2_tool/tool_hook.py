
# ---- TOOL-USE STEP for screws (tool agent, 2026-11-29; appended after carry_hook.py when fgrip.py runs with --tool) ----
# A screw mechanism step (mechanism_state of an rss screw) is done WITH THE SCENE'S TOOL when the scene has one
# (PLAN["tools"] = [{"name", "cls"}], cls screwdriver | precision | power | hexkey | wrench):
#  1. pick: the carry-test attach (collision-checked empty gripper -> FixedJoint palm<->tool, 3 cm lift check);
#  2. the tool's working end (found from its collision points: tip point + bit direction in the tool frame) is carried
#     along a planned collision-free path to 5 cm out from the screw head ON THE SCREW AXIS, bit direction = into the hole,
#     then moved in along the axis in small steps until PhysX reports tool<->screw contact;
#  3. engage: only with contact, tip within the head radius of the axis and the bit within 6 deg of it, a 'bit' joint
#     tool<->screw is made: a D6 joint with EVERY dof free and one angular velocity drive about the screw axis, torque
#     capped at the tool class limit (the bit seated in the screw's recess: it passes torque about the axis and nothing
#     else but a no-tilt lock; tool<->screw collision stays on). The screw turns in its own exported thread mechanism (turn joint + gear +
#     carrier, weld break torque, thread friction); the rss runtime alone decides cracked / threaded / seated / loose.
#     A per-physics-step gate REMOVES the bit joint before any step whose last contact report has no tool<->screw contact
#     force (> 0.02 N); it is re-made only when contact is back. No torque reaches the screw without contact. The gripper
#     follows the head along the axis (lead) and keeps 1-12 N on the tip.
#  4. withdraw along the axis, remove the bit joint; the tool is kept in hand for the next screw step, then carried back
#     and put down where it was picked (planned path, lowered, joint removed, gripper leaves).
# If the part holding the screw moves under the torque, the second gripper holds it (carry attach) and the drive is retried.
# No tool / tool unusable before any contact -> the existing fingertip primitive (primitives.run) is used and reported.
# TOOL_NEG=1 (negative test): the tool stops 20 mm short of the head and the normal drive is run for 2.5 s: no contact ->
# no bit joint is ever made (joint_steps 0) and the screw must not move; the step then fails by design.
import os as _tos
_T_NEG = _tos.environ.get("TOOL_NEG", "")
_T_MODE = _tos.environ.get("TOOL_MODE", "drive")   # drive: torque on the screw + thread joint drive (contact gated);
#                                                    turn / contact: PURE TOOL ROTATION by the gripper, nothing put on the screw
_T_TORQUE = {"precision": 1.0, "screwdriver": 4.0, "hexkey": 8.0, "wrench": 30.0, "power": 10.0}     # N m, tool class cap
_T_SPEED = {"precision": 360.0, "screwdriver": 360.0, "hexkey": 240.0, "wrench": 120.0, "power": 720.0}  # deg/s
_T_HELD = {}        # tool in hand: name, cls, car, p_g, q_g, gr, body
_T_GEOM = {}
_T_MON = {"on": False, "tool": None, "screw": None, "last": {}, "drive": None, "steps": 0, "csteps": 0, "gated": 0,
          "gap": 0, "maxgap": 0, "fpeak": 0.0, "f": 0.0, "any": 0, "dsteps": 0, "breaks": 0, "fsteps": 0, "sep": None, "touch": False}
_T_N = [0]
_T_DEFER = []
_T_LOG = []
try:
    import carb as _carb_t
except Exception:  # noqa: BLE001
    _carb_t = None
_T_SEP = 0.00005    # m
_T_FMIN = 0.02      # N: a tool<->screw contact pair with less force than this is 'near', not 'in contact'


def _t_status(ci, st, **kw):
    kw.setdefault("t", _c_t())
    if "status" in kw:
        kw["result"] = kw.pop("status")
    status(check=ci, status=st, **kw)


def _t_v(x):
    return [round(float(v), 4) for v in x]


# ---------------------------------------------------------------- contact monitor + drive gate (every physics step)
def _t_tick(_t):
    M = _T_MON
    if not M["tool"]:
        return
    try:
        from pxr import PhysicsSchemaTools as _PST
        headers, data = world._s.sim.get_contact_report()
        tb, sb = M["tool"], M["screw"]
        last, seps = {}, {}
        for h in headers:
            a0, a1 = str(_PST.intToSdfPath(int(h.actor0))), str(_PST.intToSdfPath(int(h.actor1)))
            if a0 == tb:
                other = a1
            elif a1 == tb:
                other = a0
            else:
                continue
            imp = [0.0, 0.0, 0.0]
            for k in range(h.contact_data_offset, h.contact_data_offset + h.num_contact_data):
                c = data[k]
                imp = [imp[0] + c.impulse[0], imp[1] + c.impulse[1], imp[2] + c.impulse[2]]
                try:
                    seps[other] = min(seps.get(other, 9.0), float(c.separation))
                except Exception:  # noqa: BLE001
                    pass
            last[other] = last.get(other, 0.0) + math.sqrt(sum(v * v for v in imp)) / world._s.dt
        M["last"] = last
        if last:
            M["any"] += 1
        f, sep = None, None
        if sb:
            for o, v in last.items():
                if o == sb or o.startswith(sb + "/") or sb.startswith(o + "/"):
                    f = (f or 0.0) + v
                    if o in seps:
                        sep = seps[o] if sep is None else min(sep, seps[o])
        M["f"], M["sep"] = f, sep
        # TOUCHING = a PhysX tool<->screw contact point with force > 0.02 N, or closer than 0.05 mm (surfaces touching, no
        # load in that step). A contact pair further apart (inside the contact offset only) does not count.
        touch = f is not None and (f > _T_FMIN or (sep is not None and sep <= _T_SEP))
        M["touch"] = touch
        D = M["drive"]
        if D is not None:
            M["steps"] += 1
            if f is not None and f > _T_FMIN:
                M["fsteps"] += 1
            if touch:
                M["csteps"] += 1
                M["gap"] = 0
                M["fpeak"] = max(M["fpeak"], f or 0.0)
                if D["jp"] is None and D.get("mk") and not D.get("hold"):
                    D["mk"]()                  # contact in the last step: the turn drive is on for this step
                if D["jp"]:
                    M["dsteps"] += 1
                E = D.get("ext")
                if E is not None and not E["on"]:
                    D["hold"] = False
                if E is not None and E["on"] and f > _T_FMIN:   # the crack torque needs a loaded tip, not just touching
                    # seated screw: the tool's torque is put on the screw body itself (and its reaction on the tool), ramped
                    # to the tool cap; PhysX breaks the weld at its own breakTorque. Stops at the first degree of turn.
                    import primitives as _Pq
                    rq_ = _t_rel(E["sc"])[0]
                    if abs(_Pq._twist(rq_, E["rq0"], E["ax_h"])) > math.radians(1.0) or E["sc"].state != "seated":
                        E["on"] = False
                        D["hold"] = False          # weld cracked: from here the bit joint's speed-regulated drive turns it
                    else:
                        E["tau"] = min(E["cap"], E["tau"] + E["ramp"])
                        E["peak"] = max(E["peak"], E["tau"])
                        E["steps"] += 1
                        tv = [E["tau"] * v for v in E["dir"]]
                        world._s.sim.apply_torque(E["sid"], E["screw"], _carb_t.Float3(*tv))
                        world._s.sim.apply_torque(E["sid"], E["tool"], _carb_t.Float3(*[-v for v in tv]))
            else:
                M["gated"] += 1
                M["gap"] += 1
                M["maxgap"] = max(M["maxgap"], M["gap"])
                if D["jp"] and not D.get("forced"):   # no contact in the last step -> the turn drive is off before this step
                    D["rm"]()
                    M["breaks"] += 1
                if D.get("ext") is not None:
                    D["ext"]["tau"] = 0.0             # and the torque ramp starts again from zero
    except Exception as e:  # noqa: BLE001
        D = M["drive"]
        if D is not None and D.get("jp"):   # fail closed: no contact data -> no bit joint
            try:
                D["rm"]()
            except Exception:  # noqa: BLE001
                pass
        if len(_T_LOG) < 5:
            _T_LOG.append(repr(e)[:200])
            log("tool: contact monitor error", repr(e)[:200])


def _t_watch(tool_body, screw_body):
    from pxr import PhysxSchema
    M = _T_MON
    if not M["on"]:
        world._s.kin.append(_t_tick)
        M["on"] = True
    pr = world._stage.GetPrimAtPath(tool_body)
    if not pr.HasAPI(PhysxSchema.PhysxContactReportAPI):
        PhysxSchema.PhysxContactReportAPI.Apply(pr).CreateThresholdAttr(0.0)
    M["tool"], M["screw"] = tool_body, screw_body
    M["last"], M["f"] = {}, None


def _t_contact(window=0.06):
    """tool<->screw contact force (N) seen in the next ``window`` s of physics, or None."""
    n = max(2, round(window / world._s.dt))
    best = None
    for _ in range(n):
        world.step(1)
        f = _T_MON["f"]
        if f is not None and f > _T_FMIN:
            best = max(best or 0.0, f)
    return best


# ---------------------------------------------------------------- tool geometry (working end) from collision points
def _t_geom(name, cls):
    key = (name, cls)
    if key in _T_GEOM:
        return _T_GEOM[key]
    L = _np.asarray(local_points(name), dtype=float)
    c = L.mean(0)
    X = L - c
    w, V = _np.linalg.eigh(_np.cov(X.T))
    a0, a1, a2 = V[:, 2], V[:, 1], V[:, 0]
    out = []

    def rad_about(P, o, d):
        Y = P - o
        return float(_np.sqrt(_np.maximum(0.0, (Y * Y).sum(1) - (Y @ d) ** 2)).max()) if len(P) else 0.0

    if cls == "wrench":
        s = X @ a0
        ends = []
        for sg in (1.0, -1.0):
            slab = L[(sg * s) > (sg * s).max() - 0.02]
            ends.append((float(_np.ptp((slab - c) @ a1)), sg, slab))
        ends.sort(key=lambda e: -e[0])
        for wid, sg, slab in ends:           # wider end first (the jaw / ring)
            tc = slab.mean(0)
            for nsg in (1.0, -1.0):
                d = nsg * a2
                tip = tc + d * float(((slab - tc) @ d).max())
                out.append({"tip": tip, "dir": d, "r_end": round(wid / 2, 4), "kind": "wrench_face",
                            "r_tool": round(rad_about(L, tip, d), 4)})
    else:
        for ax in (a0, a1):
            if float(_np.ptp(X @ ax)) < 0.05:
                continue
            for sg in (1.0, -1.0):
                d0 = sg * ax
                s = X @ d0
                end = L[s > s.max() - 0.025]
                if len(end) < 6:
                    continue
                ec = end.mean(0)
                ww, VV = _np.linalg.eigh(_np.cov((end - ec).T))
                d = VV[:, 2] if ww[2] > 2.0 * ww[1] else d0
                if float((ec - c) @ d) < 0:
                    d = -d
                s2 = (L - ec) @ d
                near = _np.linalg.norm(L - ec, axis=1) < 0.04
                s2n = _np.where(near, s2, -1e9)
                tslab = L[s2n > s2n.max() - 0.003]
                tc = tslab.mean(0)
                tip = tc + d * float(((tslab - tc) @ d).max())
                endp = L[near & (s2 > s2n.max() - 0.012)]
                out.append({"tip": tip, "dir": d / _np.linalg.norm(d), "r_end": round(rad_about(endp, tip, d), 4),
                            "kind": "bit_end", "r_tool": round(rad_about(L, tip, d), 4)})
        out.sort(key=lambda e: e["r_end"])
        thin = [e for e in out if e["r_end"] <= 0.012]
        out = thin or out[:2]
        if cls == "hexkey" and len(out) > 1:   # the short arm in the socket (long arm = lever) first when both are thin
            out.sort(key=lambda e: e["r_tool"])
            out = out[::-1]
    _T_GEOM[key] = out
    return out


def _t_qvec(u, v):
    """Shortest rotation (xyzw) taking unit vector u to v."""
    import primitives as _P
    u, v = _P._norm(tuple(u)), _P._norm(tuple(v))
    d = max(-1.0, min(1.0, _P._dot(u, v)))
    if d > 1 - 1e-9:
        return (0.0, 0.0, 0.0, 1.0)
    if d < -1 + 1e-9:
        e1, _ = _P._perp_basis(u)
        return _P._aa(e1, math.pi)
    return _P._aa(_P._cross(u, v), math.acos(d))


def _t_pose(gm, q_ref, head, axis, standoff, psi):
    """Tool body pose with its tip ``standoff`` out from the head on the screw axis, bit pointing into the hole,
    rolled psi about the axis."""
    import primitives as _P
    b = Rm(q_ref) @ gm["dir"]
    q = qn(qmul(_P._aa(axis, psi), qmul(_t_qvec(b, tuple(-x for x in axis)), q_ref)))
    p = _np.asarray(head) + _np.asarray(axis) * standoff - Rm(q) @ gm["tip"]
    return tuple(float(x) for x in p), q


def _t_tip(name, gm):
    p, q = world.pose(name)
    return _np.asarray(p) + Rm(q) @ gm["tip"], Rm(q) @ gm["dir"]


# ---------------------------------------------------------------- pick / carry / put down
def _t_attach_poses(name):
    """Carry-test attach candidates + tilted ones (approach 45 / 25 deg below the horizontal, 8 azimuths): a small part
    lying on a surface (side poses hit the surface) that must go onto a stud (top poses hit the stud)."""
    out = list(_c_attach_poses(name))
    P = world_points(name)
    lo, hi = P.min(0), P.max(0)
    c = (lo + hi) / 2
    for el in (45.0, 25.0, 65.0):
        ce, se = math.cos(math.radians(el)), math.sin(math.radians(el))
        for ph in range(0, 360, 45):
            a_ = math.radians(ph)
            d = _np.array((math.cos(a_) * ce, math.sin(a_) * ce, -se))      # approach direction (towards the object)
            s_ = float(((P - c) @ d).min())
            tp = c + d * (s_ - 0.015 - 0.005)
            Zg = -d
            Yg = _np.array((-math.sin(a_), math.cos(a_), 0.0))
            Xg = _np.cross(Yg, Zg)
            out.append((tuple(float(v) for v in tp), mat2q(_np.column_stack((Xg, Yg, Zg))), f"tilt{int(el)}_{ph}", tuple(float(v) for v in -d)))
    return out



_T_PSI = [math.radians(a) for a in (0, 180, 90, 270, 45, 135, 225, 315, 22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5)]


def _t_options(car, gm, q_ref, head, axis, sbody, lever_sgn=None):
    """(psi, pre pose) list: assembly clear at the pre pose (5 cm out) and along the approach to 4 mm from the head
    (the screw itself ignored there). Lever tools: also a 40 deg stroke about the axis must be clear."""
    ign0 = tuple(car.ign)
    out, rej = [], Counter()
    for psi in _T_PSI:
        pp, pq = _t_pose(gm, q_ref, head, axis, 0.05, psi)
        car.ign = ign0
        if not car.clear(pp, pq):
            rej["pre:" + str(car.last_hit).split("/")[-1][:24]] += 1
            continue
        car.ign = ign0 + (sbody,)
        ok = True
        for s_ in (0.04, 0.03, 0.022, 0.016, 0.010, 0.004):
            ap, aq = _t_pose(gm, q_ref, head, axis, s_, psi)
            if not car.clear(ap, aq):
                rej["approach:" + str(car.last_hit).split("/")[-1][:24]] += 1
                ok = False
                break
        if ok and lever_sgn is not None:
            for k in (1, 2, 3, 4):
                ap, aq = _t_pose(gm, q_ref, head, axis, 0.004, psi + lever_sgn * math.radians(10.0 * k))
                if not car.clear(ap, aq):
                    rej["stroke:" + str(car.last_hit).split("/")[-1][:24]] += 1
                    ok = False
                    break
        car.ign = ign0
        if ok:
            out.append((psi, pp, pq))
            if len(out) >= 4:
                break
    car.ign = ign0
    return out, rej


def _t_cm(H, p, q, speed):
    """carry_to for the held tool, remembering the pose (the way in is the way out from under an overhang)."""
    carry_to(H["car"], p, q, speed)
    tr = H.setdefault("trail", [])
    if not tr or math.dist(tr[-1][0], p) > 0.004 or qang(tr[-1][1], q) > 2.0:
        tr.append((tuple(p), tuple(q)))


def _t_retrace(H):
    tr = H.get("trail") or []
    if len(tr) < 2:
        return False
    for p, q in reversed(tr[:-1]):
        carry_to(H["car"], p, q, SPEED_CARRY)
    H["trail"] = tr[:1]
    return True


def _t_go(car, name, p_to, q_to, H=None):
    """Planned collision-free carry to (p_to, q_to); when no plan exists from here (e.g. under a seat: the planner
    always lifts first) and the tool came here along a recorded trail, it first goes back along it. -> None or reason."""
    for attempt in (0, 1):
        p_h, q_h = world.pose(name)
        wps, how, H_ = plan_transit(car, p_h, q_h, p_to, q_to)
        if wps is not None:
            break
        if attempt == 0 and H is not None and _t_retrace(H):
            continue
        return f"no collision-free path ({car.last_hit})"
    pf, qf = p_h, q_h
    for wp, wq in list(wps) + [(p_to, q_to)]:
        if math.dist(pf, wp) < 1e-5 and qang(qf, wq) < 0.05:
            continue
        carry_to(car, wp, wq, SPEED_CARRY if math.dist(pf, wp) > 0.05 else SPEED_SLOW, pf, qf)
        if H is not None:
            H.setdefault("trail", []).append((tuple(wp), tuple(wq)))
        pf, qf = wp, wq
        if obj_offset(name, car) > 0.01:
            return "tool pushed off the joint pose in transit"
    return None


def _t_pick(ci, tool, cls, gm_list, head, axis, sbody, lever_sgn_of):
    """Attach the tool (carry attach) at a pose from which some working end reaches the screw. -> (held, gm, opts) or (None, why)."""
    name = tool
    if not resolve_name(name):
        return None, "tool not on the stage"
    settle(name)
    gr, W_C = grippers[0], 0.03
    if len(grippers) > 1 and not _IDLE_UP:
        _IDLE_UP.append(1)
        _PARKZ.append(max(g_.target_pos[2] for g_ in grippers) + 0.5)
        for g_ in grippers[1:]:
            _c_park(g_)
    p0, q0 = world.pose(name)
    cands, rej = [], Counter()
    for tp, tq, lab, back in _t_attach_poses(name):
        if hits_gripper(tp, tq, W_C, ("/World/Doab",), 0.002):
            rej["start"] += 1
            continue
        rp = tuple(Rm(q0).T @ (_np.asarray(tp) - _np.asarray(p0)))
        rq = qn(qmul(qinv(q0), tq))
        pcar = _CCarry(name, [gr], [(rp, rq)], [W_C])
        for gm in gm_list:
            opts, rj = _t_options(pcar, gm, q0, head, axis, sbody, lever_sgn_of(gm))
            if opts:
                cands.append((tp, tq, lab, back, gm))
                break
            rej.update(rj)
        else:
            rej["no_reach"] += 1
    if not cands:
        return None, f"no attach pose on the tool that is clear at its rest place and reaches the screw ({dict(rej.most_common(6))})"
    last = "no attach pose reachable by an empty gripper"
    for tp, tq, lab, back, gm in cands[:3]:
        if not free_gripper_to(gr, tp, tq, W_C, ("/World/Doab",), back):
            last = f"{lab}: no clear path for an empty gripper to the tool"
            continue
        world.wait(0.2)
        g_ = _c_grab(gr, name, lab, W_C)
        if g_ is None:
            return None, f"{lab}: carry attach of the tool failed"
        car, p_g, q_g = g_
        H = {"name": name, "cls": cls, "car": car, "p_g": p_g, "q_g": q_g, "gr": gr, "body": _c_body(name), "lab": lab,
             "trail": [tuple(world.pose(name))]}
        _T_HELD.clear()
        _T_HELD.update(H)
        _t_status(ci, "tool_picked", tool=name, cls=cls, pose=lab, end=gm["kind"], r_end_mm=round(gm["r_end"] * 1000, 1),
                  tip_local=_t_v(gm["tip"]), dir_local=_t_v(gm["dir"]))
        return _T_HELD, gm
    return None, last


def _t_putdown(ci=None, why=""):
    """Carry the held tool back to where it was picked, lower it, remove the joint, leave. -> (ok, detail)."""
    if not _T_HELD:
        return True, "no tool in hand"
    H = dict(_T_HELD)
    name, car = H["name"], H["car"]
    p_g, q_g = H["p_g"], H["q_g"]
    up = (p_g[0], p_g[1], p_g[2] + 0.004)
    r = _t_go(car, name, up, q_g, _T_HELD)
    det = ""
    if r is not None:
        det = f"no path back to the pick place ({r}); "
        ok = False
    else:
        carry_to(car, (p_g[0], p_g[1], p_g[2] + 0.001), q_g, SPEED_TOUCH)
        world.wait(0.2)
        ok = True
    _T_MON["tool"] = None
    if not ok:   # do not drop it from the air: lower straight down while clear, then let go
        p_h, q_h = world.pose(name)
        z = p_h[2]
        while z > p_g[2] and car.clear((p_h[0], p_h[1], z - 0.01), q_h):
            z -= 0.01
            carry_to(car, (p_h[0], p_h[1], z), q_h, SPEED_SLOW)
    _release(car)
    world.wait(0.8)
    pa, qa = world.pose(name)
    d, a_ = math.dist(pa, p_g), qang(qa, q_g)
    _T_HELD.clear()
    ok = ok and d < 0.03 and a_ < 20.0
    _t_status(ci, "tool_putdown", tool=name, ok=bool(ok), back_err_mm=round(d * 1000, 1), back_err_deg=round(a_, 1),
              detail=det + why)
    return ok, det + f"tool {d * 1000:.0f} mm / {a_:.0f} deg from its pick place"


# ---------------------------------------------------------------- hold the host part with the second gripper
_T_HOLD = {}


def _t_hold(ci, host, head, tool_tcp):
    if len(grippers) < 2:
        return False, "one gripper only"
    if not resolve_name(host) or _c_body(host) is None:
        return False, "host has no rigid body"
    g2, W_C = grippers[1], 0.03
    cands = []
    for tp, tq, lab, back in _c_attach_poses(host):
        if math.dist(tp, head) < 0.07:
            continue
        if hits_gripper(tp, tq, W_C, ("/World/Doab",), 0.002):
            continue
        if tool_tcp is not None and not _grip_apart(tool_tcp[0], tool_tcp[1], tp, tq, W_C, 0.02):
            continue
        cands.append((-math.dist(tp, head), tp, tq, lab, back))
    cands.sort(key=lambda c: c[0])
    for _d, tp, tq, lab, back in cands[:3]:
        if not free_gripper_to(g2, tp, tq, W_C, ("/World/Doab",), back):
            continue
        world.wait(0.2)
        jp, body = _c_attach(g2, host)
        if jp is None:
            continue
        world.wait(0.2)
        _T_HOLD.update(host=host, g=g2)
        _t_status(ci, "tool_host_held", host=host, pose=lab)
        return True, lab
    return False, f"no clear hold pose on {host} ({len(cands)} candidates)"


def _t_unhold():
    if not _T_HOLD:
        return
    host, g2 = _T_HOLD["host"], _T_HOLD["g"]
    _T_HOLD.clear()
    _c_detach(host, {g2.path})
    world.wait(0.3)
    try:
        _escape_up(g2, ("/World/Doab",), soft=(obj_path(host),))
        _c_park(g2)
    except Exception as e:  # noqa: BLE001
        log("tool: hold gripper retreat:", repr(e)[:200])


# ---------------------------------------------------------------- bit joint
_T_BITS = []
_T_VARIANTS = ("d6", "d6lat", "rev")


def _t_bit_make(tool_body, screw_body, head, axis, vel_deg_s, torque, variant="d6"):
    """The bit joint, authored COMPLETE in one Sdf change block (type, bodies, frames, tilt lock, drive: PhysX then
    parses the finished prim once; schemas applied to an already parsed joint were not picked up); it exists only while
    tool<->screw contact holds.
    d6: D6, translations free, tilt (rotY/rotZ) locked, velocity drive about the screw axis capped at the tool torque.
    d6lat: as d6 + lateral translations locked (bit centred in the recess), axial free.  rev: revolute joint (diagnostic)."""
    from pxr import Gf, Sdf
    stg = world._stage
    _T_N[0] += 1
    jp = f"/World/Doab/l2op_tool_bit_{_T_N[0]}"
    qx = _t_qvec((1.0, 0.0, 0.0), axis)
    fr = []
    for body in (tool_body, screw_body):
        t_ = world._physx.get_rigidbody_transformation(body)
        bp, bq = tuple(t_["position"]), tuple(t_["rotation"])
        lp = Rm(bq).T @ (_np.asarray(head) - _np.asarray(bp))
        lq = qn(qmul(qinv(bq), qx))
        fr.append((Gf.Vec3f(*[float(v) for v in lp]), Gf.Quatf(float(lq[3]), float(lq[0]), float(lq[1]), float(lq[2]))))
    rev = variant == "rev"
    dname = "angular" if rev else "rotX"
    locks = () if rev else ("rotY", "rotZ") + (("transY", "transZ") if variant == "d6lat" else ())
    layer = stg.GetEditTarget().GetLayer()
    V = Sdf.ValueTypeNames
    with Sdf.ChangeBlock():
        ps = Sdf.CreatePrimInLayer(layer, jp)
        ps.specifier = Sdf.SpecifierDef
        ps.typeName = "PhysicsRevoluteJoint" if rev else "PhysicsJoint"
        ps.SetInfo("apiSchemas", Sdf.TokenListOp.CreateExplicit([f"PhysicsDriveAPI:{dname}"] + [f"PhysicsLimitAPI:{d_}" for d_ in locks]))

        def at(name, typ, val):
            a_ = Sdf.AttributeSpec(ps, name, typ)
            a_.default = val

        for k, body in ((0, tool_body), (1, screw_body)):
            r_ = Sdf.RelationshipSpec(ps, f"physics:body{k}", custom=False)
            r_.targetPathList.explicitItems = [Sdf.Path(body)]
            at(f"physics:localPos{k}", V.Point3f, fr[k][0])
            at(f"physics:localRot{k}", V.Quatf, fr[k][1])
        if rev:
            at("physics:axis", V.Token, "X")
        at("physics:jointEnabled", V.Bool, True)
        at("physics:collisionEnabled", V.Bool, True)          # the tip keeps touching the head: contact keeps the joint
        at("physics:excludeFromArticulation", V.Bool, True)
        for d_ in locks:
            at(f"limit:{d_}:physics:low", V.Float, 1.0)       # low > high: locked
            at(f"limit:{d_}:physics:high", V.Float, -1.0)
        at(f"drive:{dname}:physics:type", V.Token, "force")
        at(f"drive:{dname}:physics:stiffness", V.Float, 0.0)
        at(f"drive:{dname}:physics:damping", V.Float, float(torque) / 30.0)   # saturates at the cap from 30 deg/s of speed error
        at(f"drive:{dname}:physics:targetVelocity", V.Float, float(vel_deg_s))
        at(f"drive:{dname}:physics:maxForce", V.Float, float(torque))
    _T_BITS.append(jp)
    return jp


def _t_bit_remove(jp, keep=False):
    if not keep:
        _T_MON["drive"] = None
    if jp:
        world._stage.RemovePrim(jp)
        if jp in _T_BITS:
            _T_BITS.remove(jp)


def _t_rel(sc):
    import primitives as _P
    (pa, qa), (pb, qb) = world.pose(sc.a), world.pose(sc.b)
    return _P._qmul(_P._conj(qa), qb), pa, qa


def _t_drive(ci, sc, geo, H, gm, mode, want, cls, forced=False, max_s=None):
    """Tool on the head: crack the weld (torque on the screw body + reaction on the tool), then turn the screw through its
    exported thread joint's drive, both only on steps with tool<->screw contact, until the runtime reports ``want``."""
    import primitives as _P
    tool, car, gr = H["name"], H["car"], H["gr"]
    axis = tuple(geo.axis)
    ts = sc.tight_sign or -1.0
    sgn = ts if mode == "in" else -ts            # wanted screw twist about the OUT axis
    cap, om = _T_TORQUE.get(cls, 3.0), _T_SPEED.get(cls, 360.0)
    st0, last0 = sc.state, dict(sc.last)
    jsign, vi = [_T_JSIGN[0]], _T_VAR[0]
    M = _T_MON
    M.update(steps=0, csteps=0, gated=0, gap=0, maxgap=0, fpeak=0.0, dsteps=0, breaks=0, fsteps=0)
    D = {"jp": None, "forced": forced}

    # the exported thread's own turn joint (carrier -> screw) and its drive: while threaded, the turn is made by giving
    # THIS drive a target speed (its torque stays capped at the thread friction torque, as the runtime set it); the target
    # is non-zero only on physics steps that follow a step with tool<->screw contact
    from pxr import UsdPhysics as _UP2
    vattr = None
    for _j in sc.j_thread:
        _pj = world._stage.GetPrimAtPath(_j)
        if _pj and _pj.IsA(_UP2.RevoluteJoint):
            _dv = _UP2.DriveAPI.Get(_pj, "angular")
            if _dv and _dv.GetTargetVelocityAttr():
                vattr = _dv.GetTargetVelocityAttr()
                D["turn_joint"] = _j
    fric = 0.0
    try:
        fric = float(sc._thread_friction_nm(world._stage.GetPrimAtPath(D.get("turn_joint")))) if D.get("turn_joint") else 0.0
    except Exception:  # noqa: BLE001
        pass

    def mk():
        if vattr is not None and sc.state == "threaded":
            vattr.Set(float(jsign[0] * sgn * om))
            D["jp"] = "on"

    def rm():
        if D["jp"]:
            vattr.Set(0.0)
            D["jp"] = None

    D["mk"], D["rm"] = mk, rm
    E = None
    if mode == "out" and st0 == "seated" and _carb_t is not None:
        from pxr import UsdUtils, PhysicsSchemaTools as _PST2
        E = {"on": True, "tau": 0.0, "peak": 0.0, "steps": 0, "cap": cap, "ramp": cap * world._s.dt / 0.8, "sc": sc,
             "rq0": _t_rel(sc)[0], "ax_h": tuple(sc.axis), "dir": tuple(sgn * v for v in axis),
             "sid": UsdUtils.StageCache.Get().GetId(world._stage).ToLongInt(),
             "screw": int(_PST2.sdfPathToInt(sc.b)), "tool": int(_PST2.sdfPathToInt(H["body"]))}
        D["ext"] = E
        D["hold"] = True     # no bit joint while the weld is being loaded (its drive would act against the torque ramp)
    M["drive"] = D
    if forced:
        mk()
    rq_prev, pa0, qa0 = _t_rel(sc)
    ax_axis = tuple(sc.axis)
    tw, tw_thr, ax_thr0, flipped, cal = 0.0, 0.0, None, False, False
    geo.update()
    h0 = _P._dot(geo.head, axis)
    P0, Q0 = tuple(gr.target_pos), tuple(gr.target_quat)
    corr, t0, t_prog, tw_prog = 0.0, world.t, world.t, 0.0
    d0_var, vlog, lead, tw_lead0, ax_min0 = 0, [], 0.0, None, last0.get("axial_m", 0.0)
    t_cal0, d_cal0, cal_flip = None, 0, False
    d_lead0, ntick, trace, d_last = None, 0, [], 0
    rev = (abs(last0.get("axial_m", sc.tl)) + sc.tl) / max(sc.pitch, 1e-5)
    T = max_s or (rev * 360.0 / om * 6.0 + 15.0)
    states, why, res = [st0], None, None
    guard = _P._Guard(gr, world)
    dtk = world._s.dt
    while world.t - t0 < T:
        world.step(max(1, round(0.02 / dtk)))
        rq, pa, qa = _t_rel(sc)
        d = _P._twist(rq, rq_prev, ax_axis) * sgn
        rq_prev = rq
        tw += d
        st = sc.state
        if st != states[-1]:
            states.append(st)
        if st == want and not forced:
            res = "engaged"
            break
        if forced:
            continue
        f = M["f"]
        g_ = guard.check()
        if g_:
            res, why = "guard:" + g_, "while driving"
            break
        # drive sign calibration: the screw must turn the wanted way (joint drive sign convention), else flip once
        # (PhysX D6 drive sign is not documented: turned 3 deg the wrong way, or no turn in 1 s of driven contact -> flip)
        if E is None or not E["on"]:
            if t_cal0 is None:
                t_cal0, d_cal0 = world.t, M["dsteps"]
            if not cal and (tw > math.radians(8) or tw < -math.radians(3) or (M["dsteps"] - d_cal0) * dtk > 1.0):
                cal = True
                if tw <= math.radians(8):
                    jsign[0] = -jsign[0]
                    rm()
                    tw, tw_lead0 = 0.0, None
                    t_prog = world.t
                    cal_flip = True
                    corr, lead = corr + lead, 0.0
                elif not cal_flip:
                    _T_JSIGN[0] = jsign[0]
            if cal and cal_flip and tw > math.radians(8):
                _T_JSIGN[0], cal_flip = jsign[0], False
        # wrong thread hand: turned half a turn on the thread and moved the wrong way along the axis -> flip once
        if st == "threaded":
            ax = sc.last.get("axial_m", 0.0)
            if ax_thr0 is None:
                ax_thr0, tw_thr = ax, tw
            elif not flipped and tw - tw_thr > math.pi:
                exp = (-1 if mode == "in" else 1) * sc.pitch * (tw - tw_thr) / (2 * math.pi)
                if (ax - ax_thr0) * exp < 0 and abs(ax - ax_thr0) > 0.3 * abs(exp):
                    sgn, flipped = -sgn, True
                    rm()
                    ax_thr0, tw_thr, tw, tw_lead0 = ax, 0.0, 0.0, None
                    corr, lead = corr + lead, 0.0
                    rq_prev = rq
        # the part holding the screw must stay put
        if math.dist(pa, pa0) > 0.004 or qang(qa, qa0) > 3.0:
            res, why = "host_moved", f"the part holding the screw moved {math.dist(pa, pa0) * 1000:.1f} mm / {qang(qa, qa0):.1f} deg under the tool"
            break
        # follow the THREAD LEAD (pitch x the turn made on the thread, never the head itself: following the head would
        # push a sliding screw further in) + a light contact: advance slowly when contact is light / lost, back off
        # faster when it is firm
        axn = sc.last.get("axial_m", 0.0)
        # tool position along the axis: force only, the tip YIELDS to the screw. out: the rising screw presses on the tip
        # (>= 0.3 N) -> the tool backs out at up to the thread's lead speed; contact lost -> it closes in slowly.
        # in: the head sinks away -> the tool follows it in while the contact is light, and backs off when it is firm.
        vstep = sc.pitch * om / 360.0 * 0.02
        if st == "threaded" and mode == "out":
            if f is not None and f >= 0.3:
                corr += vstep
            elif f is None or f <= _T_FMIN:
                corr -= 0.3 * vstep
        else:
            if f is None or f < 0.3:
                corr -= vstep if st == "threaded" else 0.00002
            elif f > 3.0:
                corr += vstep
        ntick += 1
        if ntick % 10 == 0 and len(trace) < 60:
            trace.append([round(world.t - t0, 2), round(math.degrees(tw), 1), round(1000 * axn, 3), None if f is None else round(f, 2),
                          1 if D["jp"] else 0, jsign[0], round(1000 * (lead + corr), 3), st[:2]])
        zlim = sc.tl + 0.006
        if abs(lead + corr) > zlim:
            corr = max(-zlim, min(zlim, lead + corr)) - lead
        gr.move_to(tuple(P0[i] + axis[i] * (lead + corr) for i in range(3)), Q0, speed=0.03, wait=False)
        if st != "loose" and axn < min(ax_min0, 0.0) - 0.0015:
            res, why = "stalled", (f"the screw was pushed {1000 * (min(ax_min0, 0.0) - axn):.1f} mm in past its seat by the tip load "
                                   f"(peak {M['fpeak']:.1f} N): its thread does not hold the axial load (state {st})")
            break
        if abs(tw) - tw_prog > math.radians(15) or len(states) > 1 and states[-1] != st0 and tw_prog == 0.0:
            tw_prog, t_prog = max(abs(tw), 1e-9), world.t
        if E is not None and E["on"] and E["tau"] < cap - 1e-9:
            t_prog = world.t          # the crack torque is still ramping up
        if world.t - t_prog > 3.0:
            res = "stalled"
            why = (f"screw not turning at the {cls} torque cap {cap} N m (state {st}"
                   + (f", torque on the screw reached {E['peak']:.2f} N m" if E is not None else "")
                   + (f", crack torque {((sc.d.get('triggers') or {}).get('crack') or {}).get('torque_nm')} N m" if st == "seated" else "")
                   + f", contact {M['csteps']}/{M['steps']} steps, driven {M['dsteps']})")
            break
    gr.stop() if hasattr(gr, "stop") else None
    world.run_until_done([gr], timeout=2.0)
    info = dict(tool=tool, cls=cls, mode=mode, want=want, states=states, twist_deg=round(math.degrees(tw), 1),
                axial_mm=round(1000 * sc.last.get("axial_m", 0.0), 3), axial0_mm=round(1000 * last0.get("axial_m", 0.0), 3),
                drive_steps=M["steps"], contact_steps=M["csteps"], no_contact_steps=M["gated"], joint_steps=M["dsteps"], driven_steps=M["dsteps"],
                force_steps=M["fsteps"], force_frac=round(M["fsteps"] / max(1, M["steps"]), 4),
                joint_breaks=M["breaks"], max_gap_s=round(M["maxgap"] * dtk, 4), contact_frac=round(M["csteps"] / max(1, M["steps"]), 4),
                contact_force_peak_n=round(M["fpeak"], 2), torque_cap_nm=cap, speed_deg_s=om, drive_sign=jsign[0],
                thread_hand_flipped=flipped, sim_s=round(world.t - t0, 2), forced=forced, joint="thread_turn_drive",
                crack_torque_applied_nm=None if E is None else round(E["peak"], 3), crack_steps=None if E is None else E["steps"],
                crack_torque_manifest_nm=((sc.d.get("triggers") or {}).get("crack") or {}).get("torque_nm"),
                thread_friction_nm=round(fric, 5), turn_joint=D.get("turn_joint"),
                trace_t_tw_ax_f_on_sign_tool_mm_state=trace if _tos.environ.get("TOOL_TRACE") else trace[-6:])
    rm()
    M["drive"] = None
    world.wait(0.1)
    if res is None:
        res, why = ("neg_forced", "forced bit joint") if forced else ("stalled", f"not {want} after {T:.0f} s sim (state {sc.state})")
    if res == "engaged" and fric > cap:
        res, why = "stalled", f"thread friction {fric} N m is above the {cls} torque cap {cap} N m"
    if res == "engaged" and info["contact_frac"] < 0.9:
        res, why = "stalled", f"tip contact not kept while driving ({M['csteps']}/{M['steps']} steps)"
    info.update(status=res, reason=why or f"{sc.name} {want}")
    log("tool: drive", _json.dumps(info, default=str))
    return info


# ---------------------------------------------------------------- PURE TOOL ROTATION (no joint driving, no torque put on the screw)
def _t_turn(ci, sc, geo, H, gm, mode, want, cls, press_n=float(_tos.environ.get("TOOL_PRESS", "4.0")), max_s=None, stroke_deg=None):
    """The tool is turned about the screw axis by its gripper, tip pressed on the head; nothing else acts on the screw.
    Ratchet strokes: press (>= press_n N), turn the wanted way by the stroke following the thread lead, lift 2 mm (free),
    turn back, press again. A full turn that is clear of the scene is made without lifting. Whatever turns the screw is
    the simulator's business (contact friction, or the mechanism runtime's engaged-tool rule). -> dict(status, ...)."""
    import primitives as _P
    tool, car, gr = H["name"], H["car"], H["gr"]
    axis = tuple(geo.axis)
    ts = sc.tight_sign or -1.0
    sgn = ts if mode == "in" else -ts
    st0, last0 = sc.state, dict(sc.last)
    M = _T_MON
    M.update(steps=0, csteps=0, gated=0, gap=0, maxgap=0, fpeak=0.0, dsteps=0, breaks=0, fsteps=0)
    M["drive"] = {"jp": None, "mk": None, "rm": (lambda: None), "forced": False}     # counters only
    dtk = world._s.dt
    geo.update()
    head0 = tuple(geo.head)
    ign0 = tuple(car.ign)
    car.ign = ign0 + (sc.b,)
    p_t, q_t = world.pose(tool)

    def pose_at(a_deg, dz):
        a_ = math.radians(a_deg)
        pp = _P._rot_about(tuple(p_t), axis, a_, head0)
        return tuple(pp[i] + axis[i] * dz for i in range(3)), qn(qmul(_P._aa(axis, a_), q_t))

    # largest clear stroke (the wanted way from here), up to a full turn
    S = 0.0
    for k in range(1, 37):
        if not car.clear(*pose_at(sgn * 10.0 * k, 0.0)) or not car.clear(*pose_at(sgn * 10.0 * k, 0.003)):
            break
        S = 10.0 * k
    car.ign = ign0
    full = S >= 360.0
    if stroke_deg:
        S, full = min(S, stroke_deg), False
    S = min(S, 120.0) if not full else 360.0
    rev = (abs(last0.get("axial_m", sc.tl)) + sc.tl) / max(sc.pitch, 1e-5)
    info = dict(tool=tool, cls=cls, mode=mode, want=want, stroke_deg=S, full_turns=bool(full), press_target_n=press_n)
    if S < 20.0:
        M["drive"] = None
        info.update(status="no_engage", reason=f"no clear tool stroke about the screw axis (clear {S:.0f} deg; hits {str(car.last_hit).split('/')[-1]})", states=[st0])
        return info
    w0 = gr.ang_speed
    gr.ang_speed = 2.5
    t0 = world.t
    T = max_s or (rev * (2.5 if full else 5.0) * 360.0 / math.degrees(2.5) + 25.0)
    rq_prev = _t_rel(sc)[0]
    ax_axis = tuple(sc.axis)
    _pa0, _qa0 = world.pose(sc.a)
    tw, tool_rot, z, ang, states, strokes, res, why = 0.0, 0.0, 0.0, 0.0, [st0], [], None, None
    guard = _P._Guard(gr, world)
    lead_sign = -1.0 if mode == "in" else 1.0

    def upd():
        nonlocal tw, rq_prev
        rq = _t_rel(sc)[0]
        tw += _P._twist(rq, rq_prev, ax_axis) * sgn
        rq_prev = rq
        if sc.state != states[-1]:
            states.append(sc.state)

    def press():
        nonlocal z
        fs = []
        for _ in range(400):
            f = M["f"]
            if f is not None and f >= press_n:
                break
            z -= 0.00002 if (f or 0.0) > 0.2 else 0.00006
            if z < -0.008:
                return None
            gr_p, gr_q = pose_at(ang, z)
            carry_to(car, gr_p, gr_q, SPEED_TOUCH)
            world.step(max(1, round(0.01 / dtk)))
            upd()
        return M["f"]

    try:
        while world.t - t0 < T:
            f0 = press()
            if f0 is None:
                res, why = "stalled", "tip lost the head (8 mm in without the press force)"
                break
            tw_a, ang_a = tw, ang
            fsum, fn, fmin = 0.0, 0, 1e9
            nseg = max(2, int(S / 10.0))
            for k in range(1, nseg + 1):
                a_k = ang_a + sgn * S * k / nseg
                # follow the lead of the turn the SCREW has actually made (a screw that does not turn does not rise)
                zk = z + lead_sign * sc.pitch * max(0.0, tw - tw_a) / (2 * math.pi)
                carry_to(car, *pose_at(a_k, zk), SPEED_SLOW)
                upd()
                f = M["f"]
                if f is not None:
                    fsum, fn, fmin = fsum + f, fn + 1, min(fmin, f)
                if f is None or f < 0.3:
                    zk -= 0.00008
                elif f > 3.0 * press_n:
                    zk += 0.00008
                z = zk - lead_sign * sc.pitch * max(0.0, tw - tw_a) / (2 * math.pi)
                if sc.state == want:
                    break
            z += lead_sign * sc.pitch * max(0.0, tw - tw_a) / (2 * math.pi)
            ang = a_k
            tool_rot += abs(ang - ang_a)
            strokes.append([round(abs(ang - ang_a), 1), round(math.degrees(tw - tw_a), 2), round(fsum / max(1, fn), 2), round(fmin if fn else 0.0, 2), sc.state[:2]])
            g_ = guard.check()
            if g_:
                res, why = "guard:" + g_, "while turning"
                break
            if sc.state == want:
                res = "engaged"
                break
            pa_, qa_ = world.pose(sc.a)
            if math.dist(pa_, _pa0) > 0.004 or qang(qa_, _qa0) > 3.0:
                res, why = "host_moved", f"the part holding the screw moved {math.dist(pa_, _pa0) * 1000:.1f} mm / {qang(qa_, _qa0):.1f} deg under the tool"
                break
            if len(strokes) >= 6 and sum(abs(x[1]) for x in strokes[-6:]) < 3.0:
                res, why = "stalled", f"screw does not turn with the tool: last 6 strokes {sum(x[0] for x in strokes[-6:]):.0f} deg of tool turn, {sum(x[1] for x in strokes[-6:]):.1f} deg of screw turn (state {sc.state})"
                break
            if not full:      # ratchet: lift clear, turn back, come down again
                carry_to(car, *pose_at(ang, z + 0.002), SPEED_SLOW)
                upd()
                ang -= sgn * S
                carry_to(car, *pose_at(ang, z + 0.002), SPEED_SLOW)
                upd()
                carry_to(car, *pose_at(ang, z + 0.0004), SPEED_SLOW)
                z += 0.0004
                upd()
    finally:
        gr.ang_speed = w0
    upd()
    nstep = M["steps"]
    info.update(states=states, screw_turn_deg=round(math.degrees(tw), 1), tool_turn_deg=round(tool_rot, 1),
                slip=round(1.0 - (math.degrees(tw) / tool_rot if tool_rot > 0 else 0.0), 4), n_strokes=len(strokes),
                strokes_tooldeg_screwdeg_fmean_fmin_state=strokes[:4] + strokes[-4:] if len(strokes) > 8 else strokes,
                axial_mm=round(1000 * sc.last.get("axial_m", 0.0), 3), axial0_mm=round(1000 * last0.get("axial_m", 0.0), 3),
                contact_steps=M["csteps"], steps=nstep, contact_frac=round(M["csteps"] / max(1, nstep), 4),
                force_frac=round(M["fsteps"] / max(1, nstep), 4), contact_force_peak_n=round(M["fpeak"], 2),
                crack_torque_manifest_nm=((sc.d.get("triggers") or {}).get("crack") or {}).get("torque_nm"),
                friction_torque_bound_nm=round(1.0 * M["fpeak"] * min(gm.get("r_end", 0.003), geo.r), 5),
                engaged_tool=dict(getattr(sc, "tool_last", None) or {}) or None, sim_s=round(world.t - t0, 2))
    M["drive"] = None
    if res is None:
        res, why = "stalled", f"not {want} after {T:.0f} s sim (state {sc.state})"
    info.update(status=res, reason=why or f"{sc.name} {want} by tool rotation")
    log("tool: turn", _json.dumps(info, default=str))
    return info


_T_JSIGN = [1.0]    # sign of the D6 drive velocity that turns the screw + about the joint axis (calibrated at the first screw)
_T_VAR = [0, None]     # joint variant index in use, name once one has turned a screw


# ---------------------------------------------------------------- diagnostic (TOOL_DIAG=1): which tool<->screw couplings act
def _t_diag(ci, sc, geo, H):
    import primitives as _P
    from pxr import UsdPhysics, Gf, Sdf
    gr, tb, sb = H["gr"], H["body"], sc.b
    axis, head = tuple(geo.axis), tuple(geo.head)

    def meas():
        rq, pa, qa = _t_rel(sc)
        return rq, qa, world.pose(H["name"])[1]

    def rot(deg):
        p, q = tuple(gr.target_pos), tuple(gr.target_quat)
        a_ = math.radians(deg)
        gr.move_to(_P._rot_about(p, axis, a_, head), qn(qmul(_P._aa(axis, a_), q)), speed=0.02)
        world.wait(0.2)

    def fixed(path):
        t0_, t1_ = world._physx.get_rigidbody_transformation(tb), world._physx.get_rigidbody_transformation(sb)
        pp, pq, po, qo = tuple(t0_["position"]), tuple(t0_["rotation"]), tuple(t1_["position"]), tuple(t1_["rotation"])
        lp = Rm(pq).T @ (_np.asarray(po) - _np.asarray(pp))
        lq = qn(qmul(qinv(pq), qo))
        j = UsdPhysics.FixedJoint.Define(world._stage, path)
        j.CreateBody0Rel().SetTargets([Sdf.Path(tb)])
        j.CreateBody1Rel().SetTargets([Sdf.Path(sb)])
        j.CreateLocalPos0Attr(Gf.Vec3f(*[float(v) for v in lp]))
        j.CreateLocalRot0Attr(Gf.Quatf(float(lq[3]), float(lq[0]), float(lq[1]), float(lq[2])))
        j.CreateLocalPos1Attr(Gf.Vec3f(0.0, 0.0, 0.0))
        j.CreateLocalRot1Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
        return path

    out = {}
    from pxr import UsdUtils, PhysicsSchemaTools as _PST3
    stg = world._stage
    pr = stg.GetPrimAtPath(sb)
    ha = sc.a
    ids = {"cache": UsdUtils.StageCache.Get().GetId(stg).ToLongInt()}
    try:
        import omni.usd as _ou
        ids["ctx"] = int(_ou.get_context().get_stage_id())
    except Exception as e:  # noqa: BLE001
        ids["ctx_err"] = repr(e)[:100]
    out["screw_prim"] = {"type": str(pr.GetTypeName()), "schemas": [str(x) for x in pr.GetAppliedSchemas()],
                         "attrs": {a_.GetName(): str(a_.Get()) for a_ in pr.GetAttributes() if a_.GetName().startswith(("physics:", "physxRigidBody:"))},
                         "tf_ret": bool((world._physx.get_rigidbody_transformation(sb) or {}).get("ret_val")),
                         "children": [c.GetName() + ":" + ",".join(str(x) for x in c.GetAppliedSchemas()) for c in pr.GetChildren()][:6]}
    hp = stg.GetPrimAtPath(ha)
    out["host_prim"] = {"type": str(hp.GetTypeName()), "schemas": [str(x) for x in hp.GetAppliedSchemas()],
                        "attrs": {a_.GetName(): str(a_.Get()) for a_ in hp.GetAttributes() if a_.GetName().startswith(("physics:", "physxRigidBody:"))}}
    out["contacts_last"] = {k: round(v, 3) for k, v in _T_MON["last"].items()}
    out["stage_ids"] = ids
    out["joints_on_screw"] = [(j_, o_) for j_, o_ in attachments(str(sb).rsplit("/", 1)[-1])][:8]
    log("tool: diag0", _json.dumps(out, default=str))

    def run(label, body, vec, n, sid_, mode="torque"):
        r0 = meas()
        p_h0 = world.pose(ha)[0]
        bi = int(_PST3.sdfPathToInt(body))
        err = None
        for _ in range(n):
            try:
                if mode == "torque":
                    world._s.sim.apply_torque(sid_, bi, _carb_t.Float3(*vec))
                else:
                    c_ = world.pose(body)[0]
                    world._s.sim.apply_force_at_pos(sid_, bi, _carb_t.Float3(*vec), _carb_t.Float3(*c_), "Force")
            except Exception as e:  # noqa: BLE001
                err = repr(e)[:160]
                break
            world.step(1)
        r1 = meas()
        out[label] = {"screw_twist_in_host_deg": round(math.degrees(_P._twist(r1[0], r0[0], tuple(sc.axis))), 2),
                      "host_rot_deg": round(qang(r1[1], r0[1]), 2), "host_move_mm": round(1000 * math.dist(world.pose(ha)[0], p_h0), 2),
                      "state": sc.state, "err": err}
        log("tool: diag", label, _json.dumps(out[label], default=str))
        world.wait(0.3)

    for nm, sid_ in ids.items():
        if not isinstance(sid_, int):
            continue
        run(f"torque_screw_0.5Nm_100steps[{nm}]", sb, [0.5 * v for v in axis], 100, sid_)
        run(f"force_host_up_3N_50steps[{nm}]", ha, [0.0, 0.0, 3.0], 50, sid_, "force")
        run(f"torque_host_z_0.2Nm_50steps[{nm}]", ha, [0.0, 0.0, 0.2], 50, sid_)
    _t_status(ci, "tool_diag", **out)


# ---------------------------------------------------------------- loose screw -> onto its thread start (carry attach)
def _t_start(ci, sc):
    """A loose screw / nut is carried (carry attach, planned path) to the hole axis 3 cm out, axis-aligned, and moved in
    along the axis until the rss runtime reports ``threaded`` (its own thread trigger); then released. -> (ok, why)."""
    import primitives as _P
    name = str(sc.b).rsplit("/", 1)[-1]
    if not resolve_name(name) or _c_body(name) != sc.b:
        return False, f"screw body {sc.b} not addressable by name"
    if _T_HELD:
        _t_putdown(ci, "hand free to start the screw")
    settle(name)
    gr, W_C = grippers[0], 0.03
    pa, qa = world.pose(sc.a)
    ax_w = _P._norm(_P._rot(qa, tuple(sc.axis)))
    seat = _P._add(pa, _P._rot(qa, tuple(sc.rel["p"])))
    q_s = qn(qmul(qa, tuple(sc.rel["q"])))
    Pax = lambda v: tuple(seat[i] + ax_w[i] * v for i in range(3))
    p0, q0 = world.pose(name)
    cands, rej = [], Counter()
    for tp, tq, lab, back in _t_attach_poses(name):
        if hits_gripper(tp, tq, W_C, ("/World/Doab",), 0.002):
            rej["start"] += 1
            continue
        rp = tuple(Rm(q0).T @ (_np.asarray(tp) - _np.asarray(p0)))
        rq = qn(qmul(qinv(q0), tq))
        pcar = _CCarry(name, [gr], [(rp, rq)], [W_C])
        for psi in _T_PSI[:8]:
            qg = qn(qmul(_P._aa(ax_w, psi), q_s))
            if not pcar.clear(Pax(sc.tl + 0.03), qg):
                rej["pre"] += 1
                continue
            # at the thread start the screw itself is in its hole (host ignored for the screw only): the gripper must be clear
            g_ok = all(not hits_gripper(*pcar.tcps(Pax(sc.tl + d_), qg)[0], W_C, ("/World/Doab", sc.b), 0.002)
                       for d_ in (0.02, 0.01, 0.0, -0.002))
            if not g_ok:
                rej["gripper_at_hole"] += 1
                continue
            cands.append((tp, tq, lab, back, qg))
            break
    if not cands:
        return False, f"no attach pose on the loose screw clear at its place and at the thread start ({dict(rej)})"
    last = "no attach pose reachable by an empty gripper"
    for tp, tq, lab, back, qg in cands[:3]:
        if not free_gripper_to(gr, tp, tq, W_C, ("/World/Doab",), back):
            last = f"{lab}: no clear path for an empty gripper to the screw"
            continue
        world.wait(0.2)
        g_ = _c_grab(gr, name, lab, W_C)
        if g_ is None:
            return False, f"{lab}: carry attach of the screw failed"
        car, p_g, q_g = g_
        r = _t_go(car, name, Pax(sc.tl + 0.03), qg)
        if r is None:
            v = sc.tl + 0.03
            while v > sc.tl - sc.th_entry and sc.state != "threaded":
                v -= 0.001 if v > sc.tl + 0.004 else 0.0004
                carry_to(car, Pax(v), qg, SPEED_TOUCH)
                world.wait(0.05)
            if sc.state == "threaded":
                _release(car)
                world.wait(0.4)
                if sc.state == "threaded":
                    return True, f"{name} carried to its thread start ({lab}), runtime: threaded ({dict(sc.last)})"
                return False, f"thread caught while held but the screw is {sc.state} after release"
            last = f"{lab}: thread did not catch at the thread start ({dict(sc.last)})"
        else:
            last = f"{lab}: {r} to the thread start"
        r2 = _t_go(car, name, (p_g[0], p_g[1], p_g[2] + 0.004), q_g)
        _release(car)
        world.wait(0.4)
        if r2 is not None:
            return False, last + "; screw could not be carried back"
    return False, last


# ---------------------------------------------------------------- the screw step
def _t_lever(cls, gm):
    return cls == "wrench" or gm.get("r_tool", 0.0) > 0.045


def _t_screw(step, tools):
    """-> (True/False, prim_status, detail) or None when no tool got as far as touching the screw (caller falls back)."""
    import primitives as _P
    ci = step.get("check_index")
    chk = step.get("check") or {}
    args = chk.get("args") or {}
    mname = args.get("a") or args.get("mechanism") or args.get("name")
    goal = step.get("goal_state") or chk.get("value")
    sc = _P.find_screw(world, mname)
    geo = _P._ScrewGeo(world, sc)
    st0, last0 = sc.state, dict(sc.last)
    if goal == "seated":
        mode, want = "in", "seated"
    elif goal == "threaded":
        if st0 != "seated":
            return None
        mode, want = "out", "threaded"
    else:
        mode, want = "out", "loose"
    if st0 == want:
        s_run0 = _T_ST0.get(sc.name)
        self_ch = s_run0 is not None and s_run0 != st0
        _t_status(ci, "tool_already", mech=str(mname), state=st0, state_at_run_start=s_run0, self_changed=bool(self_ch), last=last0)
        return True, "engaged", (f"already {want}" + (f" (NOT driven: it was {s_run0} when the run began and became {st0} on its own before this step)" if self_ch else ""))
    if mode == "in" and st0 == "loose":
        oks, whys = _t_start(ci, sc)
        _t_status(ci, "tool_screw_start", ok=bool(oks), detail=str(whys)[:300])
        if not oks:
            _T_DEFER_WHY[ci] = "start on the thread: " + str(whys)[:300]
            return None
        geo.update()
        st0, last0 = sc.state, dict(sc.last)
    ts = sc.tight_sign or -1.0
    sgn = ts if mode == "in" else -ts
    head, axis = tuple(geo.head), tuple(geo.axis)
    _t_status(ci, "tool_step", mech=str(mname), goal=goal, state=st0, last=last0, head=_t_v(head), axis=_t_v(axis), head_r_mm=round(geo.r * 1000, 1),
              host=str(sc.a).rsplit("/", 1)[-1], tools=[t_["name"] for t_ in tools])
    sbody = sc.b
    host = str(sc.a).rsplit("/", 1)[-1]
    nutty = any(k in (str(mname) + " " + str(sbody)).lower() for k in ("bolt", "nut", "hex"))
    pref = (["wrench", "hexkey", "power", "screwdriver", "precision"] if nutty else
            ["screwdriver", "precision", "power", "hexkey", "wrench"])
    order = sorted(tools, key=lambda t_: (pref.index(t_["cls"]) if t_["cls"] in pref else 9, t_["name"] != _T_HELD.get("name")))
    touched, why_all = False, []
    for tl in order:
        tool, cls = tl["name"], tl["cls"]
        try:
            gms = _t_geom(tool, cls)
        except Exception as e:  # noqa: BLE001
            why_all.append(f"{tool}: geometry {type(e).__name__}: {e}")
            continue
        if not gms:
            why_all.append(f"{tool}: no working end found")
            continue
        lev = lambda gm, _c=cls: (sgn if _t_lever(_c, gm) else None)
        H = gm = opts = None
        if _T_HELD.get("name") == tool:
            H = _T_HELD
            q_ref = world.pose(tool)[1]
            for gm_ in gms:
                opts, rj = _t_options(H["car"], gm_, q_ref, head, axis, sbody, lev(gm_))
                if opts:
                    gm = gm_
                    break
            if not opts:
                why_all.append(f"{tool} (in hand): working end cannot reach the head clear of the scene ({dict(rj.most_common(4))})")
                _t_putdown(ci, "regrasp for the next screw")
                H = None
        elif _T_HELD:
            _t_putdown(ci, "other tool needed")
        if H is None:
            r_ = _t_pick(ci, tool, cls, gms, head, axis, sbody, lev)
            if r_[0] is None:
                why_all.append(f"{tool}: {r_[1]}")
                continue
            H, gm = r_
            q_ref = world.pose(tool)[1]
            opts, rj = _t_options(H["car"], gm, q_ref, head, axis, sbody, lev(gm))
            if not opts:
                why_all.append(f"{tool}: after pick-up no clear pose at the screw ({dict(rj.most_common(4))})")
                continue
        car, gr = H["car"], H["gr"]
        _t_watch(H["body"], sbody)
        went = None
        for psi, pp, pq in opts:
            went = _t_go(car, tool, pp, pq, H)
            if went is None:
                break
        if went is not None:
            why_all.append(f"{tool}: {went} to the pre-engage pose")
            continue
        q_ref, psi = pq, 0.0          # pq already carries the roll
        # approach along the axis: to 4 mm (checked), then 0.4 mm steps until contact
        ign0 = tuple(car.ign)
        car.ign = ign0 + (sbody,)
        stop_at = 0.02 if _T_NEG else 0.004
        ok_ap = True
        for s_ in (0.035, 0.02, 0.012, 0.004):
            if s_ < stop_at - 1e-9:
                break
            ap, aq = _t_pose(gm, q_ref, head, axis, s_, psi)
            if not car.clear(ap, aq):
                ok_ap = False
                break
            _t_cm(H, ap, aq, SPEED_SLOW)
        car.ign = ign0
        if not ok_ap:
            why_all.append(f"{tool}: approach along the screw axis blocked by {car.last_hit}")
            continue
        fc, s_ = _t_contact(0.1), stop_at
        if _T_NEG:
            # ---- negative test: tool held 20 mm away ----
            rqa, _pa, _qa = _t_rel(sc)
            axa = sc.last.get("axial_m", 0.0)
            world.wait(0.5)
            Bi = (_t_turn if _T_MODE in ("turn", "contact") else _t_drive)(ci, sc, geo, H, gm, mode, want, cls, max_s=2.5)   # the normal drive, tool 20 mm short of the head
            rqb, _pa, _qa = _t_rel(sc)
            mv = abs(math.degrees(_P._twist(rqb, rqa, tuple(sc.axis))))
            dax = abs(sc.last.get("axial_m", 0.0) - axa) * 1000
            okn = (fc is None and mv < 0.2 and dax < 0.02 and sc.state == st0 and Bi["contact_steps"] == 0
                   and Bi.get("joint_steps", 0) == 0)
            _t_status(ci, "tool_neg", tool=tool, standoff_mm=20.0, contact_before=fc, drive_attempt=Bi, screw_twist_deg=round(mv, 3),
                      screw_axial_move_mm=round(dax, 4), state=sc.state, state0=st0, neg_pass=bool(okn))
            _t_cm(H, pp, pq, SPEED_SLOW)
            return False, "neg_test", f"NEGATIVE TEST {'PASS' if okn else 'FAIL'}: tool 20 mm from the head, screw twist {mv:.3f} deg, axial {dax:.4f} mm, state {sc.state}"
        while fc is None and s_ > -0.004:
            s_ -= 0.0002
            ap, aq = _t_pose(gm, q_ref, head, axis, s_, psi)
            _t_cm(H, ap, aq, SPEED_TOUCH)
            fc = _t_contact(0.04)
        if fc is None:
            oth = sorted(_T_MON["last"])[:3]
            tipn, _bd = _t_tip(tool, gm)
            h_old = _np.asarray(head)
            geo.update()
            why_all.append(f"{tool}: tip reached 4 mm past the head top without tool<->screw contact (tool touching {[o.split('/')[-1] for o in oth]}; "
                           f"tip {(_np.linalg.norm(tipn - _np.asarray(geo.head)) * 1000):.1f} mm from the head now, head moved "
                           f"{(_np.linalg.norm(_np.asarray(geo.head) - h_old) * 1000):.1f} mm since the step began, screw {sc.state}, "
                           f"tool {obj_offset(tool, car) * 1000:.1f} mm off its joint pose)")
            _t_cm(H, pp, pq, SPEED_SLOW)
            continue
        touched = True
        tip, bdir = _t_tip(tool, gm)
        geo.update()
        off = _np.asarray(tip) - _np.asarray(geo.head)
        lat = float(_np.linalg.norm(off - _np.asarray(geo.axis) * float(off @ _np.asarray(geo.axis))))
        ang = math.degrees(math.acos(max(-1.0, min(1.0, float(-(bdir @ _np.asarray(geo.axis)))))))
        _t_status(ci, "tool_contact", tool=tool, force_n=round(fc, 2), standoff_mm=round(s_ * 1000, 2), tip_lateral_mm=round(lat * 1000, 2),
                  bit_angle_deg=round(ang, 2), head_r_mm=round(geo.r * 1000, 1), screw_state=sc.state)
        if lat > max(geo.r, 0.003) or ang > 6.0:
            why_all.append(f"{tool}: contact but not engaged (tip {lat * 1000:.1f} mm off the axis, bit {ang:.1f} deg off)")
            _t_cm(H, pp, pq, SPEED_SLOW)
            continue
        if _tos.environ.get("TOOL_DIAG"):
            _t_diag(ci, sc, geo, H)
        _drv = _t_turn if _T_MODE in ("turn", "contact") else _t_drive
        info = _drv(ci, sc, geo, H, gm, mode, want, cls)
        if info["status"] == "host_moved":
            _t_status(ci, "tool_drive", **info)
            _t_cm(H, _t_pose(gm, q_ref, head, axis, 0.03, psi)[0], pq, SPEED_SLOW)
            hk, hw = _t_hold(ci, host, head, gr.tcp())
            if hk:
                geo.update()
                head, axis = tuple(geo.head), tuple(geo.axis)
                s2, fc = 0.004, None
                _t_cm(H, *_t_pose(gm, q_ref, head, axis, s2, psi), SPEED_SLOW)
                fc = _t_contact(0.1)
                while fc is None and s2 > -0.004:
                    s2 -= 0.0002
                    _t_cm(H, *_t_pose(gm, q_ref, head, axis, s2, psi), SPEED_TOUCH)
                    fc = _t_contact(0.04)
                if fc is not None:
                    info = _drv(ci, sc, geo, H, gm, mode, want, cls)
                    info["host_held"] = hw
                else:
                    info["reason"] += "; host held, no contact on the retry"
            else:
                info["reason"] += f" (hold with the second gripper: {hw})"
        _t_status(ci, "tool_drive", **info)
        # withdraw along the axis from where the tool is now (a loosened screw may have dropped away: never follow it)
        try:
            p_w, q_w = world.pose(tool)
            for back_ in (0.05, 0.03, 0.015):
                tgt_ = tuple(p_w[i] + axis[i] * back_ for i in range(3))
                if car.seg_clear(p_w, tgt_, q_w):
                    _t_cm(H, tgt_, q_w, SPEED_SLOW)
                    break
        except Exception as e:  # noqa: BLE001
            log("tool: withdraw:", repr(e)[:200])
        _t_unhold()
        world.wait(0.3)
        if info["status"] == "engaged":
            if sc.state != want:
                return False, "stalled", f"{sc.name} was {want} with the tool on it but is {sc.state} after the tool left"
            return True, "engaged", (f"{sc.name} {want} with {tool} ({cls}): {info.get('twist_deg', info.get('screw_turn_deg'))} deg"
                                     + (f" by {info.get('tool_turn_deg')} deg of tool rotation" if "tool_turn_deg" in info else "")
                                     + f", contact {info['contact_steps']}/{info.get('drive_steps', info.get('steps'))} steps, peak {info['contact_force_peak_n']} N")
        return False, info["status"], f"{tool}: {info['reason']}"
    if touched:
        return False, "no_engage", "; ".join(why_all)[-300:]
    _T_DEFER_WHY[ci] = "; ".join(why_all)[-400:]
    return None


_T_DEFER_WHY = {}
_mech_lib_t = mechanism_step


def _t_next_is_tool(step):
    try:
        st = PLAN["steps"]
        i = next(k for k, s in enumerate(st) if s is step or (s.get("check_index") == step.get("check_index") and s["kind"] == "mechanism"))
        return i + 1 < len(st) and st[i + 1]["kind"] == "mechanism" and _t_is_screw(st[i + 1])
    except Exception:  # noqa: BLE001
        return False


def _t_is_screw(step):
    try:
        import primitives as _P
        ar = (step.get("check") or {}).get("args") or {}
        _P.find_screw(world, ar.get("a") or ar.get("mechanism") or ar.get("name"))
        return True
    except Exception:  # noqa: BLE001
        return False


_T_ST0 = {}


def _t_mech_core(step):
    ci = step.get("check_index")
    if not _T_ST0:
        try:
            import primitives as _P0
            _T_ST0.update({n: sc_.state for n, sc_ in _P0._runtime(world).screws.items()})
            log("tool: screw states at the first mechanism step:", _json.dumps(_T_ST0))
        except Exception as e:  # noqa: BLE001
            _T_ST0["_err"] = repr(e)[:100]
    tools = [t_ for t_ in (PLAN.get("tools") or []) if resolve_name(t_["name"])]
    if not tools or not _t_is_screw(step):
        if _T_HELD:
            _t_putdown(ci, "non-tool step next")
        if tools or not _t_is_screw(step):
            return _mech_lib_t(step)
        status(check=ci, status="tool_none", detail="no tool object in the scene: fingertip primitive")
        try:   # finger-tighten: a loose screw / nut is first carried onto its thread start, then the fingertip twist
            import primitives as _P
            _ar = (step.get("check") or {}).get("args") or {}
            _sc = _P.find_screw(world, _ar.get("a") or _ar.get("mechanism") or _ar.get("name"))
            if (step.get("goal_state") or (step.get("check") or {}).get("value")) == "seated" and _sc.state == "loose":
                _oks, _whys = _t_start(ci, _sc)
                _t_status(ci, "tool_screw_start", ok=bool(_oks), detail=str(_whys)[:300])
        except Exception as _e:  # noqa: BLE001
            log("tool: finger start:", repr(_e)[:200])
        return _mech_lib_t(step)
    r = None
    try:
        r = _t_screw(step, tools)
    except Exception:  # noqa: BLE001
        import traceback as _tb
        log("tool: screw step error:", _tb.format_exc()[-1500:])
        r = (False, "tool_error", "tool step error: " + _tb.format_exc()[-260:])
    finally:
        for _jp in list(_T_BITS):
            _t_bit_remove(_jp)
        _t_unhold()
    keep = r is not None and r[0] and _t_next_is_tool(step) and not step.get("_retry")
    pd_ok, pd_det = True, ""
    if _T_HELD and not keep:
        pd_ok, pd_det = _t_putdown(ci)
    if r is None:
        why = _T_DEFER_WHY.get(ci, "")
        if why and not step.get("_retry") and not _T_NEG:
            _T_DEFER.append(step)      # retried once after the other steps (a part in the way may have been moved)
            status(check=ci, status="tool_deferred", detail=why[:300])
            return False
        status(check=ci, status="tool_unusable", detail=(why or "screw state not a tool case (loose screw to start / already there)")[:300])
        return _mech_lib_t(step)       # fingertip primitive (reports mechanism_done / mechanism_failed itself)
    ok, ps, det = r
    if ok and not pd_ok:
        ok, ps, det = False, "tool_not_put_down", det + "; " + pd_det
    status(check=ci, status="mechanism_done" if ok else "mechanism_failed", prim_status=ps, detail=str(det)[:300], via="tool")
    return bool(ok)


def mechanism_step(step):
    ci, sim = step.get("check_index"), world._s
    G = sim.deadline
    t0, w0 = float(sim.t), _ctime.time()
    if G is not None:
        sim.deadline = (min(G[0], t0 + _OBJ_SIM) if _OBJ_SIM > 0 else G[0],
                        min(G[1], w0 + _OBJ_WALL) if _OBJ_WALL > 0 else G[1])
    try:
        return _t_mech_core(step)
    except BaseException as e:  # noqa: BLE001
        if type(e).__name__ != "BudgetExceeded" or G is None or sim.t > G[0] or _ctime.time() > G[1]:
            raise
        sim.deadline = G
        status(check=ci, status="budget_object", t=_c_t(),
               detail=f"per-step budget ({_OBJ_WALL:.0f} s wall / {_OBJ_SIM:.0f} s sim) used up in the screw step")
        for _jp in list(_T_BITS):
            _t_bit_remove(_jp)
        _t_unhold()
        if _T_HELD:
            try:
                _t_putdown(ci, "budget")
            except BaseException:  # noqa: BLE001
                _c_detach(_T_HELD.get("name"))
                _T_HELD.clear()
        return False
    finally:
        if G is not None and sim.deadline is not None:
            sim.deadline = G
        status(check=ci, status="obj_window", t0=round(t0, 3), t1=_c_t())


def _t_finish():
    """After the plan loop: retry deferred screw steps once, then make sure no tool is left in hand."""
    for s_ in list(_T_DEFER):
        _T_DEFER.remove(s_)
        try:
            mechanism_step(dict(s_, _retry=True))
        except Exception:  # noqa: BLE001
            import traceback as _tb
            status(check=s_.get("check_index"), status="error", detail=_tb.format_exc()[-1500:])
    if _T_HELD:
        _t_putdown(None, "end of plan")
