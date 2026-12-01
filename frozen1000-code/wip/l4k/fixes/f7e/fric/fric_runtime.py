class _FrictionStick:
    """An rss friction stick (``params.mode == "friction"``, soft_friction.py in the exporter): the static friction
    PhysX's deformable contact lacks, for a volume deformable resting on another one or on its support.

    Rows: the upper body's contact vertices, bonded by one compliant attachment (``OmniPhysicsVtxTetAttachment`` to
    the lower deformable's tets, or ``OmniPhysicsVtxXformAttachment`` to a rigid / static body) of stiffness ``k``.
    Per step and row: the bond's stretch d = vertex - anchor is split along the contact normal n (carried with the
    lower body: its tet's deformation, or the body's rotation) into a normal part dn and a tangential part dt.
    * a row SLIPS (its bond is dropped) when k |dt| > mu_s N_i (``row_break_n``: Coulomb, N_i the vertex's share of
      the as-built normal load), or when it is pulled off, dn > ``floor/2`` (no adhesion);
    * a slipped row RE-STICKS only after it has slipped and come back to rest: its vertex moves less than
      ``rest_speed`` relative to the lower body for ``rest_time``, and lies within ``pos_tol`` of the lower
      surface; it is bonded where it lies (new anchor), with its as-built N_i.
    State: ``stuck`` while any row holds, else ``slipping``.
    """

    def __init__(self, stage, d):
        import numpy as np
        from pxr import Gf, UsdGeom
        self.np, self.Gf, self.UsdGeom = np, Gf, UsdGeom
        self.stage, self.name = stage, d.get("name")
        p = d.get("params") or {}
        self.joined_state, self.free_state = "stuck", "slipping"
        br = d.get("break") or {}
        self.joined_state = br.get("from_state") or self.joined_state
        self.free_state = br.get("to_state") or self.free_state
        self.upper, self.lower = (d.get("bodies") or [None, None])[:2]
        self.att_path = (p.get("attachments") or [None])[0]
        self.att = stage.GetPrimAtPath(self.att_path)
        self.k = float(p.get("stiffness_n_per_m") or 0.0)
        self.floor = float(p.get("floor_m") or 0.0005)
        self.rest_speed = float(p.get("rest_speed_mps") or 0.002)
        self.rest_time = float(p.get("rest_time_s") or 0.1)
        self.pos_tol = float(p.get("pos_tol_m") or 0.001)
        self.restick = bool(p.get("restick", True))
        self.soft = p.get("attach") == "vtx_tet"
        self.Fb = np.asarray(p.get("row_break_n") or [], float)
        self.N = np.asarray(p.get("normal_n") or [], float)
        self.n0 = np.asarray(p.get("normals") or [], float).reshape(-1, 3)
        # every row (bonded as built, or a candidate that bonds when it comes to rest on the lower surface):
        # rss:row* on the attachment; the omniphysics arrays hold the bonded rows only
        def _arr(name, fallback, dtype, shape=None):
            at = self.att.GetAttribute(name)
            v = at.Get() if at and at.IsValid() else None
            if v is None:
                at = self.att.GetAttribute(fallback)
                v = at.Get() if at and at.IsValid() else None
            a = np.asarray(v if v is not None else [], dtype)
            return a.reshape(shape) if shape else a
        self._arr = _arr
        self.vtx = _arr("rss:rowVtxIndicesSrc0", "omniphysics:vtxIndicesSrc0", int)
        bon = self.att.GetAttribute("rss:rowBonded")
        on = self.att.GetAttribute("omniphysics:attachmentEnabled").Get()
        if bon and bon.IsValid() and bon.Get() is not None:
            self.alive = np.asarray(bon.Get(), bool) & (True if on is None else bool(on))
        else:
            self.alive = np.full(len(self.vtx), True if on is None else bool(on))
        self._up = stage.GetPrimAtPath(self.upper)
        self._lo = stage.GetPrimAtPath(self.lower)
        if self.soft:
            self.tet = _arr("rss:rowTetIndicesSrc1", "omniphysics:tetIndicesSrc1", int)
            self.uvw = _arr("rss:rowTetCoordsSrc1", "omniphysics:tetCoordsSrc1", float, (-1, 3))
            self.T = np.asarray(self._lo.GetAttribute("tetVertexIndices").Get(), int).reshape(-1, 4)
            self.F = np.asarray(self._lo.GetAttribute("surfaceFaceVertexIndices").Get(), int).reshape(-1, 3)
            XB = self._points(self._lo)
            self.Dm_inv = np.linalg.inv(self._Ds(XB, self.tet))  # per row: its tet as exported
            self._face_tet = None
        else:
            self.local = _arr("rss:rowLocalPositionsSrc1", "omniphysics:localPositionsSrc1", float, (-1, 3))
            m = UsdGeom.Xformable(self._lo).ComputeLocalToWorldTransform(0)
            M = np.array([[m[i][j] for j in range(4)] for i in range(4)])
            self.scale = np.linalg.norm(M[:3, :3], axis=1)  # the src1 frame's scale (a static Cube's)
        if self.k > 0:
            self.att.GetAttribute("omniphysics:stiffness").Set(float(self.k))
        self.as_built = int(self.alive.sum())
        self.rows = len(self.vtx)
        # Coulomb capacity: the pair's as-built normal load (equilibrium of the stack, exact) shared over the rows
        # that hold, in proportion to their as-built shares; mu_s * N_pair in all
        self.mu = float(p.get("mu_s") or 0.0)
        self.N_pair = float(self.N.sum())
        self._refresh_fb()
        if self.soft:
            self._elastic_init(d)
        self.prev_d, self.prev_t = None, None
        self.calm = np.zeros(len(self.vtx))
        # rows never bonded yet (as-built contacts the body had not settled onto at export): bond on touch-down
        # (within pos_tol of the lower surface, whatever the speed) during the settle window, then by the rest rule
        self.never = ~self.alive.copy()
        self.settle_window = float(p.get("settle_window_s") or 0.5)
        self.events, self.last = [], {}

    def _refresh_fb(self):
        np = self.np
        w = np.where(self.alive, self.N, 0.0)
        tot = float(w.sum())
        # a slipped row keeps its as-built share as its capacity for when it re-sticks
        self.Fb = self.mu * np.where(self.alive, self.N_pair * w / max(tot, 1e-30), self.N)
        self.Nnow = np.where(self.alive, self.N_pair * w / max(tot, 1e-30), self.N)

    def _elastic_init(self, d):
        """A deformable-deformable attachment is rigid in PhysX (its stiffness is ignored: < 1 um stretch under
        load), so a soft row's load is read from the body that owns the bonded vertex: the elastic force its tets
        put on it (co-rotated linear elasticity, the material's E and nu, the body's rest shape), measured from
        the moment the bond formed. At rest, bond force = -(change of that elastic force) (gravity is constant)."""
        np = self.np
        from pxr import UsdShade
        prim = self._up
        T = np.asarray(prim.GetAttribute("omniphysics:restTetVtxIndices").Get() or prim.GetAttribute("tetVertexIndices").Get(), int).reshape(-1, 4)
        R0 = np.asarray(prim.GetAttribute("omniphysics:restShapePoints").Get() or prim.GetAttribute("points").Get(), float).reshape(-1, 3)
        E, nu = 1e6, 0.3
        try:
            mat, _ = UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial("physics")
            if mat:
                E = float(mat.GetPrim().GetAttribute("omniphysics:youngsModulus").Get() or E)
                nu = float(mat.GetPrim().GetAttribute("omniphysics:poissonsRatio").Get() or nu)
        except Exception:  # noqa: BLE001
            pass
        self.lam_mu = (E * nu / ((1 + nu) * (1 - 2 * nu)), E / (2 * (1 + nu)))
        rows_v = set(int(v) for v in self.vtx)
        adj = np.flatnonzero(np.isin(T, list(rows_v)).any(1))
        self.eT = T[adj]
        Dm = np.stack([R0[self.eT[:, 1]] - R0[self.eT[:, 0]], R0[self.eT[:, 2]] - R0[self.eT[:, 0]], R0[self.eT[:, 3]] - R0[self.eT[:, 0]]], -1)
        self.eDmi = np.linalg.inv(Dm)
        self.eV = np.abs(np.linalg.det(Dm)) / 6
        self.f_form = np.zeros((len(self.vtx), 3))
        self._form_pending = self.alive.copy()  # as-built rows: their reference is taken at the first step
        self.E_nu = (E, nu)

    def _fint(self, X):
        """Elastic force of the adjacent tets on every row's vertex (n_rows, 3)."""
        np = self.np
        lam, mu = self.lam_mu
        T = self.eT
        Ds = np.stack([X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]], X[T[:, 3]] - X[T[:, 0]]], -1)
        F = Ds @ self.eDmi
        U, S, Vt = np.linalg.svd(F)
        D = np.ones((len(F), 3)); D[:, 2] = np.sign(np.linalg.det(U @ Vt))
        R = (U * D[:, None, :]) @ Vt
        RtF = np.einsum("nji,njk->nik", R, F)
        tr = np.trace(RtF, axis1=1, axis2=2) - 3.0
        P = 2 * mu * (F - R) + lam * tr[:, None, None] * R
        H = -self.eV[:, None, None] * P @ np.transpose(self.eDmi, (0, 2, 1))
        f = np.zeros((len(X), 3))
        np.add.at(f, T[:, 1], H[:, :, 0]); np.add.at(f, T[:, 2], H[:, :, 1]); np.add.at(f, T[:, 3], H[:, :, 2])
        np.add.at(f, T[:, 0], -H.sum(2))
        return f[self.vtx]

    @property
    def state(self):
        return self.joined_state if bool(self.alive.any()) else self.free_state

    def _points(self, prim):
        np = self.np
        a = np.asarray(prim.GetAttribute("points").Get(), float).reshape(-1, 3)
        m = self.UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)
        M = np.array([[m[i][j] for j in range(4)] for i in range(4)])
        return a @ M[:3, :3] + M[3, :3]

    def _Ds(self, X, tet):
        np = self.np
        V = X[self.T[tet]]
        return np.stack([V[:, 1] - V[:, 0], V[:, 2] - V[:, 0], V[:, 3] - V[:, 0]], -1)

    def _anchors(self, pose):
        """World anchor of every row and the contact normal carried by the lower body."""
        np = self.np
        if self.soft:
            XB = self._points(self._lo)
            V = XB[self.T[self.tet]]
            u = self.uvw
            a = V[:, 0] * u[:, :1] + V[:, 1] * u[:, 1:2] + V[:, 2] * u[:, 2:3] + V[:, 3] * (1 - u.sum(1))[:, None]
            Fd = np.einsum("nij,njk->nik", self._Ds(XB, self.tet), self.Dm_inv)  # deformation gradient
            n = np.einsum("nji,nj->ni", np.linalg.inv(Fd), self.n0)  # F^-T n
            return a, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30), XB
        pb, qb = pose(self.lower)
        R = np.array(_rot_mat(qb))
        a = np.asarray(pb) + (self.local * self.scale) @ R.T
        return a, self.n0 @ R.T, None

    def _reanchor(self, rows, X, XB, pose):
        """Bond rows where their vertices lie now (re-stick). Returns the rows actually in contact."""
        np = self.np
        if self.soft:
            from_tris = XB[self.F]
            if self._face_tet is None:
                key = {}
                for t, tt in enumerate(self.T):
                    for f in ((0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)):
                        key.setdefault(tuple(sorted(int(tt[i]) for i in f)), t)
                self._face_tet = np.array([key.get(tuple(sorted(map(int, f))), 0) for f in self.F], int)
            P = X[self.vtx[rows]]
            q, dist, k = _closest_on_tris(np, P, from_tris[:, 0], from_tris[:, 1], from_tris[:, 2])
            ok = dist < self.pos_tol
            rows, P, k = rows[ok], P[ok], k[ok]
            if not len(rows):
                return rows
            tet = self._face_tet[k]
            Ds = self._Ds(XB, tet)
            V = XB[self.T[tet]]
            M3 = np.stack([V[:, 0] - V[:, 3], V[:, 1] - V[:, 3], V[:, 2] - V[:, 3]], -1)
            self.uvw[rows] = np.einsum("nij,nj->ni", np.linalg.inv(M3), P - V[:, 3])  # p = V0 u + V1 v + V2 w + V3 (1-u-v-w)
            self.tet[rows] = tet
            # the normal at the new place, in the exported frame of its new tet: keep it as a world normal now and
            # make this the tet's reference shape
            tri = from_tris[k]
            nn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-30)
            sg = np.sign((nn * (tri.mean(1) - XB[self.T[tet]].mean(1))).sum(1))
            nn *= np.where(sg == 0, 1.0, sg)[:, None]
            self.n0[rows] = nn
            self.Dm_inv[rows] = np.linalg.inv(Ds)
            return rows
        pb, qb = pose(self.lower)
        R = np.array(_rot_mat(qb))
        loc = ((X[self.vtx[rows]] - np.asarray(pb)) @ R) / self.scale
        # in contact: the old normal distance from the bond plane is small (a slipped row of a resting body)
        self.local[rows] = loc
        return rows

    def _write(self):
        np = self.np
        rows = np.flatnonzero(self.alive)
        a = self.att
        a.GetAttribute("omniphysics:vtxIndicesSrc0").Set([int(self.vtx[k]) for k in rows])
        if self.soft:
            a.GetAttribute("omniphysics:tetIndicesSrc1").Set([int(self.tet[k]) for k in rows])
            a.GetAttribute("omniphysics:tetCoordsSrc1").Set([self.Gf.Vec3f(*map(float, self.uvw[k])) for k in rows])
        else:
            a.GetAttribute("omniphysics:localPositionsSrc1").Set([self.Gf.Vec3f(*map(float, self.local[k])) for k in rows])
        a.GetAttribute("omniphysics:attachmentEnabled").Set(bool(len(rows)))

    def step(self, pose, t):
        np = self.np
        if not len(self.vtx):
            return False
        try:
            X = self._points(self._up)
            anc, n, XB = self._anchors(pose)
        except Exception as exc:  # noqa: BLE001
            self.last = {"error": f"{type(exc).__name__}: {exc}"}
            return False
        d = X[self.vtx] - anc
        dn = (d * n).sum(1)
        dt = np.linalg.norm(d - dn[:, None] * n, axis=1)
        changed = False
        if self.soft:
            # rigid PhysX bond: its force from the elastic force on the vertex, change since the bond formed
            fi = self._fint(X)
            if self._form_pending.any():
                self.f_form[self._form_pending] = fi[self._form_pending]
                self._form_pending[:] = False
            df = fi - self.f_form
            bn = -(df * n).sum(1)                          # bond force along n (> 0 pushes the vertex off)
            ft = np.linalg.norm(-df + bn[:, None] * n, axis=1)  # tangential bond force
            import os as _os
            if _os.environ.get("FRIC_POOL") == "1":
                # pair-level: the bonded rows' summed tangential force against mu_s * N_pair, low-passed (tau 0.05 s)
                ftv = (-df + bn[:, None] * n)
                tot = float(np.linalg.norm(ftv[self.alive].sum(0))) if self.alive.any() else 0.0
                h = (t - self.prev_t) if self.prev_t is not None else 0.0
                a = min(1.0, h / 0.05) if h > 0 else 1.0
                self._lp = (1 - a) * getattr(self, "_lp", 0.0) + a * tot
                load_t = np.where(self.alive, self._lp * self.Fb / max(float(self.Fb[self.alive].sum()) if self.alive.any() else 1.0, 1e-30), 0.0)
            else:
                load_t = ft
            pull = self.alive & (-bn > self.Nnow)        # the pull exceeds the row's normal load: net tension
        else:
            load_t = self.k * dt
            pull = self.alive & (dn > 0.5 * self.floor)
        slip = self.alive & ((load_t > self.Fb) | pull)
        if slip.any():
            self.alive &= ~slip
            self.calm[slip] = 0.0
            changed = True
            self.events.append({"t": round(t, 4), "event": "slip", "rows": int(slip.sum()), "left": int(self.alive.sum()),
                                "pull_off": int((slip & pull).sum())})
        if t <= self.settle_window and (self.never & ~self.alive).any():
            cand = self.never & ~self.alive
            if not self.soft:
                cand &= np.abs(dn) < self.pos_tol
            got = self._reanchor(np.flatnonzero(cand), X, XB, pose) if cand.any() else np.zeros(0, int)
            if len(got):
                self.alive[got] = True
                self.never[got] = False
                if self.soft:
                    self._form_pending[got] = True
                changed = True
                self.events.append({"t": round(t, 4), "event": "touch_down", "rows": int(len(got)), "now": int(self.alive.sum())})
                anc, n, XB = self._anchors(pose)
                d = X[self.vtx] - anc
                dn = (d * n).sum(1)
                dt = np.linalg.norm(d - dn[:, None] * n, axis=1)
        if self.restick and self.prev_d is not None and (~self.alive).any():
            h = max(t - self.prev_t, 1e-9)
            v = np.linalg.norm(d - self.prev_d, axis=1) / h  # vertex speed relative to the lower body (its anchor)
            free = ~self.alive
            self.calm = np.where(free & (v < self.rest_speed), self.calm + h, 0.0)
            ready = free & (self.calm >= self.rest_time)
            if not self.soft:  # in contact with the rigid surface: on the bond plane of its face (within pos_tol)
                ready &= np.abs(dn) < self.pos_tol
            ready = np.flatnonzero(ready)
            if len(ready):
                got = self._reanchor(ready, X, XB, pose)
                if len(got):
                    self.alive[got] = True
                    self.calm[got] = 0.0
                    if self.soft:
                        self._form_pending[got] = True
                    changed = True
                    self.events.append({"t": round(t, 4), "event": "restick", "rows": int(len(got)), "now": int(self.alive.sum())})
                    anc, n, XB = self._anchors(pose)
                    d = X[self.vtx] - anc
        self.prev_d, self.prev_t = d, t
        if changed:
            self._refresh_fb()
        al = self.alive
        self.last = {"bonds": int(al.sum()), "as_built": self.as_built,
                     "max_load_ratio": round(float((load_t[al] / np.maximum(self.Fb[al], 1e-30)).max()), 3) if al.any() else None,
                     "sum_load_t_n": round(float(load_t[al].sum()), 4), "capacity_n": round(self.mu * self.N_pair, 4),
                     "max_dn_m": round(float(dn[al].max()), 6) if al.any() else None}
        if changed:
            self._write()
        return changed

    def report(self):
        return {"type": "stick", "mode": "friction", "state": self.state, "bonds": int(self.alive.sum()),
                "as_built": self.as_built, "rows": self.rows, "stiffness_n_per_m": self.k, "attach": "vtx_tet" if self.soft else "vtx_xform",
                "events": self.events[-50:], **self.last}


