#!/usr/bin/env python3
"""Build the bag-test spec of one scene (l2op bag spike, coordinator 2026-11-18T19:34Z). Offline, pxr only.

    python -P bag_spec.py --usda <isaac/scene.usda> --task <twin/task.json> --bag NAME --item NAME
                          [--goal level1_goal.json] --out spec.json

Mouth = the open boundary loop of the bag's sim mesh (a bag is closed on 3 sides). Lips = the two arcs of the loop
between its corners (extremes along the mouth line), middle 60 % kept for the pins. Normal n = smallest principal
axis of the bag points (+z side). Top lip = the lip further along n: its pin moves, the other pin holds.
Item target: if the Level 1 goal has the bag's goal film points (same vertex order), the item's goal pose is carried
into the START bag frame by a rigid (Kabsch) fit goal film -> start film; otherwise a point inside the bag
(mouth centre + 0.55 x depth along the inward axis, mid-film), item orientation kept. Recorded as target_from.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mouth  # noqa: E402
from pxr import Usd, UsdGeom, UsdPhysics  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--usda", required=True); ap.add_argument("--task", required=True)
ap.add_argument("--bag", required=True); ap.add_argument("--item", required=True)
ap.add_argument("--goal"); ap.add_argument("--out", required=True)
a = ap.parse_args()
st = Usd.Stage.Open(a.usda)


def M4(p):
    m = UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)
    return np.array([[m[i][j] for j in range(4)] for i in range(4)])


def find(name, want_body):
    hits = []
    for p in st.Traverse():
        if p.GetName() == name:
            hits.append(p)
    for p in hits:
        if not want_body or p.HasAPI(UsdPhysics.RigidBodyAPI):
            return p
    return hits[0] if hits else None


def qxyzw_from_R(R):
    from scipy.spatial.transform import Rotation
    return Rotation.from_matrix(R).as_quat().tolist()


def R_from_q(q):
    from scipy.spatial.transform import Rotation
    return Rotation.from_quat(q).as_matrix()


def find_by_asset(name):
    """Kit exports name a body prim after its asset's root prim (e.g. 449cf569 backing_card_1 -> /root/Objects/Object).
    Resolve the twin body name via twin scene.py rss.body(name=..., asset=.../assets/X.usda): the scene rigid body whose
    child prim names equal the asset root's child names. Exactly one match required, else None."""
    import re
    twin = Path(a.task).parent
    sp = twin / "scene.py"
    if not sp.exists():
        return None, "no twin scene.py"
    m = re.search(r"rss\.body\(\s*name\s*=\s*['\"]" + re.escape(name) + r"['\"][^)]*?assets/([^'\")]+\.usda)", sp.read_text())
    if not m:
        return None, "body/asset not in scene.py"
    ap = twin / "assets" / m.group(1)
    if not ap.exists():
        return None, f"asset {ap.name} missing"
    ast = Usd.Stage.Open(str(ap))
    root = ast.GetDefaultPrim() or next(iter(ast.GetPseudoRoot().GetChildren()), None)
    want = sorted(c.GetName() for c in root.GetChildren()
                  if c.GetTypeName() not in ("Material", "Shader", "Scope", "GeomSubset")) if root else []
    if not want:
        return None, "asset root has no children"
    hits = [p for p in st.Traverse() if p.HasAPI(UsdPhysics.RigidBodyAPI)
            and sorted(c.GetName() for c in p.GetChildren()
                       if c.GetTypeName() not in ("Material", "Shader", "Scope", "GeomSubset")) == want]
    if len(hits) != 1:
        return None, f"{len(hits)} bodies match asset {ap.name}"
    return hits[0], f"via asset {ap.name} (root {root.GetName()})"


def resolve(name, want_body):
    p = find(name, want_body)
    if p:
        return p, "by name"
    p, why = find_by_asset(name)
    if p is None:
        raise SystemExit(f"NO_PRIM: {name} not in scene.usda ({why})")
    return p, why


if st.GetPrimAtPath(f"/root/Deformables/{a.bag}"):
    bag, bag_from = st.GetPrimAtPath(f"/root/Deformables/{a.bag}"), "by name"
