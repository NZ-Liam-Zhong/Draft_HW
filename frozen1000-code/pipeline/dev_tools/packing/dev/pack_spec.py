#!/usr/bin/env python3
"""IN-SIM PACKING plan of one scene (pack tool, 2026-11-29). Offline, pxr only. Bag geometry as l2op bag_spec.py
v2.9 (mouth = open boundary loop of the film mesh, lips, normal n, inward axis, sealed-end body pin).

    python -P pack_spec.py --usda <scene.usda> --task <v3 task.json> [--goal base_goal.json] [--names names.json] --out plan.json

Plan = which task objects go INTO which film bag, read from the task's own CORE containment checks
(containment(a, b) or count(containment(b), items) where b is a film deformable with an open mouth), in nesting order
(a bag that is itself packed into another bag comes first), and where each packed bag has to end up (rigid yaw +
translation of its start film to the base goal's film / pose, when the base goal moves it).
"""
import argparse, fnmatch, json, re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mouth  # noqa: E402
from pxr import Usd, UsdGeom, UsdPhysics  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--usda", required=True); ap.add_argument("--task", required=True)
ap.add_argument("--goal"); ap.add_argument("--names"); ap.add_argument("--manifest"); ap.add_argument("--out", required=True)
a = ap.parse_args()
st = Usd.Stage.Open(a.usda)
task = json.loads(Path(a.task).read_text())
checks = (task.get("success") or {}).get("checks") or []
goal = json.loads(Path(a.goal).read_text()) if a.goal and Path(a.goal).exists() else {}
NAMES = json.loads(Path(a.names).read_text()) if a.names and Path(a.names).exists() else {}
MAN = json.loads(Path(a.manifest).read_text()) if a.manifest and Path(a.manifest).exists() else {}
CLOTH = set((MAN.get("cloth") or {}).keys())
OBJ = list(MAN.get("objects") or [])
notes = []


def M4(p):
    m = UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)
    return np.array([[m[i][j] for j in range(4)] for i in range(4)])


_by_name = {}
for p in st.Traverse():
    if str(p.GetPath()).startswith("/root"):
        _by_name.setdefault(p.GetName(), []).append(p)


def prim_of(name, want_body=False):
    if isinstance(name, str) and name.startswith("/") and st.GetPrimAtPath(name):
        return st.GetPrimAtPath(name)
    v = NAMES.get(name)
    if v:
        v = v[0] if isinstance(v, list) else v
        if st.GetPrimAtPath(v):
            return st.GetPrimAtPath(v)
    if st.GetPrimAtPath(f"/root/Deformables/{name}"):
        return st.GetPrimAtPath(f"/root/Deformables/{name}")
    hits = _by_name.get(name) or []
    for p in hits:
        if p.HasAPI(UsdPhysics.RigidBodyAPI):
            return p
    return hits[0] if hits else None


def film_mesh(p):
    """the film sim mesh (points + faces) of a deformable prim (itself or its first mesh child with points)"""
    if p is None:
        return None
    for q in [p] + list(Usd.PrimRange(p))[1:]:
        if q.IsA(UsdGeom.Mesh) and q.GetAttribute("points").Get() is not None and len(q.GetAttribute("points").Get()) >= 8:
            return q
    return None


def is_film(name):
    p = prim_of(name)
    if p is None:
        return None
    path = str(p.GetPath())
    if not (path.startswith("/root/Deformables/") or path in CLOTH or any(c.startswith(path) for c in CLOTH)):
        return None
    m = film_mesh(p)
    if m is None:
        return None
    if CLOTH and not any(str(m.GetPath()) == c or c.startswith(path) for c in CLOTH):
        return None   # a volume deformable (not a film)
    loops = mouth.boundary_loops(list(UsdGeom.Mesh(m).GetFaceVertexCountsAttr().Get()), list(UsdGeom.Mesh(m).GetFaceVertexIndicesAttr().Get()))
    if not loops or len(loops[0]) < 6:
        return None   # closed film / sheet without a mouth loop
    return m


