
# ---- fgrip v3 (l2op s654): bag OPEN step for put_into (pins as bag_routine v2.9 ff89b27d: top/bottom mouth lips + body) ----
# Test apparatus only: kinematic pins (no collider) tied to the lip / sealed-end film vertices by bag_pins.py (level2
# --pre-attach, gripper layer). The floating gripper does the grasp -> carry -> insert itself: transit to an entry point
# in front of the open mouth, a straight leg along the bag's inward axis to the bag_spec target (item stays in the jaw),
# open the jaw, withdraw back out of the mouth, rise. After the last item for this bag: lips home at 10 mm/s, settle 1 s,
# release the lips, settle 2 s, release the body pin, settle 1 s; then level2.py scores the scene's own L1 checks.
import os as _bos, json as _bjs
_BAGX, _BS, _BPIN, _BAG_OPEN = {}, None, {}, [None]
if _bos.environ.get("BAG_SPEC"):
    try:
        from pxr import Gf as _BGf, UsdGeom as _BUG
        _BS = _bjs.loads(open(_bos.environ["BAG_SPEC"]).read())
        _BST = world._stage
        _BPR = _BST.GetPrimAtPath(_BS["bag_prim"])
        _BN = _np.array(_BS["n"], float)
        for _lip in ("top", "bottom", "body"):
            _pp = _BST.GetPrimAtPath(f"/World/Doab/BagPin_{_lip}")
            if _pp:
                _tr = _pp.GetAttribute("xformOp:translate")
                _BPIN[_lip] = {"tr": _tr, "home": _np.array(_tr.Get(), float), "tgt": _np.array(_tr.Get(), float),
                               "att": _BST.GetPrimAtPath(f"/World/Doab/BagPin_{_lip}/attachment")}
        if "top" not in _BPIN:
            raise RuntimeError("no /World/Doab/BagPin_top (pre-attach bag_pins.py not run?)")

        def _bag_kin(t):
            for _p in _BPIN.values():
                _p["tr"].Set(_BGf.Vec3d(*map(float, _p["tgt"])))
        world._s.kin.append(_bag_kin)
        status(object=_BS["item"], status="bag_pins", pins=sorted(_BPIN), bag=_BS["bag"])
    except Exception as _e:  # noqa: BLE001
        _BS = None
        log(f"fgrip bag: pins unavailable: {type(_e).__name__}: {_e}")


def _bag_pts():
    m = _BUG.Xformable(_BPR).ComputeLocalToWorldTransform(0)
    M = _np.array([[m[i][j] for j in range(4)] for i in range(4)])
    return _np.asarray(_BPR.GetAttribute("points").Get(), float) @ M[:3, :3] + M[3, :3]


def _bag_gap_mm():
    P = _bag_pts()
    a, b = P[_BS["lips"]["top"]["full"]].mean(0), P[_BS["lips"]["bottom"]["full"]].mean(0)
    return round(float(_np.linalg.norm(a - b)) * 1000, 1)


def _bag_lift(lip, to_m, speed):
    if lip not in _BPIN:
        return
    p = _BPIN[lip]
    cur = float((p["tgt"] - p["home"]) @ _BN)
    n = max(1, int(abs(to_m - cur) / speed / world._s.dt))
    for i in range(n):
        p["tgt"] = p["home"] + _BN * (cur + (to_m - cur) * (i + 1) / n)
        world.step(1)


def _bag_open(sp):
    """open the mouth once (lift sized to the largest bag item: palm + fingers have to pass the lip too)."""
    if _BAG_OPEN[0] is None:
        hn = max(float(s["item_half_along_n_m"]) for s in _BAGSP.values())
        flat = abs(float(_BN[2])) > 0.7
        blift = 0.006 if flat else 0.0
        lift = min(0.08, max(0.04, 2 * hn + 0.03, blift + 2 * hn + 0.03))
        g0 = _bag_gap_mm()
        if blift > 0:
            _bag_lift("bottom", blift, 0.01)
        _bag_lift("top", lift, 0.02)
        world.wait(0.3)
        _BAG_OPEN[0] = {"lift": lift, "blift": blift, "flat": flat}
        status(object=sp["item"], status="bag_open", lift_mm=round(lift * 1000, 1), bottom_lift_mm=round(blift * 1000, 1),
               flat=flat, lip_gap_mm_before=g0, lip_gap_mm=_bag_gap_mm())
    o = _BAG_OPEN[0]
    hn = float(sp["item_half_along_n_m"])
    Mc, d = _np.array(sp["mouth_centre"], float), _np.array(sp["inward"], float)
    entry_n = (o["blift"] + hn + 0.004) if o["blift"] > 0 else o["lift"] / 2
    pre = Mc - d * (float(sp["item_half_along_inward_m"]) + 0.03) + _BN * entry_n
    return {"pre": tuple(map(float, pre)), "tgt": tuple(map(float, sp["target"]["p"])), "inward": d,
            "mouth": Mc + _BN * entry_n, "half_in": float(sp["item_half_along_inward_m"])}


