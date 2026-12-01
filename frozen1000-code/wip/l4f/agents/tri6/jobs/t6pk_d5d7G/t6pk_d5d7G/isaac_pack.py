"""isaac_pack.py -- a1 packed-bag goal, draped in Isaac itself (fixer 1c, 2026-11-13; plan approved by the coordinator).

    <isaac python> isaac_pack.py --bundle B --twin T --goal G --out OUT --doab ~/rss/isaac_doab [--cfg C] [--drape-s 1.5]
                                 [--no-l1] [--gpu N]

On the film-pipeline export (flat rest bend), for every bag that a task check uses as a container (containment(item, bag)):
  1. the goal G is applied with level1.apply_goal (unchanged): bag posed rigidly, items at their goal poses;
  2. the bag is laid FLAT: its own rest shape (omniphysics:restShapePoints) moved rigidly onto its goal placement, the
     bottom layer kept where the posed bag's bottom layer lies;
  3. each item is put ON the bottom film (its lowest collision point film restOffset + 0.5 mm above the bottom layer,
     along the bag normal) and HELD (kinematic; an articulation: its root fixed to the world);
  4. the top layer starts as a TENT: over each item's footprint (grown by the clearance) at the item's top +
     clearance, sloping down to the bag's seams, clearance = film contactOffset + 1 mm (>= restOffset + 1 mm);
     rest shape untouched (no stretch is baked into the rest; the tent is only where the film STARTS);
  5. PhysX drapes it for --drape-s (nothing else changed: same stage, same materials, gravity);
  6. GATE (the evaluator's own code, doab_eval.Scene): no film point of ANY bag inside ANY item, and each
     containment(item, bag) check reading film on both sides (its own pocket test) -- only then the goal is saved:
     G + item poses + deformable_points (draped film, world) -> OUT/goal.json;
  7. Level 1 runs in the SAME Isaac session: level1.run(..., app=app), unchanged, on OUT/goal.json -> OUT/level1/.
--cfg (optional json): {"poses": {item: [x,y,z,(qx,qy,qz,qw)]}} per-scene item layout overrides (written into the goal
before step 1; recorded in OUT/pack_result.json), "bags": [names] to restrict, "clear_m", "gap_m".
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--bundle", required=True)
ap.add_argument("--twin", required=True)
ap.add_argument("--goal")
ap.add_argument("--start", action="store_true")  # fixer1f: START mode (extra_items only, no goal)
ap.add_argument("--start-hold-s", type=float, default=1.0)
ap.add_argument("--start-hold-max-s", type=float, default=4.0)
ap.add_argument("--out", required=True)
ap.add_argument("--doab", required=True)
ap.add_argument("--cfg")
ap.add_argument("--drape-s", type=float, default=1.5)
ap.add_argument("--no-l1", action="store_true")
ap.add_argument("--l1-even-if-gate-fails", action="store_true")
ap.add_argument("--gpu", type=int, default=None)
a = ap.parse_args()
if a.start:
    a.no_l1 = True
elif not a.goal:
    ap.error("--goal is required (or --start)")
sys.path.insert(0, str(Path(a.doab).resolve()))
T0 = time.time()
TENT_MARGIN = 0.0005  # the tent is built 0.5 mm past the required clearance (its slopes cut corners)
import level1 as L1  # noqa: E402

app = L1.start_app(a.gpu)
T_APP = time.time() - T0

import numpy as np  # noqa: E402
from omni.physx import get_physx_interface, get_physx_simulation_interface  # noqa: E402
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdUtils  # noqa: E402

import doab_eval as de  # noqa: E402

bundle, twin, out = Path(a.bundle).resolve(), Path(a.twin).resolve(), Path(a.out).resolve()
out.mkdir(parents=True, exist_ok=True)
cfg = json.loads(Path(a.cfg).read_text()) if a.cfg else {}
if cfg.get("drape_s"):
    a.drape_s = float(cfg["drape_s"])  # per scene: a longer drape (the film still settling at release)
res: dict = {"bundle": str(bundle), "twin": str(twin), "goal_in": (str(Path(a.goal).resolve()) if a.goal and not a.start else None), "mode": "start" if a.start else "goal", "cfg": cfg,
             "drape_s": a.drape_s, "t_app_start_s": round(T_APP, 1)}


def dump():
    (out / "pack_result.json").write_text(json.dumps(res, indent=2, default=str))


def tri_edges(fvi, fvc):
    E, k = set(), 0
    for c in fvc:
        f = fvi[k:k + c]
        for i in range(c):
            e = (int(f[i]), int(f[(i + 1) % c]))
            E.add((min(e), max(e)))
        k += c
    return np.array(sorted(E))


try:
    manifest = json.loads((bundle / "manifest.json").read_text())
    task = json.loads((twin / "task.json").read_text())
    checks = (task.get("success") or {}).get("checks") or []
    info = de.load_twin_info(twin, bundle=bundle)  # cached in the twin: level1.run below reuses it
    goal0 = json.loads(Path(a.goal).read_text()) if not a.start else {"poses": {}}
    _goal_dp = goal0.pop("deformable_points", None) or {}  # fixer1k: kept; a bag the goal places by its points is packed THERE
    for k, v in (cfg.get("poses") or {}).items():
        goal0.setdefault("poses", {})[k] = v
    stage = L1.open_stage(bundle / manifest["stage"], False)
    pre = de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=manifest)

    # bags (deformable containers in containment checks) and their items
    bag_items: dict[str, list] = {}
    bag_checks = []
    def _is_deform(name):  # fixer1f: a containment b that is a region / rigid container is not a bag (was a crash)
        try:
            return pre.deformable_of(name) is not None
        except de.Unmeasurable:
            return False

    for c in ([] if a.start else checks):
        ar = c.get("args") or {}
        if c.get("measure") == "containment" and isinstance(ar.get("b"), str) and _is_deform(ar["b"]) \
                and not ar.get("region"):
            if cfg.get("bags") and ar["b"] not in cfg["bags"]:
                continue
            bag_items.setdefault(ar["b"], []).append(ar["a"])
            bag_checks.append(c)
    # fixer1d: cfg extra_items {bag: [names]} = other contents of the bag (in it at start and in the goal, no check of
    # their own); laid out and held with the task items so targets never land inside them (in-bag layout tweak, recorded)
    for _b, _ex in (cfg.get("extra_items") or {}).items():
        if _b in bag_items:
            bag_items[_b] += [x for x in _ex if x not in bag_items[_b]]
        elif a.start:
            # START mode: the bag's own contents at the start; gated with the task's own containment threshold for it
            _ref = next((c for c in checks if c.get("measure") == "containment" and (c.get("args") or {}).get("b") == _b),
                        {"op": ">=", "value": 0.9})
            bag_items[_b] = list(_ex)
            bag_checks += [{"measure": "containment", "args": {"a": x, "b": _b}, "op": _ref.get("op", ">="),
                            "value": _ref.get("value", 0.9), "_start_pack": True} for x in _ex]
    # fixer1l: nested bags (a bag that is an item of another bag) are packed first, so the outer bag packs the inner
    # bag's TENT (and carries its contents), not the inner bag's start points
    _order, _seen = [], set()

    def _visit(b_, stack=()):
        if b_ in _seen:
            return
        if b_ in stack:
            raise RuntimeError(f"bag nesting cycle at {b_}")
        for it_ in bag_items[b_]:
            if it_ in bag_items and it_ != b_:
                _visit(it_, stack + (b_,))
        _seen.add(b_)
        _order.append(b_)
    for b_ in list(bag_items):
        _visit(b_)
    bag_items = {b_: bag_items[b_] for b_ in _order}
    res["bags"] = bag_items
    if not bag_items:
        raise RuntimeError("no containment(item, bag) check")

    _pre_pose = {b_: pre.usd_pose(b_) for b_ in pre.rigid}  # fixer1k: start poses, for the articulated-link fix below
    gl = L1.apply_goal(stage, manifest, goal0, pre)
    res["goal_applied_pre"] = {k: gl.get(k) for k in ("poses", "errors") if gl.get(k)}

    def item_bodies(name):
        """Every rigid body of a thing (apply_goal's grouping) and the frame body its goal pose refers to."""
        prim0 = pre.prim_of(name)
        subtree = sorted(b for b in pre.rigid if b.startswith(prim0 + "/")) if prim0 not in pre.rigid else []
        if pre.is_family(name) or len(subtree) > 1:
            parts = pre.parts_of(name)
            if len(parts) == 1 and parts[0] not in pre.rigid and len(pre._links(parts[0])) > 1:
                links = pre._links(parts[0])
            elif pre.is_family(name):
                links = [pre._body_of_path(p) or p for p in parts]
            else:
                links = [pre.body_of(name)] + [b for b in subtree if b != pre.body_of(name)]
            return links, links[0]
        b = pre.body_of(name) or prim0
        r = art_root(b)
        if r is not None:  # an articulated item (d678's latched box): every link of its articulation
            return [b] + sorted(x for x in pre.rigid if x.startswith(r + "/") and x != b), b
        return [b], b

    def item_points(name):
        if name in new_points:  # fixer1l: a nested bag already packed: its tent and its contents (was: its start points)
            return np.concatenate([new_points[name]] + [item_points(x) for x in bag_items.get(name, []) if x != name])
        bodies, _ = item_bodies(name)
        out_ = [pre.points(name, full=True)]
        for b in bodies[1:]:
            if b not in pre.parts_of(name):
                fr, allp, _s = pre._collider_points_local(b)
                p, q = pre.usd_pose(fr)
                out_.append(allp @ de.qmat(q).T + p)
        return np.concatenate(out_)

    def move_item(name, dw, R=None, about=None):
        """fixer1l: move a thing rigidly (R about `about`, then + dw). A nested bag already packed moves as its tent points
        with all its contents; its prim transform is never touched (the tent is written in world coordinates)."""
        from scipy.spatial.transform import Rotation as _Rot
        if name in new_points:
            P_ = new_points[name]
            if R is not None:
                P_ = about + (P_ - about) @ R.T
            new_points[name] = P_ + dw
            if name in bag_frame:  # fixer1al: the nested bag's frame moves with it (the clearance check reads its contents in it)
                _c0f, _Bmf = bag_frame[name]
                if R is not None:
                    _c0f, _Bmf = about + R @ (_c0f - about), R @ _Bmf
                bag_frame[name] = (_c0f + dw, _Bmf)
            for x in bag_items.get(name, []):
                if x != name:
                    move_item(x, dw, R, about)
            return
        for b in item_bodies(name)[0]:
            p, q = pre.usd_pose(b)
            if R is not None:
                p, q = about + R @ (p - about), (_Rot.from_matrix(R) * _Rot.from_quat(q)).as_quat()
            L1.set_world_pose(stage, b, p + dw, q)

    def art_root(path):
        p = stage.GetPrimAtPath(path)
        while p and str(p.GetPath()) != "/":
            if p.HasAPI(UsdPhysics.ArticulationRootAPI):
                return str(p.GetPath())
            p = p.GetParent()
        return None

    # fixer1k: an articulated item whose goal pose names one link (2dc16d71 case_1 -> .../Asset/Base): apply_goal moves
    # that link only; PhysX carries the other links with it (reduced coordinates), but in USD they stay at their START
    # poses, and the packer reads item geometry from USD. Move every link apply_goal left at its start rigidly with the
    # frame link's goal delta (same rule as apply_goal's multi-body branch), before any item geometry is read.
    res["articulated_links_moved"] = {}
    for it in sorted({i for v in bag_items.values() for i in v} | set((goal0.get("poses") or {}))):
        if it not in (goal0.get("poses") or {}) or _is_deform(it):
            continue
        try:
            bodies_, frame_ = item_bodies(it)
        except de.Unmeasurable:
            continue
        if len(bodies_) < 2 or art_root(frame_) is None or frame_ not in _pre_pose:
            continue
        delta_ = de.pose_mul(pre.usd_pose(frame_), de.pose_inv(*_pre_pose[frame_]))
        moved_ = []
        for b_ in bodies_:
            if b_ == frame_ or b_ not in _pre_pose:
                continue
            cp_, cq_ = pre.usd_pose(b_)
            if np.allclose(cp_, _pre_pose[b_][0], atol=1e-6) and abs(abs(float(cq_ @ _pre_pose[b_][1])) - 1.0) < 1e-7:
                pp_, qq_ = de.pose_mul(delta_, _pre_pose[b_])
                L1.set_world_pose(stage, b_, pp_, qq_)
                moved_.append(b_)
        if moved_:
            res["articulated_links_moved"][it] = moved_
    _wind_links = {}
    for wb, wc in (cfg.get("wind") or {}).items():
        from scipy.spatial.transform import Rotation as _Rw
        links_, _fr = item_bodies(wb)
        Pq = [pre.usd_pose(b_) for b_ in links_]; Pc = np.array([x[0] for x in Pq]); N_ = len(links_)
        if N_ < 8:
            raise RuntimeError(f"wind {wb}: {N_} links, not a band")
        d_ = float(np.mean(np.linalg.norm(np.roll(Pc, -1, 0) - Pc, axis=1)))  # closed loop: centre spacing
        # each link's rod axis and outward direction in its own frame (from the start ring)
        cc = Pc.mean(0); loc_t, loc_o = [], []
        for i_ in range(N_):
            t_ = Pc[(i_ + 1) % N_] - Pc[i_ - 1]; t_ /= np.linalg.norm(t_)
            o_ = Pc[i_] - cc; o_ -= t_ * (o_ @ t_); o_ /= np.linalg.norm(o_)
            Ri = de.qmat(Pq[i_][1]); loc_t.append(Ri.T @ t_); loc_o.append(Ri.T @ o_)
        lt, lo = np.mean(loc_t, 0), np.mean(loc_o, 0); lt /= np.linalg.norm(lt); lo -= lt * (lo @ lt); lo /= np.linalg.norm(lo)
        # the card frame: PCA of its goal-pose points; bbox centre
        Cp = pre.points(wc["around"], full=True); m_ = Cp.mean(0); _, _, Vt_ = np.linalg.svd(Cp - m_)
        ey, ex, ez = Vt_[0], Vt_[1], Vt_[2]  # length, width, normal
        lc = (Cp - m_) @ np.stack([ex, ey, ez], 1); o_c = m_ + ((lc.max(0) + lc.min(0)) / 2) @ np.stack([ex, ey, ez])
        o_c = o_c + float(wc.get("waist_offset_m", 0.0)) * ey
        hw, ys, dl = float(wc.get("waist_half_width_m", .012)), float(wc.get("strand_half_gap_m", .0034)), float(wc.get("uturn_gap_m", .011))
        def path(r, n=4000):
            # stadium in (x, z) round the waist, arc length from the top-centre, going +x; strands A (y=+ys) / B (y=-ys)
            P_ = 4 * hw + 2 * math.pi * r
            def st(sv):
                sv = sv % P_
                if sv < hw: return np.array([sv, r])
                sv -= hw
                if sv < math.pi * r: a_ = sv / r; return np.array([hw + r * math.sin(a_), r * math.cos(a_)])
                sv -= math.pi * r
                if sv < 2 * hw: return np.array([hw - sv, -r])
                sv -= 2 * hw
                if sv < math.pi * r: a_ = sv / r; return np.array([-hw - r * math.sin(a_), -r * math.cos(a_)])
                sv -= math.pi * r; return np.array([-hw + sv, r])
            L_s = P_ - dl; pts = []
            for sv in np.linspace(dl / 2, dl / 2 + L_s, n):  # A: +x from x=+dl/2 round to x=-dl/2 (arriving +x)
                xz = st(sv); pts.append([xz[0], ys, xz[1]])
            for a_ in np.linspace(math.pi / 2, -math.pi / 2, n // 20)[1:-1]:  # U-turn at x=-dl/2 bulging +x
                pts.append([-dl / 2 + ys * math.cos(a_) * 0 + ys * math.cos(a_), ys * math.sin(a_), r])
            for sv in np.linspace(dl / 2 + L_s, dl / 2, n):  # B: back the other way
                xz = st(sv); pts.append([xz[0], -ys, xz[1]])
            for a_ in np.linspace(-math.pi / 2, math.pi / 2, n // 20)[1:-1]:  # U-turn at x=+dl/2 bulging -x
                pts.append([dl / 2 - ys * math.cos(a_), ys * math.sin(a_), r])
            return np.array(pts)
        def chords(r):
            Q = path(r); k_ = 0; out_ = [Q[0]]
            for _ in range(N_ - 1):
                j_ = k_ + 1
                while j_ < len(Q) and np.linalg.norm(Q[j_] - out_[-1]) < d_: j_ += 1
                if j_ >= len(Q): return None, np.array(out_)
                out_.append(Q[j_]); k_ = j_
            return float(np.linalg.norm(out_[-1] - out_[0])), np.array(out_)
        lo_r, hi_r = 0.0031, 0.03
        for _ in range(40):
            mr = (lo_r + hi_r) / 2; cl, _q = chords(mr)
            if cl is None or cl < d_: lo_r = mr  # path too short for the band (ran out / gap under one spacing): grow
            else: hi_r = mr
        cl, Ql = chords(mr)
        if cl is None or abs(cl - d_) > 0.15 * d_:
            raise RuntimeError(f"wind {wb}: no closing radius (r {mr:.4f}, last chord {cl}, spacing {d_:.4f})")
        rmin = 0.0028 + 0.0003
        Bw = np.stack([ex, ey, ez], 1)
        Wc = o_c + Ql @ Bw.T
        poses_ = {}
        for i_, b_ in enumerate(links_):
            t_ = Wc[(i_ + 1) % N_] - Wc[i_ - 1]; t_ /= np.linalg.norm(t_)
            q_ = Ql[i_]; ow = np.array([q_[0], 0.0, q_[2]]); ow = Bw @ ow
            ow -= t_ * (ow @ t_); ow = ow / max(np.linalg.norm(ow), 1e-9)
            # R maps (lt, lo, lt x lo) -> (t, ow, t x ow)
            A_ = np.stack([lt, lo, np.cross(lt, lo)], 1); B_ = np.stack([t_, ow, np.cross(t_, ow)], 1)
            R_ = B_ @ A_.T; qx = _Rw.from_matrix(R_).as_quat()
            L1.set_world_pose(stage, b_, Wc[i_], qx); poses_[b_] = (Wc[i_], qx)
        _wind_links[wb] = links_
        res.setdefault("wind", {})[wb] = {"around": wc["around"], "links": N_, "centre_spacing_m": round(d_, 5), "stadium_r_m": round(mr, 5),
            "closing_chord_m": round(cl, 5), "cord_to_card_gap_m": round(mr - rmin, 5), "waist_half_width_m": hw,
            "strand_half_gap_m": ys, "uturn_gap_m": dl, "max_chord_err_m": round(float(np.max(np.abs(np.linalg.norm(np.roll(Wc, -1, 0) - Wc, axis=1) - d_))), 6)}
        if mr - rmin < 0:
            raise RuntimeError(f"wind {wb}: stadium radius {mr:.4f} puts the cord into the card")
        dump()
    pre._local_pts = {}  # no collider points cached from the start poses
    # fixer1p: cfg "reshape" {item: {"mode": "roll", "grid": [rows, cols], "pitch_m", "r0_m"}} (goal-construction tooling,
    # coordinator ruling 2026-11-13, GX011138: the band is rolled before it is bagged): a deformable strip item (a
    # rows x cols grid sim mesh, row-major, rows along the strip) is ROLLED into an Archimedean spiral about its width
    # axis before the layout. Isometric: every row keeps its rest arc length along the strip (rest row-centroid arc
    # length mapped onto spiral arc length), every column its rest width offset; rest shape untouched (points only).
    # The rolled item is then laid out, tented and draped like any other item (not held), and its DRAPED points are
    # written into the goal's deformable_points. Off unless the cfg names the item.
    def _fold_volume(_it, _rs):
        # fixer1ai (coordinator approval 2026-11-14, GX011128 "fold the two wrist weights", goal-construction tooling like
        # fixer1p's roll): a VOLUMETRIC soft body (TetMesh, one connected tet mesh) is folded in half about a width-axis
        # hinge. Points only: the rest shape, material and mesh are untouched; no mechanism. In the rest frame (axis_rest =
        # length, up_rest = thickness), B = the part within hinge_from_min_end_m[0] of the min end goes over the up face
        # (over "top") or under the bottom face ("bottom") as the rigid 180-degree turn x' = 2*xm - x, z' = 2*zc - z (zc = face
        # +- gap_m / 2), A = the part beyond hinge_from_min_end_m[1] stays; the hinge nodes in between take the shape of
        # least strain (sum over tets of (|Green strain|^2 + 2 log^2 J)^2, J > 0 barrier), reached by continuation (B
        # turned in `steps` increments, every step re-minimised from the last valid shape). Then checked: every tet J > 0,
        # edge length ratio and tet volume ratio (J) inside the cfg tolerances, total volume within vol_tol, no vertex
        # inside another tet, no boundary edge through a boundary triangle, folded layers >= gap_m * 0.9 apart.
        from scipy.optimize import minimize as _min
        _prim = stage.GetPrimAtPath(pre.deformable_of(_it))
        _ta = _prim.GetAttribute("omniphysics:restTetVtxIndices")
        _T = np.asarray((_ta.Get() if _ta and _ta.Get() is not None else _prim.GetAttribute("tetVertexIndices").Get()), int).reshape(-1, 4)
        _Rl = np.asarray(_prim.GetAttribute("omniphysics:restShapePoints").Get(), float)
        _P = pre.deform_points(pre.deformable_of(_it))
        if len(_Rl) != len(_P) or _T.max() >= len(_Rl):
            raise RuntimeError(f"reshape {_it}: fold needs a TetMesh whose rest points match its points")
        _u = np.asarray(_rs.get("axis_rest", [1.0, 0.0, 0.0]), float); _u /= np.linalg.norm(_u)
        _w = np.asarray(_rs.get("up_rest", [0.0, 0.0, 1.0]), float); _w = _w - (_w @ _u) * _u; _w /= np.linalg.norm(_w)
        _v = np.cross(_w, _u)
        _c = _Rl.mean(0)
        _Q = np.stack([(_Rl - _c) @ _u, (_Rl - _c) @ _v, (_Rl - _c) @ _w], 1)  # (x along, y across, z up), rest frame
        _x0 = float(_Q[:, 0].min())
        _bl, _al = (_x0 + float(h) for h in _rs["hinge_from_min_end_m"])
        _xm = _x0 + float(_rs["mirror_from_min_end_m"])
        _g = float(_rs.get("gap_m", 0.002))
        _over = _rs.get("over", "top")
        _zc = (float(_Q[:, 2].max()) + _g / 2) if _over == "top" else (float(_Q[:, 2].min()) - _g / 2)
        _B, _A = _Q[:, 0] <= _bl, _Q[:, 0] >= _al
        _free = np.where(~(_A | _B))[0]
        if not len(_free) or not _B.any() or not _A.any():
            raise RuntimeError(f"reshape {_it}: fold hinge {_rs['hinge_from_min_end_m']} leaves no hinge / no B / no A")
        _Dm = np.stack([_Q[_T[:, k]] - _Q[_T[:, 0]] for k in (1, 2, 3)], 2)
        _DmI = np.linalg.inv(_Dm)

        def _F(X):
            return np.stack([X[_T[:, k]] - X[_T[:, 0]] for k in (1, 2, 3)], 2) @ _DmI

        def _eg(X, k=2.0, j0=0.3, kb=1e3):
            F = _F(X)
            f0, f1, f2 = F[:, :, 0], F[:, :, 1], F[:, :, 2]
            cof = np.stack([np.cross(f1, f2), np.cross(f2, f0), np.cross(f0, f1)], 2)
            J = (f0 * cof[:, :, 0]).sum(1)
            E = 0.5 * (np.transpose(F, (0, 2, 1)) @ F - np.eye(3))
            Jc = np.maximum(J, j0); lJ = np.log(Jc); lo = J < j0
            psi = (E ** 2).sum((1, 2)) + k * lJ ** 2 + kb * np.where(lo, (j0 - J) ** 2, 0.0)
            Pk = 2.0 * F @ E + np.where(lo, -2 * kb * (j0 - J), 2 * k * lJ / Jc)[:, None, None] * cof
            Pk = (2.0 * psi)[:, None, None] * Pk
            H = Pk @ np.transpose(_DmI, (0, 2, 1))
            G = np.zeros_like(X)
            for c_ in range(3):
                np.add.at(G, _T[:, c_ + 1], H[:, :, c_])
                np.add.at(G, _T[:, 0], -H[:, :, c_])
            return float((psi ** 2).sum()), G

        _tip = _Q[_B][np.argmin(_Q[_B, 0])]
        _sg = 1.0 if (_zc + (_tip[0] - _xm) * (-math.sin(0.1)) + (_tip[2] - _zc) * math.cos(0.1)) > _tip[2] else -1.0
        if _over != "top":
            _sg = -_sg
        X = _Q.copy()
        _planar = bool(_rs.get("planar", False))
        # fixer1al (coordinator ruling 2026-11-14): cfg "hinge_in_stack": true keeps every hinge node inside the z range of the stack
        # (A and the turned B at each step, +- hinge_margin_m) via L-BFGS-B bounds: no strap loop above / below the folded layers.
        _flat = bool(_rs.get("hinge_in_stack", False))
        _hm = float(_rs.get("hinge_margin_m", 0.0))

        def _bk(Xc):
            if not _flat:
                return {}
            _zl = float(Xc[_A | _B, 2].min()) - _hm
            _zh = float(Xc[_A | _B, 2].max()) + _hm
            return {"bounds": [(None, None), (None, None), (_zl, _zh)] * len(_free)}
        _steps = int(_rs.get("steps", 36))
        _wf = np.clip((_al - _Q[_free, 0]) / (_al - _bl), 0, 1)
        for st in range(1, _steps + 1):
            th = _sg * math.pi * st / _steps
            cs, sn = math.cos(th), math.sin(th)
            Xn = X.copy()
            dx, dz = _Q[_B, 0] - _xm, _Q[_B, 2] - _zc
            Xn[_B, 0], Xn[_B, 2] = _xm + cs * dx + sn * dz, _zc - sn * dx + cs * dz

            def fg(z_, Xb=Xn):
                Y = Xb.copy(); Y[_free] = z_.reshape(-1, 3)
                e_, G_ = _eg(Y)
                if _planar:  # the fold stays in the length-thickness plane (no sideways bulge)
                    G_[:, 1] = 0.0
                return e_, G_[_free].ravel()
            tw = th * _wf
            v1 = X[_free].copy()
            ddx, ddz = X[_free, 0] - _xm, X[_free, 2] - _zc
            v1[:, 0], v1[:, 2] = _xm + np.cos(tw) * ddx + np.sin(tw) * ddz, _zc - np.sin(tw) * ddx + np.cos(tw) * ddz
            v0 = min((X[_free].copy(), v1), key=lambda vv: fg(vv.ravel())[0])
            r_ = _min(fg, v0.ravel(), jac=True, method="L-BFGS-B", **_bk(Xn), options={"maxiter": 400, "maxcor": 30, "gtol": 1e-9, "ftol": 1e-12})
            Xn[_free] = r_.x.reshape(-1, 3)
            X = Xn
        r_ = _min(fg, X[_free].ravel(), jac=True, method="L-BFGS-B", **_bk(X), options={"maxiter": 5000, "maxcor": 30, "gtol": 1e-9, "ftol": 1e-12})
        X[_free] = r_.x.reshape(-1, 3)
        # checks
        J = np.linalg.det(_F(X))
        _Ed = np.unique(np.sort(np.concatenate([_T[:, [i, j]] for i in range(4) for j in range(i + 1, 4)]), 1), axis=0)
        _er = np.linalg.norm(X[_Ed[:, 0]] - X[_Ed[:, 1]], axis=1) / np.linalg.norm(_Q[_Ed[:, 0]] - _Q[_Ed[:, 1]], axis=1)
        _vr = float(np.linalg.det(np.stack([X[_T[:, k]] - X[_T[:, 0]] for k in (1, 2, 3)], 2)).sum() / np.linalg.det(_Dm).sum())
        _fc = np.sort(np.concatenate([_T[:, [0, 1, 2]], _T[:, [0, 1, 3]], _T[:, [0, 2, 3]], _T[:, [1, 2, 3]]]), 1)
        _uf, _cf = np.unique(_fc, axis=0, return_counts=True)
        _BF = _uf[_cf == 1]
        _BE = np.unique(np.sort(np.concatenate([_BF[:, [0, 1]], _BF[:, [1, 2]], _BF[:, [0, 2]]]), 1), axis=0)
        _hits = 0
        P0_, d_ = X[_BE[:, 0]], X[_BE[:, 1]] - X[_BE[:, 0]]
        for f_ in _BF:
            a_, e1, e2 = X[f_[0]], X[f_[1]] - X[f_[0]], X[f_[2]] - X[f_[0]]
            h_ = np.cross(d_, e2); det_ = h_ @ e1; ok_ = np.abs(det_) > 1e-12
            iv = np.where(ok_, 1.0 / np.where(ok_, det_, 1.0), 0.0)
            s_ = P0_ - a_; uu = iv * (s_ * h_).sum(1); q_ = np.cross(s_, e1); vv = iv * (d_ * q_).sum(1); tt = iv * (q_ @ e2)
            sh = (_BE[:, :, None] == f_[None, None, :]).any((1, 2))
            _hits += int((ok_ & ~sh & (uu > 1e-6) & (vv > 1e-6) & (uu + vv < 1 - 1e-6) & (tt > 1e-6) & (tt < 1 - 1e-6)).sum())
        _DI = np.linalg.inv(np.stack([X[_T[:, k]] - X[_T[:, 0]] for k in (1, 2, 3)], 2))
        _inside = 0
        for vi in range(len(X)):
            bb = np.einsum("mij,mj->mi", _DI, X[vi] - X[_T[:, 0]])
            _inside += int((((np.c_[1 - bb.sum(1), bb]) > 1e-7).all(1) & ~(_T == vi).any(1)).any())
        _bv = np.unique(_BF)
        _Dx = np.linalg.norm(X[_bv][:, None] - X[_bv][None], axis=2)
        _Dr = np.linalg.norm(_Q[_bv][:, None] - _Q[_bv][None], axis=2)
        _layer_gap = float(np.where(_Dr > float(_rs.get("layer_ring_m", 0.02)), _Dx, np.inf).min())
        _el, _eh = map(float, _rs.get("edge_ratio_range", [0.5, 1.5]))
        _jl, _jh = map(float, _rs.get("tet_J_range", [0.6, 1.4]))
        _vt = float(_rs.get("vol_tol", 0.05))
        rep_ = {"mode": "fold", "over": _over, "hinge_from_min_end_m": _rs["hinge_from_min_end_m"], "mirror_from_min_end_m": _rs["mirror_from_min_end_m"],
                "gap_m": _g, "planar": _planar, "hinge_nodes": int(len(_free)), "b_nodes": int(_B.sum()), "a_nodes": int(_A.sum()), "steps": _steps,
                "edge_ratio_min": round(float(_er.min()), 4), "edge_ratio_max": round(float(_er.max()), 4),
                "edge_ratio_p1_p99": [round(float(np.percentile(_er, 1)), 4), round(float(np.percentile(_er, 99)), 4)],
                "tet_J_min": round(float(J.min()), 4), "tet_J_max": round(float(J.max()), 4), "volume_ratio": round(_vr, 5),
                "self_intersections": _hits, "vertices_inside_other_tets": _inside, "layer_gap_min_m": round(_layer_gap, 5),
                "opt_energy": round(float(r_.fun), 4)}
        if _flat:
            rep_["hinge_in_stack"] = True
            rep_["hinge_margin_m"] = _hm
        bad_ = []
        if not (_el <= _er.min() and _er.max() <= _eh):
            bad_.append(f"edge ratio {_er.min():.3f}..{_er.max():.3f} outside {_el}..{_eh}")
        if not (_jl <= J.min() and J.max() <= _jh):
            bad_.append(f"tet J {J.min():.3f}..{J.max():.3f} outside {_jl}..{_jh}")
        if abs(_vr - 1.0) > _vt:
            bad_.append(f"volume ratio {_vr:.4f} outside 1 +- {_vt}")
        if _hits or _inside:
            bad_.append(f"self-intersection ({_hits} edge/triangle, {_inside} vertices inside tets)")
        if _layer_gap < 0.9 * _g:
            bad_.append(f"folded layers {_layer_gap*1000:.2f} mm apart (< 0.9 x gap)")
        if bad_:
            res.setdefault("reshape", {})[_it] = rep_
            raise RuntimeError(f"reshape {_it}: fold " + "; ".join(bad_))
        # world: the rest frame fitted rigidly onto the item's current points; the folded body's bottom where the item's was
        Xl = _c + X[:, :1] * _u + X[:, 1:2] * _v + X[:, 2:3] * _w
        A_, B_ = _Rl - _Rl.mean(0), _P - _P.mean(0)
        U_, _s, Vt_ = np.linalg.svd(A_.T @ B_)
        D_ = np.diag([1, 1, np.sign(np.linalg.det(Vt_.T @ U_.T))])
        Rw_ = Vt_.T @ D_ @ U_.T
        N_ = (Xl - _Rl.mean(0)) @ Rw_.T + _P.mean(0)
        N_[:, 2] += float(_P[:, 2].min()) - float(N_[:, 2].min())
        rep_["extent_m"] = np.round(np.ptp(N_, axis=0), 4).tolist()
        return N_, rep_

    reshaped = {}
    if cfg.get("reshape") and a.start:
        raise RuntimeError("reshape is goal-mode tooling only")
    for _it, _rs in (cfg.get("reshape") or {}).items():
        if _rs.get("mode") == "fold":  # fixer1ai: volumetric fold
            if pre.deformable_of(_it) is None:
                raise RuntimeError(f"reshape {_it}: not a deformable")
            _N, _rp = _fold_volume(_it, _rs)
            _lg: dict = {}
            L1.apply_deformable_points(stage, {"deformable_points": {_it: {"points": _N.tolist(), "frame": "world"}}}, pre, _lg)
            if _lg.get("errors"):
                raise RuntimeError(f"reshape {_it}: {_lg['errors']}")
            pre._local_pts = {}
            reshaped[_it] = pre.deformable_of(_it)
            res.setdefault("reshape", {})[_it] = _rp
            dump()
            continue
        if _rs.get("mode") != "roll":
            raise RuntimeError(f"reshape {_it}: mode {_rs.get('mode')!r} (roll | fold)")
        _dp = pre.deformable_of(_it)
        if _dp is None:
            raise RuntimeError(f"reshape {_it}: not a deformable")
        _prim = stage.GetPrimAtPath(_dp)
        _nr, _nc = map(int, _rs["grid"])
        _rest = np.asarray(_prim.GetAttribute("omniphysics:restShapePoints").Get(), float)
        _P = pre.deform_points(_dp)
        if len(_rest) != _nr * _nc or len(_P) != _nr * _nc:
            raise RuntimeError(f"reshape {_it}: {len(_rest)} rest points != grid {_nr}x{_nc}")
        _G = _rest.reshape(_nr, _nc, 3)
        _wc = np.linalg.norm(np.diff(_G, axis=1), axis=2)  # column steps per row (rest)
        if float(np.ptp(_wc, axis=0).max()) > 1e-4:
            raise RuntimeError(f"reshape {_it}: column steps differ between rows (not a row-major strip grid)")
        _wj = np.r_[0.0, np.cumsum(_wc.mean(0))]
        _wj = _wj - _wj.mean()
        _cen = _G.mean(1)
        _tri = np.asarray(_prim.GetAttribute("omniphysics:restTriVtxIndices").Get()).reshape(-1, 3)
        _E = np.unique(np.sort(np.r_[_tri[:, [0, 1]], _tri[:, [1, 2]], _tri[:, [2, 0]]], 1), axis=0)
        _loop = bool(((_E[:, 0] // _nc == 0) & (_E[:, 1] // _nc == _nr - 1)).any())  # a closed band (row 0 joins the last row)
        _stp = np.linalg.norm(np.diff(np.r_[_cen, _cen[:1]] if _loop else _cen, axis=0), axis=1)
        _si = np.r_[0.0, np.cumsum(_stp)][:_nr]
        _Ls = float(_stp.sum())
        _pitch, _r0 = float(_rs.get("pitch_m", 0.0025)), float(_rs.get("r0_m", 0.006))
        # the path: open strip = one spiral r0 + pitch*th/2pi; loop = flattened double layer (gap d) rolled: inner spiral
        # out to th1, a fold (semicircle, diameter d), the outer layer (r + d) back in, a fold back to the start; the
        # turn pitch is 2*d so the layers of successive turns stay d apart
        _d = _pitch
        _b = (2 * _d if _loop else _d) / (2 * math.pi)

        def _spiral(th, off):
            r_ = _r0 + off + _b * th
            return np.stack([r_ * np.cos(th), r_ * np.sin(th)], 1)

        def _semi(th, r_in, n_=60):  # from radius r_in to r_in + d at angle th, bulging forward (+theta side)
            c_ = (r_in + 0.5 * _d) * np.array([math.cos(th), math.sin(th)])
            rd = np.array([math.cos(th), math.sin(th)]); tg = np.array([-math.sin(th), math.cos(th)])
            ph = np.linspace(math.pi, 0.0, n_)
            return c_[None] + 0.5 * _d * (np.cos(ph)[:, None] * rd[None] + np.sin(ph)[:, None] * tg[None])

        def _path(th1):
            if not _loop:
                return _spiral(np.linspace(0.0, th1, 20001), 0.0)
            ti = np.linspace(0.0, th1, 20001)
            s1 = _semi(th1, _r0 + _b * th1)
            s2 = _semi(0.0, _r0)[::-1] * np.array([1.0, -1.0])  # the start fold bulges backward (-theta side)
            return np.concatenate([_spiral(ti, 0.0), s1[1:], _spiral(ti[::-1], _d)[1:], s2[1:]])

        def _plen(Q):
            return float(np.linalg.norm(np.diff(Q, axis=0), axis=1).sum())

        lo_, hi_ = 0.1, 400.0
        for _ in range(80):
            mid_ = 0.5 * (lo_ + hi_)
            lo_, hi_ = (mid_, hi_) if _plen(_path(mid_)) < _Ls else (lo_, mid_)
        _Q = _path(0.5 * (lo_ + hi_))
        _qa = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(_Q, axis=0), axis=1))]
        # phase: a rest fold (the shortest row step cluster) sits on the outer-end fold of the roll
        _ph = 0.0
        if _loop:
            _fold = int(np.argmin(_stp))
            _s_semi1 = float(_qa[20000] + 0.5 * (_qa[20000 + 59] - _qa[20000]))
            _ph = (_si[_fold] + 0.5 * _stp[_fold]) - _s_semi1
        _sq = np.mod(_si - _ph, _qa[-1])
        _xy = np.stack([np.interp(_sq, _qa, _Q[:, 0]), np.interp(_sq, _qa, _Q[:, 1])], 1)
        _ri = np.linalg.norm(_xy, axis=1)
        _thi = np.arctan2(_xy[:, 1], _xy[:, 0])
        # world frame of the roll: axis = the strip's width direction now (horizontal), centred where the item is
        _PG = _P.reshape(_nr, _nc, 3)
        _ax = (_PG[:, -1] - _PG[:, 0]).mean(0)
        _ax[2] = 0.0
        _ax /= np.linalg.norm(_ax)
        _ea = np.cross(np.array([0.0, 0.0, 1.0]), _ax)
        _ez = np.array([0.0, 0.0, 1.0])
        _Rout = float(_ri.max())
        _ctr = _P.mean(0)
        _ctr[2] = float(_P[:, 2].min()) + _Rout  # the roll's bottom where the item's bottom was
        _rad = _xy[:, :1] * _ea[None] + _xy[:, 1:] * _ez[None]  # (rows, 3)
        _N = (_ctr[None, None] + _rad[:, None, :] + _wj[None, :, None] * _ax[None, None]).reshape(-1, 3)
        _lr = np.linalg.norm(_rest[_E[:, 0]] - _rest[_E[:, 1]], axis=1)
        _ln = np.linalg.norm(_N[_E[:, 0]] - _N[_E[:, 1]], axis=1)
        _st = _ln / np.maximum(_lr, 1e-9)
        if float(_st.max()) > 1.0 + float(_rs.get("max_stretch", 0.005)):
            raise RuntimeError(f"reshape {_it}: roll stretches an edge {float(_st.max()):.4f} x rest")
        # clearance between turns (non-neighbour rows, same column): the pitch less the rows' chord sag
        _rows = _N.reshape(_nr, _nc, 3)[:, _nc // 2]
        _dm = np.linalg.norm(_rows[:, None] - _rows[None], axis=2)
        _ii, _jj = np.meshgrid(np.arange(_nr), np.arange(_nr), indexing="ij")
        _ds = np.abs(_si[:, None] - _si[None])
        _ds = np.minimum(_ds, _Ls - _ds) if _loop else _ds
        _far = _ds > 3 * _d
        _turn_min = float(_dm[_far].min()) if _far.any() else None
        _lg: dict = {}
        L1.apply_deformable_points(stage, {"deformable_points": {_it: {"points": _N.tolist(), "frame": "world"}}}, pre, _lg)
        if _lg.get("errors"):
            raise RuntimeError(f"reshape {_it}: {_lg['errors']}")
        pre._local_pts = {}
        reshaped[_it] = _dp
        res.setdefault("reshape", {})[_it] = {"mode": "roll", "grid": [_nr, _nc], "strip_length_m": round(_Ls, 4),
                                             "width_m": round(float(np.ptp(_wj)), 4), "pitch_m": _pitch, "r0_m": _r0,
                                             "closed_loop": _loop, "turns": round(0.5 * (lo_ + hi_) / (2 * math.pi), 3), "phase_m": round(float(_ph), 4),
                                             "outer_diameter_m": round(2 * _Rout, 4), "axis_world": np.round(_ax, 4).tolist(),
                                             "edge_ratio_max": round(float(_st.max()), 5), "edge_ratio_min": round(float(_st.min()), 5),
                                             "edge_ratio_p95_abs_dev": round(float(np.percentile(np.abs(_st - 1), 95)), 5),
                                             "turn_gap_min_m": None if _turn_min is None else round(_turn_min, 5)}
    film_off, top_idx, seam_gap = {}, {}, {}
    _riders_all = set()  # fixer1n: carried items that are not bag items (their goal poses are written below)
    new_points, layers_info, item_shift, bag_frame = {}, {}, {}, {}
    all_items = sorted({i for v in bag_items.values() for i in v})
    for bag, items in bag_items.items():
        dp = pre.deformable_of(bag)
        prim = stage.GetPrimAtPath(dp)
        co = float(prim.GetAttribute("physxCollision:contactOffset").Get() or 0.002)
        ro = float(prim.GetAttribute("physxCollision:restOffset").Get() or 0.0005)
        clear = float(cfg.get("clear_m", max(co, ro) + 0.001))
        gap = float(cfg.get("gap_m", 0.0005))
        film_off[bag] = (co, ro, clear)
        P = pre.deform_points(dp)  # posed (rigid) start shape, world
        if bag in _goal_dp and not a.start:
            # fixer1k: the goal places this bag by its points (2dc16d71's zip bags), not by a pose: fit the flat rest onto
            # the GOAL shape (was: the start shape, so the items went to their goal poses and the bag stayed at its start)
            _sp = _goal_dp[bag]
            if _sp.get("frame", "world") != "world":
                raise RuntimeError(f"{bag}: goal deformable_points frame {_sp.get('frame')!r} not supported by the packer")
            _G = np.asarray(_sp["points"], float) if "points" in _sp else np.load(str(Path(a.goal).resolve().parent / _sp["file"])).astype(float)
            _G = _G.reshape(-1, 3)
            if len(_G) != len(P):
                raise RuntimeError(f"{bag}: goal deformable_points {len(_G)} != {len(P)} points")
            P = _G
            res.setdefault("bag_target", {})[bag] = "goal deformable_points"
        rest = prim.GetAttribute("omniphysics:restShapePoints").Get()
        if rest is None or len(rest) != len(P):
            raise RuntimeError(f"{bag}: no rest shape matching its points")
        m = de.gf_to_np(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0))
        Rw = np.asarray(rest, float) @ m[:3, :3].T + m[:3, 3]
        # rigid fit rest -> posed start (the start may sag; the rest is the flat bag)
        A, B = Rw - Rw.mean(0), P - P.mean(0)
        U, _, Vt = np.linalg.svd(A.T @ B)
        D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
        Rot = Vt.T @ D @ U.T
        F = (Rw - Rw.mean(0)) @ Rot.T + P.mean(0)
        if a.start:
            F = Rw.copy()  # START mode: the flat rest shape where the prim places it (no fit to the export's crumpled start)
        c0 = F.mean(0)
        w_, v_ = np.linalg.eigh((F - c0).T @ (F - c0))
        n = v_[:, 0] * (1 if v_[2, 0] >= 0 else -1)
        e1 = v_[:, 2]
        if cfg.get("robust_normal"):
            for _ in range(4):
                h_ = (F - c0) @ n
                keep = np.abs(h_) <= 3.0 * float(np.median(np.abs(h_))) + 1e-4
                c0 = F[keep].mean(0)
                w_, v_ = np.linalg.eigh((F[keep] - c0).T @ (F[keep] - c0))
                n = v_[:, 0] * (1 if v_[2, 0] >= 0 else -1)
                e1 = v_[:, 2]
            res.setdefault("robust_normal", {})[bag] = {"kept": int(keep.sum()), "of": len(F), "normal": np.round(n, 4).tolist()}
        _st = cfg.get("standing")
        standing = bool(_st is True or (isinstance(_st, list) and bag in _st))
        if standing:
            # fixer1n: standing-pouch drape mode (approved as packer tooling 2026-11-13): the bag normal is horizontal
            # (the goal stands the pouch up); u runs up the pouch (bottom seam -> mouth), the items are held upright
            # (their goal orientation), and gravity runs along the pouch, so the item block sits low, by the bottom seam
            zw = np.array([0.0, 0.0, 1.0])
            e1 = zw - (zw @ n) * n
            if np.linalg.norm(e1) < 0.5:
                raise RuntimeError(f"{bag}: standing mode but the bag normal {np.round(n, 3)} is not horizontal")
            e1 = e1 / np.linalg.norm(e1)
        e2 = np.cross(n, e1)
        if standing:
            res.setdefault("standing", {})[bag] = {"normal": np.round(n, 4).tolist(), "u_up": np.round(e1, 4).tolist()}
        elif n[2] < (0.05 if cfg.get("allow_tilt") else 0.5):
            raise RuntimeError(f"{bag}: bag normal {np.round(n, 3)} is not up (a standing bag needs its own drape setup)")
        Bm = np.stack([e1, e2, n], 1)
        bag_frame[bag] = (c0, Bm)
        Fl = (F - c0) @ Bm
        h = Fl[:, 2]
        eps = 0.3 * float(np.median(np.abs(h)))
        top, bot = np.where(h > eps)[0], np.where(h < -eps)[0]
        # bottom layer where the posed bag's bottom layer is (along n)
        dz = float(np.median((P[bot] - F[bot]) @ n)) if not a.start else 0.0
        F = F + dz * n
        Fl[:, 2] += dz
        h0 = float(np.median(Fl[bot, 2]))
        ulo, uhi = np.percentile(Fl[bot, 0], [1, 99])
        vlo, vhi = np.percentile(Fl[bot, 1], [1, 99])
        layers_info[bag] = {"n_points": len(P), "top": len(top), "bottom": len(bot), "seam_or_other": len(P) - len(top) - len(bot),
                            "eps_m": round(eps, 5), "normal": np.round(n, 4).tolist(), "interior_uv": [round(ulo, 4), round(uhi, 4), round(vlo, 4), round(vhi, 4)],
                            "contact_offset": co, "rest_offset": ro, "clear_m": clear, "rest_to_start_dz_m": round(dz, 5)}
        # items onto the bottom film, held
        plateaus, placed = [], []
        Xs = {it: (item_points(it) - c0) @ Bm for it in items}
        # fixer1n: cfg carried {item: carrier}: an item inside another item of this bag (8c34603b's ring in its closed case)
        # moves rigidly with its carrier and is never stacked or laid out on its own (was: stacked on top of the case lid)
        carried = {k: v for k, v in (cfg.get("carried") or {}).items() if v in items}
        riders = lambda it: [k for k, v in carried.items() if v == it]
        for rk in carried:  # a rider that is not itself an item of this bag (bec580c8's ring in its case): carried, never stacked
            if rk not in Xs:
                Xs[rk] = (item_points(rk) - c0) @ Bm
                _riders_all.add(rk)
        grid = (cfg.get("grid") or {}).get(bag)
        if grid:
            # per-scene layout (the task's items, in this bag): a cols x rows grid centred in the bag, each item keeping
            # its orientation; recorded in pack_result.json
            order = sorted(i for i in items if i not in carried)
            if grid.get("align", True):
                # each item turned about the bag normal so its footprint's long side runs along u (its pose in the bag
                # is not part of the task)
                for it in order:
                    X2 = Xs[it][:, :2] - Xs[it][:, :2].mean(0)
                    ww, vv = np.linalg.eigh(X2.T @ X2)
                    ang = -math.atan2(vv[1, 1], vv[0, 1])
                    cs, sn = math.cos(ang), math.sin(ang)
                    Rl = np.array([[cs, -sn, 0], [sn, cs, 0], [0, 0, 1.0]])
                    Rw_ = Bm @ Rl @ Bm.T
                    cw0 = c0 + Bm @ Xs[it].mean(0)
                    move_item(it, np.zeros(3), Rw_, cw0)
                    for rk in riders(it):
                        move_item(rk, np.zeros(3), Rw_, cw0)
                        Xs[rk] = ((Xs[rk] - Xs[it].mean(0)) @ Rl.T) + Xs[it].mean(0)
                    Xs[it] = ((Xs[it] - Xs[it].mean(0)) @ Rl.T) + Xs[it].mean(0)
            cols, rows, gg = int(grid["cols"]), int(grid["rows"]), float(grid.get("gap_m", 0.003))
            ext = {it: (np.ptp(Xs[it][:, 0]), np.ptp(Xs[it][:, 1])) for it in order}
            cw, rh = max(e[0] for e in ext.values()), max(e[1] for e in ext.values())
            W_, H_ = cols * cw + (cols - 1) * gg, rows * rh + (rows - 1) * gg
            uc, vc = (ulo + uhi) / 2 + float(grid.get("du", 0)), (vlo + vhi) / 2 + float(grid.get("dv", 0))
            if grid.get("closed_end_margin_m") is not None:
                # fixer1t: the block sits against the closed end, margin_m from the interior edge (the mouth end is left
                # empty for fold_after_pack mode mouth_roll); the mouth is the rest mesh's open boundary (edges of one triangle)
                _trg = np.asarray(prim.GetAttribute("omniphysics:restTriVtxIndices").Get()).reshape(-1, 3)
                _eg = np.sort(np.r_[_trg[:, [0, 1]], _trg[:, [1, 2]], _trg[:, [2, 0]]], 1)
                _ue, _ce = np.unique(_eg, axis=0, return_counts=True)
                _bv = np.unique(_ue[_ce == 1].ravel())
                if not len(_bv):
                    raise RuntimeError(f"{bag}: grid closed_end_margin_m but the bag mesh has no open boundary (mouth)")
                _um = float(Fl[_bv, 0].mean())
                _mg = float(grid["closed_end_margin_m"])
                uc = (ulo + _mg + W_ / 2) if _um > (ulo + uhi) / 2 else (uhi - _mg - W_ / 2)
                res.setdefault("layout", {}).setdefault(bag, {})["closed_end"] = {"mouth_u_m": round(_um, 4), "block_centre_u_m": round(uc, 4)}
            per, nl = cols * rows, int(grid.get("layers", 1))  # fixer1d: k >= cols*rows goes to the next layer (stacked below)
            if len(order) > per * nl:
                raise RuntimeError(f"{bag}: {len(order)} items do not fit grid {cols}x{rows}x{nl}")
            for k, it in enumerate(order):
                ci, ri = (k % per) % cols, (k % per) // cols
                tu = uc - W_ / 2 + cw / 2 + ci * (cw + gg)
                tv = vc - H_ / 2 + rh / 2 + ri * (rh + gg)
                cu = (Xs[it][:, 0].min() + Xs[it][:, 0].max()) / 2
                cv = (Xs[it][:, 1].min() + Xs[it][:, 1].max()) / 2
                dw = (tu - cu) * e1 + (tv - cv) * e2
                move_item(it, dw)
                Xs[it] = Xs[it] + np.array([tu - cu, tv - cv, 0.0])
                for rk in riders(it):
                    move_item(rk, dw)
                    Xs[rk] = Xs[rk] + np.array([tu - cu, tv - cv, 0.0])
            res.setdefault("layout", {})[bag] = {"grid": grid, "cell_m": [round(cw, 4), round(rh, 4)], "block_m": [round(W_, 4), round(H_, 4)]}
        # stacked in their goal order along the normal: each rests on the film or on the items already under it
        for it in sorted((i for i in items if i not in carried), key=lambda k: float(Xs[k][:, 2].min())):
            Xl = Xs[it]
            if riders(it):  # fixer1t: a carrier's footprint / height include its riders (019fdbd0's tie wound round the tag
                # pokes past the tag's faces; was: the tent and the stacking saw the bare tag, the tie went through the film)
                Xl = np.concatenate([Xl] + [Xs[r] for r in riders(it)])
            pad = film_off[it][1] if it in new_points else 0.0  # fixer1l: a nested bag's film surface is its rest offset out
            if it not in new_points and _is_deform(it):
                # fixer1n: a deformable item that is not a bag (019ff5e2's adhesive label): its surface is its rest offset out
                pad = float(stage.GetPrimAtPath(pre.deformable_of(it)).GetAttribute("physxCollision:restOffset").Get() or 0.0005)
            fp = [Xl[:, 0].min() - pad, Xl[:, 0].max() + pad, Xl[:, 1].min() - pad, Xl[:, 1].max() + pad]
            inside = fp[0] > ulo and fp[1] < uhi and fp[2] > vlo and fp[3] < vhi
            d = (h0 + ro + gap) - (float(Xl[:, 2].min()) - pad)
            on = None
            for jt, jfp, jtop in placed:
                sel = (Xl[:, 0] >= jfp[0]) & (Xl[:, 0] <= jfp[1]) & (Xl[:, 1] >= jfp[2]) & (Xl[:, 1] <= jfp[3])
                if sel.any():
                    dj = (jtop + gap) - (float(Xl[sel, 2].min()) - pad)
                    if dj > d:
                        d, on = dj, jt
            bodies, frame = item_bodies(it)
            move_item(it, d * n)
            for rk in riders(it):
                move_item(rk, d * n)
                Xs[rk] = Xs[rk] + np.array([0.0, 0.0, d])
                item_shift[rk] = {"bag": bag, "carried_by": it, "shift_along_normal_m": round(d, 5)}
            if it not in new_points:
                fp_, fq_ = pre.usd_pose(frame)
                goal0.setdefault("poses", {})[it] = [*map(float, fp_), *map(float, fq_)]
            top_h = float(Xl[:, 2].max()) + pad + d
            placed.append((it, fp, top_h))
            _npc = (cfg.get("nested_profile") or {}).get(bag)
            if it in new_points and _npc:
                # fixer1p: cfg nested_profile {outer_bag: {"cell_m": c}}: a nested bag (its tent + contents) is a height
                # profile, not one box: one plateau per c x c cell of its points (its flat seams stay low, only the
                # part over its contents is tall). Off unless the cfg names the outer bag.
                _c = float(_npc.get("cell_m", 0.01))
                _ku = np.floor((Xl[:, 0] - Xl[:, 0].min()) / _c).astype(int)
                _kv = np.floor((Xl[:, 1] - Xl[:, 1].min()) / _c).astype(int)
                _cells = 0
                for _k in set(zip(_ku.tolist(), _kv.tolist())):
                    _m = (_ku == _k[0]) & (_kv == _k[1])
                    _X = Xl[_m]
                    plateaus.append(([_X[:, 0].min() - pad, _X[:, 0].max() + pad, _X[:, 1].min() - pad, _X[:, 1].max() + pad],
                                     float(_X[:, 2].max()) + pad + d + clear + TENT_MARGIN))
                    _cells += 1
                res.setdefault("nested_profile", {})[f"{it}|{bag}"] = {"cell_m": _c, "cells": _cells}
            else:
                plateaus.append((fp, top_h + clear + TENT_MARGIN))
            item_shift[it] = {"bag": bag, "shift_along_normal_m": round(d, 5), "rests_on": on or "bottom film",
                              "footprint_uv": [round(float(x), 4) for x in fp],
                              "inside_bag_interior": bool(inside), "height_m": round(float(np.ptp(Xl[:, 2])), 4), "bodies": len(bodies)}
        top_idx[bag] = top
        # the tent, keeping the film's lengths: the seams start at the items' mid-height (the bottom film's wings rise
        # to them, the top film falls to them) and the wings draw in so each slope is as long as the flat wing was
        cm = clear + TENT_MARGIN
        fu0 = min(fp[0] for fp, _ in plateaus) - cm; fu1 = max(fp[1] for fp, _ in plateaus) + cm
        fv0 = min(fp[2] for fp, _ in plateaus) - cm; fv1 = max(fp[3] for fp, _ in plateaus) + cm
        Htop = max(H for _, H in plateaus)
        hh = (Htop - h0) / 2.0
        hs = h0 + hh
        wings = {"u0": fu0 - ulo, "u1": uhi - fu1, "v0": fv0 - vlo, "v1": vhi - fv1}
        if standing:
            _w0 = hh / 0.97 + float(cfg.get("standing_wing_margin_m", 0.003))
            du_ = (ulo + _w0) - fu0
            if du_ < 0 or wings["u0"] <= hh / 0.97:  # down toward the bottom seam (or up off it), never past the mouth wing
                du_ = min(du_, (uhi - fu1) - _w0) if du_ > 0 else max(du_, -(fu0 - ulo))
                for it in list(items) + [r for r in _riders_all if r not in items and carried.get(r) in items]:
                    move_item(it, du_ * e1)
                fu0, fu1 = fu0 + du_, fu1 + du_
                plateaus = [([fp[0] + du_, fp[1] + du_, fp[2], fp[3]], H) for fp, H in plateaus]
                for it in items:
                    if "footprint_uv" in item_shift.get(it, {}):
                        item_shift[it]["footprint_uv"][0] = round(item_shift[it]["footprint_uv"][0] + du_, 4)
                        item_shift[it]["footprint_uv"][1] = round(item_shift[it]["footprint_uv"][1] + du_, 4)
                res.setdefault("layout", {}).setdefault(bag, {})["standing_block_shift_up_m"] = round(du_, 4)
            wings = {"u0": fu0 - ulo, "u1": uhi - fu1, "v0": fv0 - vlo, "v1": vhi - fv1}
        if min(wings.values()) <= hh / 0.97:
            # the items' block sits against a seam (d678's box at the mouth): centre it in the bag along that axis
            # (the same items in the same bag; recorded as a layout tweak)
            du_ = ((ulo + uhi) - (fu0 + fu1)) / 2 if min(wings["u0"], wings["u1"]) <= hh / 0.97 else 0.0
            dv_ = ((vlo + vhi) - (fv0 + fv1)) / 2 if min(wings["v0"], wings["v1"]) <= hh / 0.97 else 0.0
            dw = du_ * e1 + dv_ * e2
            for it in list(items) + [r for r in _riders_all if r not in items and carried.get(r) in items]:
                move_item(it, dw)
                if it not in new_points:
                    _, frame = item_bodies(it)
                    fp_, fq_ = pre.usd_pose(frame)
                    goal0["poses"][it] = [*map(float, fp_), *map(float, fq_)]
            fu0, fu1, fv0, fv1 = fu0 + du_, fu1 + du_, fv0 + dv_, fv1 + dv_
            plateaus = [([fp[0] + du_, fp[1] + du_, fp[2] + dv_, fp[3] + dv_], H) for fp, H in plateaus]
            res.setdefault("layout", {}).setdefault(bag, {})["centred_in_bag_m"] = [round(du_, 4), round(dv_, 4)]
            wings = {"u0": fu0 - ulo, "u1": uhi - fu1, "v0": fv0 - vlo, "v1": vhi - fv1}
        mode = "keep_length" if min(wings.values()) > hh / 0.97 else "lifted"
        layers_info[bag]["tent_mode"] = mode
        if mode == "lifted":
            # the items fill the bag (85eb's card in its sleeve): no room for wings; the top film is lifted over the
            # items with the seams where they are (it stretches; the drape relaxes it)
            Fn = F.copy()
            u, v = Fl[top, 0], Fl[top, 1]
            Tn = Fl[top, 2].copy()
            for fp, H in plateaus:
                lo_u, hi_u, lo_v, hi_v = fp[0] - cm, fp[1] + cm, fp[2] - cm, fp[3] + cm
                du = np.where(u < lo_u, (u - ulo) / max(lo_u - ulo, 1e-6), np.where(u > hi_u, (uhi - u) / max(uhi - hi_u, 1e-6), 1.0))
                dv = np.where(v < lo_v, (v - vlo) / max(lo_v - vlo, 1e-6), np.where(v > hi_v, (vhi - v) / max(vhi - hi_v, 1e-6), 1.0))
                w = np.clip(np.minimum(du, dv), 0.0, 1.0)
                Tn = np.maximum(Tn, h0 + (H - h0) * w)
            Fn[top] = F[top] + (Tn - Fl[top, 2])[:, None] * n[None]
            new_points[bag] = Fn
            seam_gap[bag] = float(min(fu0 + cm - ulo, uhi - fu1 + cm, fv0 + cm - vlo, vhi - fv1 + cm))
            layers_info[bag].update(tent_plateau_uv=[round(x, 4) for x in (fu0, fu1, fv0, fv1)], tent_height_m=round(Htop - h0, 4),
                                    items_to_seam_min_m=round(seam_gap[bag], 4))
        if mode == "lifted":
            pass
        elif min(wings.values()) <= hh / 0.97:
            raise RuntimeError(f"{bag}: wing {min(wings.values())*1000:.1f} mm too short for a {2*hh*1000:.1f} mm tent "
                               f"(items' block {fu1-fu0:.3f} x {fv1-fv0:.3f} m in a {uhi-ulo:.3f} x {vhi-vlo:.3f} m bag): needs a layout")
        if mode == "keep_length":
            cw_ = {k: math.sqrt(1.0 - (hh / w) ** 2) for k, w in wings.items()}

            def axis(x, a0, a1, lo, hi, c0_, c1_):
                t = np.zeros_like(x)
                xn = x.copy()
                m0, m1 = x < a0, x > a1
                t[m0] = (a0 - x[m0]) / (a0 - lo)
                t[m1] = (x[m1] - a1) / (hi - a1)
                s0 = np.minimum(a0 - x[m0], a0 - lo)
                s1 = np.minimum(x[m1] - a1, hi - a1)
                xn[m0] = a0 - s0 * c0_ - np.maximum(a0 - x[m0] - (a0 - lo), 0)
                xn[m1] = a1 + s1 * c1_ + np.maximum(x[m1] - a1 - (hi - a1), 0)
                return xn, t

            un, tu_ = axis(Fl[:, 0], fu0, fu1, ulo, uhi, cw_["u0"], cw_["u1"])
            vn, tv_ = axis(Fl[:, 1], fv0, fv1, vlo, vhi, cw_["v0"], cw_["v1"])
            traw = np.maximum(tu_, tv_)
            t = np.clip(traw, 0.0, 1.0)
            hmid = (float(np.median(Fl[top, 2])) + h0) / 2
            hn = hs + (Fl[:, 2] - hmid)  # seams / lips / anything past the wings: their rest offsets, at seam height
                # inside the bag every vertex is top or bottom film (by side of the mid-plane); seams / lips lie past the wings
            it_ = Fl[:, 2] > hmid
            ib_ = ~it_
            inner = traw < 1.0
            hn[it_ & inner] = Htop - hh * t[it_ & inner]
            hn[ib_ & inner] = h0 + hh * t[ib_ & inner]
            Fn = c0 + np.stack([un, vn, hn], 1) @ Bm.T
            new_points[bag] = Fn
            layers_info[bag].update(tent_plateau_uv=[round(x, 4) for x in (fu0, fu1, fv0, fv1)], tent_height_m=round(Htop - h0, 4),
                                    seam_height_m=round(hh, 4), wing_m={k: round(w, 4) for k, w in wings.items()},
                                    wing_draw_in={k: round(c, 3) for k, c in cw_.items()})
        # strain of the start shape against the rest (edge length ratio)
        mesh = UsdGeom.Mesh(prim)
        E = tri_edges(np.asarray(mesh.GetFaceVertexIndicesAttr().Get()), np.asarray(mesh.GetFaceVertexCountsAttr().Get()))
        lr0 = np.linalg.norm(Rw[E[:, 0]] - Rw[E[:, 1]], axis=1)
        ln0 = np.linalg.norm(Fn[E[:, 0]] - Fn[E[:, 1]], axis=1)
        layers_info[bag]["tent_edge_stretch_max_unrelaxed"] = round(float((ln0 / np.maximum(lr0, 1e-9)).max()), 3)
        # relax the tent toward the film's rest lengths (edge projections; the bottom film under the items fixed, every
        # point kept out of the items' clearance block): the film starts unstretched, so the drape does not yank
        Xr = (Fn - c0) @ Bm
        fu0_, fu1_, fv0_, fv1_ = (layers_info[bag].get("tent_plateau_uv") or [0, 0, 0, 0])
        Htop_ = h0 + float(layers_info[bag].get("tent_height_m") or 0.0)
        side = Xr[:, 2] > (h0 + Htop_) / 2  # above the items' mid-height: top film
        _prof = bool((cfg.get("nested_profile") or {}).get(bag)) and layers_info[bag].get("tent_mode") == "lifted"
        if _prof:  # fixer1p: the top film is the top layer (not "above mid-height": over the low cells it is low)
            side = np.zeros(len(Xr), bool)
            side[top] = True
            _ex = cm + float(np.median(lr0))  # out by one film edge too: an edge from a tall cell to a low one keeps its midpoint clear
            _pl = [(fp[0] - _ex, fp[1] + _ex, fp[2] - _ex, fp[3] + _ex, H) for fp, H in plateaus]
        blk = (Xr[:, 0] > fu0_) & (Xr[:, 0] < fu1_) & (Xr[:, 1] > fv0_) & (Xr[:, 1] < fv1_)
        fixed = blk & ~side
        X0 = Xr.copy()
        for _ in range(int(cfg.get("relax_iters", 400))):
            dvec = Xr[E[:, 1]] - Xr[E[:, 0]]
            ln_ = np.linalg.norm(dvec, axis=1) + 1e-12
            corr = (0.5 * (ln_ - lr0) / ln_)[:, None] * dvec
            acc = np.zeros_like(Xr); cnt = np.zeros(len(Xr))
            np.add.at(acc, E[:, 0], corr); np.add.at(acc, E[:, 1], -corr)
            np.add.at(cnt, E[:, 0], 1); np.add.at(cnt, E[:, 1], 1)
            Xr = Xr + 0.8 * acc / np.maximum(cnt, 1)[:, None]
            Xr[fixed] = X0[fixed]
            inb = (Xr[:, 0] > fu0_) & (Xr[:, 0] < fu1_) & (Xr[:, 1] > fv0_) & (Xr[:, 1] < fv1_)
            if _prof:  # fixer1p: the floor under the top film is the plateau height at that point (the profile)
                _fl = np.full(len(Xr), -np.inf)
                for _a0, _a1, _b0, _b1, _H in _pl:
                    _in = (Xr[:, 0] > _a0) & (Xr[:, 0] < _a1) & (Xr[:, 1] > _b0) & (Xr[:, 1] < _b1)
                    _fl[_in] = np.maximum(_fl[_in], _H)
                up = side & (Xr[:, 2] < _fl)
                Xr[up, 2] = _fl[up]
            else:
                up = inb & side & (Xr[:, 2] < Htop_)
                Xr[up, 2] = Htop_
                _ko = float((cfg.get("keepout_m") or {}).get(bag, 0.0)) if isinstance(cfg.get("keepout_m"), dict) else float(cfg.get("keepout_m") or 0.0)
                if _ko > 0:  # fg1: the top film just outside the items' footprint stays out of the clearance block too
                    # (relaxed side walls cut the block's edges: 6dd5 mailer_07 tent 1.43 / -0.71 mm clear)
                    ink = (Xr[:, 0] > fu0_ - _ko) & (Xr[:, 0] < fu1_ + _ko) & (Xr[:, 1] > fv0_ - _ko) & (Xr[:, 1] < fv1_ + _ko)
                    upk = ink & ~inb & side & (Xr[:, 2] < Htop_)
                    Xr[upk, 2] = Htop_
            dn = inb & ~side & (Xr[:, 2] > h0)
            Xr[dn, 2] = h0
        Fn = c0 + Xr @ Bm.T
        new_points[bag] = Fn
        lr = np.linalg.norm(Rw[E[:, 0]] - Rw[E[:, 1]], axis=1)
        ln = np.linalg.norm(Fn[E[:, 0]] - Fn[E[:, 1]], axis=1)
        layers_info[bag]["tent_edge_stretch_max"] = round(float((ln / np.maximum(lr, 1e-9)).max()), 3)
        layers_info[bag]["tent_edge_stretch_p95"] = round(float(np.percentile(ln / np.maximum(lr, 1e-9), 95)), 3)
    for it in sorted(_riders_all - set(all_items)):  # fixer1n: carried non-bag items ride with their carrier
        _, frame = item_bodies(it)
        fp_, fq_ = pre.usd_pose(frame)
        goal0.setdefault("poses", {})[it] = [*map(float, fp_), *map(float, fq_)]
    for it in all_items:  # fixer1l: final poses (a nested bag's contents move with it when the outer bag packs it)
        if it not in new_points:
            _, frame = item_bodies(it)
            fp_, fq_ = pre.usd_pose(frame)
            goal0.setdefault("poses", {})[it] = [*map(float, fp_), *map(float, fq_)]
    res["layers"], res["items"] = layers_info, item_shift
    # start clearance of the tent: film points (and edge midpoints) vs every item's colliders
    for bag, Fn in new_points.items():
        co, ro, clear = film_off[bag]
        prim = stage.GetPrimAtPath(pre.deformable_of(bag))
        mesh = UsdGeom.Mesh(prim)
        E = tri_edges(np.asarray(mesh.GetFaceVertexIndicesAttr().Get()), np.asarray(mesh.GetFaceVertexCountsAttr().Get()))
        tset = np.zeros(len(Fn), bool)
        tset[top_idx[bag]] = True
        Et = E[tset[E[:, 0]] & tset[E[:, 1]]]
        for label, S in (("top", np.concatenate([Fn[tset], 0.5 * (Fn[Et[:, 0]] + Fn[Et[:, 1]])])),
                         ("all", np.concatenate([Fn, 0.5 * (Fn[E[:, 0]] + Fn[E[:, 1]])]))):
            worst, who = np.inf, None
            for it in all_items:
                if it == bag:  # fixer1k: a nested bag is an item of its outer bag, never of itself (was a self-item: its own film read inside its own box)
                    continue
                if it in new_points:
                    # fixer1l: a nested bag: the box of its TENT in this bag's frame, out by its rest offset (was: _collider_obbs
                    # from the USD points, i.e. its start shape)
                    c0_, Bm_ = bag_frame[bag]
                    Ti = (new_points[it] - c0_) @ Bm_
                    obbs_ = [(Ti.min(0) - film_off[it][1], Ti.max(0) + film_off[it][1], c0_, None)]
                    _npc = (cfg.get("nested_profile") or {}).get(bag)
                    if _npc:  # fixer1p: the nested bag's own tent, cell by cell (its contents are checked as items)
                        _c = float(_npc.get("cell_m", 0.01))
                        _ku = np.floor((Ti[:, 0] - Ti[:, 0].min()) / _c).astype(int)
                        _kv = np.floor((Ti[:, 1] - Ti[:, 1].min()) / _c).astype(int)
                        obbs_ = []
                        for _k in set(zip(_ku.tolist(), _kv.tolist())):
                            _X = Ti[(_ku == _k[0]) & (_kv == _k[1])]
                            obbs_.append((_X.min(0) - film_off[it][1], _X.max(0) + film_off[it][1], c0_, None))
                elif _is_deform(it):
                    # fixer1n: a deformable non-bag item: the box of its points in this bag's frame, out by its rest offset
                    c0_, Bm_ = bag_frame[bag]
                    Ti = (pre.points(it, full=True) - c0_) @ Bm_
                    _ro = float(stage.GetPrimAtPath(pre.deformable_of(it)).GetAttribute("physxCollision:restOffset").Get() or 0.0005)
                    obbs_ = [(Ti.min(0) - _ro, Ti.max(0) + _ro, c0_, None)]
                else:
                    obbs_ = pre._collider_obbs(it)
                for lo, hi, p, q in obbs_:
                    Lc = (S - p) @ (bag_frame[bag][1] if (it in new_points or _is_deform(it)) else de.qmat(q))
                    dout = np.maximum(np.maximum(lo - Lc, Lc - hi), 0.0)
                    outside = np.linalg.norm(dout, axis=1)
                    inside_depth = np.minimum(Lc - lo, hi - Lc).min(axis=1)
                    sd = np.where(outside > 0, outside, -np.maximum(inside_depth, 0.0))
                    if float(sd.min()) < worst:
                        worst, who = float(sd.min()), it
            res["layers"][bag][f"start_min_{label}_film_item_distance_m"] = [round(worst, 5), who]
        need = max(co, ro) + 0.001
        tmin = res["layers"][bag]["start_min_top_film_item_distance_m"][0]
        res["layers"][bag]["tent_clear_ok"] = bool(tmin >= need - 1e-5)
        if not res["layers"][bag]["tent_clear_ok"] and bag in seam_gap and seam_gap[bag] < need:
            # an item closer to a seam than the clearance: the film at the seam cannot start that far from it
            res["layers"][bag]["tent_clear_note"] = (f"items {seam_gap[bag]*1000:.1f} mm from a seam (< {need*1000:.1f} mm): "
                                                     f"start clearance {tmin*1000:.2f} mm there; post-drape gate decides")
        elif not res["layers"][bag]["tent_clear_ok"]:
            raise RuntimeError(f"{bag}: tent only {tmin*1000:.2f} mm clear of the items (need {need*1000:.2f})")
    # write the tents (level1's own writer; it also carries the seal strips with the lips)
    shp = {"deformable_points": {b: {"points": P_.tolist(), "frame": "world"} for b, P_ in new_points.items()}}
    lg: dict = {}
    L1.apply_deformable_points(stage, shp, pre, lg)
    if lg.get("errors"):
        raise RuntimeError(f"tent write: {lg['errors']}")
    # hold the items
    held = []
    for it in all_items:
        if it in new_points:  # fixer1l: a nested bag is draped with the rest, not held (it has no rigid body)
            continue
        if _is_deform(it):  # fixer1n: a deformable item (a label) has no rigid body: draped with the film, never made kinematic
            res.setdefault("not_held_deformable", []).append(it)
            continue
        bodies, _ = item_bodies(it)
        roots = {art_root(b) for b in bodies} - {None}
        for b in bodies:
            if art_root(b) is None:
                UsdPhysics.RigidBodyAPI(stage.GetPrimAtPath(b)).CreateKinematicEnabledAttr(True)
                held.append(b)
        for link in [b for b in bodies if art_root(b) is not None]:
            # every link of an articulated item world-fixed (its lid too: a latch must not be yanked open by the drape)
            rootlink = link
            p, q = pre.usd_pose(rootlink)
            j = UsdPhysics.FixedJoint.Define(stage, Sdf.Path(f"/root/_a1hold_{len(held)}"))
            j.CreateBody1Rel().SetTargets([Sdf.Path(rootlink)])
            j.CreateLocalPos0Attr(Gf.Vec3f(*map(float, p)))
            j.CreateLocalRot0Attr(Gf.Quatf(float(q[3]), float(q[0]), float(q[1]), float(q[2])))
            j.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
            j.CreateLocalRot1Attr(Gf.Quatf(1, 0, 0, 0))
            held.append(f"{rootlink} (articulation link, world-fixed)")
    res["held"] = held
    dump()

    # drape
    physx, sim = get_physx_interface(), get_physx_simulation_interface()
    cache = UsdUtils.StageCache.Get()
    sid = cache.GetId(stage)
    stage_id = (sid if sid.IsValid() else cache.Insert(stage)).ToLongInt()
    t_d0 = time.time()
    sim.attach_stage(stage_id)
    live = de.Scene(bundle, twin, stage, twin_info=info, physx=physx, manifest=manifest)
    live.deform_ref = pre.deform_ref
    if a.start:  # the film normal from the tent start (it becomes the bundle's start), not the crumpled export start
        live.deform_ref = {**pre.deform_ref, **{pre.deformable_of(b): np.asarray(P_, float) for b, P_ in new_points.items()}}
    for name, state in ((gl.get("device_states") or {}).items()):
        live.set_device_state(name, state)
    hz = float(manifest.get("physics_hz") or 120)
    dt, t = 1.0 / hz, 0.0
    n_steps = int(math.ceil(a.drape_s * hz))
    dps = {b: live.deformable_of(b) for b in bag_items}
    dps_r = dict(reshaped)  # fixer1p: rolled items (draped free; their draped points go into the goal)
    prev = {b: live.deform_points(p) for b, p in dps.items()}
    trace, t_prev = [], 0.0
    for i in range(1, n_steps + 1):
        sim.simulate(dt, t)
        sim.fetch_results()
        t += dt
        live.on_step(t)
        if i % max(1, int(round(0.25 * hz))) == 0 or i == n_steps:
            cur = {b: live.deform_points(p) for b, p in dps.items()}
            el = max(t - t_prev, 1e-6)
            trace.append({"t": round(t, 3), **{b: {"p95_speed_mps": round(float(np.percentile(np.linalg.norm(cur[b] - prev[b], axis=1), 95)) / el, 4),
                                                   "finite": bool(np.isfinite(cur[b]).all())} for b in dps}})
            prev, t_prev = cur, t
    res["drape_trace"] = trace
    res["drape_wall_s"] = round(time.time() - t_d0, 1)
    W = {b: live.deform_points(p) for b, p in dps.items()}
    def _mouth_roll(fb, fc, S, Wb):
        # fixer1t (coordinator ruling 2026-11-13, 5c4a7756 "roll both bags closed"): goal-construction tooling. The packed,
        # draped bag's empty mouth end is rolled toward its contents: an Archimedean spiral (inner radius r0, turn pitch)
        # sitting on the table just past the filled part, the mouth lip innermost. The down (table-side) layer keeps its rest
        # arc length along the bag (isometric), the up layer lies layer_gap inside it (compressed, never stretched); widths
        # (across the bag) follow the draped hinge line. Rest shape untouched; then the bag settles with everything else.
        from scipy.spatial import cKDTree as _KD2
        _pr = stage.GetPrimAtPath(dps[fb])
        S = np.asarray(_pr.GetAttribute("omniphysics:restShapePoints").Get(), float)  # the flat rest (deform_ref is the export start)
        if S.shape != Wb.shape:
            raise RuntimeError(f"mouth_roll {fb}: rest {S.shape} != points {Wb.shape}")
        _trg = np.asarray(_pr.GetAttribute("omniphysics:restTriVtxIndices").Get()).reshape(-1, 3)
        _eg = np.sort(np.r_[_trg[:, [0, 1]], _trg[:, [1, 2]], _trg[:, [2, 0]]], 1)
        _ue, _ce = np.unique(_eg, axis=0, return_counts=True)
        lip = np.unique(_ue[_ce == 1].ravel())
        if not len(lip):
            raise RuntimeError(f"mouth_roll {fb}: no open boundary (mouth) in the rest mesh")
        c_ = S.mean(0); _, _, Vt = np.linalg.svd(S - c_)
        U, V, Hh = (S - c_) @ Vt[0], (S - c_) @ Vt[1], (S - c_) @ Vt[2]
        if U[lip].mean() > U.mean():
            U = -U
        Umin = float(U.min())
        hmax = float(np.abs(Hh).max())
        upL, dnL = Hh > 0.5 * hmax, Hh < -0.5 * hmax  # the two film layers (seams / lips between them)
        # filled part: top-bottom separation of the draped layers per rest column
        kd = _KD2(np.c_[U[dnL], V[dnL]]); _, j_ = kd.query(np.c_[U[upL], V[upL]])
        sep = np.linalg.norm(Wb[np.where(upL)[0]] - Wb[np.where(dnL)[0][j_]], axis=1)
        # per rest column (closed end -> mouth): the filled part is the run of columns from the closed end whose layers
        # stand apart (> fill_thresh_m); it ends at the first column after it where they lie together again (the mouth
        # end may gape open, so a separation near the lips is not the contents)
        thr = float(fc.get("fill_thresh_m", 0.003))
        Uu = U[upL]; ccol = np.unique(np.round(Uu, 4))[::-1]
        csep = np.array([float(sep[np.abs(Uu - cu) < 1e-3].max()) for cu in ccol])
        res.setdefault("fold_after_pack", {})[fb + "_column_sep"] = [[round(float(cu), 4), round(float(cs), 4)] for cu, cs in zip(ccol, csep)]
        k0 = np.where(csep > thr)[0]
        if not len(k0):
            raise RuntimeError(f"mouth_roll {fb}: no filled part found (layer separation <= fill_thresh_m)")
        k1 = k0[0]
        while k1 + 1 < len(ccol) and csep[k1 + 1] > thr:
            k1 += 1
        u_fill = float(ccol[k1])
        u_f = u_fill - float(fc.get("margin_m", 0.006))
        L = u_f - Umin
        if L <= 0.01:
            raise RuntimeError(f"mouth_roll {fb}: empty mouth length {L:.4f} m, nothing to roll")
        ro_ = float(_pr.GetAttribute("physxCollision:restOffset").Get() or 0.0005)
        lg = float(fc.get("layer_gap_m") or (2 * ro_ + 0.0003))
        p_ = float(fc.get("pitch_m") or (2 * lg + 0.0003))
        r0, gap_ = float(fc.get("r0_m", 0.006)), float(fc.get("gap_m", 0.002))
        if r0 <= lg:
            raise RuntimeError(f"mouth_roll {fb}: r0 {r0} <= layer gap {lg}")
        b_ = p_ / (2 * math.pi)
        def _arc(Th, n=20001):
            th = np.linspace(0.0, Th, n); r_ = r0 + b_ * th
            seg = np.sqrt(np.diff(r_) ** 2 + (0.5 * (r_[1:] + r_[:-1]) * np.diff(th)) ** 2)
            return th, np.r_[0.0, np.cumsum(seg)]
        lo_, hi_ = 0.0, 400.0
        for _ in range(80):
            m_ = 0.5 * (lo_ + hi_); _, a_ = _arc(m_)
            lo_, hi_ = (m_, hi_) if (gap_ + r0 + b_ * m_ + a_[-1]) < L else (lo_, m_)
        Th = 0.5 * (lo_ + hi_); thv, arc = _arc(Th); R = r0 + b_ * Th; flat = gap_ + R
        # world frame: hinge line = the down layer's column nearest u_f, t_u = toward the mouth (horizontal), z up
        dn_i = np.where(dnL)[0]
        cols = np.unique(np.round(U[dn_i], 4))
        uc_ = cols[np.argmin(np.abs(cols - u_f))]
        hcol = dn_i[np.abs(U[dn_i] - uc_) < 1e-3]
        hcol = hcol[np.argsort(V[hcol])]
        far = dn_i[(U[dn_i] < uc_ - 0.008) & (U[dn_i] > uc_ - 0.025)]
        if len(hcol) < 3 or not len(far):
            raise RuntimeError(f"mouth_roll {fb}: hinge column not found (u_f {u_f:.4f})")
        tu = Wb[far].mean(0) - Wb[hcol].mean(0); tu[2] = 0.0; tu /= np.linalg.norm(tu)
        ez = np.array([0.0, 0.0, 1.0])
        roll = np.where(U < uc_ - 1e-4)[0]
        Wn = Wb.copy()
        for k in roll:
            sk = uc_ - U[k]
            if sk <= flat:
                x, y, nin = sk, 0.0, np.array([0.0, 1.0])
            else:
                so = arc[-1] - (sk - flat)  # arc length from the inner end
                th = float(np.interp(max(so, 0.0), arc, thv)); r_ = r0 + b_ * th
                al = -math.pi / 2 + (Th - th)
                x, y = flat + r_ * math.cos(al), R + r_ * math.sin(al)
                nin = -np.array([math.cos(al), math.sin(al)])
            off = 0.0 if dnL[k] else (lg if upL[k] else 0.5 * lg)
            x, y = x + off * nin[0], y + off * nin[1]
            Hk = np.array([np.interp(V[k], V[hcol], Wb[hcol, d]) for d in range(3)])
            Wn[k] = Hk + x * tu + y * ez
        E_ = np.unique(_eg, axis=0)
        lr_ = np.linalg.norm(S[E_[:, 0]] - S[E_[:, 1]], axis=1)
        ln_ = np.linalg.norm(Wn[E_[:, 0]] - Wn[E_[:, 1]], axis=1)
        inr = np.isin(E_[:, 0], roll) & np.isin(E_[:, 1], roll)
        st_in = float((ln_[inr] / np.maximum(lr_[inr], 1e-9)).max())
        st_all = float((ln_ / np.maximum(lr_, 1e-9)).max())
        if st_in > 1.0 + float(fc.get("max_stretch", 0.01)):
            raise RuntimeError(f"mouth_roll {fb}: roll stretches an edge {st_in:.4f} x rest")
        res.setdefault("fold_after_pack", {})[fb] = {"mode": "mouth_roll", "lip_vertices": int(len(lip)), "u_fill_rest_m": round(u_fill, 4),
            "u_hinge_rest_m": round(float(uc_), 4), "rolled_length_m": round(float(L), 4), "turns": round(Th / (2 * math.pi), 3),
            "outer_radius_m": round(R, 4), "r0_m": r0, "pitch_m": round(p_, 5), "layer_gap_m": round(lg, 5), "gap_m": gap_,
            "edge_ratio_max_roll": round(st_in, 4), "edge_ratio_max_all": round(st_all, 4), "toward_mouth_world": np.round(tu, 4).tolist(),
            "lip_points": lip.tolist()}
        return Wn

    if cfg.get("fold_after_pack"):
        from scipy.spatial import cKDTree as _KD
        folded = {}
        for fb, fc in cfg["fold_after_pack"].items():
            S = np.asarray(pre.deform_ref[dps[fb]], float); Wb = np.asarray(W[fb], float).copy()
            if fc.get("mode") == "mouth_roll":
                folded[fb] = _mouth_roll(fb, fc, S, Wb)
                continue
            # fixer1x: the flap topology (layers by mid-plane offset, the mouth, the flap past it) from the flat REST shape, as
            # mouth_roll does (was: deform_ref = the export START, whose sagged layers interleave: both reached u 0.17 on 6dd5c6df)
            _Sr = np.asarray(stage.GetPrimAtPath(dps[fb]).GetAttribute("omniphysics:restShapePoints").Get(), float)
            if _Sr.shape == S.shape:
                S = _Sr
            c_ = S.mean(0); _, _, Vt = np.linalg.svd(S - c_); nrm = Vt[2]
            tip = np.asarray(fc["tip_points"], int); vdir = S[tip[-1]] - S[tip[0]]; vdir -= nrm * (vdir @ nrm); vdir /= np.linalg.norm(vdir)
            udir = np.cross(nrm, vdir)
            if (S[tip].mean(0) - c_) @ udir < 0: udir = -udir   # u runs from the bag body toward the flap tip
            U, V, Hh = (S - c_) @ udir, (S - c_) @ vdir, (S - c_) @ nrm
            # layers: split the rest points by their offset from the mid-plane; the lip layer holds the tip row
            hm = float(np.median(Hh)); lay = Hh > hm
            if np.ptp(Hh) < 1e-4:
                raise RuntimeError(f"fold {fb}: rest layers are coplanar, cannot split them")
            lipL = bool(np.median(lay[tip])); oth = np.where(lay != lipL)[0]; lipv = np.where(lay == lipL)[0]
            um = float(U[oth].max()); flap = lipv[U[lipv] > um + 1e-3]
            if not len(flap) or not set(tip.tolist()) <= set(flap.tolist()):
                raise RuntimeError(f"fold {fb}: flap vertices not found past the mouth (u_mouth {um:.4f})")
            kd = _KD(np.c_[U[oth], V[oth]])
            ocen = Wb[oth].mean(0); lcen = Wb[lipv[U[lipv] <= um + 1e-3]].mean(0)
            off = float(fc.get("offset_m", 0.009))
            for k in flap:
                d = U[k] - um
                dd, ii = kd.query([um - d, V[k]], k=4); w_ = 1.0 / np.maximum(dd, 1e-4); w_ /= w_.sum()
                q = (Wb[oth[ii]] * w_[:, None]).sum(0)
                # outward normal of the other layer at q: local plane fit, pointing away from the lip layer
                _, nb = kd.query([um - d, V[k]], k=8); Qn = Wb[oth[nb]] - Wb[oth[nb]].mean(0)
                n_ = np.linalg.svd(Qn)[2][2]
                if n_ @ (ocen - lcen) < 0: n_ = -n_
                Wb[k] = q + off * n_
            folded[fb] = Wb
            res.setdefault("fold_after_pack", {})[fb] = {"flap_vertices": int(len(flap)), "u_mouth_m": round(um, 4),
                "flap_len_m": round(float(U[flap].max() - um), 4), "offset_m": off}
        sim.detach_stage()
        lgf: dict = {}
        L1.apply_deformable_points(stage, {"deformable_points": {b: {"points": Wb.tolist(), "frame": "world"} for b, Wb in folded.items()}}, pre, lgf)
        if lgf.get("errors"):
            raise RuntimeError(f"fold write: {lgf['errors']}")
        sim.attach_stage(stage_id)
        live = de.Scene(bundle, twin, stage, twin_info=info, physx=physx, manifest=manifest)
        live.deform_ref = pre.deform_ref
        for name, state in ((gl.get("device_states") or {}).items()):
            live.set_device_state(name, state)
        fs = max(float(fc.get("settle_s", 1.5)) for fc in cfg["fold_after_pack"].values())
        t = 0.0
        for i in range(int(math.ceil(fs * hz))):
            sim.simulate(dt, t); sim.fetch_results(); t += dt; live.on_step(t)
        W = {b: live.deform_points(p) for b, p in dps.items()}
        for fb, fc in cfg["fold_after_pack"].items():
            if fc.get("mode") == "mouth_roll":
                lp_ = np.asarray(res["fold_after_pack"][fb]["lip_points"], int)
                res["fold_after_pack"][fb]["lip_drop_after_settle_m"] = round(float(np.linalg.norm(W[fb][lp_].mean(0) - folded[fb][lp_].mean(0))), 4)
                continue
            tp = np.asarray(fc["tip_points"], int); res["fold_after_pack"][fb]["tip_drop_after_settle_m"] = round(float(
                np.linalg.norm(W[fb][tp].mean(0) - folded[fb][tp].mean(0))), 4)
            if fc.get("target_points"):
                res["fold_after_pack"][fb]["tip_target_centroid_m"] = round(float(np.linalg.norm(
                    W[fb][tp].mean(0) - W[fb][np.asarray(fc["target_points"], int)].mean(0))), 4)
        dump()
    WO = {}  # fixer1w: other deformables' settled shapes (release_settle only)
    if cfg.get("release_settle") and not a.start:
        # fixer1w (2026-11-13): cfg release_settle {"min_s", "max_s"}: after the drape the held items (kinematic bodies and
        # world-fixed articulation links) are RELEASED inside the draped film and settle with it under gravity, so the goal
        # holds each item where the film actually carries it (was: held at the flat-start film height; the film sank under
        # them during the drape, L1 released them -> they dropped 2-6 mm, tilted, film caught in the hinge seam, f36866f8).
        # Same release/settle rule as START mode (item and film speed < 5 mm/s); the gate below runs on the settled state.
        rcfg = cfg["release_settle"]
        r_min, r_max = float(rcfg.get("min_s", 1.0)), float(rcfg.get("max_s", 4.0))
        WR0 = {b: live.deform_points(p) for b, p in dps_r.items()}
        Plive = {r: live.pose(r) for r in sorted(pre.rigid)}  # PhysX poses now (USD may still hold the pre-drape poses)
        stale = {r: float(np.linalg.norm(np.asarray(Plive[r][0]) - np.asarray(pre.usd_pose(r)[0]))) for r in Plive}
        sim.detach_stage()
        for r, (pp_, qq_) in Plive.items():  # every rigid body re-attached where PhysX had it (film written below likewise)
            L1.set_world_pose(stage, r, np.asarray(pp_, float), np.asarray(qq_, float))
        # fixer1ac (2026-11-14): every OTHER deformable (stock bags under/beside the packed bags) re-attached at its live
        # PhysX shape too (was: only the packed bags' film was written, so at re-attach the stock bags snapped back to their
        # USD start shape and re-relaxed under the released items -- bec580c8 stock bags 38 mm, cases tumbled 13-155 deg)
        _own0 = set(dps.values()) | set(dps_r.values())
        OD0, od_skip = {}, {}
        for body_, pts_ in sorted(live.deformables.items()):
            if pts_ in _own0:
                continue
            nm_ = body_.rstrip("/").split("/")[-1]
            if pre.deformable_of(nm_) != pts_:
                od_skip[nm_] = "name does not resolve to its points prim"
                continue
            OD0[nm_] = live.deform_points(pts_)
        # fixer1ac cfg release_settle.other_deformables: "live" (default: their live shape) | "start": every other deformable
        # re-attached at its EXPORT start shape and left out of the goal, so the release starts where Level 1 starts them
        # (bec580c8: the 12 stock bags are not at rest at export, they puff 38 mm; written puffed under the packed bags the
        # goal blew up in a fresh Level 1)
        _od_mode = str(rcfg.get("other_deformables", "live"))
        if _od_mode not in ("live", "start"):
            raise RuntimeError(f"release_settle.other_deformables {_od_mode!r} (live | start)")
        if _od_mode == "start":
            OD0 = {nm_: np.asarray(pre.deform_ref[pre.deformable_of(nm_)], float) for nm_ in OD0}
        lg3: dict = {}
        L1.apply_deformable_points(stage, {"deformable_points": {b: {"points": Wb.tolist(), "frame": "world"}
                                                                 for b, Wb in {**W, **WR0, **OD0}.items()}}, pre, lg3)
        if lg3.get("errors"):
            raise RuntimeError(f"release film write: {lg3['errors']}")
        for hb in held:
            if "(articulation" in hb:
                continue
            UsdPhysics.RigidBodyAPI(stage.GetPrimAtPath(hb)).CreateKinematicEnabledAttr(False)
        for jp in [str(p_.GetPath()) for p_ in stage.GetPrimAtPath("/root").GetChildren() if p_.GetName().startswith("_a1hold_")]:
            UsdPhysics.Joint(stage.GetPrimAtPath(jp)).CreateJointEnabledAttr(False)
        sim.attach_stage(stage_id)
        live = de.Scene(bundle, twin, stage, twin_info=info, physx=physx, manifest=manifest)
        live.deform_ref = {**pre.deform_ref, **{dps[b]: np.asarray(Wb, float) for b, Wb in W.items()}}
        for name, state in ((gl.get("device_states") or {}).items()):
            live.set_device_state(name, state)
        rig_r = sorted(pre.rigid)
        R0 = {r: live.pose(r) for r in rig_r}
        rel_items = [it for it in all_items if it not in new_points and not _is_deform(it)]
        rel_items += [rk for rk in (cfg.get("carried") or {}) if rk not in rel_items and not _is_deform(rk)]  # riders too
        ibod_r = sorted({b for it in rel_items for b in item_bodies(it)[0]})
        prevI = {r: R0[r][0] for r in ibod_r}
        prev = {b: live.deform_points(p) for b, p in dps.items()}
        odp = {nm_: pre.deformable_of(nm_) for nm_ in OD0}  # fixer1ac: the other deformables must settle too
        prevO = {nm_: live.deform_points(p_) for nm_, p_ in odp.items()}
        t_r, chunk, rtrace = 0.0, max(1, int(round(0.25 * hz))), []
        while True:
            for _ in range(chunk):
                sim.simulate(dt, t)
                sim.fetch_results()
                t += dt
                t_r += dt
                live.on_step(t)
            el = chunk * dt
            curI = {r: live.pose(r)[0] for r in ibod_r}
            cur = {b: live.deform_points(p) for b, p in dps.items()}
            vi = max([float(np.linalg.norm(curI[r] - prevI[r])) for r in ibod_r] or [0.0]) / el
            vf = max(float(np.percentile(np.linalg.norm(cur[b] - prev[b], axis=1), 95)) for b in dps) / el
            curO = {nm_: live.deform_points(p_) for nm_, p_ in odp.items()}
            vo = max([float(np.percentile(np.linalg.norm(curO[k_] - prevO[k_], axis=1), 95)) for k_ in odp] or [0.0]) / el
            rtrace.append({"t": round(t_r, 3), "item_max_speed_mps": round(vi, 4), "film_p95_speed_mps": round(vf, 4),
                           "other_film_p95_speed_mps": round(vo, 4)})
            prevI, prev, prevO = curI, cur, curO
            r_settled = vi < 0.005 and vf < 0.005 and vo < 0.005
            if (t_r >= r_min - 1e-9 and r_settled) or t_r >= r_max - 1e-9:
                break
        W = {b: live.deform_points(p) for b, p in dps.items()}
        R1 = {r: live.pose(r) for r in rig_r}
        drift_r, tilt_r = {}, {}
        for r in ibod_r:
            drift_r[r] = round(float(np.linalg.norm(R1[r][0] - R0[r][0])), 5)
            tilt_r[r] = round(math.degrees(2 * math.acos(min(1.0, abs(float(np.dot(R1[r][1], R0[r][1])))))), 2)
        # the goal: every item body at its settled pose (frame first, then its other bodies; apply_goal applies in order)
        for it in rel_items:
            bods_, frame_ = item_bodies(it)
            if it in (goal0.get("poses") or {}) or it in (cfg.get("carried") or {}):
                goal0.setdefault("poses", {})[it] = [*map(float, R1[frame_][0]), *map(float, R1[frame_][1])]
            for b_ in bods_:
                if b_ != frame_:
                    goal0["poses"][b_] = [*map(float, R1[b_][0]), *map(float, R1[b_][1])]
        other_r = {}
        for r in rig_r:
            if r not in ibod_r:
                d_ = float(np.linalg.norm(R1[r][0] - R0[r][0]))
                if d_ > 0.001:
                    other_r[r] = round(d_, 5)
                    goal0["poses"][r] = [*map(float, R1[r][0]), *map(float, R1[r][1])]
        # fixer1ac: every seal / stick strip on a packed bag's lips at its settled pose too (was: only strips that moved
        # > 1 mm during the release; the rest were left to Level 1's best-fit placement from the export pose, 1-7 mm off
        # the lips the film settled with -> the attachments tug the lips: f36866f8 bag_1 crept 5 cm standalone)
        _strips_w = []
        for _d in pre.mech.values():
            _prm = _d.get("params") or {}
            _bag = _prm.get("bag") or (_prm.get("soft") or {}).get("path") or _prm.get("sheet")
            if _d.get("type") in ("seal", "stick") and _bag and any(_p == _bag or _p.startswith(_bag) for _p in list(dps.values()) + list(dps_r.values())):
                _sc = "/root/Mechanisms/" + str(_d.get("name")) + "/"
                for r in rig_r:
                    if r.startswith(_sc):
                        goal0["poses"][r] = [*map(float, R1[r][0]), *map(float, R1[r][1])]
                        _strips_w.append(r)
        # every OTHER deformable (stock bags the packed bag lies on, ...) at its settled shape too: the goal is the whole
        # settled state (was: L1 reset them to their start shape under the packed film -> film-film overlap, drift)
        own_pts = set(dps.values()) | set(dps_r.values())
        other_def = {}
        for body_, pts_ in sorted(live.deformables.items()):
            if pts_ in own_pts:
                continue
            nm_ = body_.rstrip("/").split("/")[-1]
            Pn_ = live.deform_points(pts_)
            P0_ = pre.deform_ref.get(pts_)
            dmax_ = float(np.linalg.norm(Pn_ - P0_, axis=1).max()) if P0_ is not None and len(P0_) == len(Pn_) else None
            if pre.deformable_of(nm_) != pts_:
                other_def[nm_] = {"skipped": "name does not resolve to its points prim", "max_disp_m": dmax_}
                continue
            if (dmax_ is None or dmax_ > 0.0005) and _od_mode == "live":
                WO[nm_] = Pn_
            other_def[nm_] = {"max_disp_m": None if dmax_ is None else round(dmax_, 5), "written_to_goal": nm_ in WO}
        res["release_settle"] = {"other_deformables": other_def, "other_deformables_not_rewritten_at_release": od_skip, "strip_poses_written_to_goal": len(_strips_w), "other_deformables_mode": _od_mode,
                                 "usd_vs_physx_before_release_max_m": round(max(stale.values() or [0.0]), 5),
                                 "usd_vs_physx_gt_1mm": {k: round(v, 5) for k, v in stale.items() if v > 0.001},
                                 "settled": r_settled, "settle_s": round(t_r, 3), "trace": rtrace,
                                 "item_drift_m": drift_r, "item_tilt_deg": tilt_r,
                                 "item_drift_max_m": round(max(drift_r.values() or [0.0]), 5),
                                 "other_moved_bodies_gt_1mm_written_to_goal": other_r}
        if not r_settled:
            res["release_settle"]["note"] = "NOT settled at max_s: gate fails"
        dump()
    WR = {b: live.deform_points(p) for b, p in dps_r.items()}  # fixer1p (fixer1t: after the fold settle, if any)
    # gate: the evaluator's own measures
    pen = {}
    for b, Wb in W.items():
        for it in all_items:
            if it == b:  # fixer1k: a nested bag is not an item of itself
                continue
            k = int(live._film_inside_item(it, Wb))
            if k:
                pen[f"{it}|{b}"] = k
    live._bag_points_now = None
    meas = live.measure_all(bag_checks)
    gate_checks = []
    for c, r in zip(bag_checks, meas):
        val = r.get("value") if isinstance(r, dict) else r
        det = (r.get("detail") if isinstance(r, dict) else None) or {}
        ok = val is not None and de.compare(val, c.get("op"), c.get("value"))
        gate_checks.append({"a": c["args"]["a"], "b": c["args"]["b"], "value": val, "pass": bool(ok),
                            "film_points_inside_item": det.get("film_points_inside_item"),
                            "film_supports_item": det.get("film_supports_item"), "pocket": det.get("pocket")})
    finite = all(np.isfinite(Wb).all() for Wb in list(W.values()) + list(WR.values()))
    gate = finite and not pen and all(g["pass"] for g in gate_checks)
    if res.get("release_settle") and not res["release_settle"]["settled"]:
        gate = False
    res["gate"] = {"pass": gate, "finite": finite, "film_points_inside_items": pen, "checks": gate_checks}
    if a.start and gate:
        # START mode: the draped film written as the start, the items released (dynamic), held at rest under gravity
        sim.detach_stage()
        lg2: dict = {}
        L1.apply_deformable_points(stage, {"deformable_points": {b: {"points": Wb.tolist(), "frame": "world"} for b, Wb in W.items()}}, pre, lg2)
        if lg2.get("errors"):
            raise RuntimeError(f"start film write: {lg2['errors']}")
        for hb in held:
            if "(articulation" in hb:
                raise RuntimeError("START mode: articulated items are not supported")
            UsdPhysics.RigidBodyAPI(stage.GetPrimAtPath(hb)).CreateKinematicEnabledAttr(False)
        sim.attach_stage(stage_id)
        live = de.Scene(bundle, twin, stage, twin_info=info, physx=physx, manifest=manifest)
        live.deform_ref = {**pre.deform_ref, **{dps[b]: np.asarray(Wb, float) for b, Wb in W.items()}}
        for name, state in ((gl.get("device_states") or {}).items()):
            live.set_device_state(name, state)
        rig = sorted(pre.rigid)
        P0 = {r: live.pose(r) for r in rig}
        ibod = sorted({b for it in all_items if it not in new_points for b in item_bodies(it)[0]})
        prevI = {r: P0[r][0] for r in ibod}
        prev = {b: live.deform_points(p) for b, p in dps.items()}
        t_h, chunk, htrace = 0.0, max(1, int(round(0.25 * hz))), []
        while True:
            for _ in range(chunk):
                sim.simulate(dt, t)
                sim.fetch_results()
                t += dt
                t_h += dt
                live.on_step(t)
            el = chunk * dt
            curI = {r: live.pose(r)[0] for r in ibod}
            cur = {b: live.deform_points(p) for b, p in dps.items()}
            vi = max(float(np.linalg.norm(curI[r] - prevI[r])) for r in ibod) / el
            vf = max(float(np.percentile(np.linalg.norm(cur[b] - prev[b], axis=1), 95)) for b in dps) / el
            htrace.append({"t": round(t_h, 3), "item_max_speed_mps": round(vi, 4), "film_p95_speed_mps": round(vf, 4)})
            prevI, prev = curI, cur
            settled = vi < 0.005 and vf < 0.005
            if (t_h >= a.start_hold_s - 1e-9 and settled) or t_h >= a.start_hold_max_s - 1e-9:
                break
        W = {b: live.deform_points(p) for b, p in dps.items()}
        P1 = {r: live.pose(r) for r in rig}
        pen2 = {f"{it}|{b}": int(live._film_inside_item(it, Wb)) for b, Wb in W.items() for it in all_items}
        pen2 = {k: v for k, v in pen2.items() if v}
        live._bag_points_now = None
        meas2 = live.measure_all(bag_checks)
        hold_checks = []
        for c, r in zip(bag_checks, meas2):
            val = r.get("value") if isinstance(r, dict) else r
            hold_checks.append({"a": c["args"]["a"], "b": c["args"]["b"], "value": val,
                                "pass": bool(val is not None and de.compare(val, c.get("op"), c.get("value")))})
        fin2 = all(np.isfinite(Wb).all() for Wb in W.values())
        drift = {r: float(np.linalg.norm(P1[r][0] - P0[r][0])) for r in ibod}
        gate = bool(fin2 and not pen2 and all(g["pass"] for g in hold_checks) and settled)
        wxyz = lambda q: [float(q[3]), float(q[0]), float(q[1]), float(q[2])]
        sp = {"frame": "world", "quat_order": "wxyz", "bodies": {}, "other_moved_bodies": {},
              "source": "isaac_pack_new.py --start (fixer1f, 2026-11-13): extra_items packed into the bag at its start "
                        "placement, film draped round them (held), then released and held at rest in Isaac"}
        for it in all_items:
            bods, frame = item_bodies(it)
            sp["bodies"][it] = {"path": frame, "pos": [float(x) for x in P1[frame][0]], "quat": wxyz(P1[frame][1])}
            for b in bods[1:]:
                sp["bodies"][f"{it}:{b}"] = {"path": b, "pos": [float(x) for x in P1[b][0]], "quat": wxyz(P1[b][1])}
        for r in rig:
            if r not in ibod:
                d_ = float(np.linalg.norm(P1[r][0] - P0[r][0]))
                if d_ > 0.001:
                    sp["other_moved_bodies"][r] = {"pos": [float(x) for x in P1[r][0]], "quat": wxyz(P1[r][1]), "drift_during_hold_m": round(d_, 5)}
        res["start_hold"] = {"pass": gate, "settled": settled, "hold_s": round(t_h, 3), "trace": htrace, "finite": fin2,
                             "film_points_inside_items": pen2, "checks": hold_checks,
                             "item_settle_drift_max_m": round(max(drift.values()), 5),
                             "item_settle_drift_m": {k: round(v, 5) for k, v in drift.items()},
                             "other_moved_bodies_gt_1mm": len(sp["other_moved_bodies"])}
        (out / ("start_poses.json" if gate else "start_poses_GATE_FAILED.json")).write_text(json.dumps(sp, indent=1))
    _wind_final = {b_: pre.usd_pose(b_) for wl in _wind_links.values() for b_ in wl}
    sim.detach_stage()
    cache.Erase(stage)
    del live, pre, stage
    # the goal: G + item poses + draped film
    g_out = dict(goal0)
    if _wind_final:  # fixer1q wind: each segment's final pose after the item's own goal pose (apply_goal applies them in order)
        g_out["poses"] = {k: v for k, v in g_out["poses"].items() if k not in _wind_final}
        for b_, (pp_, qq_) in _wind_final.items():
            g_out["poses"][b_] = [*map(float, pp_), *map(float, qq_)]
    g_out["deformable_points"] = {}
    for b, Wb in W.items():
        fn = f"{b}_points.npy"
        np.save(out / fn, Wb.astype(np.float64))
        g_out["deformable_points"][b] = {"file": fn, "frame": "world", "n": int(len(Wb)),
                                         "source": f"isaac_pack.py (fixer 1c, 2026-11-13): items held on the bottom film, top film "
                                                   f"tented {film_off[b][2]*1000:.1f} mm clear and draped {a.drape_s} s in Isaac; rest shape flat"}
    for b, Wb in WR.items():  # fixer1p: the rolled item's draped shape
        fn = f"{b}_points.npy"
        np.save(out / fn, Wb.astype(np.float64))
        g_out["deformable_points"][b] = {"file": fn, "frame": "world", "n": int(len(Wb)),
                                         "source": (f"isaac_pack (fixer1p reshape roll, 2026-11-13): {b} rolled isometrically "
                                                   f"(layer gap {res['reshape'][b]['pitch_m']*1000:.1f} mm), packed and draped {a.drape_s} s in Isaac; rest shape unchanged")
                                         if res['reshape'][b].get('mode', 'roll') == 'roll' else
                                                  (f"isaac_pack (fixer1ai reshape fold, 2026-11-14): {b} folded in half (least-strain hinge, edge ratio "
                                                   f"{res['reshape'][b]['edge_ratio_min']}..{res['reshape'][b]['edge_ratio_max']}, volume x{res['reshape'][b]['volume_ratio']}, "
                                                   f"layer gap {res['reshape'][b]['gap_m']*1000:.1f} mm), packed and draped {a.drape_s} s in Isaac; rest shape unchanged")}
    for b, Wb in WO.items():  # fixer1w release_settle: other deformables at their settled shape
        fn = f"{b}_points.npy"
        np.save(out / fn, Wb.astype(np.float64))
        g_out["deformable_points"][b] = {"file": fn, "frame": "world", "n": int(len(Wb)),
                                         "source": "isaac_pack release_settle (fixer1w, 2026-11-14): not a task bag; its shape "
                                                   "after the pack drape and the release settle in Isaac (rest shape unchanged)"}
    g_out["_isaac_pack"] = {"gate": gate, "items": item_shift, "cfg_poses": cfg.get("poses") or {}}
    (out / ("goal.json" if gate else "goal_GATE_FAILED.json")).write_text(json.dumps(g_out, indent=1))
    res["t_pack_s"] = round(time.time() - T0, 1)
    dump()
    if not a.no_l1 and (gate or a.l1_even_if_gate_fails):
        g_out["_dir"] = str(out)
        t_l = time.time()
        r = L1.run(bundle=bundle, twin=twin, out=out / "level1", seconds=2.0, goal=g_out, render=False, sample_dt=0.05,
                   gpu=a.gpu, mode="level1", app=app)
        res["level1"] = {"pass": r.get("pass"), "checks_pass": r.get("checks_pass"), "stable": r.get("stable"),
                         "deformable_goal_ok": r.get("deformable_goal_ok"), "error": r.get("error"),
                         "failing": [(c["check"].get("measure"), c["check"].get("args"), c.get("value"))
                                     for c in r.get("checks", []) if not c.get("pass")],
                         "wall_s": round(time.time() - t_l, 1)}
except Exception as exc:  # noqa: BLE001
    import traceback
    res["error"] = f"{type(exc).__name__}: {exc}"
    res["traceback"] = traceback.format_exc()[-3000:]
res["t_total_s"] = round(time.time() - T0, 1)
dump()
print("ISAAC_PACK " + json.dumps({k: res.get(k) for k in ("error", "t_total_s")} | {"gate": (res.get("gate") or {}).get("pass"),
      "level1": res.get("level1")}, default=str), flush=True)
app.close()