def _closest_on_tris(np, X, A, B, C, chunk=128):
    """Closest point of each X on the triangles (A, B, C): (q, dist, triangle index)."""
    nX = len(X)
    oq, od, ok = np.zeros((nX, 3)), np.full(nX, np.inf), np.zeros(nX, int)
    ab, ac = B - A, C - A
    for s in range(0, nX, chunk):
        P = X[s:s + chunk, None, :]
        ap = P - A
        d1, d2 = (ab * ap).sum(-1), (ac * ap).sum(-1)
        bp = P - B; d3, d4 = (ab * bp).sum(-1), (ac * bp).sum(-1)
        cp = P - C; d5, d6 = (ab * cp).sum(-1), (ac * cp).sum(-1)
        va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
        den = va + vb + vc
        den = np.where(np.abs(den) < 1e-30, 1e-30, den)
        Q = A + ab * (vb / den)[..., None] + ac * (vc / den)[..., None]
        out = (va < 0) | (vb < 0) | (vc < 0)
        if out.any():
            def seg(P0, P1):
                dd = P1 - P0
                tt = np.clip(((P - P0) * dd).sum(-1) / np.maximum((dd * dd).sum(-1), 1e-30), 0, 1)
                return P0 + dd * tt[..., None]
            cands = np.stack([seg(A, B), seg(B, C), seg(A, C)], 0)
            j = np.linalg.norm(P[None] - cands, axis=-1).argmin(0)
            Qe = np.take_along_axis(cands, j[None, ..., None].repeat(3, -1), 0)[0]
            Q = np.where(out[..., None], Qe, Q)
        D = np.linalg.norm(P - Q, axis=-1)
        k = D.argmin(1)
        r = np.arange(len(k))
        oq[s:s + chunk], od[s:s + chunk], ok[s:s + chunk] = Q[r, k], D[r, k], k
    return oq, od, ok
