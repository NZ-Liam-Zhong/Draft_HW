class DeformableContactMonitor:
    """Palm / finger contact with deformables (cloth, surface/volume soft bodies), from their simulated points.

    Rigid contact reports do not include deformables, so every ``every`` steps the points PhysX writes back to the
    stage are tested against each palm housing and finger pad box (gripper frames):
    * any point inside a palm housing (+1 mm) = palm contact -> invalid, as for rigid bodies;
    * a pad closing on the points it touches faster than 0.3 m/s (pad velocity minus the touched points' mean
      velocity, along the pad's inward normal) for 3+ samples -> invalid.
    Pad force on a deformable is NOT measured (pinching cloth legitimately squeezes points into the pad's contact
    offset, so depth is no force proxy); the deepest point-in-pad depth is reported for reference only.
    """
    V_MAX, V_STEPS, PAD_MARGIN, PALM_MARGIN = 0.3, 3, 0.002, 0.001

    def __init__(self, stage, physx, grippers, dt, every=5):
        import numpy as np
        self.np, self._stage, self._physx, self.grippers, self.every = np, stage, physx, grippers, max(1, every)
        self.dt = dt * self.every
        self.prims = {}  # body path -> points prim path
        for p in stage.Traverse():
            if "OmniPhysicsDeformableBodyAPI" not in p.GetAppliedSchemas():
                continue
            if p.GetAttribute("points"):
                self.prims[str(p.GetPath())] = str(p.GetPath())
                continue
            kids = [c for c in p.GetChildren() if any(a in c.GetAppliedSchemas() for a in (
                "OmniPhysicsSurfaceDeformableSimAPI", "OmniPhysicsVolumeDeformableSimAPI"))]
            self.prims[str(p.GetPath())] = str((kids[:1] or [p])[0].GetPath())
        self.readable = True
        self._prev_pts, self._prev_pose, self._fast = {}, {}, {}
        self.palm = {"samples": 0, "first_t": None, "bodies": {}, "max_depth_m": 0.0}
        self.pads = {"samples": 0, "bodies": {}, "max_depth_m": 0.0, "max_closing_m_s": 0.0}
        self.violations, self._flagged = [], set()

    def _world_points(self, path):
        from pxr import UsdGeom
        prim = self._stage.GetPrimAtPath(path)
        pts = prim.GetAttribute("points").Get() if prim else None
        if pts is None:
            self.readable = False
            return None
        m = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)
        a = self.np.asarray(pts, float).reshape(-1, 3)
        M = self.np.array([[m[i][j] for j in range(4)] for i in range(4)])  # row-vector convention
        return a @ M[:3, :3] + M[3, :3]

    def _pose(self, path):
        got = self._physx.get_rigidbody_transformation(path)
        return (tuple(map(float, got["position"])), tuple(map(float, got["rotation"]))) if got and got.get("ret_val") else None

    def _R(self, q):
        x, y, z, w = q
        return self.np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                              [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])

    def _inside(self, pts, pose, center, half, margin):
        """Mask of points inside a box (body frame center/half), and each point's depth below the box surface."""
        np = self.np
        R = self._R(pose[1])
        loc = (pts - np.asarray(pose[0])) @ R - np.asarray(center)
        d = (np.asarray(half) + margin) - np.abs(loc)
        mask = np.all(d > 0, axis=1)
        return mask, (d.min(axis=1) - margin)

    def update(self, n, t):
        if not self.prims or n % self.every:
            return
        np = self.np
        poses = {}
        for gr in self.grippers:
            for part in ("palm", "finger_left", "finger_right"):
                poses[f"{gr.path}/{part}"] = self._pose(f"{gr.path}/{part}")
        lo = np.array([min(p[0][i] for p in poses.values() if p) - 0.15 for i in range(3)])
        hi = np.array([max(p[0][i] for p in poses.values() if p) + 0.15 for i in range(3)])
        for body, pp in self.prims.items():
            pts = self._world_points(pp)
            if pts is None:
                continue
            prev = self._prev_pts.get(pp)
            self._prev_pts[pp] = pts
            near = np.all((pts >= lo) & (pts <= hi), axis=1)
            if not near.any():
                continue
            for gr in self.grippers:
                palm = poses.get(f"{gr.path}/palm")
                if palm:
                    m, depth = self._inside(pts, palm, (0, 0, G.PALM_CENTER_Z), G.PALM_HALF, self.PALM_MARGIN)
                    if m.any():
                        self.palm["samples"] += 1
                        self.palm["first_t"] = self.palm["first_t"] or round(t, 4)
                        self.palm["bodies"][body] = self.palm["bodies"].get(body, 0) + 1
                        self.palm["max_depth_m"] = max(self.palm["max_depth_m"], float(depth[m].max()))
                for side, sgn in (("left", 1.0), ("right", -1.0)):
                    fpath = f"{gr.path}/finger_{side}"
                    fp = poses.get(fpath)
                    if not fp:
                        continue
                    m, depth = self._inside(pts, fp, (0, sgn * G.PAD_HALF[1], G.PAD_CENTER_Z), G.PAD_HALF,
                                            self.PAD_MARGIN)
                    key = (fpath, body)
                    closing = None
                    if m.any():
                        self.pads["samples"] += 1
                        self.pads["bodies"][body] = self.pads["bodies"].get(body, 0) + 1
                        self.pads["max_depth_m"] = max(self.pads["max_depth_m"], float(depth[m].max()))
                        fprev = self._prev_pose.get(fpath)
                        if prev is not None and prev.shape == pts.shape and fprev:
                            c = pts[m].mean(axis=0)
                            # pad material point at c: now c; before = prev pose applied to c's local coords
                            R1, R0 = self._R(fp[1]), self._R(fprev[1])
                            loc = (c - np.asarray(fp[0])) @ R1
                            c_before = np.asarray(fprev[0]) + R0 @ loc
                            v_pad = (c - c_before) / self.dt
                            v_pts = (pts[m] - prev[m]).mean(axis=0) / self.dt
                            n_in = R1 @ np.array([0.0, -sgn, 0.0])  # pad inner face normal (towards the jaw centre)
                            closing = float((v_pad - v_pts) @ n_in)
                            self.pads["max_closing_m_s"] = max(self.pads["max_closing_m_s"], closing)
                    fast = closing is not None and closing > self.V_MAX
                    self._fast[key] = self._fast.get(key, 0) + 1 if fast else 0
                    if self._fast[key] >= self.V_STEPS and key not in self._flagged:
                        self._flagged.add(key)
                        self.violations.append({"type": "finger_closing_speed_on_deformable", "t": round(t, 4),
                                                "finger": fpath, "body": body, "closing_m_s": round(closing, 3),
                                                "limit_m_s": self.V_MAX})
        self._prev_pose = {k: v for k, v in poses.items() if v}


