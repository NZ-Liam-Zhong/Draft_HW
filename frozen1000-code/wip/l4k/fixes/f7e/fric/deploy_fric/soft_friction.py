"""Static friction for volume deformables in resting contact (fixer 7e, 2026-11-14; user-approved option (b), 898c69ae).

PhysX's deformable-deformable contact has no static friction: a soft body resting on another one slips under any
tangential load (two 898c69ae packets on a 15 degree slope, below their 28.8 degree friction angle, slid 8.4 mm/s,
the same at mu 0.55 / 1 / 3). RoboSimStudio's contact is Coulomb: it holds up to mu_s * N. This adds the missing
part, and only that: per pair in resting contact, the upper body's contact vertices are bonded to the body under
them (a compliant PhysX attachment), each bond letting go when its tangential load exceeds mu_s * N_i or on any
pull-off (no adhesion). N_i is the vertex's share of the CURRENT normal load, measured at run time from the momentum
of the bodies in the pair's column (params load="momentum": F = sum share_j M_j (a_j - g); bodies that leave the
column drop out); the as-built load computed here is only the initial value. It re-forms only after it slipped and
came back to rest in contact. The runtime is mech_runtime._FrictionStick (``params.mode == "friction"``).

Scope (user option (1)): bonds between volume deformables and the rigid support they rest on
(RSS_SOFT_FRICTION=support, default). Soft-soft (packet-on-packet) pairs are research, not enabled. Pure USD + numpy: it reads the written stage (TetMesh points, surface
faces, tets, bound materials; rigid Cube / Mesh colliders) and writes the attachments + the descriptors.

* rows: the upper body's surface vertices within ``contact_tol`` of the lower body's surface, where the lower
  surface faces up (outward normal z > ``min_nz``) and the vertex is not deep inside it;
* N_i: bodies are processed from the top down; a body's vertical load (its weight, density * tet volume * g, plus
  what the bodies on it put on it) is shared over all its support rows by lumped vertex area; N_i = share * n_z;
* mu_s: sqrt(mu_a * mu_b) of the two bound materials' static friction (RoboSimStudio / Newton VBD mixes
  particle-shape friction as the geometric mean; equal materials -> the same mu);
* one stiffness per attachment (PhysX has one): k = max(min_i, k_frac * median_i)(mu_s N_i) / ``floor`` (the bond's slip stretch is
  then >= floor, PhysX's rest noise, for every kept row); rows whose mu_s N_i is below k * floor would be held
  harder than Coulomb allows at that stiffness and are NOT bonded (they keep PhysX's sliding friction only).
"""
from __future__ import annotations

import json

import numpy as np

G = 9.81


def _world_points(prim):
    from pxr import UsdGeom
    P = np.asarray(prim.GetAttribute("points").Get(), float).reshape(-1, 3)
    m = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)
    M = np.array([[m[i][j] for j in range(4)] for i in range(4)])
    return P @ M[:3, :3] + M[3, :3], M


def closest_on_tris(X, A, B, C, chunk=128):
    """Closest point of each X (n,3) on the triangles (m,3): (q (n,3), dist (n,), tri index (n,)). Ericson."""
    nX = len(X)
    out_q, out_d, out_k = np.zeros((nX, 3)), np.full(nX, np.inf), np.zeros(nX, int)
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
        v, w = vb / den, vc / den
        Q = A + ab * v[..., None] + ac * w[..., None]
        out = (va < 0) | (vb < 0) | (vc < 0)
        if out.any():
            def seg(P0, P1):
                d = P1 - P0
                t = np.clip(((P - P0) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-30), 0, 1)
                return P0 + d * t[..., None]
            cands = np.stack([seg(A, B), seg(B, C), seg(A, C)], 0)
            dd = np.linalg.norm(P[None] - cands, axis=-1)
            j = dd.argmin(0)
            Qe = np.take_along_axis(cands, j[None, ..., None].repeat(3, -1), 0)[0]
            Q = np.where(out[..., None], Qe, Q)
        D = np.linalg.norm(P - Q, axis=-1)
        k = D.argmin(1)
        r = np.arange(len(k))
        out_q[s:s + chunk], out_d[s:s + chunk], out_k[s:s + chunk] = Q[r, k], D[r, k], k
    return out_q, out_d, out_k