else:
    bag, bag_from = resolve(a.bag, False)
mesh = UsdGeom.Mesh(bag)
P = np.array(mesh.GetPointsAttr().Get(), float)
M = M4(bag)
W = P @ M[:3, :3] + M[3, :3]
loops = mouth.boundary_loops(list(mesh.GetFaceVertexCountsAttr().Get()), list(mesh.GetFaceVertexIndicesAttr().Get()))
loop = loops[0]
la, lb, corners, mdir = mouth.lips(W, loop)
full_a, full_b, _, _ = mouth.lips(W, loop, keep=1.0)
c = W.mean(0)
n = np.linalg.svd(W - c)[2][2]
n = n if n[2] >= 0 else -n
A, B = W[la].mean(0), W[lb].mean(0)
top, bot = (la, lb) if (A - B) @ n >= 0 else (lb, la)
ftop, fbot = (full_a, full_b) if (A - B) @ n >= 0 else (full_b, full_a)
Mc = W[loop].mean(0)
d = c - Mc; d = d - (d @ n) * n; d /= np.linalg.norm(d)
depth = float(((W - Mc) @ d).max())
# v2.8 body pin: the sealed far end of the pocket (last 12 mm along inward, >= 6 vertices, mouth loop excluded). The
# mouth lift slid 019fe1eb's pouch body 40-145 mm toward the pinned mouth (s433/s436); a hand presses the far end down.
_along = (W - Mc) @ d
_lipset = set(int(i) for i in loop)
for _band in (0.012, 0.02, 0.03, 0.05):
    body = [int(i) for i in np.where(_along >= depth - _band)[0] if int(i) not in _lipset]
    if len(body) >= 6:
        break
item, item_from = resolve(a.item, True)
# v2.4: stacked items (c06c78 wallets 01<02, 03<04, 08<04; 6dd5c6df carton_04 < carton_16): a covered item has no
# transit (NO_TRANSIT at start+12 mm, the test picked the wrong item, not a scene fault). If the requested item is
# covered by another rigid body, pick an uncovered sibling (same name stem, rigid, with a goal pose if the goal has poses);
# recorded as item_requested / covered_by / item_pick.
_bbc = UsdGeom.BBoxCache(0, ["default", "physics", "proxy"])
def _box(p):
    r = _bbc.ComputeWorldBound(p).ComputeAlignedRange(); return np.array(r.GetMin()), np.array(r.GetMax())
_rig_all = [p for p in st.Traverse() if p.HasAPI(UsdPhysics.RigidBodyAPI) and not str(p.GetPath()).startswith("/root/Deformables/")]
def covered_by(it):
    lo, hi = _box(it); zc = 0.5 * (lo[2] + hi[2]); fa = max(1e-9, (hi[0] - lo[0]) * (hi[1] - lo[1])); ip_ = str(it.GetPath()); out_ = []
    for q in _rig_all:
        qp = str(q.GetPath())
        if qp == ip_ or qp.startswith(ip_ + "/") or ip_.startswith(qp + "/"):
            continue
        ql, qh = _box(q)
        ov = max(0.0, min(hi[0], qh[0]) - max(lo[0], ql[0])) * max(0.0, min(hi[1], qh[1]) - max(lo[1], ql[1]))
        if ov / fa > 0.3 and ql[2] > zc:
            out_.append(qp)
    return out_
_goal_poses = (json.loads(Path(a.goal).read_text()).get("poses") or {}) if a.goal and Path(a.goal).exists() else {}
item_requested = a.item; cov = covered_by(item); item_pick = "requested"
if cov:
    import re as _re
    stem = _re.sub(r"\d+$", "", a.item)
    _tchecks = json.loads(Path(a.task).read_text())["success"]["checks"]
    _with_bag = lambda nm: any(a.bag in json.dumps(c_.get("args")) and nm in json.dumps(c_.get("args")) for c_ in _tchecks)
    # the sibling must belong in THIS bag (a task check names both), else its goal target is another bag's
    alts = sorted({p.GetName() for p in _rig_all if p.GetName() != a.item and _re.sub(r"\d+$", "", p.GetName()) == stem
                   and (not _goal_poses or p.GetName() in _goal_poses) and _with_bag(p.GetName())})
    for nm in alts:
        cand, cf = resolve(nm, True)
        if not covered_by(cand):
            item, item_from, a.item, item_pick = cand, cf, nm, f"auto: {item_requested} covered by {[c.rsplit('/', 1)[-1] for c in cov]} -> uncovered sibling {nm}"
            break
    else:
        item_pick = f"requested item covered by {[c.rsplit('/', 1)[-1] for c in cov]}, no uncovered sibling among {alts}"