def _bag_insert(car, name, pf, qf, q2, bx):
    """(1) held item straight in along the inward axis until the pads are 15 mm past the mouth (the 140 mm palm cannot
    enter a pouch) or the target; open the jaw; withdraw out of the mouth. (2) if the item is short of the target:
    fingertip push with the empty, closed jaw from behind the item's trailing edge along the inward axis (contact only).
    Stall rules: item lags the jaw by > 10 mm while held; fingertips advance 15 mm without the item moving."""
    tgt, d = _np.asarray(bx["tgt"], float), bx["inward"]
    lim = float(_np.dot(bx["mouth"], d)) + 0.015
    n = max(1, int(math.dist(pf, tgt) / 0.004))
    rel0, stall, k_in = obj_offset(name, car), None, 0
    for k in range(1, n + 1):
        wp = tuple(a + (b - a) * k / n for a, b in zip(pf, tgt))
        carry_to(car, wp, q2, SPEED_TOUCH)
        k_in = k
        if obj_offset(name, car) - rel0 > 0.01:
            stall = round(math.dist(wp, tgt) * 1000, 1)
            log(f"fgrip bag: item lags the jaw by >10 mm, {stall} mm before the target; stop the held insert")
            break
        if max(float(_np.dot(_np.asarray(gr.tcp()[0]), d)) for gr in car.gs) >= lim:
            break
    world.wait(0.2)
    pb, _ = world.pose(name)
    for gr in car.gs:
        gr.open(width=min(STROKE, gr.width() + 0.02), wait=False)
    world.run_until_done(car.gs)
    world.wait(0.3)
    depth = max(float(_np.dot(_np.asarray(gr.tcp()[0]), d)) for gr in car.gs) - (lim - 0.015)
    pr0, _ = world.pose(name)
    for _k in range(int((max(depth, 0.0) + 0.03) / 0.01) + 1):
        for gr in car.gs:
            tp, tq = gr.tcp()
            gr.move_to(tuple(_np.asarray(tp) - d * 0.01), speed=SPEED_TOUCH, wait=False)
        world.run_until_done(car.gs)
    drag = math.dist(world.pose(name)[0], pr0)
    p1, _ = world.pose(name)
    short = float(_np.dot(tgt - _np.asarray(p1), d))
    push = None
    if short > 0.005:
        gr = car.gs[0]
        tp, tq = gr.tcp()
        zt = Rm(tq)[:, 2]
        gr.open(width=0.004, wait=False)
        world.run_until_done(car.gs)
        world.wait(0.3)
        half = float(bx["half_in"])
        tips = _np.asarray(p1) - d * (half + 0.012) + _np.array([0, 0, 0.001])
        tcp_b = tips + zt * 0.015            # pad tips are 15 mm below the TCP along the tool axis
        up_b = (tcp_b[0], tcp_b[1], max(tcp_b[2], tp[2]))
        gr.move_to(up_b, tq, speed=SPEED_SLOW)
        gr.move_to(tuple(tcp_b), tq, speed=SPEED_TOUCH)
        world.wait(0.2)
        moved_tip, last_p, still = 0.0, _np.asarray(world.pose(name)[0]), 0.0
        while True:
            pc = _np.asarray(world.pose(name)[0])
            if float(_np.dot(tgt - pc, d)) <= 0.002:
                break
            tp, _ = gr.tcp()
            gr.move_to(tuple(_np.asarray(tp) + d * 0.004), tq, speed=SPEED_TOUCH)
            moved_tip += 0.004
            pn = _np.asarray(world.pose(name)[0])
            still = still + 0.004 if float(_np.dot(pn - last_p, d)) < 0.001 else 0.0
            last_p = pn
            if still >= 0.015 or moved_tip > short + 0.05:
                break
        push = {"tip_travel_mm": round(moved_tip * 1000, 1), "stalled": still >= 0.015,
                "short_after_mm": round(float(_np.dot(tgt - _np.asarray(world.pose(name)[0]), d)) * 1000, 1)}
        for _k in range(int(moved_tip / 0.01) + 4):
            tp, _ = gr.tcp()
            gr.move_to(tuple(_np.asarray(tp) - d * 0.01), tq, speed=SPEED_TOUCH)
    for gr in car.gs:
        tp, tq = gr.tcp()
        gr.move_to((tp[0], tp[1], tp[2] + 0.12), speed=SPEED_SLOW, wait=False)
    world.run_until_done(car.gs)
    world.wait(0.5)
    pa, _ = world.pose(name)
    status(object=name, status="placed", bag_insert=True, xy_err=round(math.dist(pa[:2], tgt[:2]), 4),
           dz=round(pa[2] - tgt[2], 4), err_before_release_mm=round(math.dist(pb, tgt) * 1000, 1),
           held_steps=f"{k_in}/{n}", stall_mm_before_target=stall, withdraw_drag_mm=round(drag * 1000, 1),
           short_after_release_mm=round(short * 1000, 1), push=push)
    return True


def _bag_close(name):
    if _BAG_OPEN[0] is None:
        return
    if _BAG_OPEN[0]["blift"] > 0:
        _bag_lift("bottom", 0.0, 0.01)
    _bag_lift("top", 0.0, 0.01)
    world.wait(1.0)
    g = _bag_gap_mm()
    for k in ("top", "bottom"):
        if k in _BPIN:
            _BPIN[k]["att"].GetAttribute("omniphysics:attachmentEnabled").Set(False)
    world.wait(2.0)
    if "body" in _BPIN:
        _BPIN["body"]["att"].GetAttribute("omniphysics:attachmentEnabled").Set(False)
        world.wait(1.0)
    p, _ = world.pose(name)
    status(object=name, status="bag_closed", lip_gap_mm_closed=g, lip_gap_mm_final=_bag_gap_mm(),
           item_p=[round(float(v), 4) for v in p])
    _BAG_OPEN[0] = None


_BAGSP = {s["object"]: s["bagspec"] for s in PLAN["steps"] if s.get("bagspec") and s["bagspec"]["bag_prim"] == _BS["bag_prim"]} if _BS is not None else {}
_BAG_LAST = [s["object"] for s in PLAN["steps"] if s.get("object") in _BAGSP][-1:] or [None]