def tet_bary(X, V):
    """PhysX's tet coordinates (u, v, w) of X (n,3) in tets V (n,4,3): p = V0 u + V1 v + V2 w + V3 (1-u-v-w)
    (PxTetrahedronMeshExt barycentrics, the first three stored)."""
    M = np.stack([V[:, 0] - V[:, 3], V[:, 1] - V[:, 3], V[:, 2] - V[:, 3]], -1)
    return np.einsum("nij,nj->ni", np.linalg.inv(M), X - V[:, 3])


def _vertex_areas(P, F):
    a = 0.5 * np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1)
    out = np.zeros(len(P))
    for j in range(3):
        np.add.at(out, F[:, j], a / 3)
    return out


def _outward(P, F, T):
    """Face normals of the surface triangles F oriented away from the body (the tet each face belongs to)."""
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)
    tet_of = face_tets(F, T)
    c = P[T[tet_of]].mean(1)
    flip = ((P[F[:, 0]] - c) * n).sum(1) < 0
    n[flip] *= -1
    return n, tet_of


def face_tets(F, T):
    key = {}
    for t, tt in enumerate(T):
        for f in ((0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)):
            key.setdefault(tuple(sorted(int(tt[i]) for i in f)), t)
    return np.array([key.get(tuple(sorted(map(int, f))), 0) for f in F], int)


def _material(stage, prim, attr_ns):
    from pxr import UsdShade
    try:
        mat, _ = UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial("physics")
    except Exception:  # noqa: BLE001
        mat = None
    if not mat:
        rel = prim.GetRelationship("material:binding:physics")
        tg = rel.GetTargets() if rel else []
        mat = UsdShade.Material(stage.GetPrimAtPath(tg[0])) if tg else None
    if not mat:
        return {}
    m = mat.GetPrim()
    out = {}
    for k in ("staticFriction", "density"):
        a = m.GetAttribute(f"{attr_ns}:{k}")
        if a and a.Get() is not None:
            out[k] = float(a.Get())
    return out


def _rigid_surfaces(stage, skip_root="/root/Deformables"):
    """Static / rigid colliders as world triangles: Cube and Mesh collision prims (others are listed as skipped)."""
    from pxr import Usd, UsdGeom, UsdPhysics
    out, skipped = [], []
    for p in stage.Traverse():
        sp = str(p.GetPath())
        if sp.startswith(skip_root) or not p.HasAPI(UsdPhysics.CollisionAPI) or not p.IsActive():
            continue
        m = UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)
        M = np.array([[m[i][j] for j in range(4)] for i in range(4)])
        if p.IsA(UsdGeom.Cube):
            h = float(UsdGeom.Cube(p).GetSizeAttr().Get() or 2.0) / 2
            V = np.array([[x, y, z] for x in (-h, h) for y in (-h, h) for z in (-h, h)])
            tri = []
            for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
                tri += [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
            Vw = V @ M[:3, :3] + M[3, :3]
            Fi = np.array(tri)
            cen = Vw.mean(0)
        elif p.IsA(UsdGeom.Mesh):
            mesh = UsdGeom.Mesh(p)
            V = np.asarray(mesh.GetPointsAttr().Get(), float)
            counts = mesh.GetFaceVertexCountsAttr().Get(); idx = list(mesh.GetFaceVertexIndicesAttr().Get())
            tri, o = [], 0
            for n in counts:
                f = idx[o:o + n]; o += n
                tri += [(f[0], f[k], f[k + 1]) for k in range(1, n - 1)]
            Vw = V @ M[:3, :3] + M[3, :3]
            Fi = np.array(tri, int).reshape(-1, 3)
            cen = Vw.mean(0)
        else:
            skipped.append(sp)
            continue
        n = np.cross(Vw[Fi[:, 1]] - Vw[Fi[:, 0]], Vw[Fi[:, 2]] - Vw[Fi[:, 0]])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)
        # outward (convex pieces: away from the piece's centre; a mesh's own winding otherwise)
        if p.IsA(UsdGeom.Cube):
            flip = ((Vw[Fi[:, 0]] - cen) * n).sum(1) < 0
            n[flip] *= -1
        # the body a bond attaches to: the nearest rigid-body ancestor, else the collider itself (static)
        body = p
        q = p
        while q and str(q.GetPath()) != "/":
            if q.HasAPI(UsdPhysics.RigidBodyAPI):
                body = q
                break
            q = q.GetParent()
        mu = _material(stage, p, "physics").get("staticFriction")
        out.append({"path": sp, "body": str(body.GetPath()), "V": Vw, "F": Fi, "n": n,
                    "lo": Vw.min(0), "hi": Vw.max(0), "mu": 0.5 if mu is None else mu})
    return out, skipped