# v2.3: bag_insert drives RIGID items only (wrench on the body). A deformable item (film card, band) has no body pose
# -> the run would be a false fail (s414 GX011138 instruction_card: stall at 0 %, 'final dist' from a zero pose).
_ip = str(item.GetPath())
_rig = item.HasAPI(UsdPhysics.RigidBodyAPI)
item_rigid = bool(_rig and not _ip.startswith("/root/Deformables/"))   # insert mode refuses non-rigid (bag_job.sh)
IM = M4(item)
ip = IM[3, :3]
iR = (IM[:3, :3] / np.linalg.norm(IM[:3, :3], axis=1)[:, None]).T  # USD row-vector matrix -> column rotation (scipy)
ibb = UsdGeom.BBoxCache(0, ["default", "physics", "proxy"]).ComputeWorldBound(item).ComputeAlignedRange()
ilo, ihi = np.array(ibb.GetMin()), np.array(ibb.GetMax())
target_from, tp, tR = None, None, iR
if a.goal:
    g = json.loads(Path(a.goal).read_text())
    dp = (g.get("deformable_points") or {}).get(a.bag)
    gp = (g.get("poses") or {}).get(a.item)
    if dp and gp:
        if "points" in dp:   # level1.py goal format: {file | points, frame: world | work_surface}
            G = np.asarray(dp["points"], float).reshape(-1, 3)
        else:
            f = Path(dp["file"]); f = f if f.is_absolute() else Path(a.goal).parent / f
            G = np.load(str(f)).reshape(-1, 3)
        if dp.get("frame", "world") == "world" and len(G) == len(W):
            gc, wc = G.mean(0), W.mean(0)
            U, S, Vt = np.linalg.svd((G - gc).T @ (W - wc))
            D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
            R = Vt.T @ D @ U.T
            rms = float(np.sqrt((((G - gc) @ R.T + wc - W) ** 2).sum(1).mean()))
            tp = R @ (np.array(gp[:3]) - gc) + wc
            tR = R @ R_from_q(gp[3:7])
            target_from = f"goal pose via Kabsch goal film -> start film (rms {rms*1000:.1f} mm)"
if tp is None:
    tp = Mc + d * 0.55 * depth
    target_from = "bag interior point (no goal film shape for this bag): mouth centre + 0.55 depth along inward axis"
    # v2.5: with no goal pose the item keeps its start orientation; if that is wider ACROSS the mouth than the mouth
    # (s419 6dd5c6df carton_04 250 mm vs mailer mouth 244 mm -> STALL at 28 %), yaw it about n to its narrowest across-mouth
    # extent that fits (mouth - 10 mm) and its inward extent fits 0.9 x depth. None fits -> keep start, log.
    _lr = UsdGeom.BBoxCache(0, ["default", "physics", "proxy"]).ComputeUntransformedBound(item).ComputeAlignedRange()
    _ext = (np.array(_lr.GetMax()) - np.array(_lr.GetMin())) * np.linalg.norm(IM[:3, :3], axis=1)
    _C = np.array([[sx, sy, sz] for sx in (-.5, .5) for sy in (-.5, .5) for sz in (-.5, .5)]) * _ext
    _mw = float(np.linalg.norm(W[corners[0]] - W[corners[1]]))
    _ax = np.cross(n, d); _ax /= np.linalg.norm(_ax)
    def _fit(th):
        K = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
        Rn = np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K
        X = _C @ (Rn @ iR).T
        return Rn, float(np.ptp(X @ _ax)), float(np.ptp(X @ d))
    _, w0, _ = _fit(0.0)
    if w0 > _mw - 0.010:
        best = None   # narrowest across-mouth extent (enter narrow end first; the opened mouth narrows), ties -> smaller turn
        for th in sorted(np.radians(np.arange(-90, 91, 5)), key=abs):
            Rn, wa, wd = _fit(th)
            if wa <= _mw - 0.010 and wd <= 0.9 * depth and (best is None or wa < best[2] - 0.002):
                best = (th, Rn, wa)
        if best:
            tR = best[1] @ iR; _yawed = True
            target_from += f"; yawed {np.degrees(best[0]):.0f} deg about n to fit the mouth (across {w0*1000:.0f} -> {best[2]*1000:.0f} mm, mouth {_mw*1000:.0f} mm)"
        else:
            target_from += f"; item {w0*1000:.0f} mm across does not fit mouth {_mw*1000:.0f} mm at any yaw"
