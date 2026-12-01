class FingerForceMonitor:
    """Finger-pad contact forces from PhysX contact reports (impulse / dt), every physics step.

    A run is invalid if a finger pushes a scene body with more than max(60 N, 5 x its weight) continuously for over
    0.1 s (single-step solver spikes are ignored), or CLOSES on it faster than 0.3 m/s for 3+ steps: the relative
    velocity of the pad and the body AT the contact points along the contact normal, rigid-body exact (both bodies'
    previous poses), so carrying a held object -- or rotating with it -- is never a violation.
    """
    F_MIN, WEIGHT_X, HOLD_S, V_MAX, V_STEPS = 60.0, 5.0, 0.1, 0.3, 3

    def __init__(self, stage, physx, sim, grippers, dt):
        from collections import deque
        from pxr import PhysicsSchemaTools, UsdPhysics
        self._stage, self._physx, self._sim, self.dt = stage, physx, sim, dt
        self._int2path = PhysicsSchemaTools.intToSdfPath
        self.fingers, self._side = {}, {}
        for gr in grippers:
            for side, sgn in (("left", 1.0), ("right", -1.0)):
                path = f"{gr.path}/finger_{side}"
                self.fingers[int(PhysicsSchemaTools.sdfPathToInt(path))] = path
                self._side[path] = sgn
        self._UsdPhysics = UsdPhysics
        self._mass, self._prev = {}, {}
        self._win = {}                       # (finger, body) -> deque of forces over the last HOLD_S
        self._wlen = max(2, int(round(self.HOLD_S / dt)) + 1)
        self._deque = deque
        self._fast = {}
        self.raw_peak = {"force_n": 0.0, "finger": None, "body": None, "t": None}
        self.sustained_peak = {"force_n": 0.0, "finger": None, "body": None, "t": None}
        self.violations, self._flagged = [], set()
        self.steps_with_contact = 0
        self._series = deque(maxlen=40)      # (t, max force, pair) per contact step
        self.peak_series, self._post = [], 0

    def _body_mass(self, path):
        if path not in self._mass:
            prim = self._stage.GetPrimAtPath(path)
            m = None
            while prim and prim.GetPath() != prim.GetPath().absoluteRootPath:
                if prim.HasAPI(self._UsdPhysics.RigidBodyAPI):
                    kin = self._UsdPhysics.RigidBodyAPI(prim).GetKinematicEnabledAttr().Get()
                    a = self._UsdPhysics.MassAPI(prim).GetMassAttr() if prim.HasAPI(self._UsdPhysics.MassAPI) else None
                    m = None if kin else (float(a.Get()) if a and a.Get() else None)
                    break
                prim = prim.GetParent()
            self._mass[path] = m  # None: static / kinematic / unknown mass -> the 60 N floor
        return self._mass[path]

    def _pose(self, path):
        got = self._physx.get_rigidbody_transformation(path)
        if got and got.get("ret_val"):
            return tuple(map(float, got["position"])), tuple(map(float, got["rotation"]))
        return None

    def _point_vel(self, path, pt, cur):
        """Velocity of the material point of body ``path`` now at ``pt`` (finite difference of the rigid pose)."""
        now, before = cur.get(path), self._prev.get(path)
        if now is None:            # static body (no PhysX pose): at rest
            return (0.0, 0.0, 0.0) if path not in self.fingers else None
        if before is None:
            return None
        (p1, q1), (p0, q0) = now, before
        local = G._rot((-q1[0], -q1[1], -q1[2], q1[3]), tuple(a - b for a, b in zip(pt, p1)))
        was = G._add(p0, G._rot(q0, local))
        return tuple((a - b) / self.dt for a, b in zip(pt, was))

    def update(self, dt, t):
        headers, data = self._sim.get_contact_report()
        pairs = {}
        for h in headers:
            a0, a1 = int(h.actor0), int(h.actor1)
            if a0 in self.fingers:
                f, other = self.fingers[a0], str(self._int2path(a1))
            elif a1 in self.fingers:
                f, other = self.fingers[a1], str(self._int2path(a0))
            else:
                continue
            if other.startswith("/World/Doab"):
                continue
            e = pairs.setdefault((f, other), {"imp": [0.0, 0.0, 0.0], "pts": []})
            for k in range(h.contact_data_offset, h.contact_data_offset + h.num_contact_data):
                c = data[k]
                e["imp"] = [e["imp"][0] + c.impulse[0], e["imp"][1] + c.impulse[1], e["imp"][2] + c.impulse[2]]
                e["pts"].append((tuple(map(float, c.position)), tuple(map(float, c.normal))))
        cur = {f: self._pose(f) for f in self.fingers.values()}
        for (_, other) in pairs:
            if other not in cur:
                cur[other] = self._pose(other)
        step_max = (0.0, None)
        if pairs:
            self.steps_with_contact += 1
        for (f, other), e in pairs.items():
            key = (f, other)
            F = math.sqrt(sum(v * v for v in e["imp"])) / dt
            if F > step_max[0]:
                step_max = (F, key)
            if F > self.raw_peak["force_n"]:
                self.raw_peak = {"force_n": round(F, 3), "finger": f, "body": other, "t": round(t, 4)}
                self._post = 15
                self.peak_series = [{"t": s[0], "force_n": s[1], "pair": s[2]} for s in self._series]
            w = self._win.setdefault(key, self._deque(maxlen=self._wlen))
            w.append(F)
            if len(w) == self._wlen:
                sus = min(w)       # force held for the whole last HOLD_S
                if sus > self.sustained_peak["force_n"]:
                    self.sustained_peak = {"force_n": round(sus, 3), "finger": f, "body": other, "t": round(t, 4)}
                m = self._body_mass(other)
                thr = max(self.F_MIN, self.WEIGHT_X * m * 9.81) if m else self.F_MIN
                if sus > thr and ("force",) + key not in self._flagged:
                    self._flagged.add(("force",) + key)
                    self.violations.append({"type": "finger_force", "t": round(t, 4), "finger": f, "body": other,
                                            "force_n_min_over_window": round(sus, 2), "limit_n": round(thr, 2),
                                            "window_s": self.HOLD_S})
            # closing speed at the contact points along the normal (oriented out of the pad)
            closing = None
            fp = cur.get(f)
            if fp is not None and e["pts"]:
                sgn = self._side[f]
                pad_c = G._add(fp[0], G._rot(fp[1], (0.0, sgn * G.PAD_HALF[1], G.PAD_CENTER_Z)))
                vals = []
                for pt, n in e["pts"]:
                    if sum((a - b) * c for a, b, c in zip(pt, pad_c, n)) < 0:
                        n = tuple(-x for x in n)
                    vf, vo = self._point_vel(f, pt, cur), self._point_vel(other, pt, cur)
                    if vf is None or vo is None:
                        continue
                    vals.append(sum((a - b) * c for a, b, c in zip(vf, vo, n)))
                if vals:
                    closing = sum(vals) / len(vals)
            fast = closing is not None and closing > self.V_MAX
            self._fast[key] = self._fast.get(key, 0) + 1 if fast else 0
            if self._fast[key] >= self.V_STEPS and ("speed",) + key not in self._flagged:
                self._flagged.add(("speed",) + key)
                self.violations.append({"type": "finger_closing_speed_in_contact", "t": round(t, 4), "finger": f,
                                        "body": other, "closing_m_s": round(closing, 3), "limit_m_s": self.V_MAX})
        for key in list(self._win):
            if key not in pairs:
                self._win[key].clear()
                self._fast[key] = 0
        if pairs:
            self._series.append((round(t, 4), round(step_max[0], 2), list(step_max[1]) if step_max[1] else None))
            if self._post > 0:
                self._post -= 1
                self.peak_series.append({"t": round(t, 4), "force_n": round(step_max[0], 2), "pair": step_max[1]})
        self._prev = cur


