"""Harness-level improvements for the graph operator, applied as SOURCE PATCHES at load time inside level2gap runs
only (routine_gap.py): the shared planner_lib.py / primitives.py on the VMs stay unchanged. Every patch asserts its
anchor, so a changed base file fails loudly instead of silently running unpatched code.

Coordinator priorities (2026-11-13):
 1. grasp in clutter: oblique (45 deg) approaches besides top-down and side grasps; moving a blocking neighbour
    aside is a connector sub-operation (place.pick_place clear_blockers=N);
 2. free placement spot search: denser candidate grids in the target region / rings, and the object's 90/180/270
    deg yaw variants;
 3. slip: carry speeds and wrist turn rate are globals the connector lowers (place.pick_place slow=true), hold grip;
 4. palm contact on hinges: finger-only push poses -- before every push step the palm box is checked against the
    whole scene (the pushed body included); the gripper is rolled about the push direction to find a palm-clear
    pose, else the primitive stops (no_engage, retryable) instead of touching (guard, run invalid).
"""

PLANNER = [
    # 1. oblique approaches
    ('''        for Yg in (_np.array((0.0, 0.0, 1.0)), _np.array((-d[1], d[0], 0.0))):
            Xg = _np.cross(Yg, Zg)
            out.append(("side", mat2q(_np.column_stack((Xg, Yg, Zg))), oy + ph))
    return out''',
     '''        for Yg in (_np.array((0.0, 0.0, 1.0)), _np.array((-d[1], d[0], 0.0))):
            Xg = _np.cross(Yg, Zg)
            out.append(("side", mat2q(_np.column_stack((Xg, Yg, Zg))), oy + ph))
    if _EXT.get("oblique", True):   # level2gap: 45 deg approaches (fingers down-and-in), jaws horizontal
        for ph in range(0, 360, 30):
            a = math.radians(oy + ph)
            t = math.radians(45.0)
            d = _np.array((math.cos(a) * math.cos(t), math.sin(a) * math.cos(t), -math.sin(t)))
            Zg = -d
            Yg = _np.array((-math.sin(a), math.cos(a), 0.0))
            Xg = _np.cross(Yg, Zg)
            out.append(("oblique", mat2q(_np.column_stack((Xg, Yg, Zg))), oy + ph))
    return out'''),
    ('''_MU = 1.0
''', '''_MU = 1.0
_EXT = {"oblique": True, "ang_speed": 0.6}   # level2gap ext_patches knobs (connector sets them)
'''),
    # 2. denser spot search
    ('''        for n in (1, 3, 5):
            for i in range(n):
                for j in range(n):''',
     '''        for n in (1, 3, 5, 7, 9):
            for i in range(n):
                for j in range(n):'''),
    ('''            rings = [(val + d, 16) for d in (0.05, 0.10, 0.20, 0.35)]''',
     '''            rings = [(val + d, 24) for d in (0.03, 0.05, 0.08, 0.10, 0.15, 0.20, 0.28, 0.35, 0.5)]'''),
    ('''            rings = [(0.0, 1)] + [(f * val, 12) for f in (0.4, 0.7, 0.9)]''',
     '''            rings = [(0.0, 1)] + [(f * val, 16) for f in (0.2, 0.4, 0.55, 0.7, 0.8, 0.9)]'''),
    # 2b. containment: search for a support from just INSIDE the top of the target box, not from far above it; from
    #     above, the enclosure's roof was taken as the support and every candidate failed the in-box test (microwave
    #     interior -> roof at z 1.31, organizer stack region -> 1.27; fleet 2026-11-13)
    ("""        ztop = max(ztop, float(hi[2]) + ext[2] + 0.05)""",
     """        ztop = float(hi[2]) - 0.003   # level2gap: start inside the target box (finds its floor, not a roof)"""),
    # 2c. containment: search for the support only down to 5 cm below the region floor; if nothing is found there,
    #     the object rests on the region floor itself -- cloth work mats (deformables) are invisible to overlap
    #     queries, so the search fell through to the floor (candidate z -0.74; 39fc7ea2, 6dd5, 03e1, fleet 02:40)
    ("""        zs = find_support(fx, fy, hx, hy, ztop, ztop - 2.0, ign)
        if zs is None:
            continue""",
     """        _cont = m == "containment" and b is not None
        zs = find_support(fx, fy, hx, hy, ztop, (float(lo[2]) - 0.05) if _cont else ztop - 2.0, ign)
        if zs is None and _cont:
            zs = float(lo[2]) + 0.001   # level2gap: rest on the region floor (a cloth mat is not in overlap queries)
        if zs is None:
            continue"""),
    # 2d. height relative to another body (doab_eval: ref = b's top for relative_to support_top/top, else b's origin):
    #     derive_goal had no branch for it ("cannot derive a target from measure 'height'", 22 node failures)
    ('''    else:
        return None, f"cannot derive a target from measure {m!r}"''',
     '''    elif m == "height" and isinstance(val, (int, float)) and b is not None:
        rel = args.get("relative_to", "origin")
        try:
            ref = float(world.bbox(b)[1][2]) if rel in ("support_top", "top") else float(_origin_of(b)[2])
            bxy = _origin_of(b)[:2]
        except Exception as exc:  # noqa: BLE001
            return None, f"height relative to {b!r}: {exc}"
        for r, n in ((0.0, 1), (0.12, 8), (0.25, 12), (0.4, 16)):
            for k in range(n):
                a_ = 2 * math.pi * k / n
                cands.append((p[0] + r * math.cos(a_), p[1] + r * math.sin(a_)))
        for r, n in ((0.0, 1), (0.05, 8)):
            for k in range(n):
                a_ = 2 * math.pi * k / n
                cands.append((float(bxy[0]) + r * math.cos(a_), float(bxy[1]) + r * math.sin(a_)))
        pred = lambda o: _cmp(float(o[2] - ref), op, float(val))
        ztop = max(ztop, ref + float(val) + ext[2] + 0.3)
    else:
        return None, f"cannot derive a target from measure {m!r}"'''),
    # 3a. grip mode "grip": close without pad creep (primitives.grip: stop at contact, hold by position); the harness
    #     close() kept squeezing and the pads sank 7.6 mm into a 44 mm screwdriver handle that then stayed on the
    #     table (Video_29e3 g8, 2026-11-13)
    ("""        for gr in gs:
            try:   # after a slip: hold by position (harness --grip-mode hold) instead of a force squeeze
                gr.close(wait=False, force=force, mode=_GRIP[0])
            except TypeError:
                gr.close(wait=False, force=force)
        world.run_until_done(gs)""",
     """        if _GRIP[0] == "grip":   # level2gap: no-creep grip (primitives.grip), one gripper after the other
            for gr in gs:
                _PRIM.grip(gr, world, force=force, max_in=0.002)
        else:
            for gr in gs:
                try:   # after a slip: hold by position (harness --grip-mode hold) instead of a force squeeze
                    gr.close(wait=False, force=force, mode=_GRIP[0])
                except TypeError:
                    gr.close(wait=False, force=force)
        world.run_until_done(gs)"""),
    # 3b. planner's own slip retry switches to "hold"; in level2gap a "grip" request stays "grip"
    ("""            _GRIP[0] = "hold"
            status(object=name, status="slip_retry", attempt=att)""",
     """            _GRIP[0] = "grip" if _GRIP[0] == "grip" else "hold"
            status(object=name, status="slip_retry", attempt=att)"""),
    # 3c. per-finger force cap 20 N (the planner allowed 25 N; with the 1.5x drive cap and overshoot that reached the
    #     60 N sustained guard, 26d5 at 60.2 N)
    ("""        force = min(25.0, max(15.0, m * 9.81 * 2.0 / (2 * _MU * len(gs))))
        if need_two and len(gs) == 1:
            force = 25.0""",
     """        force = min(20.0, max(15.0, m * 9.81 * 2.0 / (2 * _MU * len(gs))))
        if need_two and len(gs) == 1:
            force = 20.0"""),
    # 3. slower wrist turns while holding (slip)
    ('''            gr.ang_speed = 0.25 if (need_two and len(gs) == 1) else 0.6  # rad/s while holding: slow turns keep the grip''',
     '''            gr.ang_speed = 0.25 if (need_two and len(gs) == 1) else _EXT.get("ang_speed", 0.6)  # level2gap knob'''),
    # 2e. relational "at b" placement: distance <= d at contact scale (lid on mug, tag on band, screwdriver on screw)
    #     is a mate -- a's evaluator origin onto b's origin (+ b_offset), not a spot resting on whatever support is
    #     under b's footprint (that sat on b's top, d + several cm away: 37 node failures 2026-11-13). Tried before
    #     the ring search; b itself may be touched there (it is what a mates with).
    ("""    tried, dbg = 0, []
    for (x, y) in cands:""",
     """    dbg = []
    if m == "distance" and b is not None and op in ("<", "<=") and isinstance(val, (int, float)) \\
            and float(val) <= 0.03 and not args.get("axes") and not args.get("a_offset"):
        try:
            obm = _np.asarray(_origin_of(b), float)
            if args.get("b_offset") is not None:
                obm = obm + Rm(world.pose(b)[1]) @ _np.asarray(args["b_offset"], float)
            off = _np.asarray(_origin_of(name), float) - p     # evaluator origin relative to the body pose
            ign_b = ign + (obj_path(b),)
            tmpm = Carry.__new__(Carry)
            tmpm.name, tmpm.gs, tmpm.rels, tmpm.widths, tmpm.ign = name, [], [], [], ign_b
            tmpm.L, tmpm.last_hit = L, None
            keys = _np.floor(L / Carry.VOX).astype(int)
            uk, inv = _np.unique(keys, axis=0, return_inverse=True)
            inv = inv.ravel()
            tmpm.vox = [((L[inv == i].min(0) + L[inv == i].max(0)) / 2,
                         _np.maximum((L[inv == i].max(0) - L[inv == i].min(0)) / 2, 0.003)) for i in range(len(uk))]
            for dz in (0.0, 0.4 * float(val), 0.8 * float(val)):
                o = obm - off + _np.array((0.0, 0.0, dz))
                if _np.linalg.norm(o + off - obm) > float(val):
                    continue
                if tmpm.clear(tuple(o), q):
                    log(f"planner: derived MATE target for {name} at {b} (distance {op} {val}): origin "
                        f"{[round(v, 3) for v in o]} (+{dz * 1000:.1f} mm)")
                    return [float(o[0]), float(o[1]), float(o[2])] + [float(v) for v in q], None
                dbg.append(("mate_hit", round(dz, 4), str(tmpm.last_hit).rsplit("/", 1)[-1]))
        except Exception as exc:  # noqa: BLE001
            dbg.append(("mate_err", str(exc)[:80]))
    tried = 0
    for (x, y) in cands:"""),
    # 5. articulated objects (L2h 2026-11-14, articulated requeue 0/10): grasp_candidates sampled the WHOLE asset
    #    (parts_of = carton_body + dust flaps + lid, Carrier + key caps, box + lid/side flaps), so the jaws closed on
    #    hinged links: the flap swung and the frame body stayed (lift 0.0000, "attached" by the object's own hinges),
    #    or a 2 mm flap at its limit dragged the carton up. A grasp is kept only if EACH pad's contact patch has
    #    points on the frame body (+ links welded to it by fixed joints); squeezing a closed lid together with the
    #    shell stays allowed (d40ab1d1 pencil boxes: frame-only sampling lost that grasp, regression 07:53Z).
    ('''_PTS = {}
''', '''_PTS = {}
_ARTIC = {}   # level2gap: name -> (frame-body set, movable-link set) of an articulated object


def _artic_links(name):
    """(rigid bodies welded to the frame body, rigid bodies tied to it through non-fixed joints) of the named object,
    both limited to the frame body's articulation (nearest ancestor with ArticulationRootAPI); ((op,), ()) if none."""
    if name in _ARTIC:
        return _ARTIC[name]
    from pxr import UsdPhysics
    op = obj_path(name)
    st = world._stage
    res = ((op,), ())
    try:
        pr = st.GetPrimAtPath(op)
        root = None
        while pr and str(pr.GetPath()) != "/":
            if pr.HasAPI(UsdPhysics.ArticulationRootAPI):
                root = str(pr.GetPath())
                break
            pr = pr.GetParent()
        if root is not None:
            edges = []
            for jp in st.Traverse():
                if not jp.IsA(UsdPhysics.Joint) or not str(jp.GetPath()).startswith(root + "/"):
                    continue
                j = UsdPhysics.Joint(jp)
                if j.GetJointEnabledAttr().Get() is False:
                    continue
                b0 = [str(t) for t in j.GetBody0Rel().GetTargets()]
                b1 = [str(t) for t in j.GetBody1Rel().GetTargets()]
                if b0 and b1 and b0[0].startswith(root + "/") and b1[0].startswith(root + "/"):
                    edges.append((b0[0], b1[0], jp.IsA(UsdPhysics.FixedJoint)))
            frame, moving, grow = {op}, set(), True
            while grow:
                grow = False
                for a, b, fixed in edges:
                    for x, y in ((a, b), (b, a)):
                        if x in frame and y not in frame and y not in moving:
                            (frame if fixed else moving).add(y)
                            grow = True
                        elif x in moving and y not in frame and y not in moving:
                            moving.add(y)
                            grow = True
            if moving:
                res = (tuple(sorted(frame)), tuple(sorted(moving)))
    except Exception as exc:  # noqa: BLE001
        log("planner: articulation links of", name, "failed:", repr(exc)[:200])
    _ARTIC[name] = res
    if res[1]:
        log(f"planner: {name} is articulated: grasps on {list(res[0])}, hinged/sliding links {len(res[1])} kept as obstacles")
    return res


def _frame_body_points(name, p, q):
    """World points of the frame body's own colliders (+ fixed-welded links) for an articulated object, else None.
    Authored (time 0) transforms -> body frame by the frame body's authored pose -> live pose (p, q)."""
    key = ("__frame__", name)
    if key not in _PTS:
        L = None
        frame, moving = _artic_links(name)
        if moving:
            from pxr import UsdGeom, UsdPhysics
            sc = world.scene
            op = obj_path(name)
            fp0, fq0 = sc.usd_pose(op)
            out = []
            for c in sc.colliders:
                own = next((f for f in frame if c == f or c.startswith(f + "/")), None)
                if own is None:
                    continue
                prim = world._stage.GetPrimAtPath(c)
                anc, nested = prim.GetParent(), False   # a collider of a rigid link nested under the frame body
                while anc and str(anc.GetPath()) != own and str(anc.GetPath()) != "/":
                    if anc.HasAPI(UsdPhysics.RigidBodyAPI):
                        nested = True
                        break
                    anc = anc.GetParent()
                if nested:
                    continue
                loc = _surface_samples(prim)
                if loc is None or not len(loc):
                    continue
                m = _np.array(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0), float).T
                out.append((loc @ m[:3, :3].T + m[:3, 3] - _np.asarray(fp0)) @ Rm(fq0))
            if out:
                L = _np.vstack(out)
                if len(L) > 4000:
                    L = L[_np.random.RandomState(0).choice(len(L), 4000, replace=False)]
                if len(L) < 50:
                    L = None
            log(f"planner: {name}: frame-body grasp points {0 if L is None else len(L)}")
        _PTS[key] = L
    L = _PTS[key]
    return None if L is None else L @ Rm(q).T + _np.asarray(p)
'''),
    ('''    p, q = world.pose(name)
    P = world_points(name, p, q)
    zbot = float(P[:, 2].min())
    com = P.mean(0)''',
     '''    p, q = world.pose(name)
    P = world_points(name, p, q)
    _Pf = _frame_body_points(name, p, q)   # level2gap: articulated -> each pad must touch the frame body
    _FR = None
    if _Pf is not None:   # label the object's points: on the frame body (within 4 mm of its own collider samples)
        _FR = _np.zeros(len(P), bool)
        for _i0 in range(0, len(P), 250):
            _FR[_i0:_i0 + 250] = ((P[_i0:_i0 + 250, None, :] - _Pf[None, :, :]) ** 2).sum(-1).min(1) < 0.004 ** 2
    zbot = float(P[:, 2].min())
    com = P.mean(0)'''),
    ("""                  if not flat:
                      rej["not_antipodal"] = rej.get("not_antipodal", 0) + 1
                      continue""",
     """                  if not flat:
                      rej["not_antipodal"] = rej.get("not_antipodal", 0) + 1
                      continue
                  _wp = w[inpad] >= tz - 0.002   # at / above the fingertip line: what the pads actually touch
                  if _FR is not None and not all((_FR[inpad] & _wp & sd_).any() for sd_ in
                                                 (v[inpad] - v0 < 0.003, v1 - v[inpad] < 0.003)):
                      rej["pad_on_link"] = rej.get("pad_on_link", 0) + 1   # level2gap: a pad only on a flap / key
                      continue"""),
    # 5b. the object's own hinges / slides do not hold it to the world: "attached" listed them (dust_a_hinge, Travel_003)
    ('''    op = obj_path(name)
    out = []
    st = world._stage
    for pr in st.Traverse():
        if not pr.IsA(UsdPhysics.Joint):''',
     '''    op = obj_path(name)
    out = []
    st = world._stage
    _own = tuple(_artic_links(name)[0]) + tuple(_artic_links(name)[1])   # level2gap: the object's own links
    for pr in st.Traverse():
        if not pr.IsA(UsdPhysics.Joint):'''),
    ('''        mine = lambda ts: any(t == op or t.startswith(op + "/") or op.startswith(t + "/") for t in ts)''',
     '''        mine = lambda ts: any(t == o or t.startswith(o + "/") or o.startswith(t + "/") for t in ts for o in _own)'''),
    # 5c. thin walls (2 mm cardboard rims): Gripper.holding() wants the pads > 4 mm apart, but grasp_candidates
    #     accepts clusters from 1.5 mm. Every rim pinch (closed 1.8 mm, carton lifted 0.0297-0.030 of 0.03) was read
    #     as "not held" (3da8c7b7 g11..g35, 9+ attempts each). Held = pads stopped at >= half the grasped width
    #     (>= 0.8 mm, at most the old 4 mm) AND the object came up with the jaws (unchanged lift test).
    ("""        held = all(gr.holding() for gr in gs) and abs((pz - p_g[2]) - 0.03) < 0.012""",
     """        held = all(gr.holding(min_width=min(0.004, max(0.0008, 0.5 * c_["width"]))) for gr, c_ in zip(gs, chosen)) \\
            and abs((pz - p_g[2]) - 0.03) < 0.012"""),
    # 5d. containment target: the support under a candidate spot must carry the footprint. find_support took the first
    #     collider from above, so in 3da8c7b7 packed_area (table region) the scene's right_arm link_4 (top z 1.056,
    #     covering 2 of 9 footprint points) became the "floor": the carton was released 31 cm above the table on the
    #     arm link, fell (placed xy_err 0.73, dz -0.996) and its dust_a flap swung into the palm (guard, g29 dev run
    #     06:34Z). A support covering < 6 of 9 footprint points (+-0.4 extent grid) is skipped and the search goes on
    #     below it; the object-fit test then rejects spots under the arm.
    ("""        zs = find_support(fx, fy, hx, hy, ztop, (float(lo[2]) - 0.05) if _cont else ztop - 2.0, ign)
        if zs is None and _cont:""",
     """        zs = find_support(fx, fy, hx, hy, ztop, (float(lo[2]) - 0.05) if _cont else ztop - 2.0, ign)
        while zs is not None and _cont:   # level2gap: skip supports that do not carry the footprint
            _cov = sum(bool(world.overlap((fx + a_ * hx, fy + b_ * hy, zs - 0.004), (0.004, 0.004, 0.003), ignore=ign))
                       for a_ in (-1, 0, 1) for b_ in (-1, 0, 1))
            if _cov >= 6:
                break
            if len(dbg) < 6:
                dbg.append(("thin_support", round(zs, 3), _cov))
            zs = find_support(fx, fy, hx, hy, zs - 0.012, float(lo[2]) - 0.05, ign)
        if zs is None and _cont:"""),
    # 5g. containment target: release only on a FLAT support. g29 v2 put box_07 on box_02's top, whose tuck tab
    #     stood up (0.69 rad): the carton slid 2.5 cm on release and its upright dust_a flap ran into the palm
    #     (guard; containment itself held 1.0). The support height is sampled at the 9 footprint points (2 mm
    #     resolution); a support whose samples spread more than 5 mm is skipped like a thin one.
    ("""            if _cov >= 6:
                break""",
     """            if _cov >= 6:
                _zp = [find_support(fx + a_ * hx, fy + b_ * hy, 0.004, 0.004, zs + 0.02, zs - 0.03, ign)
                       for a_ in (-1, 0, 1) for b_ in (-1, 0, 1)]
                _zp = [z_ for z_ in _zp if z_ is not None]
                if len(_zp) >= 6 and max(_zp) - min(_zp) <= 0.005:
                    break
                if len(dbg) < 6:
                    dbg.append(("uneven_support", round(zs, 3), round(max(_zp) - min(_zp), 4) if _zp else None))
                zs = find_support(fx, fy, hx, hy, zs - 0.012, float(lo[2]) - 0.05, ign)
                continue"""),
]