half_d = 0.5 * float(np.abs((ihi - ilo) * d).sum())
half_n = 0.5 * float(np.abs((ihi - ilo) * n).sum())
if globals().get("_yawed"):   # v2.5: pre-pose/entry extents of the item in its (yawed) insert orientation
    _X = _C @ tR.T
    half_d, half_n = 0.5 * float(np.ptp(_X @ d)), 0.5 * float(np.ptp(_X @ n))
# the item must clear the bottom film: lift the target along n to bottom film (start shape, within 25 mm in-plane)
# + half the item's extent along n + 2 mm (the Kabsch-carried goal pose can sit through a flat start bag, e.g.
# bad9780a bracket_1 6.4 mm into packing_ledge on precheck)
_rel = W - tp; _inpl = np.linalg.norm(_rel - np.outer(_rel @ n, n), axis=1)
_near = W[_inpl < 0.025] if (_inpl < 0.025).sum() >= 3 else W[np.argsort(_inpl)[:10]]
_bot = float(((_near - tp) @ n).min())
_need = _bot + half_n + 0.002
target_lift_m = max(0.0, _need)
tp = tp + n * target_lift_m
checks = [c_ for c_ in json.loads(Path(a.task).read_text())["success"]["checks"]
          if a.item in json.dumps(c_.get("args"))]
out = {"bag": a.bag, "bag_prim": str(bag.GetPath()), "item": a.item, "item_prim": str(item.GetPath()), "bag_prim_from": bag_from, "item_prim_from": item_from, "item_rigid": item_rigid, "item_requested": item_requested, "covered_by": cov, "item_pick": item_pick,
       "n": n.tolist(), "mouth_dir": mdir.tolist(), "inward": d.tolist(), "mouth_centre": Mc.tolist(),
       "mouth_width_m": float(np.linalg.norm(W[corners[0]] - W[corners[1]])), "bag_depth_m": depth,
       "lips": {"top": {"vtx": [int(i) for i in top], "full": [int(i) for i in ftop]},
                "bottom": {"vtx": [int(i) for i in bot], "full": [int(i) for i in fbot]},
                "body": {"vtx": body, "band_m": _band}},
       "loop": [int(i) for i in loop], "corners": [int(i) for i in corners],
       "item_start": {"p": ip.tolist(), "q": qxyzw_from_R(iR)}, "item_aabb": [ilo.tolist(), ihi.tolist()],
       "item_half_along_inward_m": half_d, "item_half_along_n_m": half_n,
       "target": {"p": [float(x) for x in tp], "q": qxyzw_from_R(tR)}, "target_from": target_from, "target_lift_m": target_lift_m,
       "checks": checks, "usda": str(Path(a.usda).resolve())}
Path(a.out).write_text(json.dumps(out, indent=1))
print(json.dumps({k: out[k] for k in ("bag_prim", "item_prim", "item_prim_from", "item_pick", "mouth_width_m", "bag_depth_m", "target_from")}),
      "item size mm", ((ihi - ilo) * 1000).round(1).tolist(), "target", np.round(tp, 4).tolist(),
      "mouth c", np.round(Mc, 4).tolist(), "n", np.round(n, 2).tolist(), "in", np.round(d, 2).tolist(),
      "checks", len(checks))
