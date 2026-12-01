#!/usr/bin/env python3
"""l1_precheck.py -- static Level-1 precheck (no physics): put the scene in its goal state exactly as level1.py does
(level1.apply_goal on a pxr stage), then report, per item, PASS / FLAG / INFO:

  (A) GOAL CLEARANCE  pairs of colliding things that OVERLAP at the goal (deeper than --pen-mm), using the exported
                      collision geometry (cube/sphere/capsule/cylinder/plane exact, convexHull meshes as their hull,
                      other meshes as their surface + winding-number inside test), honouring what PhysX honours
                      (same body, enabled joints without collisionEnabled, FilteredPairs, collision groups, articulation
                      self-collision off, static-static / kinematic-static). Film / deformable points inside rigid
                      colliders. Pairs closer than max(1 mm, contact offsets) are counted as TOUCH (info only).
  (B) CHECK SANITY    every success check measured on the goal with the live grader (doab_eval.Scene.measure, poses
                      from USD): FAIL_ON_GOAL / UNMEASURABLE flags.
                      Satisfiability: distance checks whose threshold is below the smallest origin distance the two
                      things' collision hulls allow (UNSAT_DISTANCE); containment of a thing wider / bigger than its
                      container (UNSAT_FIT); several things that must all be in one container / near one thing but
                      cannot all fit (UNSAT_GROUP, translation search over the convex hulls).
                      Negative goal: per check, the checked thing moved out by 2x the threshold (distance / height:
                      2x value; containment: out of the target; angle: rotated 2x) -- a check still passing is
                      INSENSITIVE (the static evaluation cannot tell the goal from the negative).
  (C) report on stdout + --json; exit 0 = no FLAG, 1 = FLAG(s), 2 = error.

    <python with pxr + numpy + scipy> l1_precheck.py --bundle <isaac dir> --twin <twin dir> --goal goal.json
        [--toolkit DIR (level1.py + doab_eval.py; default ~/rss/isaac_doab)] [--json out.json] [--pen-mm 1]
        [--no-negative] [--no-clearance]

Static: the goal poses are what level1 WRITES before PhysX attaches (no settle, no depenetration). A flag is a
reason to look, not a verdict: L1 may still pass (PhysX pushes a 1-2 mm overlap apart) or fail for dynamic reasons
this tool does not see (instability, joint breaks, drift).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
import traceback
from pathlib import Path

import numpy as np

VERSION = "l1_precheck 0.7 (f7c 2026-11-18)"
MAX_SAMPLES = 2500
WIND_GATE = 0.02
STATIC_SKIP = ("speed", "angular_speed", "velocity", "stable", "still", "motion")


def _patch_usd():
    """usd-core (no Omni/PhysX plugins) drops unregistered API schemas from Prim.GetAppliedSchemas(), so doab_eval would
    not see OmniPhysicsDeformableBodyAPI & co. (deformables read as static meshes). Return the composed apiSchemas
    list op as well -- exactly what Kit's USD reports."""
    from pxr import Usd

    if getattr(Usd.Prim, "_l1pc_patched", False):
        return
    orig = Usd.Prim.GetAppliedSchemas

    def applied(self):
        out = list(orig(self))
        md = self.GetMetadata("apiSchemas")
        if md:
            for t in md.ApplyOperations([]):
                if t not in out:
                    out.append(t)
        return out
    Usd.Prim.GetAppliedSchemas = applied
    Usd.Prim._l1pc_patched = True


# --------------------------------------------------------------------------------------------- geometry
def _decomp(m):
    """doab_eval.gf_to_np matrix (column-vector convention: world = A @ x + t) -> (R with rows = the local axes in
    world, scale per local axis, t)."""
    M = np.asarray(m, float)
    A = M[:3, :3]
    s = np.linalg.norm(A, axis=0)
    s[s == 0] = 1.0
    return (A / s[None, :]).T, s, M[:3, 3].copy()


def _fib(n):
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    th = math.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1)


DIRS = _fib(400)


class Shape:
    """One collider in world: sdf(X) (<0 inside), samples (surface points), hull points (for support functions)."""

    def __init__(self, path, owner, kind, **kw):
        self.path, self.owner, self.kind = path, owner, kind
        self.__dict__.update(kw)
        self._samples = None

    # local frame helpers (R rows = axes, origin t; metric local coords)
    def _loc(self, X):
        return (np.asarray(X, float) - self.t) @ self.R.T

    def sdf(self, X):
        X = np.atleast_2d(X)
        k = self.kind
        if k == "plane":
            return (X - self.p0) @ self.n
        if k == "sphere":
            return np.linalg.norm(X - self.t, axis=1) - self.r
        L = self._loc(X)
        if k == "box":
            q = np.abs(L) - self.h
            return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0)
        if k in ("capsule", "cylinder"):
            ax = self.axis
            z = L[:, ax]
            rr = np.linalg.norm(np.delete(L, ax, axis=1), axis=1)
            if k == "capsule":
                zc = np.clip(z, -self.hh, self.hh)
                return np.sqrt(rr ** 2 + (z - zc) ** 2) - self.r
            d = np.stack([rr - self.r, np.abs(z) - self.hh], 1)
            return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(axis=1), 0)
        if k == "hull":
            return (X @ self.eqA.T + self.eqb).max(axis=1)
        if k == "trimesh":
            from scipy.spatial import cKDTree
            if not hasattr(self, "_tree"):
                self._tree = cKDTree(self.surf)
            d, _ = self._tree.query(X)
            if self.closed:
                # winding number only where it can matter: inside the mesh box and within WIND_GATE of its surface
                # (an intruder deeper than that still has surface samples within it)
                lo, hi = self.V.min(0), self.V.max(0)
                m = (d < WIND_GATE) & np.all((X >= lo) & (X <= hi), axis=1)
                if m.any():
                    inside = np.zeros(len(X), bool)
                    inside[m] = _winding(X[m], self.V, self.F) > 0.5
                    d = np.where(inside, -d, d)
            return d
        raise ValueError(k)

    def samples(self):
        if self._samples is not None:
            return self._samples
        k = self.kind
        if k == "plane":
            S = np.zeros((0, 3))
        elif k == "sphere":
            S = self.t + DIRS * self.r
        elif k == "box":
            g = [np.linspace(-h, h, max(2, min(25, int(2 * h / 0.004) + 2))) for h in self.h]
            pts = []
            for ax in range(3):
                o = [a for a in range(3) if a != ax]
                A, B = np.meshgrid(g[o[0]], g[o[1]], indexing="ij")
                for sgn in (-1, 1):
                    P = np.zeros((A.size, 3))
                    P[:, o[0]], P[:, o[1]], P[:, ax] = A.ravel(), B.ravel(), sgn * self.h[ax]
                    pts.append(P)
            S = np.concatenate(pts) @ self.R + self.t
        elif k in ("capsule", "cylinder"):
            nz = max(2, min(30, int(2 * self.hh / 0.004) + 2))
            na = max(8, min(48, int(2 * math.pi * self.r / 0.004)))
            a = np.linspace(0, 2 * math.pi, na, endpoint=False)
            zz = np.linspace(-self.hh, self.hh, nz)
            A, Z = np.meshgrid(a, zz, indexing="ij")
            o = [i for i in range(3) if i != self.axis]
            P = np.zeros((A.size, 3))
            P[:, o[0]], P[:, o[1]], P[:, self.axis] = self.r * np.cos(A.ravel()), self.r * np.sin(A.ravel()), Z.ravel()
            caps = []
            for sgn in (-1, 1):
                if self.kind == "capsule":
                    D = DIRS[DIRS[:, 2] * sgn >= 0][::3]
                    C = np.zeros((len(D), 3))
                    C[:, o[0]], C[:, o[1]], C[:, self.axis] = D[:, 0] * self.r, D[:, 1] * self.r, sgn * self.hh + D[:, 2] * self.r
                else:
                    rr = np.linspace(0, self.r, 4)
                    R_, A_ = np.meshgrid(rr, a, indexing="ij")
                    C = np.zeros((R_.size, 3))
                    C[:, o[0]], C[:, o[1]], C[:, self.axis] = R_.ravel() * np.cos(A_.ravel()), R_.ravel() * np.sin(A_.ravel()), sgn * self.hh
                caps.append(C)
            S = np.concatenate([P] + caps) @ self.R + self.t
        else:  # hull / trimesh: vertices + area-weighted face samples
            S = self.surf
        if len(S) > MAX_SAMPLES:
            S = S[np.random.default_rng(0).choice(len(S), MAX_SAMPLES, replace=False)]
        self._samples = S
        return S

    def hull_pts(self):
        if self.kind == "plane":
            return None
        if self.kind in ("hull", "trimesh"):
            return self.V
        return self.samples()


