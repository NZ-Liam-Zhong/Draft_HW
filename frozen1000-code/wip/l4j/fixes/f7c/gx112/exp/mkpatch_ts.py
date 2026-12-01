# mkpatch_ts.py IN OUT : GX011112 tape-to-carrier snap (coordinator A, 2026-11-15T21:27Z) as a one-sided D6 + seam bend.
import sys

src = open(sys.argv[1]).read()

# 1. record candidates in _mechanisms (non-catch snaps between an articulation link and the rigid carrier of a stick)
old1 = """            path = f"{scope}/{joined}_0"
            catch = rigid[a] and rigid[b] and self._same_articulation(a, b)
"""
new1 = """            path = f"{scope}/{joined}_0"
            catch = rigid[a] and rigid[b] and self._same_articulation(a, b)
            if not catch and getattr(spec, "type", "") == "snap" and rigid[a] and rigid[b]:
                carriers = {int(x.body_b) for x in items if getattr(x.spec, "type", "") == "stick"
                            and not getattr(x, "soft_side", "")}
                link = {x: self._is_link(x) for x in (a, b)}
                for c, l in ((b, a), (a, b)):
                    if c in carriers and link[l] and not link[c]:
                        self.__dict__.setdefault("tape_snap_candidates", []).append(
                            {"name": spec.name, "path": path, "carrier": c, "link": l, "scope": scope})
                        break
"""
assert src.count(old1) == 1
src = src.replace(old1, new1)

# 2. helper _is_link next to _same_articulation
old2 = """    def _same_articulation(self, a: int, b: int) -> bool:"""
new2 = """    def _is_link(self, a: int) -> bool:
        \"\"\"The body is a link of an exported articulation.\"\"\"
        pa = self.body_path.get(a)
        return bool(pa) and any(pa.startswith(r + "/") for r in (getattr(self, "articulation_roots", None) or []))

    def _same_articulation(self, a: int, b: int) -> bool:"""
assert src.count(old2) == 1
src = src.replace(old2, new2)

# 3. post pass, before the articulation break-limit scaling
old3 = """        self._held_mechanisms()
"""
new3 = """        self._held_mechanisms()
        self._tape_snaps()
"""
assert src.count(old3) == 1
src = src.replace(old3, new3)

