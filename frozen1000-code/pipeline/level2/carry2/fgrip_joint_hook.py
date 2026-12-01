
# ---- fgrip v4 (l2op s658): rigid articulation step for joint_position checks (flaps, lids, doors, drawers) ----
# step = {"kind": "joint", "check_index": i, "object": <check a>, "joint": <check args.joint>, "op", "value", "phase": pre|post}
# The joint's child body is driven with the closed fingertips (mech_prims.hinge_arc, falling back to primitives.hinge;
# primitives.slide for prismatic joints) to the check value + 0.05 past the threshold. Contact only, collisions on.
# phase pre  (before any pick): run only when the move OPENS the joint (child centroid moves away from the parent body
#            horizontally), so closed flaps/lids/drawers no longer block the grasps; closing moves are deferred.
# phase post (after picks + mechanisms): run every joint check that does not hold now (closing after placing, re-open).
def _fg_joint_body(name, joint):
    from pxr import UsdPhysics
    st = world._stage
    root = world.paths.get(name) if name else None
    for p in st.Traverse():
        if p.GetName() != joint or not (p.IsA(UsdPhysics.RevoluteJoint) or p.IsA(UsdPhysics.PrismaticJoint)):
            continue
        if root and not str(p.GetPath()).startswith(root.rsplit("/", 1)[0]):
            continue
        tg = UsdPhysics.Joint(p).GetBody1Rel().GetTargets()
        if tg:
            return p, str(tg[0])
    return None, None


def _fg_cmp(v, op, x):
    return {"<=": v <= x, "<": v < x, ">=": v >= x, ">": v > x}.get(op, abs(v - x) < 0.035)


def joint_step(step):
    import os, sys
    import primitives as _P
    if os.path.join(os.path.dirname(os.path.dirname(_P.__file__)), "level2gap") not in sys.path:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(_P.__file__)), "level2gap"))
    try:
        import mech_prims as _MP
    except Exception:  # noqa: BLE001
        _MP = None
    ci, jn, op, val = step["check_index"], step.get("joint"), step.get("op"), float(step.get("value") or 0.0)
    prim, body = _fg_joint_body(step.get("object"), jn) if jn else (None, None)
    if prim is None:
        body = world.paths.get(step.get("object"), step.get("object"))
        prim, is1 = _P._joint_of(world, body)
    else:
        is1 = True
    if prim is None:
        status(check=ci, object=step.get("object"), status="joint_failed", phase=step["phase"],
               detail=f"no revolute/prismatic joint {jn!r} for {step.get('object')}")
        return False
    jg = _P._JointGeo(world, prim, is1)
    v0 = jg.value()
    tgt = val + (0.05 if op in (">", ">=") else -0.05 if op in ("<", "<=") else 0.0)
    if jg.kind == "prismatic":
        tgt = val + (0.003 if op in (">", ">=") else -0.003 if op in ("<", "<=") else 0.0)
    if _fg_cmp(v0, op, val):
        status(check=ci, object=step.get("object"), joint=jn, status="joint_held", phase=step["phase"], value=round(v0, 4))
        return True
    mov = jg.moving
    lo, hi = world.local_extent(mov)
    pm, qm = world.pose(mov)
    ctr = _P._add(pm, _P._rot(qm, tuple((l + h) / 2 for l, h in zip(lo, hi))))
    axis, pivot = jg.axis_w()
    if jg.kind == "revolute":
        c2 = _P._rot_about(ctr, axis, jg.sign * (tgt - v0), pivot)
    else:
        c2 = _P._add(ctr, _P._mul(axis, jg.sign * (tgt - v0)))
    par = jg.b1 if mov == jg.b0 else jg.b0
    pp = world.pose(par)[0] if par else pivot
    d0, d1 = math.dist(ctr[:2], pp[:2]), math.dist(c2[:2], pp[:2])
    opening = d1 > d0 + 0.005
    if step["phase"] == "pre" and not opening:
        status(check=ci, object=step.get("object"), joint=jn, status="joint_deferred", phase="pre",
               value=round(v0, 4), target=round(tgt, 4), detail=f"closing move (centroid {d0*1000:.0f}->{d1*1000:.0f} mm from parent)")
        return False
    status(check=ci, object=step.get("object"), joint=jn, status="joint_start", phase=step["phase"], kind=jg.kind,
           value=round(v0, 4), target=round(tgt, 4), opening=opening)
    g = grippers[0]
    if jg.kind == "revolute":
        r = _MP.hinge_arc(g, world, mov, tgt) if _MP is not None and hasattr(_MP, "hinge_arc") else None
        if r is None or not r.get("ok"):
            if r is not None:
                log(f"fgrip joint {jn}: hinge_arc {r.get('status')} {r.get('reason')}; falling back to primitives.hinge")
            r = _P.hinge(g, world, mov, tgt)
    else:
        r = _P.slide(g, world, mov, tgt)
    try:
        _P._back_off(g, (0.0, 0.0, -1.0), 0.04)
    except Exception:  # noqa: BLE001
        pass
    world.wait(1.0)
    v1 = jg.value()
    ok = _fg_cmp(v1, op, val)
    status(check=ci, object=step.get("object"), joint=jn, status="joint_done" if ok else "joint_failed", phase=step["phase"],
           prim_status=r.get("status"), detail=str(r.get("reason", ""))[:240], value=round(v1, 4), target=round(tgt, 4))
    return ok
