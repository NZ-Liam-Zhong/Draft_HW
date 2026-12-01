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