old4 = """    def _articulation_break_limits(self) -> None:"""
new4 = '''    TAPE_SNAP_PUSH_M = 0.01
    """How far a tape snap's carrier may be pushed INTO its link along the tape normal by the joint (the contact stops it
    long before: the joint only forbids pulling off)."""

    TAPE_CARRIER_MAX_HALF_THICKNESS_M = 0.0015
    """A tape snap's carrier is a thin strip: one box collider at most 3 mm thick and at most a tenth as thick as wide."""

    def _tape_snaps(self) -> None:
        """A snap between an articulation link and the rigid carrier of a stuck tape (``rss.stick``'s rigid side) as a
        ONE-SIDED D6 with a seam bend (coordinator A, 2026-11-15, GX011112).

        A FixedJoint there carried the whole load path: an upright sealed carton standing on its 6 g, 1.2 mm bottom tape
        backing put the carton's weight (compression) and the floor's moment about the seam through the two welds, and
        PhysX broke both (12 N / 0.45 N m physical) although a real taped carton stands on its tape: tape is pulled off
        (peel/shear), never pushed through, and it folds along the seam. So, in the carrier's box axes (x = long axis =
        the seam line, z = the thin axis = the tape normal), the D6:

        * shear (transX, transY) and in-plane twist (rotZ): drives capped at the snap's break force / torque (an
          articulation catch's law): locked, they fought the flap contact and PhysX put landing impacts through them;
          rotY (pitch along the seam) free: the flap face holds it by contact, with the one-sided normal;
        * transZ ONE-SIDED: pull-off locked, push-in free (``TAPE_SNAP_PUSH_M``); the push is carried by contact, so
          ``physics:collisionEnabled`` is on and the carrier's ``physxCollision:restOffset`` is the mated gap between
          the carrier's and the link's box surfaces (the adhesive layer), so contact holds the mated pose;
        * rotX (fold about the seam) free with an angular drive at the tape's bending stiffness: D (the stick sheet's
          plate bending stiffness, E h^3 / 12(1 - nu^2), from its exported material) times the seam length over the
          bent half width (the carrier's half width), target the mated (flat) angle.

        Break force / torque are unchanged (scaled by ``_articulation_break_limits`` like every link joint). A carrier
        that is not one thin box (``TAPE_CARRIER_MAX_HALF_THICKNESS_M``; a clip frame, a card holder) keeps its weld.
        """
        from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics

        cands = getattr(self, "tape_snap_candidates", None) or []
        if not cands:
            return
        descs = {d.get("name"): d for d in getattr(self, "mechanism_descriptors", [])}
        sheets = {}
        for d in descs.values():
            if d.get("type") == "stick" and len(d.get("bodies", [])) == 2:
                sheets[d["bodies"][1]] = (d.get("params") or {}).get("sheet") or d["bodies"][0]
        report = getattr(self, "cloth_report", {}) or {}

        def cubes(body_path: str) -> list:
            out = []
            root = self.stage.GetPrimAtPath(body_path)
            for p in Usd.PrimRange(root):
                if p != root and p.HasAPI(UsdPhysics.RigidBodyAPI):
                    continue
                if p.IsA(UsdGeom.Cube) and p.HasAPI(UsdPhysics.CollisionAPI):
                    out.append(p)
            return out

        def colliders(body_path: str) -> list:
            out = []
            root = self.stage.GetPrimAtPath(body_path)
            for p in Usd.PrimRange(root):
                if p != root and p.HasAPI(UsdPhysics.RigidBodyAPI):
                    continue
                if p.HasAPI(UsdPhysics.CollisionAPI) and (p.IsA(UsdGeom.Cube) or p.IsA(UsdGeom.Mesh)):
                    out.append(p)
            return out

        def collider_points(prim, body_path: str):
            # a box's corners or a mesh's points, in the body's frame
            m = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
            mb = UsdGeom.Xformable(self.stage.GetPrimAtPath(body_path)).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
            M = np.array([[(m * mb.GetInverse())[i][j] for j in range(4)] for i in range(4)], float)
            if prim.IsA(UsdGeom.Cube):
                h = float(UsdGeom.Cube(prim).GetSizeAttr().Get() or 2.0) / 2.0
                loc = np.array([[sx, sy, sz] for sx in (-h, h) for sy in (-h, h) for sz in (-h, h)], float)
            else:
                pts = UsdGeom.Mesh(prim).GetPointsAttr().Get()
                if not pts:
                    return None
                loc = np.asarray(pts, float)
            return loc @ M[:3, :3] + M[3, :3]

        def box_in_body(cube, body_path: str):
            # (centre, rotation matrix columns = box axes, half extents) in the body's frame
            m = UsdGeom.Xformable(cube).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
            mb = UsdGeom.Xformable(self.stage.GetPrimAtPath(body_path)).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
            rel = m * mb.GetInverse()  # row-vector convention: cube -> body
            size = float(UsdGeom.Cube(cube).GetSizeAttr().Get() or 2.0)
            M = np.array([[rel[i][j] for j in range(4)] for i in range(4)], float)
            axes = M[:3, :3]  # rows = cube unit axes scaled
            lens = np.linalg.norm(axes, axis=1)
            half = lens * size / 2.0
            R = (axes / lens[:, None]).T  # columns = unit axes in body frame
            return M[3, :3].copy(), R, half

        def quat_from_matrix(R: np.ndarray) -> np.ndarray:
            # xyzw from a rotation matrix (columns = rotated axes)
            t = np.trace(R)
            if t > 0:
                s = math.sqrt(t + 1.0) * 2
                q = [(R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s, 0.25 * s]
            else:
                i = int(np.argmax(np.diag(R)))
                j, k = (i + 1) % 3, (i + 2) % 3
                s = math.sqrt(1.0 + R[i, i] - R[j, j] - R[k, k]) * 2
                q = [0.0, 0.0, 0.0, (R[k, j] - R[j, k]) / s]
                q[i] = 0.25 * s
                q[j] = (R[j, i] + R[i, j]) / s
                q[k] = (R[k, i] + R[i, k]) / s
            q = np.asarray(q, float)
            return q / np.linalg.norm(q)

        def q_of(gq) -> np.ndarray:
            im = gq.GetImaginary()
            return np.array([im[0], im[1], im[2], gq.GetReal()], float)

        gaps: dict[str, list] = {}
        for c in cands:
            prim = self.stage.GetPrimAtPath(c["path"])
            if not prim or not prim.IsA(UsdPhysics.FixedJoint):
                continue
            cpath, lpath = self.body_path[c["carrier"]], self.body_path[c["link"]]
            cb = cubes(cpath)
            if len(cb) != 1:
                continue  # not a tape backing (a clip frame, a card holder: a mesh): its weld stays
            ctr, Rc, half = box_in_body(cb[0], cpath)
            order = np.argsort(half)  # thin, mid, long
            if half[order[0]] > self.TAPE_CARRIER_MAX_HALF_THICKNESS_M or half[order[0]] > 0.1 * half[order[1]]:
                continue  # not a thin strip under a laminated tape: its weld stays
            ex, ez = Rc[:, order[2]], Rc[:, order[0]]
            ey = np.cross(ez, ex)
            Q = quat_from_matrix(np.stack([ex, ey, ez], axis=1))  # joint axes in the carrier's frame
            # bending: the stick sheet's plate stiffness
            sheet = sheets.get(cpath)
            rep = report.get(sheet, {}) if sheet else {}
            D = None
            sh = rep.get("superdex_shell") or {}
            if sh.get("bending_D_Nm"):
                D = float(sh["bending_D_Nm"])
            elif rep.get("written"):
                w = rep["written"]
                h = float(w.get("surfaceThickness") or 0.0)
                E, nu = float(w.get("youngsModulus") or 0.0), float(w.get("poissonsRatio") or 0.3)
                D = E * h ** 3 / (12.0 * (1.0 - nu * nu)) if h > 0 and E > 0 else None
            if D is None:
                self.notes.append(f"tape snap {c['name']!r}: no tape sheet material for {cpath}, kept as a weld")
                continue
            k_rad = D * (2.0 * half[order[2]]) / max(half[order[1]], 1e-4)
            j = UsdPhysics.Joint(prim)
            t0 = [str(t) for t in j.GetBody0Rel().GetTargets()]
            t1 = [str(t) for t in j.GetBody1Rel().GetTargets()]
            p0, p1 = np.array(j.GetLocalPos0Attr().Get(), float), np.array(j.GetLocalPos1Attr().Get(), float)
            q0, q1 = q_of(j.GetLocalRot0Attr().Get()), q_of(j.GetLocalRot1Attr().Get())
            if not (t1 and t1[0] in (cpath, lpath) and t0 and t0[0] in (cpath, lpath)):
                continue
            ident_ok = np.allclose(p1, 0.0, atol=1e-7) and abs(abs(q1[3]) - 1.0) < 1e-6
            if not ident_ok:
                continue
            carrier_is_1 = t1[0] == cpath
            # T01 = body1 in body0's frame (frame 0 = that pose, frame 1 = identity)
            T01p, T01q = p0, q0
            if carrier_is_1:
                f0p, f0q = T01p, _quat_mul(T01q, Q)
                f1p, f1q = np.zeros(3), Q
                link_in_c = -_quat_rotate(_quat_conj(T01q), T01p)
            else:
                f0p, f0q = np.zeros(3), Q
                inv_q = _quat_conj(T01q)
                f1p, f1q = -_quat_rotate(inv_q, T01p), _quat_mul(inv_q, Q)
                link_in_c = T01p
            # the link's side of the carrier, along the joint z (in the carrier's frame)
            lz = float(np.dot(link_in_c - ctr, ez))
            side = -1.0 if lz < 0 else 1.0
            sgn = (1.0 if carrier_is_1 else -1.0) * (-side)   # sign of transZ that pulls the tape off
            # the mated gap: link boxes under the carrier's footprint, their surface toward the carrier
            gap = None
            for lc in colliders(lpath):
                corners = collider_points(lc, lpath)
                if corners is None:
                    continue
                if carrier_is_1:  # link = body0; point in body0 -> body1 (carrier): inverse(T01)
                    pc = [_quat_rotate(_quat_conj(T01q), x - T01p) for x in corners]
                else:              # link = body1; point in body1 -> body0 (carrier): T01
                    pc = [T01p + _quat_rotate(T01q, x) for x in corners]
                pc = np.array([[np.dot(x - ctr, ex), np.dot(x - ctr, ey), np.dot(x - ctr, ez)] for x in pc])
                hx, hy = half[order[2]], half[order[1]]
                if pc[:, 0].max() < -hx or pc[:, 0].min() > hx or pc[:, 1].max() < -hy or pc[:, 1].min() > hy:
                    continue
                hz = half[order[0]]
                g = (-hz - pc[:, 2].max()) if side < 0 else (pc[:, 2].min() - hz)
                ro = lc.GetAttribute("physxCollision:restOffset")
                rv = ro.Get() if ro and ro.HasAuthoredValue() else None
                if rv is not None and math.isfinite(float(rv)) and float(rv) > 0:
                    g -= float(rv)  # PhysX rests at the sum of both shapes' rest offsets
                gap = g if gap is None else min(gap, g)
            # replace the weld with the D6
            attrs = {a.GetName(): a.Get() for a in prim.GetAttributes() if a.HasAuthoredValue()}
            cd = dict(prim.GetCustomData())
            path = c["path"]
            self.stage.RemovePrim(path)
            d6 = UsdPhysics.Joint.Define(self.stage, path)
            d6.CreateBody0Rel().SetTargets([Sdf.Path(t0[0])])
            d6.CreateBody1Rel().SetTargets([Sdf.Path(t1[0])])
            d6.CreateLocalPos0Attr(Gf.Vec3f(*map(float, f0p)))
            d6.CreateLocalRot0Attr(_quat_xyzw_to_gf(f0q))
            d6.CreateLocalPos1Attr(Gf.Vec3f(*map(float, f1p)))
            d6.CreateLocalRot1Attr(_quat_xyzw_to_gf(f1q))
            d6.CreateExcludeFromArticulationAttr(True)
            d6.CreateJointEnabledAttr(bool(attrs.get("physics:jointEnabled", False)))
            d6.CreateCollisionEnabledAttr(True)
            if attrs.get("physics:breakForce") is not None:
                d6.CreateBreakForceAttr(float(attrs["physics:breakForce"]))
            if attrs.get("physics:breakTorque") is not None:
                d6.CreateBreakTorqueAttr(float(attrs["physics:breakTorque"]))
            jp = d6.GetPrim()
            # shear (transX/Y) and in-plane twist (rotZ): drives capped at the snap's own break force / torque, as an
            # articulation catch's (saturating within 1 mm / 0.5 deg); a hard lock there fights the flap contact and PhysX
            # routed landing impacts through it (GX011112: torque spikes > 57 N m on a 1 kg carton, 2026-11-15). Past the cap
            # the tape slides; the runtime frees the snap once it is release_pos_tol off. rotY (the backing pitching along
            # the seam) is held by the flap face through contact, with the one-sided normal: free here.
            bf, bt = attrs.get("physics:breakForce"), attrs.get("physics:breakTorque")
            for dof, cap, kind in (("transX", bf, "lin"), ("transY", bf, "lin"), ("rotZ", bt, "ang")):
                if cap is None or not math.isfinite(float(cap)):
                    lim = UsdPhysics.LimitAPI.Apply(jp, dof)
                    lim.CreateLowAttr(1.0)
                    lim.CreateHighAttr(-1.0)  # no limit given: locked
                    continue
                k = float(cap) / 0.001 if kind == "lin" else float(cap) / 0.5  # angular stiffness is per degree
                dr = UsdPhysics.DriveAPI.Apply(jp, dof)
                dr.CreateTypeAttr("force")
                dr.CreateStiffnessAttr(float(k))
                dr.CreateDampingAttr(float(0.05 * k))
                dr.CreateMaxForceAttr(float(cap))
                dr.CreateTargetPositionAttr(0.0)
            lim = UsdPhysics.LimitAPI.Apply(jp, "transZ")
            if sgn > 0:
                lim.CreateLowAttr(-self.TAPE_SNAP_PUSH_M)
                lim.CreateHighAttr(0.0)
            else:
                lim.CreateLowAttr(0.0)
                lim.CreateHighAttr(self.TAPE_SNAP_PUSH_M)
            drv = UsdPhysics.DriveAPI.Apply(jp, "rotX")
            drv.CreateTypeAttr("force")
            drv.CreateStiffnessAttr(float(k_rad * math.pi / 180.0))  # USD angular drive stiffness is per degree
            drv.CreateDampingAttr(0.0)
            drv.CreateTargetPositionAttr(0.0)
            info = {"seam_axis_in_carrier": [float(x) for x in ex], "normal_in_carrier": [float(x) for x in ez],
                    "pull_off_transZ_sign": int(sgn), "bend_D_Nm": D, "bend_k_nm_per_rad": float(k_rad),
                    "mated_gap_m": (float(gap) if gap is not None else None), "sheet": sheet,
                    "shear_twist": "drives capped at break force/torque", "pitch_rotY": "free (flap contact)"}
            for k, v in cd.items():
                if k != "userDocBrief":
                    jp.SetCustomDataByKey(k, v)
            jp.SetCustomDataByKey("rss:tape_snap", json.dumps(info))
            d = descs.get(c["name"])
            if d is not None:
                d.setdefault("params", {})["tape_snap"] = {"kind": "d6_one_sided", "joint": path, **info}
                self.stage.GetPrimAtPath(c["scope"]).SetCustomDataByKey("rss:mechanism", json.dumps(d))
            if gap is not None:
                gaps.setdefault(cpath, []).append(gap)
            self.counts["tape_snaps_one_sided"] += 1
        # contact at the mated gap: the carrier's rest offset = the smallest mated gap of its snaps
        for cpath, gl in gaps.items():
            g = min(gl)
            cb = cubes(cpath)[0]
            if g < 0:
                self.notes.append(f"tape snap carrier {cpath}: mated pose overlaps the link by {-g * 1e3:.2f} mm; rest offset 0")
                g = 0.0
            cb.AddAppliedSchema("PhysxCollisionAPI")
            co = cb.GetAttribute("physxCollision:contactOffset")
            cur = float(co.Get()) if co and co.HasAuthoredValue() and co.Get() is not None and co.Get() > 0 else 0.002
            cb.CreateAttribute("physxCollision:restOffset", Sdf.ValueTypeNames.Float, custom=False).Set(float(g))
            cb.CreateAttribute("physxCollision:contactOffset", Sdf.ValueTypeNames.Float, custom=False).Set(
                float(max(cur, g + 0.001)))
            self.counts["tape_snap_carrier_rest_offsets"] += 1

    def _articulation_break_limits(self) -> None:'''
assert src.count(old4) == 1
src = src.replace(old4, new4)
open(sys.argv[2], "w").write(src)
print("ok")