def plan(stage, *, contact_tol=0.003, bond_tol=0.001, min_nz=0.5, floor=0.0005, k_frac=0.25, deep=0.002,
         scope="/root/Mechanisms", write=True, rest_speed=0.002, root="/root/Deformables",
         kinds=("soft", "rigid"), g=G, bodies=None):
    """Find the resting soft-soft pairs (and their supports), write one attachment per pair, return
    (descriptors, report)."""
    from pxr import Gf, Sdf, UsdGeom
    vols = {}
    for p in stage.Traverse():
        sp = str(p.GetPath())
        if p.GetTypeName() != "TetMesh" or not sp.startswith(root + "/") or not p.IsActive():
            continue
        P, _ = _world_points(p)
        T = np.asarray(p.GetAttribute("tetVertexIndices").Get(), int).reshape(-1, 4)
        F = np.asarray(p.GetAttribute("surfaceFaceVertexIndices").Get(), int).reshape(-1, 3)
        if not len(T) or not len(F):
            continue
        mat = _material(stage, p, "omniphysics")
        V = P[T]
        vol = float(np.abs(np.einsum("ij,ij->i", np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]), V[:, 3] - V[:, 0])).sum() / 6)
        n, tet_of = _outward(P, F, T)
        sv = np.unique(F)
        vols[sp] = {"prim": p, "P": P, "T": T, "F": F, "n": n, "tet_of": tet_of, "sv": sv,
                    "area": _vertex_areas(P, F), "mu": mat.get("staticFriction", 0.5),
                    "W": mat.get("density", 1000.0) * vol * G, "lo": P.min(0), "hi": P.max(0)}
    rep = {"volumes": len(vols), "pairs": []}
    if len(vols) < 2 and not bodies:
        return [], rep

    def near(a, b):
        return bool(np.all(a["lo"] - contact_tol <= b["hi"]) and np.all(b["lo"] - contact_tol <= a["hi"]))

    def contacts(A, V, Fi, n, down=False):
        """A's surface verts resting on the surface (V, Fi, normals n) -- or, ``down``, under a surface that faces
        down onto them: rows, closest points, face, normal (the surface's, outward), gap."""
        X = A["P"][A["sv"]]
        lo, hi = V[Fi].reshape(-1, 3).min(0) - contact_tol, V[Fi].reshape(-1, 3).max(0) + contact_tol
        m = np.all((X >= lo) & (X <= hi), 1)
        if not m.any():
            return None
        X = X[m]
        q, d, k = closest_on_tris(X, V[Fi[:, 0]], V[Fi[:, 1]], V[Fi[:, 2]])
        nk = n[k]
        side = ((X - q) * nk).sum(1)
        facing = (-nk[:, 2] if down else nk[:, 2]) > min_nz
        # outside within contact_tol, or slightly inside (overlap within `deep`)
        ok = facing & (((d < contact_tol) & (side >= 0)) | ((side < 0) & (side > -deep) & (d < deep)))
        if not ok.any():
            return None
        return {"vtx": A["sv"][m][ok], "q": q[ok], "face": k[ok], "n": nk[ok], "gap": side[ok]}

    # pairs: (src0, src1, kind) -> rows. The upper body's vertices on the lower one ("on"), and -- a soft-soft
    # contact is made by both meshes' vertices -- the lower body's vertices under the upper one's faces ("under")
    pairs = {}
    for a, A in vols.items():
        for b, B in vols.items():
            if a == b or not near(A, B):
                continue
            c = contacts(A, B["P"], B["F"], B["n"])
            if c is not None:
                c.update(upper=a, lower=b, area=A["area"][c["vtx"]])
                pairs[(a, b, "soft")] = c
            c = contacts(B, A["P"], A["F"], A["n"], down=True)
            if c is not None:
                c.update(upper=a, lower=b, area=B["area"][c["vtx"]])
                pairs[(b, a, "soft_under")] = c
    group = {x for k in pairs for x in k[:2]}
    if bodies:  # explicit volumes also bonded to their support (default: the soft bodies in resting soft-soft contact)
        group |= {b for b in bodies if b in vols}
    if not group:
        return [], rep
    rigids, skipped = _rigid_surfaces(stage, root)
    rep.update(rigid_colliders=len(rigids), skipped_colliders=skipped)
    for a in sorted(group):
        A = vols[a]
        for r in rigids:
            if not near(A, r):
                continue
            c = contacts(A, r["V"], r["F"], r["n"])
            if c is not None:
                c.update(upper=a, lower=r["path"], area=A["area"][c["vtx"]])
                pairs[(a, r["path"], "rigid")] = c
    rep["soft_soft_pairs"] = len({tuple(sorted(k[:2])) for k in pairs if k[2] != "rigid"})
    rep["soft_rigid_pairs"] = sum(k[2] == "rigid" for k in pairs)
    # loads, top down: a body's vertical load over all its support rows by lumped vertex area
    order = sorted(group, key=lambda s: -vols[s]["P"][:, 2].mean())
    recv = {s: 0.0 for s in group}
    # the column of each pair: which bodies' weight (fraction of each) reaches the lower body through it -- the
    # runtime's momentum load reads the current support force from these bodies' motion (Newton on the column)
    col = {s: {s: 1.0} for s in group}
    for a in order:
        A = vols[a]
        mine = [v for v in pairs.values() if v["upper"] == a]
        tot_area = sum(float(v["area"].sum()) for v in mine)
        load = A["W"] * g / G + recv[a]
        A["load"] = load
        for v in mine:
            Vi = load * v["area"] / max(tot_area, 1e-30)
            v["N"] = Vi * np.abs(v["n"][:, 2])
            frac = float(v["area"].sum()) / max(tot_area, 1e-30)
            v["column"] = {j: f * frac for j, f in col[a].items()}
            if v["lower"] in recv:
                recv[v["lower"]] += float(Vi.sum())
                for j, f in v["column"].items():
                    col[v["lower"]][j] = col[v["lower"]].get(j, 0.0) + f
    # where each body rests (for the runtime's "still on the column" test): its own contact vertices on each lower
    # body ("on" rows; at most 64, spread over the rows)
    rests = {}
    for (a_, b_, kd), v in pairs.items():
        if kd == "soft_under":
            continue
        idx = np.asarray(v["vtx"], int)
        if len(idx) > 64:
            idx = idx[np.linspace(0, len(idx) - 1, 64).round().astype(int)]
        rests.setdefault(a_, []).append({"lower": b_, "vtx": [int(i) for i in idx]})
    descs = []
    rmap = {r["path"]: r for r in rigids}
    for (a, b, kind), c in pairs.items():
        A = vols[a]
        rel = "under" if kind == "soft_under" else "on"
        kind = "soft" if kind == "soft_under" else kind
        if kind not in kinds:  # loads are still carried through it (the support rows' N_i include it)
            continue
        mu = float(np.sqrt(A["mu"] * (vols[b]["mu"] if kind == "soft" else rmap[b]["mu"])))
        Fb = mu * c["N"]
        # one stiffness: the lightest row slips at the floor stretch, unless it is under a quarter of the median
        # row (then those lightest rows are left unbonded rather than making every bond very soft)
        k = max(float(Fb.min()), float(np.median(Fb)) * k_frac) / floor
        keep = Fb >= k * floor * (1 - 1e-6)
        vtx, Xv, q, nrm, gap = c["vtx"][keep], A["P"][c["vtx"][keep]], c["q"][keep], c["n"][keep], c["gap"][keep]
        # a row within bond_tol of the lower surface is bonded as built, where its vertex is (no pull); a row
        # farther off (the body has not settled onto it yet) is a candidate, anchored at the surface point under
        # it, and bonds when it comes to rest there (the runtime's re-stick rule)
        bonded = np.abs(gap) <= bond_tol
        X = np.where(bonded[:, None], Xv, q)
        name = f"friction__{a.rsplit('/', 1)[-1]}__{rel}__{b.rsplit('/', 1)[-1]}"
        path = f"{scope}/{name}/bonds"
        params = {"mode": "friction", "gravity_dir_built": [0.0, 0.0, -1.0], "mu_s": round(mu, 4), "stiffness_n_per_m": k, "floor_m": floor,
                  "rest_speed_mps": rest_speed, "pos_tol_m": bond_tol, "restick": True, "sheet": a,
                  "attachments": [path], "rows": int(keep.sum()), "bonds": int(bonded.sum()),
                  "rows_unbonded_light": int((~keep).sum()),
                  "normal_n": [round(float(x), 6) for x in c["N"][keep]],
                  "row_break_n": [round(float(x), 6) for x in Fb[keep]],
                  "load_n": round(float(vols[c["upper"]]["load"]), 4), "upper": c["upper"],
                  "light_rows_load_share": round(float(c["N"][~keep].sum() / max(c["N"].sum(), 1e-30)), 4),
                  "load": "momentum",
                  "column": [{"body": j, "share": round(float(f), 6), "rests_on": rests.get(j, [])}
                             for j, f in sorted(c["column"].items(), key=lambda kv: -kv[1]) if f > 1e-4]}
        if write:
            stage.DefinePrim(f"{scope}/{name}", "Xform")
            B = vols.get(b)
            if kind == "soft":
                tet = B["tet_of"][c["face"][keep]]
                uvw = tet_bary(X, B["P"][B["T"][tet]])
                att = stage.DefinePrim(path, "OmniPhysicsVtxTetAttachment")
                all_ref = {"rss:rowTetIndicesSrc1": (Sdf.ValueTypeNames.IntArray, [int(t) for t in tet]),
                           "rss:rowTetCoordsSrc1": (Sdf.ValueTypeNames.Float3Array, [Gf.Vec3f(*map(float, u)) for u in uvw])}
                phys = {"omniphysics:tetIndicesSrc1": (Sdf.ValueTypeNames.IntArray, [int(t) for t in tet[bonded]]),
                        "omniphysics:tetCoordsSrc1": (Sdf.ValueTypeNames.Float3Array, [Gf.Vec3f(*map(float, u)) for u in uvw[bonded]])}
                params["normals"] = [[round(float(x), 5) for x in v] for v in nrm]  # world, at export
                params["attach"] = "vtx_tet"
            else:
                body = stage.GetPrimAtPath(rmap[b]["body"])
                m = UsdGeom.Xformable(body).ComputeLocalToWorldTransform(0)
                M = np.array([[m[i][j] for j in range(4)] for i in range(4)])
                Mi = np.linalg.inv(M)
                loc = X @ Mi[:3, :3] + Mi[3, :3]
                att = stage.DefinePrim(path, "OmniPhysicsVtxXformAttachment")
                all_ref = {"rss:rowLocalPositionsSrc1": (Sdf.ValueTypeNames.Point3fArray, [Gf.Vec3f(*map(float, p)) for p in loc])}
                phys = {"omniphysics:localPositionsSrc1": (Sdf.ValueTypeNames.Point3fArray, [Gf.Vec3f(*map(float, p)) for p in loc[bonded]])}
                R = M[:3, :3] / np.linalg.norm(M[:3, :3], axis=1, keepdims=True)
                params["normals"] = [[round(float(x), 5) for x in v] for v in (nrm @ R.T)]  # body frame
                params["attach"] = "vtx_xform"
                b = rmap[b]["body"]
            att.CreateRelationship("omniphysics:src0").SetTargets([Sdf.Path(a)])
            att.CreateRelationship("omniphysics:src1").SetTargets([Sdf.Path(b)])
            att.CreateAttribute("omniphysics:vtxIndicesSrc0", Sdf.ValueTypeNames.IntArray).Set([int(v) for v in vtx[bonded]])
            for kk, (tp, val) in phys.items():
                att.CreateAttribute(kk, tp).Set(val)
            # every row (bonded or candidate), in the descriptor's row order, for the runtime
            att.CreateAttribute("rss:rowVtxIndicesSrc0", Sdf.ValueTypeNames.IntArray).Set([int(v) for v in vtx])
            att.CreateAttribute("rss:rowBonded", Sdf.ValueTypeNames.BoolArray).Set([bool(x) for x in bonded])
            for kk, (tp, val) in all_ref.items():
                att.CreateAttribute(kk, tp).Set(val)
            att.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool).Set(bool(bonded.any()))
            att.CreateAttribute("omniphysics:stiffness", Sdf.ValueTypeNames.Float).Set(float(k))
        else:
            b = rmap[b]["body"] if kind == "rigid" else b
        d = {"schema": "rss-mechanism/1", "name": name, "type": "stick", "bodies": [a, b],
             "initial_state": "stuck" if bonded.any() else "slipping",
             "states": {"stuck": {"joints": []}, "slipping": {"joints": []}},
             "break": {"force": None, "torque": None, "from_state": "stuck", "to_state": "slipping"},
             "triggers": {}, "params": params}
        if write:
            stage.GetPrimAtPath(f"{scope}/{name}").SetCustomDataByKey("rss:mechanism", json.dumps(d))
        descs.append(d)
        rep["pairs"].append({"name": name, "kind": kind, "rows": int(keep.sum()), "bonded": int(bonded.sum()),
                             "light": int((~keep).sum()), "mu": round(mu, 3), "k": round(k, 2),
                             "N_sum": round(float(c["N"].sum()), 4), "light_share": params["light_rows_load_share"]})
    rep["skipped_colliders"] = len(skipped)
    return descs, rep