def items_of(ar):
    if isinstance(ar.get("items"), list):
        return [str(x) for x in ar["items"]]
    pre, mt, ex = ar.get("prefix"), ar.get("match"), ar.get("exclude") or []
    ex = ex if isinstance(ex, list) else [ex]
    out = []
    for n in OBJ:
        if pre and not str(n).startswith(str(pre)):
            continue
        if mt and not (fnmatch.fnmatch(n, mt) or re.search(str(mt), n)):
            continue
        if not pre and not mt:
            continue
        if any(fnmatch.fnmatch(n, e) or n == e for e in ex):
            continue
        out.append(n)
    return out


# ---- pairs (item -> bag) from the CORE containment checks ----
pairs = {}      # item -> bag
need = []


def add(item, bag, ci):
    if item == bag:
        return
    if item in pairs and pairs[item] != bag:
        notes.append(f"{item}: in {pairs[item]} and {bag} (check {ci}); first kept")
        return
    pairs[item] = bag


for ci, c in enumerate(checks):
    m, ar = c.get("measure"), c.get("args") or {}
    if m == "containment" and isinstance(ar.get("b"), str) and isinstance(ar.get("a"), str) and is_film(ar["b"]) is not None:
        add(ar["a"], ar["b"], ci)
    elif m in ("count", "fraction") and isinstance(ar.get("check"), dict) and ar["check"].get("measure") == "containment":
        b = (ar["check"].get("args") or {}).get("b")
        its = items_of(ar)
        if isinstance(b, str) and is_film(b) is not None:
            its = [i for i in its if i != b]
            want = c.get("value")
            n_need = len(its)
            if isinstance(ar.get("items"), list) is False and isinstance(want, (int, float)) and m == "count" and want >= 1:
                # prefix count (>= N of the clasp_* in the bag): the items the base goal poses first, then by name
                gp = goal.get("poses") or {}
                its = sorted([i for i in its if i not in pairs], key=lambda n: (n not in gp, n))
                n_need = min(len(its), int(-(-float(want) // 1)))
            for it in its[:n_need]:
                add(it, b, ci)
        elif isinstance(b, list) and b and all(isinstance(x, str) for x in b):
            films = [x for x in b if is_film(x) is not None]
            if len(films) == len(b):
                if len(b) == len(its):
                    for it, bb in zip(its, b):
                        add(it, bb, ci)
                else:
                    ub = list(dict.fromkeys(b))
                    for k, it in enumerate(its):
                        add(it, ub[k % len(ub)], ci)
                    notes.append(f"check {ci}: {len(its)} items vs {len(b)} bags: assigned round-robin")

bags = list(dict.fromkeys(pairs.values()))
# nesting order: a bag that is an item of another bag is packed first
depth_of = {}
def _dep(b, seen=()):
    if b in seen:
        return 0
    inner = [i for i, bb in pairs.items() if bb == b and i in bags]
    return 1 + max([_dep(i, seen + (b,)) for i in inner], default=0)
bags.sort(key=lambda b: (_dep(b), b))


def kabsch(A, B):
    ca, cb = A.mean(0), B.mean(0)
    U, S, Vt = np.linalg.svd((A - ca).T @ (B - cb))
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ D @ U.T
    return R, cb - R @ ca


_EXT = {}


def _artic(p):
    q = p
    while q and str(q.GetPath()) != "/":
        if q.HasAPI(UsdPhysics.ArticulationRootAPI):
            return True
        q = q.GetParent()
    return any(c.HasAPI(UsdPhysics.ArticulationRootAPI) for c in Usd.PrimRange(p))


def item_info(name):
    v = NAMES.get(name)
    prims = [st.GetPrimAtPath(x) for x in (v if isinstance(v, list) else [v] if v else []) if st.GetPrimAtPath(x)]
    if not prims:
        p = prim_of(name, True)
        prims = [p] if p is not None else []
    if not prims:
        return {"name": name, "kind": "missing"}
    p = prims[0]
    path = str(p.GetPath())
    if name in bags:
        return {"name": name, "kind": "bag", "prim": path}
    if path.startswith("/root/Deformables/") or path in CLOTH or any(c.startswith(path + "/") for c in CLOTH):
        m = film_mesh(p)
        cloth = m is not None and (str(m.GetPath()) in CLOTH or not CLOTH)
        return {"name": name, "kind": "soft", "prim": str(m.GetPath()) if m is not None else path, "cloth": bool(cloth),
                "n_pts": int(len(m.GetAttribute("points").Get())) if m is not None else 0}
    links = []
    for q in prims:
        for r in Usd.PrimRange(q):
            if r.HasAPI(UsdPhysics.RigidBodyAPI) and str(r.GetPath()) not in links:
                links.append(str(r.GetPath()))
    if not links:
        return {"name": name, "kind": "missing", "prim": path, "why": "no rigid body under the prim"}
    art = any(_artic(st.GetPrimAtPath(l)) for l in links)
    try:   # sorted world-AABB extents of the whole item at the scene start (thin, mid, long), for the mouth opening
        bb = UsdGeom.BBoxCache(0, ["default", "render", "proxy", "guide"])
        los, his = [], []
        for l in links:
            r = bb.ComputeWorldBound(st.GetPrimAtPath(l)).ComputeAlignedRange()
            los.append(np.array(r.GetMin())); his.append(np.array(r.GetMax()))
        ext = sorted((np.max(his, axis=0) - np.min(los, axis=0)).tolist())
    except Exception:  # noqa: BLE001
        ext = None
    _EXT[name] = ext
    if len(links) == 1:
        kin = bool(UsdPhysics.RigidBodyAPI(st.GetPrimAtPath(links[0])).GetKinematicEnabledAttr().Get())
        return {"name": name, "kind": "rigid", "prim": path, "body": links[0], "links": links, "kinematic": kin, "articulated": art}
    # root link: not body1 of a joint among the links; heaviest first
    b1 = set()
    for j in st.Traverse():
        if j.IsA(UsdPhysics.Joint):
            t0, t1 = UsdPhysics.Joint(j).GetBody0Rel().GetTargets(), UsdPhysics.Joint(j).GetBody1Rel().GetTargets()
            if t0 and t1 and str(t0[0]) in links and str(t1[0]) in links:
                b1.add(str(t1[0]))
    roots = [l for l in links if l not in b1] or links
    mass = lambda l: float(UsdPhysics.MassAPI(st.GetPrimAtPath(l)).GetMassAttr().Get() or 0.0)
    roots.sort(key=lambda l: -mass(l))
    return {"name": name, "kind": "multi" if len(links) <= 6 else "chain", "prim": path, "body": roots[0], "links": links,
            "jointed": bool(b1), "articulated": art}


def bag_info(name):
    mesh = film_mesh(prim_of(name))
    P = np.array(UsdGeom.Mesh(mesh).GetPointsAttr().Get(), float)
    M = M4(mesh)
    W = P @ M[:3, :3] + M[3, :3]
    loops = mouth.boundary_loops(list(UsdGeom.Mesh(mesh).GetFaceVertexCountsAttr().Get()), list(UsdGeom.Mesh(mesh).GetFaceVertexIndicesAttr().Get()))
    loop = loops[0]
    la, lb, corners, mdir = mouth.lips(W, loop)
    fa, fb, _, _ = mouth.lips(W, loop, keep=1.0)
    c = W.mean(0)
    n = np.linalg.svd(W - c)[2][2]
    n = n if n[2] >= 0 else -n
    A, B = W[la].mean(0), W[lb].mean(0)
    top, bot = (la, lb) if (A - B) @ n >= 0 else (lb, la)
    ftop, fbot = (fa, fb) if (A - B) @ n >= 0 else (fb, fa)
    Mc = W[loop].mean(0)
    d = c - Mc; d = d - (d @ n) * n; d /= np.linalg.norm(d)
    depth = float(((W - Mc) @ d).max())
    along = (W - Mc) @ d
    lipset = set(int(i) for i in loop)
    for band in (0.012, 0.02, 0.03, 0.05):
        body = [int(i) for i in np.where(along >= depth - band)[0] if int(i) not in lipset]
        if len(body) >= 6:
            break
    seals = [d_.get("name") for d_ in (MAN.get("mechanisms") or []) if d_.get("type") in ("seal", "stick")
             and ((d_.get("params") or {}).get("bag") or "") and str(mesh.GetPath()).startswith((d_.get("params") or {}).get("bag"))]
    out = {"bag": name, "bag_prim": str(mesh.GetPath()), "n": n.tolist(), "inward": d.tolist(), "mouth_centre": Mc.tolist(),
           "mouth_width_m": float(np.linalg.norm(W[corners[0]] - W[corners[1]])), "bag_depth_m": depth, "n_pts": int(len(W)),
           "extra_loops": [len(l) for l in loops[1:4]],
           "lips": {"top": {"vtx": [int(i) for i in top], "full": [int(i) for i in ftop]},
                    "bottom": {"vtx": [int(i) for i in bot], "full": [int(i) for i in fbot]},
                    "body": {"vtx": body, "band_m": band}},
           "loop": [int(i) for i in loop], "corners": [int(i) for i in corners], "centroid": c.tolist(), "seal_mechs": seals,
           "z_low": float(np.percentile(W[:, 2], 2))}
    # destination: rigid yaw + translation start film -> base goal film (or goal pose delta)
    dest = None
    dp = (goal.get("deformable_points") or {}).get(name)
    gp = (goal.get("poses") or {}).get(name)
    try:
        if isinstance(dp, dict) and ("points" in dp or dp.get("file")):
            if "points" in dp:
                G = np.asarray(dp["points"], float).reshape(-1, 3)
            else:
                f = Path(dp["file"]); f = f if f.is_absolute() else Path(a.goal).parent / f
                G = np.load(str(f)).reshape(-1, 3)
            if len(G) == len(W) and dp.get("frame", "world") == "world":
                R, t = kabsch(W, G)
                rms = float(np.sqrt((((W @ R.T + t) - G) ** 2).sum(1).mean()))
                yaw = float(np.arctan2(R[1, 0], R[0, 0])); tilt = float(np.degrees(np.arccos(np.clip(R[2, 2], -1, 1))))
                gc = G.mean(0)
                dest = {"from": f"base goal film (Kabsch rms {rms*1000:.1f} mm, tilt {tilt:.0f} deg)", "yaw": yaw, "tilt_deg": tilt,
                        "dxy": (gc - c)[:2].tolist(), "dz": float(np.percentile(G[:, 2], 2) - np.percentile(W[:, 2], 2))}
            else:
                notes.append(f"{name}: goal film count {len(G)} != {len(W)} (no destination from the film)")
        if dest is None and isinstance(gp, list) and len(gp) >= 3:
            bp = prim_of(name)
            Mb = M4(bp); p0 = Mb[3, :3]
            R0 = (Mb[:3, :3] / np.linalg.norm(Mb[:3, :3], axis=1)[:, None]).T
            from scipy.spatial.transform import Rotation as _R
            R1 = _R.from_quat(gp[3:7]).as_matrix() if len(gp) >= 7 else R0
            Rd = R1 @ R0.T; td = np.array(gp[:3], float) - Rd @ p0
            gc = Rd @ c + td
            yaw = float(np.arctan2(Rd[1, 0], Rd[0, 0])); tilt = float(np.degrees(np.arccos(np.clip(Rd[2, 2], -1, 1))))
            dest = {"from": f"base goal pose of the bag (tilt {tilt:.0f} deg)", "yaw": yaw, "tilt_deg": tilt, "dxy": (gc - c)[:2].tolist(),
                    "dz": float(gc[2] - c[2])}
    except Exception as e:  # noqa: BLE001
        notes.append(f"{name}: destination: {type(e).__name__}: {e}")
    if dest is not None and np.linalg.norm(dest["dxy"]) < 0.005 and abs(dest["dz"]) < 0.005 and abs(dest["yaw"]) < np.radians(3):
        dest = None
    out["dest"] = dest
    out["dest_checks"] = [ci for ci, c_ in enumerate(checks) if name in json.dumps(c_.get("args")) and not
                          (c_.get("measure") == "containment" and (c_.get("args") or {}).get("b") == name)]
    return out


plan = {"bags": [], "pairs": pairs, "notes": notes, "n_checks": len(checks)}
for b in bags:
    bi = bag_info(b)
    bi["items"] = [item_info(i) for i, bb in pairs.items() if bb == b]
    for it in bi["items"]:
        it["ext_sorted_m"] = _EXT.get(it["name"])
    bi["parent_bag"] = pairs.get(b)
    # TOP-LIP PIN WIDTH. A flat pinned stretch p of the top lip lifted by h above the bottom lip needs p <= w - 2h for an
    # unstretched mouth of width w (the lip is w long: p + two slopes). l2op's bag test pinned the middle 60 % whatever
    # the lift; on a 70 mm mouth lifted 31 mm that strained the film 30-60 %. Here: p = w - 2h - 10 mm, at least the
    # thickest item's mid width + 4 mm (then the item needs more mouth than the film has: recorded as mouth_tight), at most 60 %.
    exts = [it["ext_sorted_m"] for it in bi["items"] if it.get("ext_sorted_m")]
    thick = max([e[0] for e in exts] + [0.01]); midw = max([e[1] for e in exts] + [0.01])
    w = bi["mouth_width_m"]; h = thick + 0.012
    p_geo = w - 2 * h - 0.010
    p = min(0.6 * w, max(p_geo, min(midw + 0.004, 0.6 * w), 0.012))
    mesh = film_mesh(prim_of(b)); P = np.array(UsdGeom.Mesh(mesh).GetPointsAttr().Get(), float); M = M4(mesh); Wb = P @ M[:3, :3] + M[3, :3]
    full = bi["lips"]["top"]["full"]; c0_, c1_ = Wb[bi["corners"][0]], Wb[bi["corners"][1]]
    u = (c1_ - c0_) / max(np.linalg.norm(c1_ - c0_), 1e-9); mid = 0.5 * (c0_ + c1_)
    tpos = [(float((Wb[i] - mid) @ u), int(i)) for i in full]
    vt = [i for t_, i in tpos if abs(t_) <= p / 2 + 1e-6]
    if len(vt) < 2:
        vt = [i for t_, i in sorted(tpos, key=lambda x: abs(x[0]))[:2]]
    # p1g (e5d9d): the narrow pin cut the film strain (p99 1.34 -> 1.15) but the mouth lens got too narrow for the items
    # (one snagged and was shot out); p1f with l2op's 60 % pin kept all three items between the films. Kept: 60 % pin.
    bi["lips"]["top"]["vtx_narrow"] = vt
    bi["top_pin"] = {"width_m": round(float(p), 4), "unstretched_max_m": round(float(p_geo), 4), "n_vtx": len(vt), "item_thick_m": round(thick, 4),
                     "item_mid_width_m": round(midw, 4), "mouth_tight": bool(p_geo < min(midw + 0.004, 0.6 * w))}
    plan["bags"].append(bi)
Path(a.out).write_text(json.dumps(plan, indent=1))
for b in plan["bags"]:
    print(json.dumps({"bag": b["bag"], "prim": b["bag_prim"], "mouth_mm": round(b["mouth_width_m"] * 1000), "depth_mm": round(b["bag_depth_m"] * 1000),
                      "n": np.round(b["n"], 2).tolist(), "items": [(i["name"], i["kind"]) for i in b["items"]], "parent": b["parent_bag"],
                      "dest": b["dest"], "seals": b["seal_mechs"], "top_pin": b["top_pin"]}))
print("notes", notes)
