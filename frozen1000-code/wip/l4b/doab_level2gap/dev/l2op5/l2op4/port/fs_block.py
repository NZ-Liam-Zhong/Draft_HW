

# -------------------------------------------------------------------------------------------------- fence scoop
# Thin rigid shard lying flat in a cluster (EM1-0114 fragment_01: 23 x 18 x 1.8 mm, 0.3 g): no top-down grasp (the
# lower pad would be in the table) and no room for an edge push. One gripper, both pads used:
#   A (left pad)  = the FENCE: stood upright beside the shard on the side with free room, its outer bottom corner on
#                   the table, its inner face `gap` beyond the shard's leading point;
#   B (right pad) = the PRESSER: its inner bottom edge pressed on the shard's top (force-regulated, ~f_press N).
# The gripper is rolled by beta (~2-4 deg) so A reaches the table while B sits 1.8 mm higher on the shard. Step 2 is
# the jaw closing itself: per 0.4 mm step the width shrinks and the TCP moves so A stays put and B drags the shard by
# friction (pad-shard mu 0.75 > shard-table 0.46) into the fence. Then the gripper turns about the shard's trailing
# bottom edge so the fence face lifts the leading end (tip-up against the fence; palm-clearance limited); a lift test
# shows whether that tilted A-end-face / B-top hold carries the part. Fallback (end_pinch): jaws at table height closed
# across the shard's length (fence pad as one jaw, pads may touch the table), lifted. Contact only, palm clear of the
# scene (checked with the harness margins), pads may touch only the shard and the table.
_FS_DIRS = (("-x", (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0)), ("+x", (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
            ("-y", (0.0, -1.0, 0.0), (1.0, 0.0, 0.0)), ("+y", (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)))
_TIP = 0.015          # TCP -> pad tip along the finger (PAD_HALF[2] - PAD_CENTER_Z)


def _fs_pose(e, l, lat, s_A, s_B, z_B, z_A):
    """Gripper (TCP, quat, width, roll deg) with A's inner bottom edge at s_A (along e), A's outer bottom corner at
    height z_A and B's inner bottom edge at (s_B, z_B); lateral coordinate `lat` along l. A = left finger (+Y)."""
    import numpy as np
    G = _G()
    th2 = 2 * G.PAD_HALF[1]
    H, D = z_B - z_A, s_A - s_B
    b = math.atan2(H, D + th2)
    for _ in range(12):
        w = D / math.cos(b)
        b = math.asin(max(-0.9, min(0.9, H / (w + th2))))
    w = D / math.cos(b)
    E, Z = np.asarray(e, float), np.array((0.0, 0.0, 1.0))
    u = math.cos(b) * E - math.sin(b) * Z
    n = math.sin(b) * E + math.cos(b) * Z
    q = _P()._quat_from_cols(tuple(np.cross(u, n)), tuple(u), tuple(n))
    T = s_B * E + lat * np.asarray(l, float) + z_B * Z + 0.5 * w * u + _TIP * n
    return tuple(float(v) for v in T), q, float(w), math.degrees(b)


def _pads(T, q, w):
    G = _G()
    return [(G._add(T, G._rot(q, (0.0, s * (w / 2 + G.PAD_HALF[1]), G.PAD_CENTER_Z))), tuple(G.PAD_HALF), q)
            for s in (1.0, -1.0)]


def _pads_free(world, T, q, w, ignore):
    """Exact pad boxes (no margins) clear of the scene except `ignore` (the shard, the table)."""
    for c, h, qq in _pads(T, q, w):
        if world.overlap(c, h, qq, ignore=("/World/Doab",) + tuple(ignore)):
            return False
    return True


def _pads_zmin(T, q, w):
    G = _G()
    z = 1e9
    for c, h, qq in _pads(T, q, w):
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    z = min(z, G._add(c, G._rot(qq, (sx * h[0], sy * h[1], sz * h[2])))[2])
    return z


def _fs_state(world, obj, e, l, dense=False):
    """Shard points, their coordinates along e / l, and its tilt (deg, plate normal from vertical). dense: the hull
    vertices plus points on all their chords (inside the convex hull), so a lateral window of the part finds its
    real boundary there, not just the vertices that happen to fall inside it."""
    import numpy as np
    pts = np.asarray(world.points(obj), float)
    c = pts.mean(0)
    _, _, vt = np.linalg.svd(pts - c, full_matrices=False)
    tilt = math.degrees(math.acos(min(1.0, abs(float(vt[2][2])))))
    if dense and len(pts) <= 200:
        i, j = np.triu_indices(len(pts), 1)
        A, B = pts[i], pts[j]
        pts = np.vstack([pts] + [A + t * (B - A) for t in (0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875)])
    return pts, pts @ np.asarray(e, float), pts @ np.asarray(l, float), tilt


def _fforce(world, g, side):
    fm = getattr(world._s, "finger_mon", None)
    lf = (getattr(fm, "last_forces", None) or {}) if fm is not None else {}
    return float(lf.get(f"{g.path}/finger_{side}", 0.0))


def _fs_plan(world, obj, path, sup, z_tab, top, gap, side, a_clear):
    """First fence/presser placement whose palm (harness margins) and pads (exact) are clear, with a clear vertical
    approach. Sides by the straightness of the shard's leading edge (lateral span within 3 mm of its leading point)."""
    import numpy as np
    P, G = _P(), _G()
    why = []
    dirs = []
    for name, e, l in _FS_DIRS:
        if side not in (None, "", "auto") and name != side:
            continue
        pts, s, lt, _ = _fs_state(world, obj, e, l, dense=True)
        lead = s >= s.max() - 0.003
        dirs.append((-float(np.ptp(lt[lead])) if lead.sum() > 1 else 0.0, name, e, l, s, lt))
    dirs.sort(key=lambda d: d[0])
    halfw = G.PAD_HALF[0] - 0.001
    for _st, name, e, l, s, lt in dirs:
        e_L = float(s.max())
        mid = 0.5 * float(lt.min() + lt.max())
        s_A = e_L + gap
        z_A = z_tab + a_clear
        nfail = {}
        for off in (0.0, 0.003, -0.003, 0.006, -0.006, 0.009, -0.009, 0.012, -0.012):
            lat = mid + off
            win = np.abs(lt - lat) <= halfw
            if win.sum() < 2 or float(s[win].max()) < e_L - 0.004:
                nfail["window"] = nfail.get("window", 0) + 1
                continue
            for inset in (0.007, 0.010, 0.004):
                s_B = float(s[win].min()) + inset
                if s_A - s_B < 0.006:
                    continue
                ok = True
                for dz in (0.002, -0.0008):
                    T, q, w, b = _fs_pose(e, l, lat, s_A, s_B, top + dz, z_A)
                    if not P._clear(world, T, q, w, (), palm_only=True):
                        nfail["palm"] = nfail.get("palm", 0) + 1
                        ok = False
                        break
                    if not _pads_free(world, T, q, w, (path, sup)) or _pads_zmin(T, q, w) < z_tab - 1e-4:
                        nfail["pads"] = nfail.get("pads", 0) + 1
                        ok = False
                        break
                if not ok:
                    continue
                T, q, w, b = _fs_pose(e, l, lat, s_A, s_B, top + 0.002, z_A)
                for h in (0.01, 0.025, 0.05):
                    Th = (T[0], T[1], T[2] + h)
                    if not (P._clear(world, Th, q, w, (), palm_only=True) and _pads_free(world, Th, q, w, (sup,))):
                        nfail["approach"] = nfail.get("approach", 0) + 1
                        ok = False
                        break
                if ok:
                    return dict(side=name, e=e, l=l, lat=lat, off=off, s_A=s_A, s_B=s_B, z_A=z_A, inset=inset,
                                w=w, beta=b), why
        why.append(f"{name}: {nfail}")
    return None, why


def _end_pinch(g, world, obj, path, sup, z_tab, prefer, force, lift, a_clear):
    """Jaws at table height across the shard's length (pads touching only table and shard), closed without pad creep
    and lifted `lift`. Returns (ok, info)."""
    import numpy as np
    P, G = _P(), _G()
    order = [d for d in _FS_DIRS if d[0] == prefer] + [d for d in _FS_DIRS if d[0] != prefer]
    halfw = G.PAD_HALF[0] - 0.001
    tried = []
    for name, e, l in order:
        pts, s, lt, _ = _fs_state(world, obj, e, l, dense=True)
        smax, smin = float(s.max()), float(s.min())
        L = smax - smin
        mid = 0.5 * float(lt.min() + lt.max())
        E, Lv, Z = np.asarray(e, float), np.asarray(l, float), np.array((0.0, 0.0, 1.0))
        q = P._quat_from_cols(tuple(np.cross(E, Z)), tuple(E), tuple(Z))
        w_open = L + 0.006
        for off in (0.0, 0.003, -0.003, 0.006, -0.006, 0.009, -0.009, 0.012, -0.012):
            lat = mid + off
            win = np.abs(lt - lat) <= halfw
            if win.sum() < 2:
                continue
            T = tuple(float(v) for v in 0.5 * (smax + smin) * E + lat * Lv + (z_tab + a_clear + _TIP) * Z)
            if not (P._clear(world, T, q, w_open, (), palm_only=True) and _pads_free(world, T, q, w_open, (sup,))):
                tried.append(f"{name}{off * 1000:+.0f}")
                continue
            ok = True
            for h in (0.01, 0.025, 0.05):
                Th = (T[0], T[1], T[2] + h)
                if not (P._clear(world, Th, q, w_open, (), palm_only=True) and _pads_free(world, Th, q, w_open, ())):
                    ok = False
                    break
            if not ok:
                tried.append(f"{name}{off * 1000:+.0f}^")
                continue
            g.open(width=w_open, wait=0.3)
            if not P._travel(g, world, (T[0], T[1], T[2] + 0.05), q, w_open, ignore=(path,)):
                tried.append(f"{name}{off * 1000:+.0f}:travel")
                continue
            g.move_to((T[0], T[1], T[2] + 0.008), q, speed=0.03)
            g.move_to(T, q, speed=0.008)
            world.wait(0.1)
            cs0 = getattr(G, "CLOSE_SPEED", None)
            if cs0:
                G.CLOSE_SPEED = min(cs0, 0.05)
            try:
                wc = P.grip(g, world, force=float(force))
            finally:
                if cs0:
                    G.CLOSE_SPEED = cs0
            if wc < 0.5 * L:
                g.open(width=w_open, wait=0.3)
                g.move_to((T[0], T[1], T[2] + 0.04), q, speed=0.03)
                return False, f"end pinch {name}: contact width {wc * 1000:.1f} mm of {L * 1000:.1f} (closed past it)"
            z0 = float(np.asarray(world.points(obj))[:, 2].min())
            g.move_to((T[0], T[1], T[2] + float(lift)), q, speed=0.015)
            world.wait(0.4)
            dz = float(np.asarray(world.points(obj))[:, 2].min()) - z0
            info = dict(side=name, lat_off=round(off, 4), contact_width=round(wc, 4), length=round(L, 4),
                        lift_dz=round(dz, 4), width=round(g.width(), 4))
            return dz > 0.6 * float(lift), info
    return False, f"end pinch: no clear pose ({tried[:12]})"


def fence_scoop(g, world, obj, side="auto", gap=0.003, a_clear=0.0003, f_press=1.0, tilt_max=36.0, lift=0.03,
                force=6.0, tilt_lift=True, end_pinch=True):
    """Fence-scoop a thin rigid shard lying flat (see the block comment above). Returns P._res(...) with
    status engaged and held=True when the part is off the table in gripper g's jaws (mode tilt_hold / end_pinch)."""
    import numpy as np
    P, G = _P(), _G()
    t0 = world.t
    path = world.paths.get(obj, obj)
    lo, hi = _pts_box(world, obj)
    best = _support_under(world, path, lo, hi)
    if best is None:
        return P._res(world, t0, "no_engage", f"{obj}: nothing under it")
    _, sup, slo, shi = best
    z_tab, top = float(lo[2]), float(hi[2])
    plan, why = _fs_plan(world, obj, path, sup, z_tab, top, float(gap), side, float(a_clear))
    info = {"thickness_mm": round((top - z_tab) * 1000, 2)}
    if plan is None:
        return P._res(world, t0, "no_engage", f"{obj}: no clear fence/presser placement: {why}", **info)
    e, l, lat, s_A, z_A = plan["e"], plan["l"], plan["lat"], plan["s_A"], plan["z_A"]
    info.update(side=plan["side"], lat_off_mm=round(plan["off"] * 1000, 1), roll_deg=round(plan["beta"], 2),
                w0_mm=round(plan["w"] * 1000, 1))
    guard = P._Guard(g, world)

    def pose(sb, zb):
        return _fs_pose(e, l, lat, s_A, sb, zb, z_A)

    # 1. fence + presser in place
    s_B = plan["s_B"]
    T, q, w, b = pose(s_B, top + 0.002)
    g.open(width=w, wait=0.3)
    if not P._travel(g, world, (T[0], T[1], T[2] + 0.05), q, w, ignore=(path,)):
        return P._res(world, t0, "no_engage", f"{obj}: no clear path above the fence pose", **info)
    g.move_to((T[0], T[1], T[2] + 0.01), q, speed=0.03)
    g.move_to(T, q, speed=0.008)
    world.wait(0.1)
    why_g = guard.check()
    if why_g:
        P._retreat(g, 0.04)
        return P._res(world, t0, "guard:" + why_g, "placing fence/presser", **info)
    dz = 0.002
    while dz > -0.0008 and _fforce(world, g, "right") < 0.5 * f_press:
        dz -= 0.0001
        T, q, w, b = pose(s_B, top + dz)
        g.move_to(T, q, speed=0.004)
        world.wait(0.03)
    info["press_n"] = round(_fforce(world, g, "right"), 2)
    info["press_dz_mm"] = round(dz * 1000, 2)
    # 2. jaw-closing drag into the fence (A held in place, B moves 0.4 mm per step, press force regulated)
    pts, s, lt, tilt = _fs_state(world, obj, e, l)
    prev = float(s.max())
    info["lead_gap0_mm"] = round((s_A - prev) * 1000, 2)
    trace, hist = [], []
    travel, contact_at, stalled = 0.0, None, False
    ds = 0.0004
    while travel < float(gap) + 0.008:
        F = _fforce(world, g, "right")
        if F > 3.0 * f_press:
            dz = min(dz + 0.0001, 0.0015)
        elif F < 0.3 * f_press:
            dz = max(dz - 0.00005, -0.0008)
        travel += ds
        T, q, w, b = pose(s_B + travel, top + dz)
        g.move_to(T, q, speed=0.006, wait=False)
        g.open(width=w, wait=0.08)
        g.wait_done()
        world.wait(0.02)
        pts, s, lt, tilt = _fs_state(world, obj, e, l)
        lead = float(s.max())
        hist.append((ds, lead - prev))
        prev = lead
        trace.append((round(travel * 1000, 1), round((lead - s_A) * 1000, 2), round(tilt, 1), round(F, 2)))
        why_g = guard.check()
        if why_g:
            P._retreat(g, 0.04)
            return P._res(world, t0, "guard:" + why_g, f"dragging {obj} into the fence (trace {trace[-5:]})", **info)
        if contact_at is None and lead >= s_A - 0.0006:
            contact_at = travel
        if contact_at is not None and travel - contact_at >= 0.0016:
            break
        if contact_at is None and len(hist) >= 5:
            dd = sum(h[0] for h in hist[-5:])
            ff = sum(h[1] for h in hist[-5:])
            if ff < 0.25 * dd:
                stalled = True
                break
    info["drag_trace"] = trace[::2][-14:]
    info["fence_contact"] = contact_at is not None
    info["tilt_after_drag_deg"] = round(tilt, 1)
    # 3. tip up against the fence: turn the gripper about the shard's trailing bottom edge (leading end rises)
    best_tilt, tt = tilt, []
    if contact_at is not None and not stalled and tilt_max > 0:
        E, Lv, Z = np.asarray(e, float), np.asarray(l, float), np.array((0.0, 0.0, 1.0))
        pts, s, lt, tilt = _fs_state(world, obj, e, l, dense=True)
        win = np.abs(lt - lat) <= G.PAD_HALF[0]
        s_T = float(s[win].min()) if win.any() else float(s.min())
        pivot = tuple(float(v) for v in s_T * E + lat * Lv + z_tab * Z)
        k = tuple(float(v) for v in np.cross(E, Z))
        T0, q0, w0 = tuple(g.target_pos), tuple(g.target_quat), w
        stop = "tilt_max"
        for thd in range(2, int(tilt_max) + 1, 2):
            a = math.radians(thd)
            T1 = P._rot_about(T0, k, a, pivot)
            q1 = G._qmul(P._aa(k, a), q0)
            if not P._clear(world, T1, q1, w0, (), palm_only=True):
                stop = f"palm clearance at {thd} deg"
                break
            if not _pads_free(world, T1, q1, w0, (path, sup)) or _pads_zmin(T1, q1, w0) < z_tab - 2e-4:
                stop = f"pad clearance at {thd} deg"
                break
            g.move_to(T1, q1, speed=0.004)
            world.wait(0.1)
            pts, s, lt, tilt = _fs_state(world, obj, e, l)
            zl = float(pts[:, 2].max() - z_tab)
            tt.append((thd, round(tilt, 1), round(zl * 1000, 1), round(_fforce(world, g, "left"), 2),
                       round(_fforce(world, g, "right"), 2)))
            best_tilt = max(best_tilt, tilt)
            why_g = guard.check()
            if why_g:
                P._retreat(g, 0.04)
                return P._res(world, t0, "guard:" + why_g, f"tilting {obj} (trace {tt[-4:]})", **info)
            if tilt < thd - 12.0:
                stop = f"shard lags the gripper ({tilt:.1f} of {thd} deg): slipping"
                break
        info["tilt_stop"] = stop
        info["tilt_trace"] = tt[::2]
    info["tilt_max_deg"] = round(best_tilt, 1)
    # 4a. does the tilted A-end-face / B-top hold carry it?
    if tilt_lift and best_tilt >= 8.0:
        z0 = float(np.asarray(world.points(obj))[:, 2].min())
        Tt, qt = tuple(g.target_pos), tuple(g.target_quat)
        wl = g.width()
        if all(P._clear(world, (Tt[0], Tt[1], Tt[2] + f * float(lift)), qt, wl, (), palm_only=True)
               and _pads_free(world, (Tt[0], Tt[1], Tt[2] + f * float(lift)), qt, wl, (path, sup))
               for f in (0.25, 0.5, 0.75, 1.0)):
            g.move_to((Tt[0], Tt[1], Tt[2] + float(lift)), qt, speed=0.01)
            world.wait(0.4)
            dzo = float(np.asarray(world.points(obj))[:, 2].min()) - z0
            info["tilt_lift_dz"] = round(dzo, 4)
            if dzo > 0.6 * float(lift):
                info["mode"] = "tilt_hold"
                return P._res(world, t0, "engaged", f"{obj}: tipped {best_tilt:.0f} deg against the fence pad and "
                              f"lifted {dzo:.3f} m", held=True, lift_dz=round(dzo, 4), width=round(g.width(), 4),
                              **info)
    # leave the shard: open a little and rise
    g.open(width=min(G.STROKE, g.width() + 0.008), wait=0.3)
    p_ = g.target_pos
    g.move_to((p_[0], p_[1], p_[2] + 0.04), g.target_quat, speed=0.02)
    world.wait(0.5)
    why_g = guard.check()
    if why_g:
        return P._res(world, t0, "guard:" + why_g, f"leaving {obj}", **info)
    if stalled:
        info["drag"] = "stalled (presser slips on the shard before the fence)"
    # 4b. fallback: jaws across the shard's length at table height (the fence side first)
    if end_pinch:
        ok, ep = _end_pinch(g, world, obj, path, sup, z_tab, plan["side"], force, lift, a_clear)
        info["end_pinch"] = ep
        why_g = guard.check()
        if why_g:
            return P._res(world, t0, "guard:" + why_g, f"end pinch {obj}", **info)
        if ok:
            info["mode"] = "end_pinch"
            return P._res(world, t0, "engaged", f"{obj}: tilt {best_tilt:.0f} deg did not hold; end pinch lifted it "
                          f"{ep['lift_dz']:.3f} m", held=True, lift_dz=ep["lift_dz"], width=round(g.width(), 4), **info)
    return P._res(world, t0, "stalled", f"{obj}: fence scoop did not lift it (tilt {best_tilt:.0f} deg)", **info)