PRIMITIVES = [
    # 4. finger-only push poses on hinges / slides
    ('''        tcp, q = _fingertip_pose(c2, d2, side, back=-0.001)
        g.move_to(tcp, q, speed=speed)
        why = guard.check()''',
     '''        tcp = None
        _x = _cross(d2, side)
        for _sd in (side, _x, _norm(_add(side, _x)), _norm(_sub(side, _x)), _mul(side, -1.0)):
            if math.sqrt(_dot(_sd, _sd)) < 1e-6:
                continue
            _t, _q = _fingertip_pose(c2, d2, _sd, back=-0.001)
            if _clear(world, _t, _q, 0.0, (), palm_only=True):   # palm vs the WHOLE scene, pushed body included
                tcp, q, side = _t, _q, _sd
                break
        if tcp is None:
            _back_off(g, d2)
            return _res(world, t0, "no_engage", f"no palm-clear finger push pose at value {v:.4f}",
                        value=round(jg.value(), 4))
        g.move_to(tcp, q, speed=speed)
        why = guard.check()'''),
]


def apply(src, patches, what):
    for old, new in patches:
        if src.count(old) != 1:
            raise RuntimeError(f"ext_patches: anchor not found exactly once in {what}: {old[:80]!r}")
        src = src.replace(old, new)
    return src