def _winding(X, V, F, chunk=4000):
    """Generalized winding number of points X w.r.t. a triangle mesh (V, F)."""
    out = np.zeros(len(X))
    A0, B0, C0 = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    for i in range(0, len(X), max(1, chunk * 2000 // max(1, len(F)))):
        x = X[i:i + max(1, chunk * 2000 // max(1, len(F)))]
        a, b, c = A0[None] - x[:, None], B0[None] - x[:, None], C0[None] - x[:, None]
        la, lb, lc = (np.linalg.norm(v, axis=2) for v in (a, b, c))
        det = np.einsum("ijk,ijk->ij", a, np.cross(b, c))
        den = la * lb * lc + np.einsum("ijk,ijk->ij", a, b) * lc + np.einsum("ijk,ijk->ij", b, c) * la + \
            np.einsum("ijk,ijk->ij", c, a) * lb
        out[i:i + len(x)] = np.abs(np.arctan2(det, den).sum(axis=1) / (2 * math.pi))
    return out


def _tri_surface(V, F, spacing=0.004, cap=MAX_SAMPLES):
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(B - A, C - A), axis=1)
    n = int(min(cap, max(len(F), area.sum() / spacing ** 2)))
    rng = np.random.default_rng(1)
    if area.sum() <= 0:
        return V
    idx = rng.choice(len(F), n, p=area / area.sum())
    u, v = rng.random(n), rng.random(n)
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    P = A[idx] + u[:, None] * (B[idx] - A[idx]) + v[:, None] * (C[idx] - A[idx])
    return np.concatenate([V, P])


def _closed(F):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    _, cnt = np.unique(e, axis=0, return_counts=True)
    return bool(len(cnt)) and bool(np.all(cnt == 2))


def _triangulate(counts, idx):
    F, k = [], 0
    for c in counts:
        for j in range(1, c - 1):
            F.append((idx[k], idx[k + j], idx[k + j + 1]))
        k += c
    return np.asarray(F, int).reshape(-1, 3)


def build_shape(prim, owner, gf_to_np):
    from pxr import UsdGeom

    path = str(prim.GetPath())
    m = gf_to_np(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0))
    R, s, t = _decomp(m)
    tn = prim.GetTypeName()
    axis_of = {"X": 0, "Y": 1, "Z": 2}
    if tn == "Cube":
        size = float(prim.GetAttribute("size").Get() or 2.0)
        return Shape(path, owner, "box", R=R, t=t, h=0.5 * size * s)
    if tn == "Sphere":
        r = float(prim.GetAttribute("radius").Get() or 1.0)
        return Shape(path, owner, "sphere", R=R, t=t, r=r * float(s.max()))
    if tn in ("Capsule", "Cylinder"):
        ax = axis_of.get(str(prim.GetAttribute("axis").Get() or "Z"), 2)
        r = float(prim.GetAttribute("radius").Get() or 0.5)
        hgt = float(prim.GetAttribute("height").Get() or 1.0)
        rs = float(np.delete(s, ax).max())
        return Shape(path, owner, tn.lower(), R=R, t=t, axis=ax, r=r * rs, hh=0.5 * hgt * s[ax])
    if tn == "Plane":
        ax = axis_of.get(str(prim.GetAttribute("axis").Get() or "Z"), 2)
        return Shape(path, owner, "plane", R=R, t=t, p0=t, n=R[ax])
    if tn == "Mesh":
        P = prim.GetAttribute("points").Get()
        if P is None or len(P) == 0:
            return None
        V = np.asarray(P, float).reshape(-1, 3) @ np.asarray(m, float)[:3, :3].T + t
        ap = prim.GetAttribute("physics:approximation")
        approx = str(ap.Get()) if ap and ap.Get() else "none"
        cnt, idx = prim.GetAttribute("faceVertexCounts").Get(), prim.GetAttribute("faceVertexIndices").Get()
        F = _triangulate(list(cnt or []), list(idx or []))
        if approx == "boundingSphere":
            c = V.mean(0)
            return Shape(path, owner, "sphere", R=np.eye(3), t=c, r=float(np.linalg.norm(V - c, axis=1).max()))
        if approx == "boundingCube":
            L = (V - t) @ R.T
            lo, hi = L.min(0), L.max(0)
            return Shape(path, owner, "box", R=R, t=t + ((lo + hi) / 2) @ R, h=(hi - lo) / 2)
        if approx == "convexHull" or (owner is not None and not owner.startswith("STATIC:") and approx == "none") or len(F) == 0:
            from scipy.spatial import ConvexHull
            try:
                h = ConvexHull(V)
                Vh = V[h.vertices]
                surf = _tri_surface(V, h.simplices)
                return Shape(path, owner, "hull", R=R, t=t, eqA=h.equations[:, :3], eqb=h.equations[:, 3], V=Vh,
                             surf=surf, approx=approx)
            except Exception:  # noqa: BLE001 - flat / degenerate: surface only
                return Shape(path, owner, "trimesh", R=R, t=t, V=V, F=F, surf=_tri_surface(V, F) if len(F) else V,
                             closed=False, approx=approx)
        return Shape(path, owner, "trimesh", R=R, t=t, V=V, F=F, surf=_tri_surface(V, F), closed=_closed(F),
                     approx=approx)
    return None


def support(P, dirs=DIRS):
    return (P @ dirs.T).max(axis=0)


def _hull_verts(P):
    from scipy.spatial import ConvexHull
    P = np.asarray(P, float)
    try:
        return P[ConvexHull(P).vertices]
    except Exception:  # noqa: BLE001  (flat / degenerate sets)
        return P


def min_support_sum(P, Q, cap=250000):
    """min over unit n of support(P, n) + support(Q, -n), exact (v0.5).

    = distance from the origin to the boundary of the Minkowski set P (+) (-Q) when the origin is inside it, which is
    attained at a facet normal of that hull. Sampled directions (DIRS) only give an upper bound, and for long flat
    things the bound is far off (898c69ae wallet: 43.9 mm sampled vs 32.9 mm true thinnest width). Falls back to the
    sampled bound when the origin is outside the set or the hull fails."""
    from scipy.spatial import ConvexHull
    samp = float((support(P, DIRS) + support(Q, -DIRS)).min())
    A, B = _hull_verts(P), _hull_verts(Q)
    if len(A) * len(B) > cap:
        return samp
    K = (A[:, None, :] - B[None, :, :]).reshape(-1, 3)
    try:
        h = ConvexHull(K)
    except Exception:  # noqa: BLE001
        return samp
    off = -h.equations[:, 3]  # n . x <= off for all x in K
    if off.min() < 0:
        return samp  # origin outside: the sampled bound is negative or small anyway
    return float(min(samp, off.min()))


def min_width(P):
    """Exact thinnest width of the convex hull of P (v0.5)."""
    return min_support_sum(P, P)


# --------------------------------------------------------------------------------------------- the precheck
class Precheck:
    def __init__(self, a):
        self.a = a
        tk = Path(a.toolkit).expanduser().resolve()
        _patch_usd()
        sys.path.insert(0, str(tk))
        import doab_eval as de  # noqa: E402
        import level1 as l1  # noqa: E402
        self.de, self.l1 = de, l1
        self.items = []  # {section, item, status, detail}
        self.meta = {"version": VERSION, "toolkit": str(tk),
                     "md5": {f: hashlib.md5((tk / f).read_bytes()).hexdigest()[:8] for f in ("level1.py", "doab_eval.py")}}

    def add(self, section, item, status, **detail):
        self.items.append({"section": section, "item": item, "status": status, **detail})

    # ---------------------------------------------------------------- load + goal
    def load(self):
        from pxr import Usd

        de, l1, a = self.de, self.l1, self.a
        self.bundle, self.twin = Path(a.bundle).resolve(), Path(a.twin).resolve()
        self.manifest = json.loads((self.bundle / "manifest.json").read_text())
        task = json.loads((self.twin / "task.json").read_text())
        self.checks = (task.get("success") or {}).get("checks") or []
        self.info = de.load_twin_info(self.twin, bundle=self.bundle)
        if self.info.get("pose_map_error"):
            self.meta["pose_map_error"] = str(self.info["pose_map_error"])[:300]
            if self.a.goal != "-":
                self.add("goal", "name map", "INFO", why="twin pose map unavailable (names resolved by prim name / "
                         "aliases only, as level1 would with the same cache): " + str(self.info["pose_map_error"])[:200])
        self.goal = json.loads(Path(a.goal).read_text()) if a.goal != "-" else {}
        self.goal["_dir"] = str(Path(a.goal).resolve().parent) if a.goal != "-" else "."
        sp = str(self.bundle / self.manifest["stage"])
        if getattr(a, "_fresh_layer", False):
            # the START pass: an independent copy of the root layer. Usd.Stage.Open would return the SAME in-memory
            # layer that apply_goal already edited (Sdf layer registry), so 'start' would read the goal poses (v0.5 bug).
            from pxr import Sdf
            self.stage = Usd.Stage.Open(Sdf.Layer.OpenAsAnonymous(sp))
        else:
            self.stage = Usd.Stage.Open(sp)
        pre = de.Scene(self.bundle, self.twin, self.stage, twin_info=self.info, physx=None, manifest=self.manifest)
        self.pre = pre
        self.goal_log = l1.apply_goal(self.stage, self.manifest, self.goal, pre)
        errs = list(self.goal_log.get("errors") or [])
        for e in errs:
            self.add("goal", "apply_goal", "FLAG", why=str(e)[:300])
        self.sc = self.scene()

    def scene(self):
        sc = self.de.Scene(self.bundle, self.twin, self.stage, twin_info=self.info, physx=None, manifest=self.manifest)
        sc.deform_ref = self.pre.deform_ref
        sc.goal_shape_written = getattr(self.pre, "goal_shape_written", {})
        sc.deform_ref_pose = getattr(self.pre, "deform_ref_pose", {})
        sc._goal_posed = getattr(self.pre, "_goal_posed", set())
        return sc

    # ---------------------------------------------------------------- (A) clearance
    def _collision_world(self):
        from pxr import UsdGeom, UsdPhysics

        st, sc = self.stage, self.sc
        rigid = set(sc.rigid)
        kin = set()
        for b in rigid:
            ka = st.GetPrimAtPath(b).GetAttribute("physics:kinematicEnabled")
            if ka and ka.Get():
                kin.add(b)
        self.kin = kin
        shapes = []
        deform_roots = set(sc.deformables) | set(sc.deformables.values())
        for c in sc.colliders:
            prim = st.GetPrimAtPath(c)
            ce = prim.GetAttribute("physics:collisionEnabled")
            if ce and ce.HasAuthoredValue() and not ce.Get():
                continue
            if not UsdGeom.Imageable(prim).ComputeVisibility() and False:
                continue
            if any(c == d or c.startswith(d + "/") or d.startswith(c + "/") for d in deform_roots):
                continue  # a deformable's own collision mesh: handled as points (deformable_clearance)
            owner = c
            while owner and owner not in rigid:
                owner = owner.rsplit("/", 1)[0]
            owner = owner or ("STATIC:" + c)
            try:
                sh = build_shape(prim, owner, self.de.gf_to_np)
            except Exception as exc:  # noqa: BLE001
                self.add("A", c, "INFO", why=f"collider not read: {type(exc).__name__}: {exc}")
                continue
            if sh is None:
                continue
            co = prim.GetAttribute("physxCollision:contactOffset")
            ro = prim.GetAttribute("physxCollision:restOffset")
            sh.co = float(co.Get()) if co and co.Get() is not None and float(co.Get()) >= 0 else 0.0
            sh.ro = float(ro.Get()) if ro and ro.Get() is not None and abs(float(ro.Get())) < 1 else 0.0
            shapes.append(sh)
        self.shapes = shapes
        # pairs PhysX does not collide
        excl = set()

        def anc_body(p):
            p = str(p)
            while p and p not in rigid:
                p = p.rsplit("/", 1)[0]
            return p or None

        for p in st.Traverse():
            if p.IsA(UsdPhysics.Joint):
                j = UsdPhysics.Joint(p)
                en = j.GetJointEnabledAttr().Get()
                if en is False:
                    continue
                ce = j.GetCollisionEnabledAttr().Get()
                if ce:
                    continue
                b0, b1 = j.GetBody0Rel().GetTargets(), j.GetBody1Rel().GetTargets()
                if b0 and b1:
                    x, y = anc_body(b0[0]) or str(b0[0]), anc_body(b1[0]) or str(b1[0])
                    excl.add(frozenset((x, y)))
            if p.HasAPI(UsdPhysics.FilteredPairsAPI):
                for tgt in UsdPhysics.FilteredPairsAPI(p).GetFilteredPairsRel().GetTargets():
                    excl.add(frozenset((("F", str(p.GetPath())), ("F", str(tgt)))))
            if p.HasAPI(UsdPhysics.ArticulationRootAPI):
                sc_ = p.GetAttribute("physxArticulation:enabledSelfCollisions")
                if sc_ and sc_.Get() is False:
                    links = [b for b in rigid if b == str(p.GetPath()) or b.startswith(str(p.GetPath()) + "/")]
                    if not links:  # root on a parent xform without a body under it: links by joint graph (skip)
                        pass
                    self._art_groups = getattr(self, "_art_groups", []) + [set(links)]
        self.excl = excl
        self.filtered = [tuple(x[1] for x in e) for e in excl if all(isinstance(v, tuple) for v in e)]
        # collision groups
        self.cg_of, self.cg_filt = {}, set()
        try:
            groups = [p for p in st.Traverse() if p.IsA(UsdPhysics.CollisionGroup)]
            for g in groups:
                cg = UsdPhysics.CollisionGroup(g)
                q = cg.GetCollidersCollectionAPI().ComputeMembershipQuery()
                gp = str(g.GetPath())
                for sh in shapes:
                    if q.IsPathIncluded(st.GetPrimAtPath(sh.path).GetPath()):
                        self.cg_of.setdefault(sh.path, set()).add(gp)
                for fg in cg.GetFilteredGroupsRel().GetTargets():
                    self.cg_filt.add(frozenset((gp, str(fg))))
                ic = g.GetAttribute("physics:invertFilteredGroups")
                if ic and ic.Get():
                    self.add("A", gp, "INFO", why="invertFilteredGroups not modelled")
        except Exception as exc:  # noqa: BLE001
            self.add("A", "collision_groups", "INFO", why=f"not read: {exc}")

    @staticmethod
    def _anc(p):
        out = []
        p = str(p).replace("STATIC:", "")
        while p and p != "/" and "/" in p:
            out.append(p)
            p = p.rsplit("/", 1)[0]
        return out

    def _filtered(self, pa, pb):
        """FilteredPairs between two prim paths (either direction, on any ancestor of either)."""
        if not hasattr(self, "_fmap"):
            self._fmap = {}
            for x, y in self.filtered:
                self._fmap.setdefault(x, set()).add(y)
                self._fmap.setdefault(y, set()).add(x)
        fm = self._fmap
        if not fm:
            return False
        ab = self._anc(pb)
        for x in self._anc(pa):
            t = fm.get(x)
            if t and any(y in t for y in ab):
                return True
        return False

    def _skip(self, A, B):
        oa, ob = A.owner, B.owner
        if oa == ob:
            return "same body"
        sa, sb = oa.startswith("STATIC:"), ob.startswith("STATIC:")
        if (sa or oa in self.kin) and (sb or ob in self.kin):
            return "static/kinematic pair"
        if frozenset((oa, ob)) in self.excl:
            return "joint"
        for g in getattr(self, "_art_groups", []):
            if oa in g and ob in g:
                return "articulation self-collision off"
        if self._filtered(A.path, B.path):
            return "filtered"
        ga, gb = self.cg_of.get(A.path, set()), self.cg_of.get(B.path, set())
        if any(frozenset((x, y)) in self.cg_filt for x in ga for y in gb):
            return "collision group"
        return None

    def _label(self, p):
        p = p.replace("STATIC:", "")
        return p

    def clearance(self, compare=True):

        self._collision_world()
        pen = self.a.pen_mm / 1000.0
        shapes = [s for s in self.shapes if s.kind != "plane"]
        planes = [s for s in self.shapes if s.kind == "plane"]
        boxes = []
        for s in shapes:
            S = s.samples()
            lo, hi = S.min(0), S.max(0)
            boxes.append((lo, hi))
        n = len(shapes)
        LO = np.array([b[0] for b in boxes]).reshape(-1, 3) - 0.0015
        HI = np.array([b[1] for b in boxes]).reshape(-1, 3) + 0.0015
        order = np.argsort(LO[:, 0])
        LOs, HIs = LO[order], HI[order]
        cand = []
        for k in range(n):  # sort-and-sweep on x, then y/z box overlap
            end = np.searchsorted(LOs[:, 0], HIs[k, 0], side="right")
            js = np.arange(k + 1, end)
            if len(js):
                ok = np.all((LOs[js, 1:] <= HIs[k, 1:]) & (LOs[k, 1:] <= HIs[js, 1:]), axis=1)
                cand += [(int(order[k]), int(order[j])) for j in js[ok]]
        pairs = {}
        n_tested = 0
        for i, j in cand:
            if True:
                A, B = shapes[i], shapes[j]
                (la, ha), (lb, hb) = boxes[i], boxes[j]
                clr = max(0.001, A.co + B.co)
                if np.any(la > hb + clr) or np.any(lb > ha + clr):
                    continue
                if self._skip(A, B):
                    continue
                n_tested += 1
                dab = float(B.sdf(A.samples()).min()) if len(A.samples()) else 9.0
                dba = float(A.sdf(B.samples()).min()) if len(B.samples()) else 9.0
                d = min(dab, dba)
                key = tuple(sorted((A.owner, B.owner)))
                if key not in pairs or d < pairs[key]["d"]:
                    pairs[key] = {"d": d, "shapes": (A.path, B.path), "clr": clr,
                                  "approx": [getattr(A, "approx", A.kind), getattr(B, "approx", B.kind)]}
        for P in planes:  # ground planes: everything dynamic must be above
            for s in shapes:
                if self._skip(P, s):
                    continue
                d = float(P.sdf(s.samples()).min()) if len(s.samples()) else 9.0
                key = tuple(sorted((P.owner, s.owner)))
                if d < 0.01 and (key not in pairs or d < pairs[key]["d"]):
                    pairs[key] = {"d": d, "shapes": (P.path, s.path), "clr": max(0.001, P.co + s.co), "approx": ["plane", s.kind]}
        n_over, n_touch, n_bg = 0, 0, 0
        inv = self._involved()
        for (oa, ob), v in sorted(pairs.items(), key=lambda kv: kv[1]["d"]):
            if v["d"] < -pen:
                bk = self._benign_overlap(oa, ob) if (self._is_involved(oa, inv) or self._is_involved(ob, inv)) else None
                if bk:
                    n_bg += 1
                    self.add("A", f"{self._label(oa)} <-> {self._label(ob)}", "INFO", kind="OVERLAP_" + bk[0],
                             depth_mm=round(-v["d"] * 1000, 2), shapes=v["shapes"], why=bk[1])
                elif self._is_involved(oa, inv) or self._is_involved(ob, inv):
                    n_over += 1
                    self.add("A", f"{self._label(oa)} <-> {self._label(ob)}", "FLAG", kind="OVERLAP",
                             depth_mm=round(-v["d"] * 1000, 2), shapes=v["shapes"], approx=v["approx"])
                else:
                    n_bg += 1
                    self.add("A", f"{self._label(oa)} <-> {self._label(ob)}", "INFO", kind="OVERLAP_BACKGROUND",
                             depth_mm=round(-v["d"] * 1000, 2), why="neither side is placed by the goal or checked")
            elif v["d"] < v["clr"]:
                n_touch += 1
        self.meta["clearance"] = {"colliders": len(self.shapes), "pairs_tested": n_tested, "overlap": n_over,
                                  "overlap_background": n_bg,
                                  "touch": n_touch, "pen_mm": self.a.pen_mm}
        self.deformable_clearance(self.a.film_pen_mm / 1000.0)
        if compare and self.goal:
            self.compare_start()

    # ---- v0.7: overlaps that are not goal defects (INFO) -------------------------------------------------------
    def _robot_roots(self):
        """Articulation roots that are the ROBOT (their links carry the manifest's joint_targets), not articulated assets."""
        if hasattr(self, "_rroots"):
            return self._rroots
        comps = set()
        for k in (self.manifest.get("joint_targets") or {}):
            comps |= set(str(k).split("/"))
        roots = set()
        for r in (self.manifest.get("articulations") or []):
            r = str(r)
            for b in self.sc.rigid:
                if (b == r or b.startswith(r + "/")) and b.rsplit("/", 1)[-1] in comps:
                    roots.add(r)
                    break
        self._rroots = roots
        return roots

    def _is_robot(self, path):
        p = str(path).replace("STATIC:", "")
        return any(p == r or p.startswith(r + "/") for r in self._robot_roots())

    def _rod_of(self, path):
        p = str(path).replace("STATIC:", "")
        for name, r in (self.manifest.get("rods") or {}).items():
            rp = str((r or {}).get("path") or "")
            if rp and (p == rp or p.startswith(rp + "/")):
                return name
        return None

    def _rod_hosts(self, rod):
        """Bodies a twin rod is attached to: rss.rod(..., attach=((end, body), ...)) in the twin scene.py."""
        if not hasattr(self, "_rhosts"):
            self._rhosts = {}
            try:
                txt = (self.twin / "scene.py").read_text()
            except Exception:  # noqa: BLE001
                txt = ""
            import re
            for name in (self.manifest.get("rods") or {}):
                hs = set()
                for m in re.finditer(r"[\"']" + re.escape(name) + r"[\"']", txt):
                    seg = txt[m.end(): m.end() + 1500]
                    nxt = re.search(r"\n\S", seg)  # stop at the next top-level statement
                    seg = seg[: nxt.start()] if nxt else seg
                    am = re.search(r"attach\s*=\s*\((.*?)\)\s*\)", seg, re.S)
                    if am:
                        hs |= set(re.findall(r"[\"']([^\"']+)[\"']", am.group(1))) - {"start", "end"}
                paths = set()
                for h in hs:
                    try:
                        paths |= set(self.sc.parts_of(h))
                    except Exception:  # noqa: BLE001
                        pass
                    paths |= {b for b in self.sc.rigid if b.rsplit("/", 1)[-1] == h}
                self._rhosts[name] = paths
        return self._rhosts.get(rod, set())

    def _posed(self):
        if not hasattr(self, "_posedset"):
            ps = set(getattr(self.pre, "_goal_posed", set()) or set())
            for v in ((self.goal_log or {}).get("poses") or {}).values():
                if isinstance(v, str) and v.startswith("/"):
                    ps.add(v.split(" ")[0])
            for n in (self.goal.get("poses") or {}):
                try:
                    ps |= set(self.sc.parts_of(n))
                except Exception:  # noqa: BLE001
                    pass
            self._posedset = ps
        return self._posedset

    def _benign_overlap(self, oa, ob):
        """(kind, why) for overlaps that are not goal defects, else None:
        ROBOT: one side is a robot link (an object held in / touching the gripper at the goal; L1 does not pose the robot
        from the goal, and the grasp contact is the robot's, not the layout's).
        ROD_HOST: a rod segment vs the body the twin attaches that rod to (attach= in scene.py).
        ROD_SUPPORT: a rod segment vs a static/kinematic body or a body the goal does not place (desk, floor): the goal
        places a flexible rod as ONE rigid pose of its exported chain, so its capsules conform on the support in L1."""
        if self._is_robot(oa) or self._is_robot(ob):
            return ("ROBOT", "one side is a robot link (held/grasp contact at goal)")
        for r, other in ((self._rod_of(oa), ob), (self._rod_of(ob), oa)):
            if not r or self._rod_of(other) == r:
                continue
            o = str(other).replace("STATIC:", "")
            if self._is_involved(o, self._rod_hosts(r)):
                return ("ROD_HOST", f"rod {r} vs its attach host (twin attach=)")
            if str(other).startswith("STATIC:") or o in self.kin or not self._is_involved(o, self._posed()):
                return ("ROD_SUPPORT", f"rod {r} (flexible, placed as one rigid pose) vs a support the goal does not place")
        return None

    def _involved(self):
        """Prim paths the goal places or the checks name (their bodies / deformables): overlaps elsewhere are the
        exported scene's own state (background), reported as INFO."""
        if hasattr(self, "_inv"):
            return self._inv
        sc, inv = self.sc, set()
        inv |= set(getattr(self.pre, "_goal_posed", set()) or set())
        gl = self.goal_log or {}
        for v in (gl.get("poses") or {}).values():
            if isinstance(v, str) and v.startswith("/"):
                inv.add(v.split(" ")[0])
        for j in (gl.get("joints") or {}).values():
            if isinstance(j, dict):
                inv |= set(j.get("moved") or [])
        names = set((self.goal.get("poses") or {})) | set((self.goal.get("deformable_points") or {}))
        for c in self.checks:
            for k in ("a", "b"):
                x = (c.get("args") or {}).get(k)
                if isinstance(x, str):
                    names.add(x)
        for n in names:
            try:
                for p in sc.parts_of(n):
                    inv.add(p)
                d = sc._deformable_or_none(n)
                if d:
                    inv.add(d)
            except Exception:  # noqa: BLE001
                pass
        self._inv = inv
        return inv

    def _is_involved(self, path, inv):
        p = str(path).replace("STATIC:", "")
        return any(p == x or p.startswith(x + "/") or x.startswith(p + "/") for x in inv)

    def compare_start(self):
        """Overlaps already in the exported START state (same pair, >= 80 % of the depth) are the asset's / export's
        own (e.g. a case's inner sleeve inside its rim): downgraded to INFO OVERLAP_AT_START. Only goal-made ones stay FLAG."""
        import copy
        b = copy.copy(self.a)
        b.goal = "-"
        b._fresh_layer = True
        st = Precheck(b)
        st.load()
        st._inv = self._involved()
        st.clearance(compare=False)
        start = {}
        for x in st.items:
            if x["section"] == "A" and "depth_mm" in x:
                start[x["item"]] = max(start.get(x["item"], 0.0), float(x["depth_mm"]))
        n = 0
        for x in self.items:
            if x["section"] == "A" and x["status"] == "FLAG" and "depth_mm" in x:
                d0 = start.get(x["item"])
                if d0 is not None and d0 >= 0.8 * float(x["depth_mm"]):
                    x["status"], x["kind"], x["start_depth_mm"] = "INFO", x["kind"] + "_AT_START", d0
                    n += 1
                    k = "film_in_rigid" if "points in" in x["item"] else "overlap"
                    self.meta["clearance"][k] = self.meta["clearance"].get(k, 1) - 1
        self.meta.setdefault("clearance", {})["same_at_start"] = n

    def deformable_clearance(self, pen):
        sc = self.sc
        from pxr import UsdPhysics

        rigid_shapes = [s for s in self.shapes if s.kind != "plane"]
        boxes = [(s.samples().min(0), s.samples().max(0)) if len(s.samples()) else (np.full(3, 9e9), np.full(3, -9e9))
                 for s in rigid_shapes]
        nflag = 0
        inv = self._involved()
        for body, pts in sc.deformables.items():
            try:
                X = sc.deform_points(pts)
            except Exception:  # noqa: BLE001
                continue
            if body in sc.granular:
                continue
            lo, hi = X.min(0) - 0.002, X.max(0) + 0.002
            worst = {}
            tight = {}
            fro = 0.0
            for pp in (pts, body):
                a_ = self.stage.GetPrimAtPath(pp).GetAttribute("physxCollision:restOffset") if self.stage.GetPrimAtPath(pp) else None
                if a_ and a_.Get() is not None and 0 <= float(a_.Get()) < 1:
                    fro = float(a_.Get())
                    break
            for s, (sl, sh) in zip(rigid_shapes, boxes):
                if np.any(sl > hi) or np.any(lo > sh):
                    continue
                if self._filtered(body, s.path) or self._filtered(pts, s.path) or self._filtered(body, s.owner):
                    continue
                m = np.all((X >= sl - 0.001) & (X <= sh + 0.001), axis=1)
                if not m.any():
                    continue
                d = s.sdf(X[m])
                gap = fro + max(getattr(s, "ro", 0.0), 0.0)
                kt = int(((d >= -pen) & (d < gap - 2e-4)).sum()) if gap > 2e-4 else int(((d >= -pen) & (d < 0)).sum())
                kin = int(((d >= -pen) & (d < 0)).sum())
                if kt or kin:
                    t = tight.setdefault(s.owner, [0, gap, 0])
                    t[0] += kt
                    t[2] += kin
                k = int((d < -pen).sum())
                if k:
                    w = worst.setdefault(s.owner, [0, 0.0, s.path])
                    w[0] += k
                    w[1] = max(w[1], float(-d.min()))
            tot, owners_ = 0, []
            for owner, (kt, gap, kin) in sorted(tight.items(), key=lambda kv: -kv[1][0]):
                invd = bool(self._is_involved(body, inv) or self._is_involved(pts, inv) or self._is_involved(owner, inv))
                if invd and kin:
                    tot += kin
                    owners_.append(self._label(owner))
                self.add("A", f"{body} points within rest gap of {self._label(owner)}", "INFO", kind="FILM_TIGHT",
                         n_points=kt, n_inside_surface=kin, of=int(len(X)), rest_gap_mm=round(gap * 1000, 2), involved=invd)
            if tot >= self.a.tight_n:
                # INFO, not FLAG: VALID scenes have it too (150570 t0055: a sheet 32 pts <1 mm into its cartons, L1 passes)
                self.add("A", f"{body} at zero gap on {len(owners_)} bodies", "INFO", kind="FILM_ZERO_GAP",
                         n_points=tot, of=int(len(X)), bodies=owners_[:12],
                         why="film points on or inside goal-placed bodies' collision surface (zero gap, up to --film-pen-mm "
                             "deep), closer than the pairs' rest offsets: PhysX pushes them out at the first step")
            for owner, (k, dep, sp) in sorted(worst.items(), key=lambda kv: -kv[1][1]):
                if self._is_involved(body, inv) or self._is_involved(pts, inv) or self._is_involved(owner, inv):
                    nflag += 1
                    self.add("A", f"{body} points in {self._label(owner)}", "FLAG", kind="FILM_IN_RIGID", n_points=k,
                             of=int(len(X)), depth_mm=round(dep * 1000, 2), shape=sp)
                else:
                    self.add("A", f"{body} points in {self._label(owner)}", "INFO", kind="FILM_IN_RIGID_BACKGROUND",
                             n_points=k, of=int(len(X)), depth_mm=round(dep * 1000, 2))
        # deformable vs deformable: points of one inside another's VOLUME (TetMesh boundary, winding number)
        vols = {}
        for body, pts in sc.deformables.items():
            prim = self.stage.GetPrimAtPath(pts)
            tv = prim.GetAttribute("tetVertexIndices")
            if tv and tv.Get() is not None and len(tv.Get()):
                try:
                    th = self._thing_of_deformable(pts)
                    vols[body] = th
                except Exception:  # noqa: BLE001
                    pass
        for body, pts in sc.deformables.items():
            if body in sc.granular:
                continue
            try:
                X = sc.deform_points(pts)
            except Exception:  # noqa: BLE001
                continue
            lo, hi = X.min(0), X.max(0)
            for vb, sh in vols.items():
                if vb == body or self._filtered(body, vb) or self._filtered(pts, vb):
                    continue
                vlo, vhi = sh.V.min(0), sh.V.max(0)
                if np.any(vlo > hi) or np.any(lo > vhi):
                    continue
                m = np.all((X >= vlo) & (X <= vhi), axis=1)
                d = sh.sdf(X[m])
                k = int((d < -pen).sum())
                if k:
                    inv_ = self._is_involved(body, inv) or self._is_involved(vb, inv)
                    nflag += inv_
                    self.add("A", f"{body} points in {vb}", "FLAG" if inv_ else "INFO",
                             kind="DEFORMABLE_IN_VOLUME" if inv_ else "DEFORMABLE_IN_VOLUME_BACKGROUND", n_points=k,
                             of=int(len(X)), depth_mm=round(float(-d.min()) * 1000, 2))
        self.meta["clearance"]["deformables"] = len(sc.deformables)
        self.meta["clearance"]["film_in_rigid"] = nflag

    # ---------------------------------------------------------------- (B) checks
    def _thing_points(self, name):
        """World points of a named thing (its collider hull points / its deformable points) and its origin."""
        sc = self.sc
        d = sc._deformable_or_none(name)
        if d is not None:
            X = sc.deform_points(d)
            return X, X.mean(0), "deformable"
        parts = sc.parts_of(name)
        P = []
        for s in self.shapes:
            if any(s.path == r or s.path.startswith(r + "/") or s.owner == r for r in parts):
                hp = s.hull_pts()
                if hp is not None:
                    P.append(hp)
        if not P:
            return None, None, None
        o = np.asarray(sc.origin(name), float)
        return np.concatenate(P), o, "rigid"

    def checks_sanity(self):
        sc = self.sc
        self.goal_values = []
        for i, c in enumerate(self.checks):
            if c.get("measure") in STATIC_SKIP:
                r = {"value": None, "pass": None, "detail": {"not_static": c.get("measure")}}
                self.goal_values.append(r)
                self.add("B", f"#{i} {c.get('measure')} {json.dumps(c.get('args'), sort_keys=True)[:120]}", "INFO",
                         kind="NOT_STATIC", why="needs motion samples (L1 judges it during the run)")
                continue
            r = sc.measure(c)
            self.goal_values.append(r)
            lab = f"#{i} {c.get('measure')} {json.dumps(c.get('args'), sort_keys=True)[:120]} {c.get('op')} {c.get('value')}"
            det = r.get("detail") or {}
            if r.get("pass") is True:
                self.add("B", lab, "PASS", kind="GOAL_VALUE", value=r.get("value"))
            elif r.get("pass") is False:
                self.add("B", lab, "FLAG", kind="FAIL_ON_GOAL", value=r.get("value"))
            elif "unmeasurable" in det:
                self.add("B", lab, "FLAG", kind="UNMEASURABLE", why=str(det["unmeasurable"])[:300])
            else:
                self.add("B", lab, "INFO", kind="NOT_STATIC", why=str({k: v for k, v in det.items()
                                                                         if k in ("history_deferred", "history_pending")})[:200])
        self._sat_distance()
        self._sat_containment()

    # ---- true-geometry things (rigid colliders / volume-deformable surface / film surface), moved by translation
    def _thing(self, name, nsamp=1500):
        """(shapes, samples, origin, solid) of a named thing: its rigid colliders, or a deformable's surface mesh
        (a TetMesh's boundary triangles: closed; a film: open, points only)."""
        key = (name, nsamp)
        cache = self.__dict__.setdefault("_things", {})
        if key in cache:
            return cache[key]
        sc, st = self.sc, self.stage
        o = np.asarray(sc.origin(name), float)
        d = sc._deformable_or_none(name)
        if d is not None:
            X = sc.deform_points(d)
            prim = st.GetPrimAtPath(d)
            tv = prim.GetAttribute("tetVertexIndices")
            tv = tv.Get() if tv else None
            if tv is not None and len(tv):
                T = np.asarray(tv, int).reshape(-1, 4)
                faces = np.concatenate([T[:, [0, 1, 2]], T[:, [0, 1, 3]], T[:, [0, 2, 3]], T[:, [1, 2, 3]]])
                fs = np.sort(faces, axis=1)
                u, inv, cnt = np.unique(fs, axis=0, return_inverse=True, return_counts=True)
                F = faces[cnt[inv.ravel()] == 1]
                sh = Shape(d, d, "trimesh", R=np.eye(3), t=np.zeros(3), V=X, F=F, surf=_tri_surface(X, F), closed=True,
                           approx="tetmesh")
                shapes, solid = [sh], True
            else:
                cnt_, idx_ = prim.GetAttribute("faceVertexCounts").Get(), prim.GetAttribute("faceVertexIndices").Get()
                F = _triangulate(list(cnt_ or []), list(idx_ or []))
                sh = Shape(d, d, "trimesh", R=np.eye(3), t=np.zeros(3), V=X, F=F,
                           surf=_tri_surface(X, F) if len(F) else X, closed=False, approx="film")
                shapes, solid = [sh], False
        else:
            parts = sc.parts_of(name)
            bodies = set()
            for p in parts:
                bodies |= {r for r in sc.rigid if r == p or r.startswith(p + "/")}
                bb = sc._body_of_path(p)
                if bb:
                    bodies.add(bb)
            shapes = [x for x in self.shapes if x.kind != "plane" and (x.owner in bodies or any(
                x.path == p or x.path.startswith(p + "/") for p in parts))]
            solid = True
        if not shapes:
            cache[key] = None
            return None
        S = np.concatenate([x.samples() for x in shapes])
        if len(S) > nsamp:
            S = S[np.random.default_rng(2).choice(len(S), nsamp, replace=False)]
        cache[key] = (shapes, S, o, solid)
        return cache[key]

    def _thing_of_deformable(self, d):
        X = self.sc.deform_points(d)
        T = np.asarray(self.stage.GetPrimAtPath(d).GetAttribute("tetVertexIndices").Get(), int).reshape(-1, 4)
        faces = np.concatenate([T[:, [0, 1, 2]], T[:, [0, 1, 3]], T[:, [0, 2, 3]], T[:, [1, 2, 3]]])
        u, inv, cnt = np.unique(np.sort(faces, axis=1), axis=0, return_inverse=True, return_counts=True)
        F = faces[cnt[inv.ravel()] == 1]
        return Shape(d, d, "trimesh", R=np.eye(3), t=np.zeros(3), V=X, F=F, surf=_tri_surface(X, F), closed=True,
                     approx="tetmesh")

    @staticmethod
    def _sdf_min(th, X):
        shapes, _, _, solid = th
        if not solid:
            return np.full(len(X), 9.0)
        return np.min([sh.sdf(X) for sh in shapes], axis=0)

    def _pen(self, A, dA, B, dB):
        """Penetration depth (m, >= 0) of thing A translated by dA and thing B translated by dB."""
        rel = np.asarray(dA, float) - np.asarray(dB, float)
        m1 = float(self._sdf_min(B, A[1] + rel).min()) if B[3] else 9.0
        m2 = float(self._sdf_min(A, B[1] - rel).min()) if A[3] else 9.0
        return max(0.0, -min(m1, m2))

    def _min_origin_dist(self, A, B, pen_tol):
        """Smallest |o_A - o_B| over translations of A (goal orientations, B fixed) with A, B overlapping <= pen_tol:
        per direction n, bisection on s with o_A = o_B + s n (true colliders, not hulls)."""
        oA, oB = A[2], B[2]
        span = float(np.linalg.norm(A[1].max(0) - A[1].min(0)) + np.linalg.norm(B[1].max(0) - B[1].min(0))) + 0.01
        best = (9e9, None)
        for n in DIRS[::10]:
            if self._pen(A, oB + span * n - oA, B, 0) > pen_tol:
                continue
            lo, hi = 0.0, span
            if self._pen(A, oB - oA, B, 0) <= pen_tol:
                return 0.0, n
            for _ in range(11):
                mid = 0.5 * (lo + hi)
                if self._pen(A, oB + mid * n - oA, B, 0) > pen_tol:
                    lo = mid
                else:
                    hi = mid
            if hi < best[0]:
                best = (hi, n)
        return best

    def _jointed(self, a, b):
        sc = self.sc
        try:
            ba, bb = sc.body_of(a), sc.body_of(b)
        except Exception:  # noqa: BLE001
            return False
        return frozenset((ba, bb)) in self.excl if ba and bb else False

    def _sat_distance(self):
        """Distance checks (origin to origin, op <=) that FAIL on the goal: is the threshold reachable at all?"""
        pen_tol = self.a.pen_mm / 1000.0
        dchecks = []
        for i, c in enumerate(self.checks):
            args = c.get("args") or {}
            if c.get("measure") != "distance" or c.get("op") not in ("<=", "<") or not args.get("b"):
                continue
            if any(k in args for k in ("point_a", "point_b", "a_offset", "b_offset", "landmark_a", "landmark_b",
                                       "a_landmark", "b_landmark", "metric", "axis", "axes", "surface")):
                continue
            if not isinstance(c.get("value"), (int, float)):
                continue
            v = float(c["value"])
            failing = self.goal_values[i].get("pass") is False
            lab = f"#{i} distance({args['a']},{args['b']}) <= {v}"
            try:
                A, B = self._thing(args["a"], 600), self._thing(args["b"], 600)
            except Exception as e:  # noqa: BLE001
                if failing:
                    self.add("B", lab, "INFO", kind="SAT_NOT_EVALUATED", why=f"{type(e).__name__}: {e}"[:200])
                continue
            if A is None or B is None or self._jointed(args["a"], args["b"]):
                if failing:
                    self.add("B", lab, "INFO", kind="SAT_NOT_EVALUATED",
                             why="jointed pair" if A is not None and B is not None else "no geometry")
                continue
            dchecks.append((i, args["a"], args["b"], v, failing))
            if not failing:
                continue  # the goal itself shows it is reachable (an overlap there is reported in (A))
            dh = min_support_sum(A[1] - A[2], B[1] - B[2])
            if dh > v + 5e-4:
                self.add("B", f"#{i} distance({args['a']},{args['b']}) <= {v}", "FLAG", kind="UNSAT_DISTANCE_HULL",
                         min_origin_distance_m=round(dh, 4),
                         why="outside each other's convex hull the origins cannot get this close: reachable only if "
                             "one thing nests inside the other's cavity")
            dmin, n = self._min_origin_dist(A, B, pen_tol)
            if dmin > v + 5e-4:
                self.add("B", f"#{i} distance({args['a']},{args['b']}) <= {v}", "FLAG", kind="UNSAT_DISTANCE",
                         min_origin_distance_m=round(dmin, 4),
                         direction=[round(float(x), 2) for x in n] if n is not None else None,
                         why="the two things' collision geometry (goal orientations, any translation) cannot bring "
                             "their origins this close without overlapping")
            elif dh <= v + 5e-4:
                self.add("B", lab, "INFO", kind="DISTANCE_REACHABLE", min_origin_distance_m=round(dmin, 4),
                         hull_min_origin_distance_m=round(dh, 4))
        self._sat_group(dchecks)

    def _sat_group(self, dchecks):
        """Things tied together by several distance checks, one of them failing on the goal: is there any translation
        of them (goal orientations) meeting every check without overlaps? Powell search, random restarts."""
        from scipy.optimize import minimize

        if len(dchecks) < 2:
            return
        names = sorted({x for d in dchecks for x in (d[1], d[2])})
        parent = {n: n for n in names}

        def f(x):
            while parent[x] != x:
                x = parent[x]
            return x
        for d in dchecks:
            parent[f(d[1])] = f(d[2])
        comps = {}
        for d in dchecks:
            comps.setdefault(f(d[1]), []).append(d)
        pen_tol = self.a.pen_mm / 1000.0
        for comp in comps.values():
            if len(comp) < 2 or not any(d[4] for d in comp):
                continue
            nm = sorted({x for d in comp for x in (d[1], d[2])})
            if len(nm) > 6:
                self.add("B", "group " + ", ".join(f"#{d[0]}" for d in comp), "INFO", kind="GROUP_TOO_BIG", things=nm)
                continue
            T = {n: self._thing(n, 250) for n in nm}
            cnt = {}
            for d in comp:
                cnt[d[2]] = cnt.get(d[2], 0) + 1
            fixed = max(cnt, key=cnt.get)
            free = [n for n in nm if n != fixed]
            # the static world near them (table, walls, floor) as one more fixed thing
            c0 = T[fixed][2]
            stat = [x for x in self.shapes if x.owner.startswith("STATIC:") and x.kind != "plane" and len(x.samples())
                    and np.linalg.norm(np.clip(c0, x.samples().min(0), x.samples().max(0)) - c0) < 0.3]
            stat += [x for x in self.shapes if x.kind == "plane"]
            if stat:
                SS = np.concatenate([x.samples() for x in stat if len(x.samples())] or [np.zeros((0, 3))])
                if len(SS) > 250:
                    SS = SS[np.random.default_rng(3).choice(len(SS), 250, replace=False)]
                T["__static__"] = (stat, SS, np.zeros(3), True)
                nm_all = nm + ["__static__"]
            else:
                nm_all = nm
            # pairs that may not overlap: those not overlapping at the goal (nested parts stay allowed)
            pairs = [(x, y) for i_, x in enumerate(nm_all) for y in nm_all[i_ + 1:]
                     if not self._jointed(x, y) and self._pen(T[x], 0, T[y], 0) <= pen_tol]

            def cost(z):
                dd = {n: (z[3 * k:3 * k + 3] if n in free else np.zeros(3)) for k, n in enumerate(free)}
                dd[fixed] = np.zeros(3)
                dd["__static__"] = np.zeros(3)
                e = 0.0
                for (_, a, b, v, _f) in comp:
                    e += max(0.0, float(np.linalg.norm(T[a][2] + dd[a] - T[b][2] - dd[b])) - v) ** 2
                for x, y in pairs:
                    e += max(0.0, self._pen(T[x], dd[x], T[y], dd[y]) - pen_tol) ** 2
                return e
            best = None
            rng = np.random.default_rng(0)
            for trial in range(4):
                z0 = np.zeros(3 * len(free)) if trial == 0 else rng.normal(0, 0.02, 3 * len(free))
                r = minimize(cost, z0, method="Powell", options={"maxfev": 400, "xtol": 3e-4, "ftol": 1e-10})
                if best is None or r.fun < best.fun:
                    best = r
                if best.fun < 1e-8:
                    break
            resid = math.sqrt(max(best.fun, 0.0))
            if resid > 1e-3:
                self.add("B", "group " + ", ".join(f"#{d[0]}" for d in comp), "FLAG", kind="UNSAT_GROUP",
                         things=nm, fixed=fixed, residual_mm=round(resid * 1000, 2),
                         why="no translation of these things (goal orientations, true colliders) meets all these distance "
                             "checks together without two of them overlapping (search, not proof)")
            else:
                self.add("B", "group " + ", ".join(f"#{d[0]}" for d in comp), "PASS", kind="GROUP_SATISFIABLE", things=nm,
                         fixed=fixed, pairs=pairs, solution_mm={n: [round(float(x) * 1000, 1) for x in best.x[3 * k:3 * k + 3]]
                                                              for k, n in enumerate(free)})

    def _sat_containment(self):
        sc = self.sc
        by_b = {}
        for i, c in enumerate(self.checks):
            args = c.get("args") or {}
            if c.get("measure") != "containment" or c.get("op") not in (">=", ">"):
                continue
            a, b = args.get("a"), args.get("b") or args.get("region")
            if not isinstance(a, str) or b is None:
                continue
            try:
                Pa, oa, ka = self._thing_points(a)
            except Exception:  # noqa: BLE001
                continue
            if Pa is None or ka != "rigid":
                continue
            try:
                lo, hi, how = sc.box(b)
            except Exception:  # noqa: BLE001
                continue
            lo, hi = np.asarray(lo, float), np.asarray(hi, float)
            frac = float(c.get("value") or 0)
            if frac < 0.9 or self.goal_values[i].get("pass") is not False:
                continue  # judged only where the goal fails it (a passing goal shows it fits)
            ext_b = hi - lo
            wa = support(Pa, DIRS) + support(Pa, -DIRS)  # width of a along each direction
            wb = (np.abs(DIRS) @ ext_b)  # width of the box along each direction
            # a convex thing fits in a box only if its minimal width <= the box's minimal width (support functions)
            wmin = min_width(Pa)
            if wmin > ext_b.min() * 1.001 + 1e-4 and how != "inline_deformable":
                self.add("B", f"#{i} containment({a},{b})", "FLAG", kind="UNSAT_FIT",
                         thing_min_width_m=round(float(wmin), 4), container_dims_m=[round(float(x), 4) for x in ext_b],
                         why="the thing's thinnest width exceeds the container box's smallest dimension")
            try:
                from scipy.spatial import ConvexHull
                va = ConvexHull(Pa).volume
            except Exception:  # noqa: BLE001
                va = 0.0
            by_b.setdefault(json.dumps(b, sort_keys=True), []).append((i, a, va, float(np.prod(ext_b))))
        for b, L in by_b.items():
            if len(L) < 2:
                continue
            vs, vb = sum(x[2] for x in L), L[0][3]
            if vs > vb * 1.0:
                self.add("B", "group " + ", ".join(f"#{x[0]}" for x in L), "FLAG", kind="UNSAT_GROUP_VOLUME",
                         container=b, sum_volume_l=round(vs * 1000, 3), container_volume_l=round(vb * 1000, 3),
                         why="the things' hull volumes add up to more than the container box")

    # ---------------------------------------------------------------- negative goals
    def _move(self, name, delta=None, rot=None):
        """Move a named thing rigidly in USD (all its bodies / its deformable points). Returns an undo closure."""
        from pxr import Gf, Vt

        sc, st = self.sc, self.stage
        undo = []
        d = sc._deformable_or_none(name)
        if d is not None:
            prim = st.GetPrimAtPath(d)
            old = prim.GetAttribute("points").Get()
            W = sc.deform_points(d)
            c = W.mean(0)
            if rot is not None:
                W = (W - c) @ rot.T + c
            if delta is not None:
                W = W + delta
            m = self.de.gf_to_np(__import__("pxr").UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0))
            L = (W - m[:3, 3]) @ np.linalg.inv(m[:3, :3].T)
            prim.GetAttribute("points").Set(Vt.Vec3fArray([Gf.Vec3f(*map(float, v)) for v in L]))
            undo.append(lambda prim=prim, old=old: prim.GetAttribute("points").Set(old))
            return lambda: [u() for u in undo]
        parts = sc.parts_of(name)
        bodies = []
        for p in parts:
            b = sc._body_of_path(p)
            sub = [r for r in sc.rigid if r == p or r.startswith(p + "/")]
            bodies += sub or ([b] if b else [p])
        bodies = sorted(set(bodies))
        if not bodies:
            raise ValueError("no bodies")
        o = np.asarray(sc.origin(name), float)
        for b in bodies:
            prim = st.GetPrimAtPath(b)
            ops = [(op.GetAttr(), op.GetAttr().Get()) for op in __import__("pxr").UsdGeom.Xformable(prim).GetOrderedXformOps()]
            order = __import__("pxr").UsdGeom.Xformable(prim).GetXformOpOrderAttr().Get()
            undo.append(lambda prim=prim, ops=ops, order=order: self._restore(prim, ops, order))
            p, q = sc.usd_pose(b)
            if rot is not None:
                from scipy.spatial.transform import Rotation as Ro
                p = rot @ (p - o) + o
                q = (Ro.from_matrix(rot) * Ro.from_quat(q)).as_quat()
            if delta is not None:
                p = p + delta
            self.l1.set_world_pose(st, b, p, q, zero_velocity=False)
        return lambda: [u() for u in undo]

    @staticmethod
    def _restore(prim, ops, order):
        from pxr import UsdGeom
        xf = UsdGeom.Xformable(prim)
        cur = [op.GetOpName() for op in xf.GetOrderedXformOps()]
        if order is not None and list(order) != cur:
            xf.GetXformOpOrderAttr().Set(order)
        for attr, v in ops:
            if v is not None:
                attr.Set(v)

    def negatives(self):
        sc = self.sc
        for i, (c, r) in enumerate(zip(self.checks, self.goal_values)):
            if r.get("pass") is not True:
                continue
            m, args, op, v = c.get("measure"), c.get("args") or {}, c.get("op"), c.get("value")
            a, b = args.get("a"), args.get("b")
            lab = f"#{i} {m} {json.dumps(args, sort_keys=True)[:100]} {op} {v}"
            moves = []
            try:
                oa = np.asarray(sc.origin(a), float) if isinstance(a, str) else None
                ob = np.asarray(sc.origin(b), float) if isinstance(b, str) and m != "containment" else None
            except Exception:  # noqa: BLE001
                oa = ob = None
            if oa is None:
                self.add("N", lab, "INFO", kind="NOT_PERTURBED", why="no movable thing a")
                continue
            if m == "distance" and op in ("<=", "<") and isinstance(v, (int, float)):
                dvec = oa - ob if ob is not None else np.array([0, 0, 1.0])
                n = dvec / np.linalg.norm(dvec) if np.linalg.norm(dvec) > 1e-6 else np.array([0, 0, 1.0])
                moves = [("away 2x", 2 * float(v) * n + 1e-3 * n, None)]
            elif m == "distance" and op in (">=", ">") and ob is not None:
                moves = [("onto b", ob - oa, None)]
            elif m == "containment" and op in (">=", ">"):
                try:
                    lo, hi, _ = sc.box(b if b is not None else args.get("region"))
                    ext = float(np.max(np.asarray(hi) - np.asarray(lo)))
                except Exception:  # noqa: BLE001
                    ext = 0.3
                Pa, _, _ = self._thing_points(a)
                sa = float(np.max(Pa.max(0) - Pa.min(0))) if Pa is not None else 0.1
                D = 2 * (ext + sa)
                moves = [("out +z", np.array([0, 0, D]), None), ("out +x", np.array([D, 0, 0]), None)]
            elif m == "height" and isinstance(v, (int, float)) and isinstance(r.get("value"), (int, float)):
                # mirror the goal's margin about the threshold (+5 mm): goal height h, threshold v -> v - (h - v) - 5 mm
                gap = abs(float(r["value"]) - float(v)) * 2 + 0.005
                s = -1 if op in (">=", ">") else 1
                moves = [("height mirrored", np.array([0, 0, s * gap]), None)]
            elif m in ("upright", "orientation", "angle") and isinstance(v, (int, float)):
                units = str(c.get("units") or "").lower()
                ang = float(v) if units.startswith("rad") else (math.radians(float(v)) if units.startswith("deg") else None)
                if ang is None or op not in ("<=", "<"):
                    self.add("N", lab, "INFO", kind="NOT_PERTURBED", why=f"{m} units {units!r} op {op}")
                    continue
                th = min(math.pi, 2 * ang + 0.05)
                from scipy.spatial.transform import Rotation as Ro
                moves = [("tilt 2x about x", None, Ro.from_rotvec([th, 0, 0]).as_matrix()),
                         ("tilt 2x about y", None, Ro.from_rotvec([0, th, 0]).as_matrix())]
            else:
                self.add("N", lab, "INFO", kind="NOT_PERTURBED", why=f"measure {m} op {op}: no generic negative")
                continue
            still = []
            for nm, dlt, rot in moves:
                try:
                    undo = self._move(a, dlt, rot)
                except Exception as exc:  # noqa: BLE001
                    self.add("N", lab, "INFO", kind="NOT_PERTURBED", why=f"move failed: {exc}")
                    still = None
                    break
                try:
                    s2 = self.scene()
                    rr = s2.measure(c)
                finally:
                    undo()
                if rr.get("pass") is True:
                    still.append((nm, rr.get("value")))
                elif rr.get("pass") is None:
                    still.append((nm, "unmeasured: " + str((rr.get("detail") or {}).get("unmeasurable", ""))[:80]))
            if still is None:
                continue
            if len(still) == len(moves):
                self.add("N", lab, "FLAG", kind="INSENSITIVE", negatives=still,
                         why="still passes with the checked thing moved out (static evaluation cannot tell them apart)")
            else:
                self.add("N", lab, "PASS", kind="NEGATIVE_FAILS", moves=[m_[0] for m_ in moves])

    # ---------------------------------------------------------------- report
    def report(self):
        flags = [x for x in self.items if x["status"] == "FLAG"]
        lines = [f"{VERSION}  bundle={self.a.bundle}", f"goal={self.a.goal}  toolkit md5 {self.meta['md5']}"]
        cl = self.meta.get("clearance") or {}
        if cl:
            lines.append(f"(A) clearance: {cl.get('colliders')} colliders, {cl.get('pairs_tested')} pairs tested, "
                         f"{cl.get('overlap')} OVERLAP > {cl.get('pen_mm')} mm, {cl.get('touch')} touching, "
                         f"{cl.get('film_in_rigid', 0)} film-in-rigid")
        sec_name = {"goal": "GOAL", "A": "A", "B": "B", "N": "NEG"}
        for x in self.items:
            if x["status"] == "PASS" and not self.a.verbose:
                continue
            if x["status"] == "INFO" and not self.a.verbose:
                continue
            extra = {k: v for k, v in x.items() if k not in ("section", "item", "status")}
            lines.append(f"  {x['status']:<5} {sec_name.get(x['section'], x['section']):<4} {x['item']}  "
                         f"{json.dumps(extra, default=str)[:400]}")
        nb = sum(1 for x in self.items if x["section"] == "B" and x.get("kind") == "GOAL_VALUE")
        lines.append(f"checks: {len(self.checks)}  pass on goal {nb}  flags {len(flags)}  "
                     f"(goal {sum(1 for x in flags if x['section']=='goal')}, A {sum(1 for x in flags if x['section']=='A')}, "
                     f"B {sum(1 for x in flags if x['section']=='B')}, NEG {sum(1 for x in flags if x['section']=='N')})")
        lines.append("VERDICT: " + ("FLAG" if flags else "PASS"))
        return "\n".join(lines), (1 if flags else 0)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--twin", required=True)
    ap.add_argument("--goal", required=True)
    ap.add_argument("--toolkit", default=os.environ.get("L1_PRECHECK_TOOLKIT", "~/rss/isaac_doab"))
    ap.add_argument("--json")
    ap.add_argument("--pen-mm", type=float, default=2.0, help="rigid-rigid overlap tolerance")
    ap.add_argument("--tight-n", type=int, default=10, help="film points within the rest gap of one goal-placed body to FLAG")
    ap.add_argument("--film-pen-mm", type=float, default=1.0, help="deformable points inside a body: tolerance")
    ap.add_argument("--no-negative", action="store_true")
    ap.add_argument("--no-clearance", action="store_true")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(argv)
    t0 = time.time()
    pc = None
    try:
        pc = Precheck(a)
        _p = lambda m: print(f"[{time.time()-t0:7.1f}s] {m}", file=sys.stderr, flush=True)
        _p("load"); pc.load(); _p("loaded")
        pc.meta["t_load_s"] = round(time.time() - t0, 1)
        if not a.no_clearance:
            pc.clearance()
        else:
            pc._collision_world()
        pc.meta["t_clear_s"] = round(time.time() - t0, 1)
        _p("clearance done"); pc.checks_sanity(); _p("checks done")
        if not a.no_negative:
            pc.negatives(); _p("negatives done")
        pc.meta["t_total_s"] = round(time.time() - t0, 1)
        txt, rc = pc.report()
        print(txt)
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR {type(exc).__name__}: {exc}")
        traceback.print_exc()
        rc = 2
    if a.json:
        out = {"rc": rc, "meta": pc.meta if pc else {}, "items": pc.items if pc else [],
               "goal_applied_errors": (pc.goal_log.get("errors") if pc and hasattr(pc, "goal_log") else None)}
        Path(a.json).write_text(json.dumps(out, indent=1, default=str))
    return rc


if __name__ == "__main__":
    sys.exit(main())
