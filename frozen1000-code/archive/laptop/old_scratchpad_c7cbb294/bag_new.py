    def _bag_grasp(self, gr, CASE, guard):
        """Grip the item with the planner's collision-checked grasps (clutter-safe approach); a grasp counts only if
        the item rises with the gripper when lifted 15 mm (thin cards / rings: the width test alone is unreliable)."""
        valid, ign_i = self._valid_grasps(CASE)
        tried = []
        _Gm = sys.modules.get("gripper")
        for cg in valid[:6]:
            gr.open(width=0.085, wait=0.2)
            self._safe_move(gr, (0.0, 0.0, 0.05), speed=0.1)
            self.ns["free_gripper_to"](gr, cg["tcp"], cg["q"], cg["w_open"], ign_i, cg["approach"])
            gr.move_to(tuple(cg["tcp"]), tuple(cg["q"]), speed=0.03)
            z0 = self.world.bbox(CASE)[0][2]
            cs0 = getattr(_Gm, "CLOSE_SPEED", None)
            if cs0:
                _Gm.CLOSE_SPEED = min(cs0, GENTLE_CLOSE)
            try:
                gr.close(force=10.0, wait=0.6, mode="hold")
            finally:
                if cs0:
                    _Gm.CLOSE_SPEED = cs0
            self._safe_move(gr, (0.0, 0.0, 0.015), speed=0.02)
            why = guard.check()
            if why:
                raise GuardViolation(f"bag item grasp: {why}")
            rise = self.world.bbox(CASE)[0][2] - z0
            if rise > 0.008:
                return cg
            tried.append(round(rise, 4))
            gr.open(width=0.085, wait=0.3)
        raise OpFailure("grasp", f"bag_open_insert: item not lifted by {len(tried)} planner grasps (rise m {tried})")

    def _carry_to(self, gr, held, pos, quat, ign, speed=0.1):
        """Collision-checked carry of gripper + held item (both boxes) to (pos, quat): up, over, down."""
        import mech_prims as MP
        w = self.world
        p0, q0 = tuple(gr.target_pos), tuple(gr.target_quat)
        base = max(p0[2], pos[2])
        for dz in (0.0, 0.04, 0.08, 0.15, 0.25):
            H = base + dz
            legs = [((p0, q0), ((p0[0], p0[1], H), q0)), (((p0[0], p0[1], H), q0), ((pos[0], pos[1], H), quat)),
                    (((pos[0], pos[1], H), quat), (tuple(pos), tuple(quat)))]
            if all(MP._seg_clear(w, gr, held, a, b, ign, step=0.02)[0] for a, b in legs):
                for _, (p, q) in legs:
                    gr.move_to(p, q, speed=speed)
                return
        raise OpFailure("path", f"bag_open_insert: no clear carry (gripper + item) to {_r(pos)}")

    def bag_open_insert(self, ctx, bag: str, item: str, seal: Optional[str] = None, g_lip: int = 1, g_item: int = 0,
                        depth: float = 0.012, lift: float = 0.05, clearance: float = 0.003, g_pin: int = -1,
                        pin_force: float = 3.0, tilt_deg: float = 45.0, speed: float = 0.02,
                        push: bool = True) -> PrimResult:
        """Put a rigid item into a film pouch (two grippers; a third pins when g_pin >= 0).
        Mouth from the bag's simulated surface (the boundary loop of an open pouch; seal = the seal mechanism whose
        strips lie at that mouth). g_item grips the item with a planner grasp (lift-verified). Seal bag: g_lip pinches
        the seal's end strip and lifts it `lift` m to hold the mouth open. No seal: g_lip pins the closed end
        (fingertips, force-limited) so the bag is not dragged. The item is turned about z to its narrowest width
        across the mouth and carried in on a planned entry (level from outside the mouth, else nose-down at up to
        `tilt_deg` over a wall, pivoting level at the mouth), every segment checked with the gripper's AND the
        item's box, until it lies `clearance` m above the bottom film with its trailing face `depth` m inside the
        mouth. Released, the fingers back out along the entry; with `push` the closed fingertips then push the
        trailing face to that depth if it is short. Result engaged if film lies below and above the item."""
        import numpy as np
        import mech_prims as MP
        w = self.world
        if len(self.grippers) < 2:
            raise OpFailure("graph", "bag_open_insert needs 2 grippers (run with grippers >= 2)")
        g0, g1 = self._g(g_item), self._g(g_lip)
        if g0 is g1:
            raise OpFailure("graph", "g_lip and g_item must differ")
        t0 = w.t
        CASE = self._name(item)
        BAG = self._name(bag)
        bag_path = w.paths.get(BAG, BAG)
        item_path = w.paths.get(CASE, CASE)
        try:
            mo = MP.bag_mouth(w, BAG)
        except RuntimeError as exc:
            raise OpFailure("path", f"bag_open_insert: {exc}")
        if seal is not None and seal != mo["seal"]:
            strips = MP._seal_strips(w).get(self._mech(seal))
            if strips is not None:
                mo["seal"], mo["strips"] = self._mech(seal), np.array(strips)
        M, d, perp = mo["M"], mo["d"], mo["perp"]
        self.ns["log"](f"bag_open_insert: mouth ({mo['from']}) centre {_r(M)} inward {_r(d)} width "
                       f"{mo['width']:.3f} length {mo['length']:.3f} seal {mo['seal']}")
        guard = self.P._Guard(g0, w)
        guard1 = self.P._Guard(g1, w)
        yawq = self.ns["yaw_quat"]
        yaw_d = math.degrees(math.atan2(d[1], d[0]))
        Bz = np.asarray(w.points(BAG))[:, 2]
        top = float(Bz.max()) + 0.12
        # ---- 1. item
        self._bag_grasp(g0, CASE, guard)
        held = MP.HeldItem(w, g0, CASE)
        self._safe_move(g0, (0.0, 0.0, 0.06), speed=0.05)
        # ---- 2. mouth: lift the seal strip, or pin the closed end
        lip_p = None
        gp = self._g(g_pin) if g_pin is not None and g_pin >= 0 else None
        if gp is not None and (gp is g0 or gp is g1):
            raise OpFailure("graph", "g_pin must differ from g_lip and g_item")
        pins = []
        if mo["seal"] is not None and mo["strips"] is not None:
            S = np.asarray(mo["strips"])
            side = int(np.argmax(np.abs((S[:, :2] - M[:2]) @ perp)))
            sp = S[side]
            x, y, z, ww = w.pose(f"/root/Mechanisms/{mo['seal']}/top_{side}")[1]
            strip_yaw = math.degrees(math.atan2(2 * (ww * z + x * y), 1 - 2 * (y * y + z * z)))
            Q1 = yawq(strip_yaw + 90.0)
            tip = sp[2] - 0.00075 - 0.0015
            self._travel(g1, (sp[0], sp[1], max(top, sp[2] + 0.1)), Q1, 0.016, 0.3, ignore=(bag_path,))
            g1.open(width=0.016, wait=0.3)
            g1.move_to((sp[0], sp[1], tip + 0.035), Q1, speed=0.1)
            g1.press((0.0, 0.0, -1.0), 2.0, max_travel=0.02, speed=0.008)
            g1.stop()
            p_ = g1.tcp()[0]
            g1.move_to((p_[0], p_[1], p_[2] + 0.001), Q1, speed=0.005)   # tips off the table before closing
            _Gm = sys.modules.get("gripper")
            _cs0 = getattr(_Gm, "CLOSE_SPEED", None)
            if _cs0:
                _Gm.CLOSE_SPEED = min(_cs0, 0.03)
            try:
                g1.close(force=8.0, wait=0.6, mode="hold")
            finally:
                if _cs0:
                    _Gm.CLOSE_SPEED = _cs0
            if g1.width() < 0.0005:
                g1.open(width=0.03, wait=0.3)
                self._safe_move(g1, (0.0, 0.0, 0.1), speed=0.1)
                raise OpFailure("primitive", f"bag_open_insert: seal strip top_{side} of {mo['seal']} not pinched")
            off = sp[:2] - d * 0.005
            g1.move_to((off[0], off[1], sp[2] + float(lift)), Q1, speed=0.02)
            why = guard1.check()
            if why:
                raise GuardViolation(f"bag lip pinch: {why}")
            lip_p = (sp, Q1)
        else:
            pins.append(g1)
        if gp is not None:
            pins.append(gp)
        if pins:
            B = np.asarray(w.points(BAG))
            far = B[np.argsort(-((B[:, :2] - M[:2]) @ d))][:20].mean(0)
            for k, gq in enumerate(pins):
                pin = far[:2] - d * 0.015 + perp * (0.0 if len(pins) == 1 else (0.02 if k == 0 else -0.02))
                sel = B[np.linalg.norm(B[:, :2] - pin, axis=1) < 0.02]
                zf = float(sel[:, 2].max()) if len(sel) else float(B[:, 2].max())
                gq.close(force=5.0, wait=0.3)
                self._travel(gq, (pin[0], pin[1], zf + 0.12), yawq(yaw_d), 0.0, 0.3, ignore=(bag_path,))
                gq.move_to((pin[0], pin[1], zf + 0.015 + 0.01), yawq(yaw_d), speed=0.1)
                gq.press((0.0, 0.0, -1.0), float(pin_force), max_travel=0.02, speed=0.005)
                self.ns["log"](f"bag_open_insert: pinning closed end at {_r(pin)} with {pin_force} N")
        # ---- 3. entry plan (gripper + item boxes; the bag and the item ignored)
        ign = (bag_path, item_path)
        tilts = tuple(t for t in (0, 15, 30, 45, 60) if t <= float(tilt_deg) + 1e-6) or (0,)
        plan = MP.plan_bag_entry(w, g0, held, mo, ign, clearance=float(clearance), inside=float(depth), tilts=tilts)
        self.ns["log"]("bag_open_insert: entry plan " + json.dumps(
            {k: v for k, v in plan.items() if k not in ("waypoints", "q_level")}, default=str)[:600])
        if plan["lateral_m"] > mo["width"] + 0.002:
            self._bag_abort(g0, lip_p, g1, pins, top)
            raise OpFailure("primitive", f"bag_open_insert: item + fingers {plan['lateral_m']:.3f} m wide, mouth "
                                         f"{mo['width']:.3f} m")
        if "waypoints" not in plan:
            self._bag_abort(g0, lip_p, g1, pins, top)
            raise OpFailure("path", "bag_open_insert: entry blocked: " + "; ".join(
                f"tilt {o['tilt']} at {o['blocked_at']}" for o in plan["options"])[:280])
        wps = plan["waypoints"]
        self._carry_to(g0, held, wps[0][0], wps[0][1], ign)
        for p, q in wps[1:]:
            cur = g0.target_pos
            n = max(1, int(math.dist(cur, p) / 0.01 + 0.999))
            for k in range(1, n + 1):
                u = k / n
                g0.move_to(tuple(a + u * (b - a) for a, b in zip(cur, p)), q, speed=min(float(speed), 0.05))
                why = guard.check()
                if why:
                    raise GuardViolation(f"bag insert: {why}")
        # ---- 4. release, back out along the entry, push the trailing face in if short
        wd = g0.width()
        g0.open(width=min(0.085, wd + 0.01), wait=0.6)
        p = g0.tcp()[0]
        g0.move_to((p[0], p[1], p[2] + 0.004), g0.target_quat, speed=0.005)
        for pq in reversed(wps[1:-1]):
            g0.move_to(pq[0][:2] + (pq[0][2] + 0.004,), g0.target_quat, speed=0.02)
        self._safe_move(g0, (0.0, 0.0, max(0.0, top - g0.tcp()[0][2])), speed=0.1)
        cs = np.array(MP.HeldItem(w, g0, CASE).corners(*g0.tcp()))   # item box now (rel. to the free gripper)
        trail = float(((cs[:, :2] - M[:2]) @ d).min())
        if push and trail < float(depth) * 0.6:
            hb = np.array(w.points(CASE)) if hasattr(w, "points") else cs
            lo_i, hi_i = (np.asarray(v, float) for v in w.bbox(CASE))
            zc = float(lo_i[2] + 0.5 * (hi_i[2] - lo_i[2]))
            src = M[:2] + d * (trail - 0.012)
            dst = M[:2] + d * (float(depth) - 0.006)
            qp = yawq(yaw_d + 90.0)
            g0.close(force=5.0, wait=0.3)
            tcp_s = (src[0], src[1], zc + 0.015)
            try:
                self._travel(g0, tcp_s, qp, 0.0, 0.2, ignore=ign)
                g0.move_to((dst[0], dst[1], zc + 0.015), qp, speed=0.01)
            except OpFailure:
                pass
            why = guard.check()
            if why:
                raise GuardViolation(f"bag push-in: {why}")
            self._safe_move(g0, (0.0, 0.0, max(0.0, top - g0.tcp()[0][2])), speed=0.1)
            del hb
        self._bag_abort(None, lip_p, g1, pins, top)
        w.wait(2.0)
        lo2, hi2 = (np.asarray(v, float) for v in w.bbox(CASE))
        Bf = np.asarray(w.points(BAG))
        m = (Bf[:, 0] > lo2[0]) & (Bf[:, 0] < hi2[0]) & (Bf[:, 1] > lo2[1]) & (Bf[:, 1] < hi2[1])
        u = Bf[m, 2]
        below = int((u <= lo2[2] + 0.001).sum())
        above = int((u >= hi2[2] - 0.002).sum())
        verdict = ("inside" if below and above else "on_top" if below else "under_film" if above else "outside")
        r = {"status": "engaged" if verdict == "inside" else "no_engage", "ok": verdict == "inside",
             "reason": f"item {verdict}: film pts under footprint {len(u)} below {below} above {above}; entry tilt "
                       f"{plan.get('tilt')} yaw {plan.get('yaw_deg')}", "state": verdict, "t": round(w.t - t0, 2)}
        if not r["ok"]:
            raise OpFailure("primitive", f"bag_open_insert: {r['reason']}")
        return self._prim(r, "bag_open_insert")

    def _bag_abort(self, g0, lip_p, g1, pins, top):
        """Let go of everything bag_open_insert holds: item gripper out and up, lip lowered and released, pins up."""
        if g0 is not None:
            g0.open(width=0.085, wait=0.4)
            self._safe_move(g0, (0.0, 0.0, max(0.0, top - g0.tcp()[0][2])), speed=0.1)
        if lip_p is not None:
            sp, Q1 = lip_p
            g1.move_to((sp[0], sp[1], sp[2] + 0.01), Q1, speed=0.02)
            g1.open(width=0.03, wait=0.5)
            self._safe_move(g1, (0.0, 0.0, max(0.0, top - g1.tcp()[0][2])), speed=0.2)
        for gq in pins:
            gq.stop()
            p = gq.tcp()[0]
            gq.move_to((p[0], p[1], max(p[2], top)), speed=0.1)
