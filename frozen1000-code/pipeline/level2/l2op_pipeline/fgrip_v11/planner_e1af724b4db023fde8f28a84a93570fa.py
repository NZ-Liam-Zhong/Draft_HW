# ---- planner_lib.py: deterministic pick-and-place for the Level 2 harness (no LLM) ----
# planner.py writes routine.py = "PLAN = {...}" + this file. It runs inside level2.py with the usual routine globals
# (grippers, g, world, log, yaw_quat, quat_yaw_deg, math, STROKE) and uses only the routine API plus read-only
# queries: world.points/pose/bbox for the object's collision geometry, world.overlap for collision checks of
# simplified bodies (gripper boxes, the carried assembly's AABB) against the scene.
# PLAN = {"steps": [{"kind": "pick_place", "object": name, "goal": [x,y,z,qx,qy,qz,qw]} |
#                   {"kind": "mechanism", "check": {...}, "check_index": i}], "grippers": n}
# Every outcome is logged as one line "PLANNER {json}" (status: placed | no_grasp | no_path | slipped | need_two |
# mechanism_*), which planner.py reads back from level2_log.json.
import json as _json
import numpy as _np

_PALM_C, _PALM_H = (0.0, 0.0, 0.070), (0.035, 0.070, 0.025)
_PAD_H, _PAD_CZ, _PAD_T = (0.011, 0.006, 0.028), 0.013, 0.012
_MU = 1.0
_DRIVE_K = 4000.0   # N/m, level2 gripper.DRIVE_K (finger position drive)
_IDLE_UP = []
_GRIP = ["squeeze"]
SPEED_FREE, SPEED_CARRY, SPEED_SLOW, SPEED_TOUCH = 0.15, 0.10, 0.05, 0.025


def status(**kw):
    log("PLANNER " + _json.dumps(kw, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))


# ---------------- quaternion helpers (xyzw) ----------------
def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def qinv(q):
    return (-q[0], -q[1], -q[2], q[3])


def qn(q):
    n = math.sqrt(sum(c * c for c in q)) or 1.0
    return tuple(c / n for c in q)


def qz(deg):
    h = math.radians(deg) / 2
    return (0.0, 0.0, math.sin(h), math.cos(h))


def qang(a, b):
    d = abs(sum(x * y for x, y in zip(qn(a), qn(b))))
    return math.degrees(2 * math.acos(min(1.0, d)))


def Rm(q):
    x, y, z, w = qn(q)
    return _np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def tf(p, q, v):
    return tuple(_np.asarray(p, float) + Rm(q) @ _np.asarray(v, float))


# ---------------- object geometry ----------------
_PTS = {}
_GDBG = {}
# ---- l2op fgrip v10 (2026-11-29, dev overlay on e482f59c; fgrip doability only, not a fleet deploy) ----
# FG_TIPSUP=1: thin parts lying flat get an extra top grasp with the fingertips 0.3 mm above the measured top of the
#   static support under them (fine 0.2 mm probe), not 1.3-3.8 mm above the part's lowest point: a real hand pinches a
#   card/tag/foam sheet with its fingertips sliding on the table. Collision checks for that grasp ignore the lowest
#   (collision inflation + 1.0 mm) of each pad (_TIP_TRIM) so the planned tip contact with the support is not read as a collision; physics
#   (pads, friction, guards) judges the rest.
# FG_GRAZE (m, default 0.003): how far a pad may graze a LOOSE (dynamic) neighbour (packed parts are pushed aside by
#   the pads; static bodies never). The push-force guard (60 N) still stops a jam.
import os as _os_fg
_FG_TIPSUP = _os_fg.environ.get("FG_TIPSUP", "0") == "1"
_FG_GRAZE = float(_os_fg.environ.get("FG_GRAZE", "0.003"))
_TIP_TRIM = [0.0]
# ---- l2op fgrip v11 (2026-11-29) on v10 ----
# (a) close-sweep check: the volume the pads sweep while closing (between the open pads, pad length x pad height,
#     3 mm inside the pad faces) must hold no LOOSE body other than the target. v10 smoke: pads cleared packed neighbours at the open
#     width but a neighbour pencil sat BETWEEN pad and target, so the close caught it (closed 31-36 mm on an 8 mm
#     pencil, pushed the target 5-30 mm). Narrower w_open options of the same grasp (width+10 mm, width+2xclear)
#     survive -> centre pinch.
# (b) wide close: after the close, a jaw width > planned width + max(6 mm, 20 %) means something else is between the
#     pads -> release, mark the grasp tried, retry another (status slip_retry detail wide_close).
# (c) tip-on-support grasps are ranked after every ordinary grasp (fallback only when no v9-type grasp is valid).
_FG_SWEEP = _os_fg.environ.get("FG_SWEEP", "1") == "1"


def _close_sweep_hits(tp, tq, w, ign, name):
    if not _FG_SWEEP:
        return []
    me = obj_path(name)
    t_ = _TIP_TRIM[0]
    t_ = t_ + 0.0015   # + the lowest 1.5 mm (3 mm with the deflation): the target's own (loose) support is not 'between'
    c = tf(tp, tq, (0.0, 0.0, _PAD_CZ + t_ / 2))
    # only LOOSE bodies reaching >= 3 mm inside the open pad faces count (a neighbour touching the target at the
    # narrow openings is grazed/pushed, as in v9; static supports are already judged by the pad checks)
    h = (max(1e-3, _PAD_H[0] - 0.0015), max(1e-3, w / 2 - 0.003), max(1e-3, _PAD_H[2] - t_ / 2 - 0.0015))
    return sorted(x for x in world.overlap(c, h, tq, ignore=ign)
                  if not (x == me or x.startswith(me + "/")) and world.is_dynamic_collider(x))
TIP_TRIM_M = 0.0010
TIP_CLEAR_M = 0.0003


def _support_top_fine(P, zbot, ign):
    """Top z of the STATIC support under the part's footprint: scan a thin slab (footprint + 15 mm) up from 4 mm below
    the part's lowest point in 0.2 mm steps; the support top is the first height with no static overlap.
    None if static bodies overlap the slab all the way up (walls in the footprint) or nothing is there."""
    lo, hi = P.min(0), P.max(0)
    c = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
    # pass 1: static support, footprint + 15 mm (where the pads go); pass 2 (part in a loose tray/bin): any body
    # directly under the middle 60 % of the part's footprint
    for marg, static in ((0.015, True), (None, False)):
        h = ((hi[0] - lo[0]) / 2 + marg, (hi[1] - lo[1]) / 2 + marg) if marg else (0.3 * (hi[0] - lo[0]), 0.3 * (hi[1] - lo[1]))
        seen = False
        z = zbot - 0.004
        while z < zbot + 0.006:
            hit = [x for x in world.overlap((c[0], c[1], z), (max(h[0], 1e-3), max(h[1], 1e-3), 0.0001), ignore=ign)
                   if not (static and world.is_dynamic_collider(x))]
            if hit:
                seen = True
            elif seen:
                return z
            z += 0.0002
    return None
_PART_OVR = {}
_SIDE_DBG = []
_VDBG = {}


def obj_path(name):
    p = world.paths.get(name)
    if p is None and getattr(world, "scene", None) is not None:
        try:
            p = world.scene.prim_of(name)
        except Exception:  # noqa: BLE001
            p = None
    return p or name


def _round_samples(prim, spacing=0.005):
    """l2d: surface points of a UsdGeom Cylinder/Capsule/Cone/Sphere in its local frame (None for other prims)."""
    from pxr import UsdGeom
    kind = next((k for k, t in (("cyl", UsdGeom.Cylinder), ("cap", UsdGeom.Capsule), ("cone", UsdGeom.Cone),
                                ("sph", UsdGeom.Sphere)) if prim.IsA(t)), None)
    if kind is None:
        return None
    def _a(n, d):
        a = prim.GetAttribute(n)
        v = a.Get() if a else None
        return d if v is None else v
    r = float(_a("radius", 1.0 if kind == "sph" else 1.0))
    h = 0.0 if kind == "sph" else float(_a("height", 2.0))
    ax = "Z" if kind == "sph" else str(_a("axis", "Z"))
    if r <= 0:
        return None
    nth = max(12, min(180, int(2 * _np.pi * r / spacing) + 1))
    th = _np.linspace(0, 2 * _np.pi, nth, endpoint=False)
    nz = max(2, min(80, int(h / spacing) + 1))
    pts = []
    if kind in ("cyl", "cap", "cone") and h > 0:
        zs = _np.linspace(-h / 2, h / 2, nz)
        for z in zs:
            rr = r * (0.5 - z / h) if kind == "cone" else r   # cone: radius r at -h/2, apex at +h/2
            pts.append(_np.stack([rr * _np.cos(th), rr * _np.sin(th), _np.full(nth, z)], 1))
    if kind == "cyl" or kind == "cone":   # flat caps (cone: base only)
        for z, sgn in ((-h / 2, 1),) + (((h / 2, 1),) if kind == "cyl" else ()):
            for rr in _np.arange(r, 0, -spacing):
                m = max(6, int(2 * _np.pi * rr / spacing) + 1)
                t = _np.linspace(0, 2 * _np.pi, m, endpoint=False)
                pts.append(_np.stack([rr * _np.cos(t), rr * _np.sin(t), _np.full(m, z)], 1))
            pts.append(_np.array([[0.0, 0.0, z]]))
    if kind in ("cap", "sph"):   # hemispheres (sphere: both, centred)
        nph = max(4, min(60, int(_np.pi * r / 2 / spacing) + 1))
        for sgn in (1, -1):
            zc = sgn * h / 2
            for ph in _np.linspace(0, _np.pi / 2, nph):
                rr = r * _np.cos(ph)
                m = max(1, int(2 * _np.pi * rr / spacing) + 1)
                t = _np.linspace(0, 2 * _np.pi, m, endpoint=False)
                pts.append(_np.stack([rr * _np.cos(t), rr * _np.sin(t), _np.full(m, zc + sgn * r * _np.sin(ph))], 1))
    P = _np.vstack(pts)
    if ax == "X":
        P = P[:, [2, 0, 1]]
    elif ax == "Y":
        P = P[:, [1, 2, 0]]
    return P


def _surface_samples(prim, spacing=0.005, cap=4000):
    """Points on a collider prim's surface in its own local frame: mesh triangles sampled by area, else its
    extent box's faces on a grid."""
    from pxr import UsdGeom
    rs = _np.random.RandomState(3)
    # l2d: sample what PhysX collides with. A mesh with physics:approximation boundingCube collides as its extent
    # box and convexHull as its hull: an open carton exported collider='aabb' is a SOLID block, and grasps found
    # on its visual walls drove the pads into it (GX010838 transfer_box: 98-120 N finger_force, pads never closed)
    _ap = prim.GetAttribute("physics:approximation") if prim.IsA(UsdGeom.Mesh) else None
    _ap = str(_ap.Get()) if _ap and _ap.Get() is not None else ""
    if _ap == "boundingCube":
        pass  # -> extent box faces below
    elif prim.IsA(UsdGeom.Mesh) and prim.GetAttribute("points").Get() is not None:
        V = _np.asarray(prim.GetAttribute("points").Get(), float).reshape(-1, 3)
        cnt = prim.GetAttribute("faceVertexCounts").Get()
        idx = prim.GetAttribute("faceVertexIndices").Get()
        tris = []
        if _ap == "convexHull" and len(V) >= 4:
            try:
                from scipy.spatial import ConvexHull
                tris = [tuple(s) for s in ConvexHull(V).simplices]
                cnt = None
            except Exception:  # noqa: BLE001 - degenerate hull: the mesh as before
                tris = []
        if cnt is not None and idx is not None:
            idx = _np.asarray(idx, int)
            k = 0
            for n in cnt:
                for j in range(1, n - 1):
                    tris.append((idx[k], idx[k + j], idx[k + j + 1]))
                k += n
        if not tris:
            return V
        T = _np.asarray(tris, int)
        A, Bv, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
        area = 0.5 * _np.linalg.norm(_np.cross(Bv - A, C - A), axis=1)
        n_tot = int(min(cap, max(len(V), area.sum() / (spacing * spacing))))
        if area.sum() <= 0:
            return V
        pick = rs.choice(len(T), n_tot, p=area / area.sum())
        r1, r2 = rs.rand(n_tot, 1), rs.rand(n_tot, 1)
        sq = _np.sqrt(r1)
        S = (1 - sq) * A[pick] + sq * (1 - r2) * Bv[pick] + sq * r2 * C[pick]
        return _np.vstack([V, S])
    # l2d: implicit round colliders (Cylinder/Capsule/Sphere/Cone) collide as their true shape, not their extent
    # box; sampled as boxes, a 76 mm bottle got 'top' pinches at the box corners where there is no glass
    # (3da8c7 g6 bottle_10: grasps 4 cm off-axis, pads on neighbour caps, lift 0)
    _rnd = _round_samples(prim, spacing)
    if _rnd is not None:
        return _rnd
    ext = UsdGeom.Boundable(prim).ComputeExtent(0) if prim.IsA(UsdGeom.Boundable) else None
    if not ext:
        return None
    lo, hi = _np.asarray(ext[0], float), _np.asarray(ext[1], float)
    g_ = [_np.linspace(lo[i], hi[i], max(2, min(40, int((hi[i] - lo[i]) / spacing) + 1))) for i in range(3)]
    X, Y, Z = _np.meshgrid(*g_, indexing="ij")
    P = _np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    onf = _np.zeros(len(P), bool)
    for i in range(3):
        onf |= _np.isclose(P[:, i], lo[i]) | _np.isclose(P[:, i], hi[i])
    return P[onf]


_APX = {}   # l2d: collider approximation tokens per object (logged with its collision points)


def _dense_world_points(name):
    """The object's collider surfaces, densely sampled, in world coordinates at its current pose."""
    from pxr import UsdGeom
    sc = world.scene
    out = []
    for part in ([_PART_OVR[name]] if name in _PART_OVR else sc.parts_of(name)):
        frame = sc._collider_points_local(part)[0]
        fp0, fq0 = sc.usd_pose(frame)   # stage (authored) pose: the colliders' USD transforms are relative to it
        fp, fq = sc.pose(frame)          # live pose
        for c in sc.colliders:
            if not (c == part or c.startswith(part + "/")):
                continue
            prim = world._stage.GetPrimAtPath(c)
            _apa = prim.GetAttribute("physics:approximation")
            _APX.setdefault(name, []).append(str(_apa.Get()) if _apa and _apa.Get() is not None else prim.GetTypeName())
            loc = _surface_samples(prim)
            if loc is None or not len(loc):
                continue
            m = _np.array(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0), float).T
            w0 = loc @ m[:3, :3].T + m[:3, 3]
            fl = (w0 - _np.asarray(fp0)) @ Rm(fq0)
            out.append(fl @ Rm(fq).T + _np.asarray(fp))
    return _np.vstack(out) if out else None


def local_points(name):
    """Collision points in the object's body frame (cached): its collider surfaces sampled densely, else
    world.points (collider vertices), else its bbox's faces."""
    if name in _PTS:
        return _PTS[name]
    p, q = world.pose(name)
    P = None
    try:
        P = _dense_world_points(name)
    except Exception as exc:  # noqa: BLE001
        log("planner: dense collider sampling failed:", repr(exc)[:300])
    if P is None or len(P) < 50:
        try:
            P = _np.asarray(world.points(name), float).reshape(-1, 3)
        except Exception as exc:  # noqa: BLE001
            log("planner: world.points failed:", exc)
    if P is None or len(P) < 50:
        lo, hi = world.local_extent(name)  # body-frame box, sampled densely on its surface
        g_ = [_np.linspace(lo[i], hi[i], max(2, int((hi[i] - lo[i]) / 0.005) + 1)) for i in range(3)]
        X, Y, Z = _np.meshgrid(*g_, indexing="ij")
        Lb = _np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
        P = Lb @ Rm(q).T + _np.asarray(p)
        log("planner: points from the bbox for", name)
    if len(P) > 4000:
        P = P[_np.random.RandomState(0).choice(len(P), 4000, replace=False)]
    L = (P - _np.asarray(p)) @ Rm(q)  # world -> body
    _PTS[name] = L
    log(f"planner: {name}: {len(L)} collision points, body extent {_np.round(L.max(0) - L.min(0), 3).tolist()}"
        f" colliders {sorted(set(_APX.get(name, [])))}")
    return L


def world_points(name, p=None, q=None):
    if p is None:
        p, q = world.pose(name)
    return local_points(name) @ Rm(q).T + _np.asarray(p)


def obj_mass(name):
    try:
        from pxr import UsdPhysics
        prim = world._stage.GetPrimAtPath(obj_path(name))
        while prim and not prim.HasAPI(UsdPhysics.MassAPI) and str(prim.GetPath()) != "/":
            prim = prim.GetParent()
        m = UsdPhysics.MassAPI(prim).GetMassAttr().Get() if prim else None
        if m and m > 0:
            return float(m)
    except Exception:  # noqa: BLE001
        pass
    return None


# ---------------- gripper geometry and collision checks ----------------
def gripper_boxes(tp, tq, w):
    """World (centre, half, quat) of the palm housing and both pads of a gripper at TCP pose (tp, tq), opening w."""
    out = [(tf(tp, tq, _PALM_C), _PALM_H, tq)]
    t_ = _TIP_TRIM[0]
    ph = (_PAD_H[0], _PAD_H[1], _PAD_H[2] - t_ / 2) if t_ else _PAD_H
    for s in (1, -1):
        out.append((tf(tp, tq, (0.0, s * (w / 2 + _PAD_H[1]), _PAD_CZ + t_ / 2)), ph, tq))
    return out


def gripper_corners(tp, tq, w):
    pts = []
    for c, h, q in gripper_boxes(tp, tq, w):
        R = Rm(q)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    pts.append(_np.asarray(c) + R @ _np.array((sx * h[0], sy * h[1], sz * h[2])))
    return _np.array(pts)


MARGINS = [(0.003, 0.005), (0.0015, 0.003), (0.0005, 0.002)]  # (collision inflation, min pad clearance/side)
_M = list(MARGINS[0])


def hits_gripper(tp, tq, w, ignore, infl=None, pin=False):
    """Scene colliders hit by the palm (inflated) or the pads. Pads may graze loose (dynamic) neighbours by up to
    3 mm -- finger contact is the legitimate channel -- but no static body.
    pin=True (grasp pose / final descent of a downward approach): the graze is only lateral; a pad whose tip sinks
    into a neighbour's top would press it onto the support (pinned, it cannot be pushed aside) and jam the close."""
    infl = _M[0] if infl is None else infl
    down = pin and float(Rm(tq)[2, 2]) > 0.7  # gripper +z = up: fingers point down
    hs = set()
    for i, (c, h, q) in enumerate(gripper_boxes(tp, tq, w)):
        hit = world.overlap(c, tuple(x + infl for x in h), q, ignore=ignore)
        if i and hit:
            dyn = [x for x in hit if world.is_dynamic_collider(x)]
            if dyn:
                g_ = _FG_GRAZE
                hd = (max(1e-3, h[0] - g_), max(1e-3, h[1] - g_), h[2] if down else max(1e-3, h[2] - g_))
                deep = set(world.overlap(c, hd, q, ignore=ignore))
                hit = [x for x in hit if x not in dyn or x in deep]
        hs.update(hit)
    return sorted(hs)


def hits_box(lo, hi, ignore, shrink=0.0):
    c = tuple((a + b) / 2 for a, b in zip(lo, hi))
    h = tuple(max(1e-3, (b - a) / 2 - shrink) for a, b in zip(lo, hi))
    return world.overlap(c, h, ignore=ignore)


# ---------------- grasp sampling ----------------
def mat2q(M):
    """Rotation matrix (columns = frame axes in world) -> quaternion xyzw."""
    m = _np.asarray(M, float)
    t = m[0, 0] + m[1, 1] + m[2, 2]
    if t > 0:
        s_ = math.sqrt(t + 1.0) * 2
        q = ((m[2, 1] - m[1, 2]) / s_, (m[0, 2] - m[2, 0]) / s_, (m[1, 0] - m[0, 1]) / s_, 0.25 * s_)
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s_ = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2
        q = (0.25 * s_, (m[0, 1] + m[1, 0]) / s_, (m[0, 2] + m[2, 0]) / s_, (m[2, 1] - m[1, 2]) / s_)
    elif m[1, 1] > m[2, 2]:
        s_ = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2
        q = ((m[0, 1] + m[1, 0]) / s_, 0.25 * s_, (m[1, 2] + m[2, 1]) / s_, (m[0, 2] - m[2, 0]) / s_)
    else:
        s_ = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2
        q = ((m[0, 2] + m[2, 0]) / s_, (m[1, 2] + m[2, 1]) / s_, 0.25 * s_, (m[1, 0] - m[0, 1]) / s_)
    return qn(q)


def gripper_frames(oy):
    """Candidate gripper orientations: (kind, quat, yaw-ish label). Top-down every 15 deg (preferred); side
    grasps (fingers horizontal) every 30 deg with the jaws closing vertically (hook / rim grasps) or horizontally."""
    out = []
    for dy in range(0, 180, 15):
        out.append(("top", yaw_quat(oy + dy), oy + dy))
    for ph in range(0, 360, 30):
        a = math.radians(oy + ph)
        d = _np.array((math.cos(a), math.sin(a), 0.0))      # approach direction (fingers point along it)
        Zg = -d
        for Yg in (_np.array((0.0, 0.0, 1.0)), _np.array((-d[1], d[0], 0.0))):
            Xg = _np.cross(Yg, Zg)
            out.append(("side", mat2q(_np.column_stack((Xg, Yg, Zg))), oy + ph))
    return out


def _planar_2d(Q, n, p0):
    """l2d: the points within 0.5 mm of the plane (n, p0) form a 2-D patch (>= 3 mm minor extent), not the strip
    a plane square to the jaw cuts through a vertical corner edge or an oblique face (1-1.5 mm at 0.5 mm)."""
    Qi = Q[_np.abs((Q - p0) @ n) < 0.0005, :2]
    if len(Qi) < 4:
        return False
    D = Qi - Qi.mean(0)
    sxx, syy, sxy = (float(x) / (len(Qi) - 1) for x in ((D[:, 0] ** 2).sum(), (D[:, 1] ** 2).sum(),
                                                        (D[:, 0] * D[:, 1]).sum()))
    ev0 = 0.5 * (sxx + syy) - math.sqrt(0.25 * (sxx - syy) ** 2 + sxy * sxy)
    return 4.0 * math.sqrt(max(ev0, 0.0)) >= 0.003


def _wedge_side(iu, iv, iw, v0, v1, width):
    """l2d: True if a jaw meets the run only on faces steeper than the friction cone (see grasp_candidates)."""
    amax = math.atan(_MU) - math.radians(5)
    rs = _np.random.RandomState(7)
    for side, sg in ((iv - v0 < min(0.5 * width, 0.03), -1.0), (v1 - iv < min(0.5 * width, 0.03), 1.0)):
        Q = _np.column_stack((iu[side], iw[side], iv[side]))
        n = len(Q)
        if n < 4:
            continue
        touch = sg * Q[:, 2] >= float((sg * Q[:, 2]).max()) - 0.0015
        # seated: the pad's first-contact patch (within 1.5 mm of the extreme) is 2-D in the pad plane = a face
        # square to the jaw, or a round part at its widest. An oblique face only gives a 1-2 mm strip.
        # l2d 2026-11-15 (flat packs / boxes pinched across a vertical corner): the patch is taken within 0.3 mm of
        # the extreme; at 1.5 mm the two faces of any 90 deg corner spread >= 3 mm along the pad and looked seated.
        Tp = Q[sg * Q[:, 2] >= float((sg * Q[:, 2]).max()) - 0.0003, :2]
        if len(Tp) >= 3:
            # smaller eigenvalue of the 2x2 sample covariance (closed form)
            Dp = Tp - Tp.mean(0)
            sxx, syy, sxy = (float(x) / (len(Tp) - 1) for x in ((Dp[:, 0] ** 2).sum(), (Dp[:, 1] ** 2).sum(),
                                                                (Dp[:, 0] * Dp[:, 1]).sum()))
            ev0 = 0.5 * (sxx + syy) - math.sqrt(0.25 * (sxx - syy) ** 2 + sxy * sxy)
            if 4.0 * math.sqrt(max(ev0, 0.0)) >= 0.003:
                continue
        # l2d 2026-11-15 (flat pack pinched across a vertical corner): leave out the end caps along the approach
        # axis (part top / underside, within 1 mm of the slice's w extremes). A plane through the jaw's touch line
        # and a strip of the top face was L-shaped, "2-D" and at any angle, so the corner looked seated.
        cap = (Q[:, 1] > float(Q[:, 1].min()) + 0.001) & (Q[:, 1] < float(Q[:, 1].max()) - 0.001)
        if cap.sum() >= 4 and (touch & cap).any():
            Q, touch = Q[cap], touch[cap]
            n = len(Q)
        T = rs.randint(0, n, size=(120, 3))
        nr = _np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]])
        nn = _np.linalg.norm(nr, axis=1)
        ok = nn > 1e-6
        if not ok.any():
            continue
        nr, T = nr[ok] / nn[ok, None], T[ok]
        # l2d 2026-11-15 (cost): point-plane distances as one (K,n) product, and the in-plane extent only for the
        # planes that pass the cheap tests (count, touch point, <= 80 deg) - same planes, same verdict as before.
        d = _np.abs(nr @ Q.T - _np.einsum("ij,ij->i", nr, Q[T[:, 0]])[:, None]) < 0.0015   # (K, n)
        ang = _np.arccos(_np.minimum(1.0, _np.abs(nr[:, 2])))
        m = (d.sum(1) >= 4) & (d & touch[None, :]).any(1) & \
            (ang <= math.radians(80))   # a face along the closing axis (card top, box lid): the pad slides on it
        if not m.any():
            continue
        good = _np.zeros(len(m), bool)
        for i in _np.flatnonzero(m)[_np.argsort(ang[m])]:
            Qi = Q[d[i], :2]
            if float(_np.linalg.norm(Qi.max(0) - Qi.min(0))) >= 0.008 and _planar_2d(Q, nr[i], Q[T[i, 0]]):
                good[i] = True
                break   # planes visited by increasing angle: the first good one is the best
        best = float(ang[good].min()) if good.any() else None
        if best is not None and best > amax:
            return True
    return False


def grasp_candidates(name):
    """Parallel-jaw grasps on the object's collision points. For each gripper orientation and offset along the
    jaw's X, the slice of points the pads sweep (everything beyond the fingertip line, within the pad width) is
    split into clusters (walls, rims, bars, races); a cluster narrow enough for the stroke, with room for both
    pads, flat contact patches on both sides and the palm clear of the object, is a grasp. Best first."""
    p, q = world.pose(name)
    P = world_points(name, p, q)
    zbot = float(P[:, 2].min())
    com = P.mean(0)
    oy = quat_yaw_deg(q)
    out = []
    rej = _GDBG.setdefault(name, {"min_width": 9.0})
    _sup = None
    if _FG_TIPSUP and float(P[:, 2].max()) - zbot < 0.025:
        try:
            _sup = _support_top_fine(P, zbot, ("/World/Doab", obj_path(name)))
        except Exception:  # noqa: BLE001
            _sup = None
        rej["fg_support_top"] = None if _sup is None else round(_sup, 5)
    tip_tz = set()
    for kind, gq, yaw in gripper_frames(oy):
        Rg = Rm(gq)
        xg, yg, zg = Rg[:, 0], Rg[:, 1], Rg[:, 2]
        u, v, w = P @ xg, P @ yg, P @ zg
        cu = float(com @ xg)
        cv = float(com @ yg)
        span = (float(u.min()) + 0.006, float(u.max()) - 0.006)
        if span[0] > span[1]:
            span = (cu, cu)
        offs = sorted({round(min(max(cu + d, span[0]), span[1]), 4) for d in _np.arange(-0.4, 0.401, 0.02)},
                      key=lambda x: abs(x - cu))[:21]
        for uc in offs:
            band = _np.abs(u - uc) < _PAD_H[0] + 0.004
            if band.sum() < 3:
                continue
            top_b = float(w[band].max())
            tzs = []
            for depth in (0.033, 0.024, 0.016):
                tz = top_b - depth
                if kind == "top":
                    tz = max(zbot + 0.020, tz)
                tzs.append((depth, tz))
            if kind == "top" and top_b - zbot < 0.06:
                # short parts: also grip higher, fingertips 1-2 cm clear of the support (seated / sunk bottoms)
                tzs += [(0.04, zbot + h) for h in (0.028, 0.036) if top_b > zbot + h - 0.015 + 0.004]
            if kind == "top" and top_b - zbot < 0.025:
                # thin parts lying flat (pencils, tags, cards): fingertips just clear of the support (collision
                # inflation + 0.8 mm), so the pads reach below the part's widest point instead of pinching its top
                tzs.append((0.033, zbot + 0.015 + _M[0] + 0.0008))
                if _sup is not None and _sup < top_b - 0.0012:
                    _tz = round(_sup + TIP_CLEAR_M + 0.015, 6)
                    tip_tz.add(_tz)
                    tzs.append((0.033, _tz))
            for depth, tz in tzs:
              S = band & (w > tz - 0.017)
              if S.sum() < 3:
                  continue
              vs = _np.sort(v[S])
              cuts = _np.where(_np.diff(vs) > _PAD_T + 0.004)[0]
              starts = _np.concatenate(([0], cuts + 1))
              ends = _np.concatenate((cuts, [len(vs) - 1]))
              for i0, i1 in zip(starts, ends):
                  v0, v1 = float(vs[i0]), float(vs[i1])
                  width = v1 - v0
                  rej["min_width"] = min(rej["min_width"], round(width, 4))
                  if width > STROKE - 0.012 or width < 0.0015:
                      rej["width"] = rej.get("width", 0) + 1
                      continue
                  vc = (v0 + v1) / 2
                  others = _np.concatenate((vs[:i0], vs[i1 + 1:]))
                  room = float(_np.min(_np.abs(others - vc))) if len(others) else 1.0
                  w_open = min(STROKE, width + 0.024, 2 * (room - _PAD_T - 0.003))
                  if w_open < width + 2 * _M[1] - 1e-6:
                      rej["room"] = rej.get("room", 0) + 1
                      continue
                  w_opts = [w_open] + [x for x in (width + 0.010, width + 2 * _M[1]) if x < w_open - 0.003]
                  w_opts = sorted(set(round(x, 4) for x in w_opts), reverse=True)
                  bite = None
                  if kind == "top" and top_b - zbot < 0.025:
                      # thin part: the pads reach down to their tips only; if it is wider just below the tips than
                      # where the pads touch it (a pencil pinched above its equator) the squeeze pops it out
                      reach = S & (v >= v0 - 1e-4) & (v <= v1 + 1e-4) & (w >= tz - 0.015)
                      below = band & (w < tz - 0.015) & (v > v0 - 0.004) & (v < v1 + 0.004)
                      if reach.sum() < 3 or (below.any() and (float(v[below].min()) < float(v[reach].min()) - 0.00025
                                                             or float(v[below].max()) > float(v[reach].max()) + 0.00025)):
                          rej["below_tips"] = rej.get("below_tips", 0) + 1
                          continue
                      # l2d 2026-11-15 (tag_pin 2 mm base plate, tilted 1 mm pile tags): each pad must bite >= 1.5 mm
                      # of the part above its tips within 3 mm of where it meets the part; a 0.7 mm lip under a closing pad is
                      # ridden over / pressed down and the part stays (closed width 0). A pencil's flank (2+ mm) is fine.
                      tip = tz - 0.015
                      bwin = min(0.003, width / 2)
                      bite = min(float(w[reach & (v <= v0 + bwin)].max(initial=-9.0)),
                                 float(w[reach & (v >= v1 - bwin)].max(initial=-9.0))) - tip
                      if bite < (0.0008 if tz in tip_tz else 0.0015):
                          rej["thin_bite"] = rej.get("thin_bite", 0) + 1
                          continue
                  inpad = S & (v >= v0 - 1e-4) & (v <= v1 + 1e-4) & (w < tz + 0.041)
                  if inpad.sum() < 3:
                      rej["no_pad_contact"] = rej.get("no_pad_contact", 0) + 1
                      continue
                  flat = True
                  for side in (v[inpad] - v0 < 0.003, v1 - v[inpad] < 0.003):
                      su, sw = u[inpad][side], w[inpad][side]
                      thr = min(0.010, max(0.002, 0.5 * width))   # small parts (screws) have small faces
                      if len(su) < 2 or (su.max() - su.min() < thr and sw.max() - sw.min() < thr):
                          flat = False
                  if not flat:
                      rej["not_antipodal"] = rej.get("not_antipodal", 0) + 1
                      continue
                  # oblique walls (l2op 2026-11-14, 1ddaa tray rim): when the gripped wall runs on past the pad
                  # (in-pad points span > 15 mm along the pad), each jaw must touch it along at least half that
                  # span; a jaw closing at an angle to a thin wall only touches a corner strip and slips.
                  iu = u[inpad]
                  span_u = float(iu.max() - iu.min())
                  if span_u > 0.015:
                      # the jaws must FACE each other: the two contact strips' u-ranges have to overlap by half the
                      # in-pad span (or 8 mm). A narrow face opposite a wide one (wheel hub vs disc, 7af68b part_02)
                      # is a real pinch; strips at opposite ends of u (jaw across a thin wall at an angle) are not.
                      oblique = False
                      rng_ = []
                      for side in (v[inpad] - v0 < 0.003, v1 - v[inpad] < 0.003):
                          su = iu[side]
                          if len(su) < 1:
                              oblique = True
                          else:
                              rng_.append((float(su.min()), float(su.max())))
                      if not oblique:
                          # l2op 4cf66e0a->: a round part (or hull-vertex sampling) gives line contacts at the same u on
                          # both jaws: that faces. Oblique only if the strips are also OFFSET along u.
                          ov = min(rng_[0][1], rng_[1][1]) - max(rng_[0][0], rng_[1][0])
                          dc = abs((rng_[0][0] + rng_[0][1]) - (rng_[1][0] + rng_[1][1])) / 2
                          if ov < min(0.5 * span_u, 0.008) and dc > max(0.006, 0.25 * span_u):
                              oblique = True
                      if oblique:
                          rej["oblique_wall"] = rej.get("oblique_wall", 0) + 1
                          continue
                  # skins (l2op 2026-11-14): on a slightly tilted thin plate (tray floor) the height cut keeps a strip
                  # of its top surface, which sampling gaps split into fake 2-3 mm "walls". A real contact face is a
                  # 2-D patch in the pad plane (u, w); a plate skin cut at v = const is a line there.
                  skin = False
                  for side in (v[inpad] - v0 < 0.003, v1 - v[inpad] < 0.003):
                      # a plate skin is a line along u at ~constant w; a line contact running down a wall (round
                      # part, sparse hull vertices: 7af68b part_02 rim) has w extent and is a real face
                      sw_ = w[inpad][side]
                      # (only narrow sections: the fake floor "walls" are 2-3 mm; a top pinch across a 55 mm disc
                      # whose rim is sampled by its top-edge vertices only is also a constant-w line, but real)
                      if width < 0.012 and (len(sw_) < 1 or float(sw_.max() - sw_.min()) < 0.002):
                          skin = True
                  if skin:
                      rej["plate_skin"] = rej.get("plate_skin", 0) + 1
                      continue
                  palm = (_np.abs(u - uc) < _PALM_H[0] + 0.006) & (_np.abs(v - vc) < _PALM_H[1] + 0.006) & \
                         (w > tz + 0.045 - 0.008)
                  if palm.any():
                      rej["palm_hits_object"] = rej.get("palm_hits_object", 0) + 1
                      continue
                  # l2d 2026-11-15 (GX010838 transfer_box corner wedges): a run that is narrow only because the slice
                  # cuts across a CORNER of a large solid (box edge at 30-60 deg to the jaw) gives a pad a face oblique
                  # to the closing axis -> outside the friction cone, the squeeze wedges the part away. Per jaw: planes
                  # through the in-pad points (>= 4 within 1.5 mm, >= 8 mm long) that contain the point the pad meets
                  # first; the pad seats on the one most square to the closing axis. If even that one is steeper than
                  # the friction cone (mu, 5 deg margin) it is not a grip. Curved faces always offer a near-square
                  # tangent plane at the touch point and thin parts have no 8 mm plane -> not judged.
                  # (checked last: the costliest per-run test, only on runs every cheaper test accepted)
                  if _wedge_side(u[inpad], v[inpad], w[inpad], v0, v1, width):
                      rej["wedge"] = rej.get("wedge", 0) + 1
                      continue
                  tcp = uc * xg + vc * yg + tz * zg
                  d_com = float(_np.linalg.norm((tcp - com)[:2])) + 0.3 * abs(float(tcp[2] - com[2]))
                  score = d_com + 0.0003 * ((yaw - oy) % 90) + 0.2 * max(0.0, width - 0.06) + \
                      (0.0 if kind == "top" else 0.05) + 0.3 * (0.033 - depth)
                  for wi, wo in enumerate(w_opts):
                      out.append({"kind": kind, "yaw": float(yaw), "q": tuple(gq), "tcp": tuple(float(x) for x in tcp), "approach": tuple(float(x) for x in zg), "width": width, "w_open": float(wo), "u": float(uc - cu), "v": float(vc - cv), "d_com": d_com, "score": score + 0.02 * wi, "depth": depth, "bite": bite, "tipsup": tz in tip_tz})
    out.sort(key=lambda c: c["score"])
    return out


def best_goal_orientation(q_now, q_goal):
    """Top-down grasps can only turn the object about world Z: the yaw d with Rz(d)*q_now closest to q_goal."""
    best = min(((qang(qmul(qz(d), q_now), q_goal), d) for d in range(-180, 180, 3)))
    d0 = best[1]
    best = min(((qang(qmul(qz(d0 + e / 4), q_now), q_goal), d0 + e / 4) for e in range(-12, 13)))
    return best[1], best[0]


def goal_object_pose(name, q_now, goal, exact=False, flip=False, drop=0.0):
    """Object pose to place: its goal xy (points centroid matched) with the reachable orientation, and the height
    that puts its lowest point where the goal pose's lowest point is."""
    gp, gq = goal[:3], goal[3:]
    if exact:   # the floating gripper is 6D: carry the object into its goal orientation
        q2, d, err = qn(gq), _yaw_between(q_now, gq), 0.0
    else:       # yaw-only (top-down grasp kept top-down)
        d, err = best_goal_orientation(q_now, gq)
        q2 = qn(qmul(qz(d), q_now))
    if flip:    # turned 180 deg about world Z (same footprint at the goal for symmetric parts; frees the far side)
        q2 = qn(qmul(qz(180.0), q2))
    L = local_points(name)
    Pg = L @ Rm(gq).T + _np.asarray(gp)
    P2 = L @ Rm(q2).T
    c_goal, c2 = Pg.mean(0), P2.mean(0)
    p2 = (float(c_goal[0] - c2[0]), float(c_goal[1] - c2[1]), float(Pg[:, 2].min() - P2[:, 2].min()) + drop)
    return p2, q2, d, err


# ---------------- carried-assembly checks and path planning ----------------
class Carry:
    """Object + the grippers holding it (TCP poses relative to the object), as one rigid assembly. Collision
    geometry: the object's points voxelized into 3 cm boxes (keeps rings / frames hollow) + the gripper boxes."""
    VOX = 0.03

    def __init__(self, name, gs, rels, widths):
        self.name, self.gs, self.rels, self.widths = name, gs, rels, widths
        self.ign = ("/World/Doab", obj_path(name))
        self.L = local_points(name)
        keys = _np.floor(self.L / self.VOX).astype(int)
        uk, inv = _np.unique(keys, axis=0, return_inverse=True)
        inv = inv.ravel()
        self.vox = []   # (centre, half) in the object frame: each voxel's points' own bounds (no overreach)
        for i in range(len(uk)):
            Q = self.L[inv == i]
            lo, hi = Q.min(0), Q.max(0)
            self.vox.append(((lo + hi) / 2, _np.maximum((hi - lo) / 2, 0.003)))
        self.last_hit = None

    def tcps(self, p, q):
        return [(tf(p, q, rp), qn(qmul(q, rq))) for rp, rq in self.rels]

    def riders(self, p, q):
        """Loose (dynamic) bodies still touching the object after it was lifted: they ride along (a bolt through
        it, a part resting on it) -- leave them out of its collision checks."""
        from pxr import UsdPhysics
        R, out = Rm(q), set()
        for cl, hl in self.vox:
            c = R @ cl + _np.asarray(p)
            for h in world.overlap(tuple(c), tuple(hl + 0.001), q, ignore=self.ign):
                if not world.is_dynamic_collider(h):
                    continue
                pr = world._stage.GetPrimAtPath(h)
                while pr and not pr.HasAPI(UsdPhysics.RigidBodyAPI) and str(pr.GetPath()) != "/":
                    pr = pr.GetParent()
                out.add(str(pr.GetPath()) if pr and str(pr.GetPath()) != "/" else h)
        if out:
            self.ign = tuple(self.ign) + tuple(sorted(out))
        return sorted(out)

    def aabb(self, p, q):
        pts = [self.L @ Rm(q).T + _np.asarray(p)]
        for (tp, tq), w in zip(self.tcps(p, q), self.widths):
            pts.append(gripper_corners(tp, tq, w))
        A = _np.vstack(pts)
        return A.min(0), A.max(0)

    def clear(self, p, q, shrink=0.002, lift_z=None):
        R = Rm(q)
        for cl, hl in self.vox:
            c = R @ cl + _np.asarray(p)
            if lift_z is not None and c[2] - _np.abs(R @ hl).max() < lift_z:
                continue
            hit = world.overlap(tuple(c), tuple(_np.maximum(hl - shrink, 1e-3)), q, ignore=self.ign)
            if hit:
                self.last_hit = hit[0]
                return False
        for (tp, tq), w in zip(self.tcps(p, q), self.widths):
            for c, hh, bq in gripper_boxes(tp, tq, w):
                if lift_z is not None and c[2] - hh[2] < lift_z:
                    continue
                hit = world.overlap(c, tuple(max(1e-3, x - 0.002) for x in hh), bq, ignore=self.ign)
                if hit:
                    self.last_hit = hit[0]
                    return False
        return True

    def seg_clear(self, p0, p1, q, step=0.025, floor=None):
        n = max(1, math.ceil(math.dist(p0, p1) / step))
        for k in range(n + 1):
            pk = tuple(a + (b - a) * k / n for a, b in zip(p0, p1))
            if not self.clear(pk, q, lift_z=floor):
                return False
        return True

    def rot_clear(self, p, q0, q1, steps=10):
        """The object at p turning from q0 to q1 as the gripper(s) will execute it (one gripper: its TCP moves on
        a straight line while slerping; two: yaw steps about the object origin)."""
        if len(self.gs) > 1:
            return all(self.clear(p, _slerp(q0, q1, k / steps)) for k in range(steps + 1))
        (t0, tq0), (t1, tq1) = self.tcps(p, q0)[0], self.tcps(p, q1)[0]
        rp, rq = self.rels[0]
        for k in range(steps + 1):
            u = k / steps
            tp = tuple(a + (b - a) * u for a, b in zip(t0, t1))
            tq = _slerp(tq0, tq1, u)
            oq = qn(qmul(tq, qinv(rq)))
            op = tuple(_np.asarray(tp) - Rm(oq) @ _np.asarray(rp))
            if not self.clear(op, oq):
                return False
        return True


def _slerp(a, b, t):
    a, b = qn(a), qn(b)
    d = sum(x * y for x, y in zip(a, b))
    if d < 0:
        b, d = tuple(-x for x in b), -d
    if d > 0.9995:
        return qn(tuple(x + t * (y - x) for x, y in zip(a, b)))
    th = math.acos(max(-1.0, min(1.0, d)))
    s_ = math.sin(th)
    return tuple(math.sin((1 - t) * th) / s_ * x + math.sin(t * th) / s_ * y for x, y in zip(a, b))


def _yaw_between(q0, q1):
    d = quat_yaw_deg(q1) - quat_yaw_deg(q0)
    return (d + 180) % 360 - 180


def plan_transit(car, ps, qs, pg, qg):
    """Waypoints [(p, q)] for the object from its lifted start to above its goal: lift, rotate, transit at a safe
    height, descend. RRT-Connect (positions, fixed orientation) when no straight transit height works."""
    zs, zg = ps[2], pg[2]
    base = max(zs, zg)
    fails = []
    for dz in (0.06, 0.10, 0.15, 0.22, 0.30, 0.40, 0.55):
        H = base + dz
        a, b = (ps[0], ps[1], H), (pg[0], pg[1], H)
        lo_s = car.aabb(ps, qs)[0][2] + 0.012
        lo_g = car.aabb(pg, qg)[0][2] + 0.012
        if not car.seg_clear(ps, a, qs, floor=lo_s):
            fails.append(("lift", round(dz, 2), car.last_hit))
            continue
        if not car.seg_clear((pg[0], pg[1], pg[2]), b, qg, floor=lo_g):
            fails.append(("descend", round(dz, 2), car.last_hit))
            continue
        fails.append(("transit", round(dz, 2)))
        if car.rot_clear(a, qs, qg) and car.seg_clear(a, b, qg):
            return [(a, qs), (a, qg), (b, qg)], "straight", H
        if car.rot_clear(b, qs, qg) and car.seg_clear(a, b, qs):
            return [(a, qs), (b, qs), (b, qg)], "straight", H
    log("planner: straight transit failed:", fails[:4], "...", fails[-2:], "last hit", car.last_hit)
    # RRT-Connect at the goal orientation, from above the start (rotation done there) to above the goal
    for dz in (0.06, 0.12, 0.2, 0.3):
        a = (ps[0], ps[1], zs + dz)
        b = (pg[0], pg[1], zg + 0.04)
        lo_s = car.aabb(ps, qs)[0][2] + 0.012
        if not (car.seg_clear(ps, a, qs, floor=lo_s) and car.rot_clear(a, qs, qg)):
            continue
        path = rrt_connect(car, a, b, qg)
        if path:
            return [(a, qs)] + [(x, qg) for x in path], "rrt", None
    return None, "no_path", None


def rrt_connect(car, a, b, q, iters=1500, step=0.04):
    rs = _np.random.RandomState(7)
    A, B = _np.asarray(a, float), _np.asarray(b, float)
    lo = _np.minimum(A, B) - _np.array((0.35, 0.35, 0.05))
    hi = _np.maximum(A, B) + _np.array((0.35, 0.35, 0.6))
    ok = lambda x, y: car.seg_clear(tuple(x), tuple(y), q, step=0.02)
    if not car.clear(tuple(B), q, lift_z=car.aabb(tuple(B), q)[0][2] + 0.03):
        return None
    Ta, Tb = [(A, -1)], [(B, -1)]

    def nearest(T, x):
        return int(_np.argmin([_np.linalg.norm(n[0] - x) for n in T]))

    def extend(T, x):
        i = nearest(T, x)
        d = x - T[i][0]
        L = _np.linalg.norm(d)
        y = x if L <= step else T[i][0] + d / L * step
        if ok(T[i][0], y):
            T.append((y, i))
            return len(T) - 1, L <= step
        return None, False

    def trace(T, i):
        out = []
        while i >= 0:
            out.append(tuple(map(float, T[i][0])))
            i = T[i][1]
        return out[::-1]

    for it in range(iters):
        x = lo + rs.rand(3) * (hi - lo)
        i, _ = extend(Ta, x)
        if i is not None:
            target = Ta[i][0]
            while True:
                j, reached = extend(Tb, target)
                if j is None:
                    break
                if reached:
                    pa, pb = trace(Ta, i), trace(Tb, j)
                    if Ta[0][0] is not A:
                        pa, pb = pb, pa
                    path = pa + pb[::-1]
                    return shortcut(path, ok)
        Ta, Tb = Tb, Ta
    return None


def shortcut(path, ok):
    out = [path[0]]
    i = 0
    while i < len(path) - 1:
        j = len(path) - 1
        while j > i + 1 and not ok(_np.asarray(path[i]), _np.asarray(path[j])):
            j -= 1
        out.append(path[j])
        i = j
    return out


# ---------------- execution ----------------
def move_all(gs, targets, speed):
    """targets: [(pos, quat)] per gripper; concurrent straight-line moves."""
    if len(gs) == 1:
        gs[0].move_to(targets[0][0], targets[0][1], speed=speed)
    else:
        parallel([(gr, t[0], t[1], speed) for gr, t in zip(gs, targets)])


def carry_to(car, p, q, speed, p_from=None, q_from=None):
    """Move the assembly so the object is at (p, q). Two-gripper yaw turns go in 4-degree steps (chords ~ arcs)."""
    if len(car.gs) > 1 and q_from is not None and qang(q_from, q) > 4:
        # several grippers turning together: 4-degree slerp steps about the object origin (chords ~ arcs)
        n = math.ceil(qang(q_from, q) / 4)
        for k in range(1, n + 1):
            qk = _slerp(q_from, q, k / n)
            pk = tuple(a + (b - a) * k / n for a, b in zip(p_from, p))
            move_all(car.gs, car.tcps(pk, qk), speed)
        return
    move_all(car.gs, car.tcps(p, q), speed)


def obj_offset(name, car):
    """Object pose error (m) relative to where the grippers say it should be."""
    p, q = world.pose(name)
    tp, tq = car.gs[0].tcp()
    rp, rq = car.rels[0]
    exp_q = qmul(tq, qinv(rq))
    exp_p = _np.asarray(tp) - Rm(exp_q) @ _np.asarray(rp)
    return float(_np.linalg.norm(_np.asarray(p) - exp_p))


def _com_pair(cands, com, same_variant=None):
    """l2d: two grasps of one orientation whose pad-to-pad segment passes within 3 cm over the centre of mass
    (0.2 <= t <= 0.8). Both pads fix a hinge line; a part held on a line far from its COM tips about it and does
    not come up level (a tray held at two points of one rim). None if no such pair."""
    by = {}
    for c in cands:
        by.setdefault(tuple(round(x, 3) for x in c["q"]), []).append(c)
    best = None
    for cs in by.values():
        for i, a0 in enumerate(cs):
            for b0 in cs[i + 1:]:
                a, b = a0, b0
                dx, dy = b["tcp"][0] - a["tcp"][0], b["tcp"][1] - a["tcp"][1]
                L2 = dx * dx + dy * dy
                if L2 < 0.01:
                    continue
                t = ((com[0] - a["tcp"][0]) * dx + (com[1] - a["tcp"][1]) * dy) / L2
                perp = abs((com[0] - a["tcp"][0]) * dy - (com[1] - a["tcp"][1]) * dx) / math.sqrt(L2)
                if not (0.2 <= t <= 0.8) or perp > 0.03:
                    continue
                if a.get("var") != b.get("var"):
                    lo_, hi_ = (a, b) if a.get("var", 0) <= b.get("var", 0) else (b, a)
                    if same_variant is None or not same_variant(hi_, lo_):
                        continue
                    keep = {k_: lo_.get(k_) for k_ in ("exact", "flip", "drop", "var")}
                    if hi_ is b:
                        b = dict(b, **keep)
                    else:
                        a = dict(a, **keep)
                L = math.sqrt(L2)
                s = -min(t, 1.0 - t) * L + 0.5 * abs(1.0 - 2.0 * t) * L + 3.0 * perp + a["score"] + b["score"] + \
                    0.05 * (a.get("var") or 0)
                if best is None or s < best[0]:
                    best = (s, a, b)
    return [best[1], best[2]] if best else None


def pick_two_pair(cands, same_variant=None, com=None):
    """Two grasps with the same gripper orientation on opposite sides of the centre of mass, valid for the same goal
    variant (same_variant(a, b) re-checks b under a's variant when they differ). Best: wide, balanced.
    l2d: with com given, pairs whose segment passes over the COM come first (_com_pair)."""
    if com is not None:
        pr = _com_pair(cands, com, same_variant)
        if pr:
            return pr
    by = {}
    for c in cands:
        by.setdefault(tuple(round(x, 3) for x in c["q"]), []).append(c)
    best = None
    # l2op 2026-11-14: pairs along the jaw axis too ("v": e.g. radial grasps on opposite sides of a round tray rim,
    # which share one orientation but are offset across the closing direction); "u" pairs keep priority.
    for ax in ("u", "v"):
      if best is not None:
          break
      for yaw, cs in by.items():
        for a0 in cs:
            for b0 in cs:
                a, b = a0, b0
                if a.get(ax, 0.0) < -0.02 and b.get(ax, 0.0) > 0.02 and b[ax] - a[ax] >= 0.10:
                    if a.get("var") != b.get("var"):
                        lo_, hi_ = (a, b) if a.get("var", 0) <= b.get("var", 0) else (b, a)
                        if same_variant is None or not same_variant(hi_, lo_):
                            continue
                        keep = {k_: lo_.get(k_) for k_ in ("exact", "flip", "drop", "var")}
                        if hi_ is b:
                            b = dict(b, **keep)
                        else:
                            a = dict(a, **keep)
                    bal = abs(a[ax] + b[ax]) + (abs(a["u"] + b["u"]) if ax == "v" else 0.0)
                    s = -min(-a[ax], b[ax]) + 0.5 * bal + a["score"] + b["score"] + 0.05 * (a.get("var") or 0)
                    if best is None or s < best[0]:
                        best = (s, a, b)
    return [best[1], best[2]] if best else None


class _Free:
    """rrt_connect adapter for an EMPTY gripper: palm + both pads at opening w, inflated like hits_gripper."""

    def __init__(self, w, ign):
        self.w, self.ign, self.last_hit = w, ign, None

    def clear(self, p, q, shrink=0.0, lift_z=None):
        h = hits_gripper(tuple(map(float, p)), q, self.w, self.ign)
        if h:
            self.last_hit = h[0]
        return not h

    def seg_clear(self, p0, p1, q, step=0.02, floor=None):
        return all(self.clear(x, q) for x in _interp(tuple(map(float, p0)), tuple(map(float, p1)), min(step, 0.02)))

    def rot_clear(self, p, q0, q1, steps=10):
        return all(self.clear(p, _slerp(q0, q1, k / steps)) for k in range(steps + 1))

    def aabb(self, p, q):
        A = gripper_corners(p, q, self.w)
        return A.min(0), A.max(0)


def _free_rrt(gr, hover, tq, w_open, ign):
    """2026-11-15 l2a: RRT-Connect fallback for an empty gripper when no straight height (nor a back-out) clears
    (a part under a robot wrist): open where it is, turn there or above the hover point, swept path to the hover.
    -> list of moves, or None. Never a blind move."""
    cur, qc = tuple(gr.target_pos), tuple(gr.target_quat)
    fo = _Free(w_open, ign)
    if not fo.clear(cur, qc):
        return None
    for qa in (tq, qc):
        if qa == tq and not fo.rot_clear(cur, qc, tq):
            continue
        if qa == qc and not fo.rot_clear(hover, qc, tq):
            continue
        path = rrt_connect(fo, cur, hover, qa)
        if path:
            mv = [("open", w_open)] + ([(cur, tq)] if qa == tq else []) + [(x, qa) for x in path[1:]]
            if qa == qc:
                mv.append((hover, tq))
            return mv
    return None


def free_gripper_to(gr, tp, tq, w_open, ign, back=(0, 0, 1)):
    """Move an empty gripper over a clear height to above its pre-grasp (8 cm back along the approach axis),
    turn, open, descend to the pre-grasp and move straight in to (tp, tq). -> True, or False (gripper not moved)
    when no checked height clears. 2026-11-14 l2op: the old fallback (cur + 0.25 m, unchecked) drove the palm 2 cm
    through the scene robot arm (0def6b g5 support_ring, left_arm link_3/5); every leg (rise, cross, turn, descend)
    is now swept, first with the planner margin, then with exact boxes (no inflation)."""
    cur, q0 = gr.target_pos, gr.target_quat
    pre = tuple(a + 0.08 * b for a, b in zip(tp, back))
    hover = (pre[0], pre[1], max(pre[2], tp[2] + 0.10))
    Hs = [max(cur[2], hover[2]) + d for d in (0.0, 0.05, 0.12, 0.25, 0.40, 0.55)]

    def legs_clear(h, infl, st=cur):
        free = lambda xs, q, w: all(not hits_gripper(x, q, w, ign, infl) for x in xs)
        return ((st is cur or free(_interp(cur, st, 0.02)[1:], q0, gr.width()))   # escape leg out from under a part
                and free(_interp(cur, (st[0], st[1], h), 0.03)[1:] if st is cur else
                         _interp(st, (st[0], st[1], h), 0.03)[1:], q0, gr.width())   # start pose may touch what it left
                and free(_interp((st[0], st[1], h), (hover[0], hover[1], h), 0.03), q0, STROKE)
                and all(free([(hover[0], hover[1], h)], _slerp(q0, tq, u / 6), STROKE) for u in range(7))
                and free(_interp((hover[0], hover[1], h), hover, 0.03), tq, w_open))
    H = next((h for infl in (None, 0.0) for h in Hs if legs_clear(h, infl)), None)
    esc = cur
    if H is None:
        # 2026-11-15 l2op: a gripper that worked under a part (1ddaa g0: under leg_frame_a / frame_screw_top after
        # the bottom screw) cannot rise in place. Back out first: along its own approach axis (out of the jaws),
        # then horizontally in 8 directions, 6-24 cm, every leg checked; then the same rise/cross/turn/descend.
        try:
            bk = tuple(float(v) for v in Rm(q0)[:, 2])
        except Exception:
            bk = (0.0, 0.0, 1.0)
        dirs = [bk] + [(math.cos(a * math.pi / 4), math.sin(a * math.pi / 4), 0.0) for a in range(8)]
        for infl in (None, 0.0):
            for d in (0.06, 0.12, 0.18, 0.24):
                for dv in dirs:
                    st = tuple(c + d * v for c, v in zip(cur, dv))
                    Hs2 = [max(st[2], hover[2]) + dd for dd in (0.0, 0.05, 0.12, 0.25, 0.40, 0.55)]
                    H = next((h for h in Hs2 if legs_clear(h, infl, st)), None)
                    if H is not None:
                        esc = st
                        break
                if H is not None:
                    break
            if H is not None:
                break
        if H is not None:
            log(f"planner: free_gripper_to: gripper {getattr(gr, 'idx', '?')} backs out to "
                f"{[round(v, 3) for v in esc]} before rising to {round(H, 3)}")
    if H is None:
        mv = _free_rrt(gr, hover, tq, w_open, ign)
        if mv is not None:
            log(f"planner: empty-gripper approach via rrt ({len(mv)} moves)")
            for m_ in mv:
                if m_[0] == "open":
                    gr.open(width=m_[1])
                else:
                    gr.move_to(m_[0], m_[1], speed=SPEED_FREE)
            if math.dist(hover, pre) > 1e-4:
                gr.move_to(pre, tq, speed=SPEED_SLOW)
            return True
        log(f"planner: free_gripper_to: no clear height for gripper {getattr(gr, 'idx', '?')} from "
            f"{[round(v, 3) for v in cur]} to {[round(v, 3) for v in hover]} (tried {[round(h, 3) for h in Hs]})")
        try:   # diagnostic only: first blocked leg and its colliders at the highest height, exact boxes
            h = Hs[-1]
            legs = (("rise", _interp(cur, (cur[0], cur[1], h), 0.03)[1:], [q0], gr.width()),
                    ("cross", _interp((cur[0], cur[1], h), (hover[0], hover[1], h), 0.03), [q0], STROKE),
                    ("turn", [(hover[0], hover[1], h)], [_slerp(q0, tq, u / 6) for u in range(7)], STROKE),
                    ("descend", _interp((hover[0], hover[1], h), hover, 0.03), [tq], w_open))
            for lg, xs, qs, w in legs:
                hit = next((([round(v, 3) for v in x], hs) for x in xs for q in qs
                            for hs in [hits_gripper(x, q, w, ign, 0.0)] if hs), None)
                if hit:
                    log(f"planner: free_gripper_to: blocked leg {lg} at {hit[0]} by {hit[1][:4]}")
                    break
        except Exception as e:
            log(f"planner: free_gripper_to: diag error {e}")
        return False
    if esc is not cur:
        gr.move_to(esc, speed=SPEED_SLOW)
    gr.move_to((esc[0], esc[1], H), speed=SPEED_FREE)
    gr.move_to((hover[0], hover[1], H), speed=SPEED_FREE)
    gr.move_to((hover[0], hover[1], H), tq, speed=SPEED_FREE)
    gr.open(width=w_open)
    gr.move_to(hover, tq, speed=SPEED_FREE)
    if math.dist(hover, pre) > 1e-4:
        gr.move_to(pre, tq, speed=SPEED_SLOW)
    return True


def _escape_up(gr, ign, soft=(), rise=0.12):
    """After a release: leave upwards only along swept, collision-checked moves. Straight up when clear, else (a robot
    arm or shelf overhead) to the nearest nearby point with a clear column above it (straight or RRT-Connect); stay put
    when nothing is clear (later moves start with their own checked plans). ``soft``: bodies ignored only when the
    gripper starts in touch with them (the part it just let go of)."""
    p, q = tuple(gr.target_pos), tuple(gr.target_quat)
    fc = _Free(max(gr.width(), 0.0), ign)
    if not fc.clear(p, q):
        fc = _Free(max(gr.width(), 0.0), tuple(ign) + tuple(soft))
    up = (p[0], p[1], p[2] + rise)
    if fc.seg_clear(p, up, q):
        gr.move_to(up, q, speed=SPEED_SLOW)
        return "up"
    cands = []
    for L in (0.06, 0.12, 0.2, 0.3):
        for k in range(8):
            a = 2 * math.pi * k / 8
            for dz in (rise, 0.06, 0.2):
                W = (p[0] + L * math.cos(a), p[1] + L * math.sin(a), p[2] + dz)
                if fc.clear(W, q) and fc.seg_clear(W, (W[0], W[1], W[2] + 0.25), q, 0.04):
                    cands.append(W)
                    break
    for i, W in enumerate(cands):
        if fc.seg_clear(p, W, q):
            gr.move_to(W, q, speed=SPEED_SLOW)
            return "side"
        if i < 4:
            path = rrt_connect(fc, p, W, q, iters=600)
            if path:
                for x in path[1:]:
                    gr.move_to(x, q, speed=SPEED_SLOW)
                log(f"planner: release escape via rrt ({len(path) - 1} moves) to {[round(v, 3) for v in W]}")
                return "rrt"
    log("planner: release escape: nothing clear above or beside the gripper; staying")
    return "stay"


def _interp(a, b, step):
    n = max(1, math.ceil(math.dist(a, b) / step))
    return [tuple(x + (y - x) * k / n for x, y in zip(a, b)) for k in range(n + 1)]


def _inside_self(tp, tq, w, name):
    """l2d: the target's own colliders (as PhysX sees them) that the open pads or the palm overlap, 1 mm deflated.
    grasp_candidates works on surface samples, which cannot tell a solid from a shell: on a box/hull collider (an
    open carton exported collider='aabb', GX010838 transfer_box) sampling gaps and the empty inside of the sampled
    faces gave pinches with a pad INSIDE the solid -> the pads were driven into it (98-126 N finger_force)."""
    me = obj_path(name)
    hs = set()
    for c, h, q in gripper_boxes(tp, tq, w):
        hit = world.overlap(c, tuple(max(1e-3, x - 0.001) for x in h), q)
        hs.update(x for x in hit if x == me or x.startswith(me + "/"))
    return sorted(hs)


def _start_side(tp, tq, ap, w_open, ign, name):
    """grasp_ok's goal-independent part: ('', pinned) if clear, else (reject reason, False)."""
    pinned = False
    h = _close_sweep_hits(tuple(tp), tq, w_open, ign, name)
    if h:
        return "close_sweep:" + h[0], False
    for k in range(0, 5):
        x = tp + ap * 0.02 * k
        h = hits_gripper(tuple(x), tq, w_open, ign)
        if h:
            return "start:" + h[0], False
        if k == 0:  # l2d: a pad tip sunk into a loose neighbour's top pins it -> ranked after unpinned grasps
            pinned = bool(hits_gripper(tuple(x), tq, w_open, ign, pin=True))
        h = _inside_self(tuple(x), tq, w_open, name)
        if h:
            return "self:" + h[0], False
    pre = tp + ap * 0.08
    for z in _np.arange(pre[2], max(pre[2], tp[2] + 0.10) + 1e-6, 0.03):
        h = hits_gripper((pre[0], pre[1], float(z)), tq, w_open, ign)
        if h:
            return "start:" + h[0], False
    return "", pinned


def grasp_ok(c, ign, goal_info, name):
    _t0 = _TIP_TRIM[0]
    _TIP_TRIM[0] = (_M[0] + TIP_TRIM_M) if c.get("tipsup") else 0.0   # collision inflation + 1 mm
    try:
        return _grasp_ok(c, ign, goal_info, name)
    finally:
        _TIP_TRIM[0] = _t0


def _grasp_ok(c, ign, goal_info, name):
    """Gripper bodies clear of the scene at the grasp, along the approach (and the drop to the pre-grasp), and at
    the goal pose with the same grasp."""
    tq, tp, ap = c["q"], _np.asarray(c["tcp"]), _np.asarray(c["approach"])
    # l2d 2026-11-15: the start-side checks (grasp pose, approach, drop to the pre-grasp, own colliders, pinned) do not
    # depend on the goal variant; pick_place calls grasp_ok once per variant (up to 10) -> evaluate them once per
    # candidate (the scene does not step between the calls) and reuse the verdict.
    ck = (tuple(ign), name, round(c["w_open"], 6), tuple(_M), _TIP_TRIM[0])
    if c.get("_start_ck") != ck:
        c["_start_ck"], c["_start_r"] = ck, _start_side(tp, tq, ap, c["w_open"], ign, name)
    if c["_start_r"][0]:
        return False, c["_start_r"][0]
    pinned = c["_start_r"][1]
    p_now, q_now = world.pose(name)
    p2, q2 = goal_info
    rel_p = Rm(q_now).T @ (tp - _np.asarray(p_now))
    rel_q = qmul(qinv(q_now), tq)
    gtp, gtq = tf(p2, q2, rel_p), qn(qmul(q2, rel_q))
    gtp = (gtp[0], gtp[1], gtp[2] + 0.006)
    h = hits_gripper(gtp, gtq, c["w_open"], ign)
    if h:
        return False, "goal:" + h[0]
    gap = Rm(gtq)[:, 2]
    for k in (2, 4):  # backing out along the approach after release
        h = hits_gripper(tuple(_np.asarray(gtp) + gap * 0.02 * k), gtq, min(STROKE, c["w_open"]), ign)
        if h:
            return False, "goal_retreat:" + h[0]
    return True, ("pinned" if pinned else "")


def attachments(name):
    """Enabled scene joints that tie the object to another body (a weld, a fastener's mate, a hinge): what holds it
    when it will not lift. Returns [(joint path, other body)]."""
    from pxr import UsdPhysics
    op = obj_path(name)
    out = []
    st = world._stage
    for pr in st.Traverse():
        if not pr.IsA(UsdPhysics.Joint):
            continue
        j = UsdPhysics.Joint(pr)
        try:
            if j.GetJointEnabledAttr().Get() is False:
                continue
        except Exception:  # noqa: BLE001
            pass
        b0 = [str(t) for t in j.GetBody0Rel().GetTargets()]
        b1 = [str(t) for t in j.GetBody1Rel().GetTargets()]
        mine = lambda ts: any(t == op or t.startswith(op + "/") or op.startswith(t + "/") for t in ts)
        if str(pr.GetPath()).startswith("/World/Doab"):
            continue
        if getattr(world, "scene", None) is not None and str(pr.GetPath()) in getattr(world.scene, "broken_joints", ()):
            continue
        if mine(b0) and not mine(b1):
            out.append((str(pr.GetPath()), (b1 or ["<world>"])[0]))
        elif mine(b1) and not mine(b0):
            out.append((str(pr.GetPath()), (b0 or ["<world>"])[0]))
    return out


def resolve_name(name):
    """Make world.pose(name) work for task names that are not manifest object names: the twin_info mapping
    (doab_eval) gives the prim; its rigid body (or the prim itself) becomes the name's pose path."""
    if name in world.paths:
        return True
    sc = getattr(world, "scene", None)
    if sc is None:
        return False
    try:
        pr = sc.prim_of(name)
        body = sc._body_of_path(pr) or pr
        # start-pose check (as doab_eval's articulation fallback): the twin's declared pose (work-surface frame)
        # should be where that body starts; if not, take the exported body that starts within 5 cm of it
        spec = ((sc.info.get("bodies") or {}).get(name) or {}).get("pose")
        start = (sc.manifest.get("body_poses_xyz_xyzw") or {}) if getattr(sc, "manifest", None) else {}
        if spec and start:
            want = _np.asarray(sc.surface, float).reshape(-1)[:3] + _np.asarray(spec[:3], float)
            d0 = _np.linalg.norm(_np.asarray(start.get(body, [9e9] * 3)[:3], float) - want)
            if d0 > 0.05:
                ds = sorted((float(_np.linalg.norm(_np.asarray(v[:3], float) - want)), k) for k, v in start.items()
                            if world._stage.GetPrimAtPath(k))
                if ds and ds[0][0] <= 0.05 and (len(ds) == 1 or ds[1][0] > ds[0][0] + 0.02):
                    log(f"planner: {name}: {body} starts {d0:.3f} m from the twin pose; using {ds[0][1]} (start-pose match)")
                    body = ds[0][1]
                    _PART_OVR[name] = body
        if body and world._stage.GetPrimAtPath(body):
            world.paths[name] = body
            log(f"planner: {name} -> {body}")
            return True
    except Exception as exc:  # noqa: BLE001
        log(f"planner: cannot resolve {name}: {exc}")
    return False


# ---------------- targets derived from the check (no Level 1 goal pose) ----------------
def find_support(x, y, hx, hy, zhi, zlo, ign):
    """Top z of whatever is under the footprint (x, y, +-hx, +-hy) between zhi and zlo (1 cm steps, then 2 mm)."""
    z = zhi
    while z > zlo:
        if world.overlap((x, y, z), (hx, hy, 0.005), ignore=ign):
            z2 = z + 0.01
            while z2 > z and not world.overlap((x, y, z2), (hx, hy, 0.001), ignore=ign):
                z2 -= 0.002
            return z2 + 0.001
        z -= 0.01
    return None


def _target_box(b):
    sc = world.scene
    lo, hi, how = sc.box(b)
    return _np.asarray(lo, float), _np.asarray(hi, float), how


def _region_frame_of(b, args):
    """(local lo, local hi, frame position, frame rotation matrix) of a frame-attached containment region (a named
    region with a frame, an args["region"] relative to b, or b's cavity), placed as the evaluator places it: in the
    frame's FULL pose (doab_eval region_frame). None for world-axis regions."""
    sc = world.scene
    if sc is None or not hasattr(sc, "region_frame"):
        return None
    try:
        if isinstance(args.get("region"), dict):
            reg = dict(args["region"])
            reg.setdefault("frame", b if isinstance(b, str) else "")
        else:
            reg = b if isinstance(b, dict) else (sc.info.get("regions") or {}).get(b) if isinstance(b, str) else None
            cav = ((sc.info.get("bodies") or {}).get(b) or {}).get("cavity") if isinstance(b, str) and reg is None \
                else None
            if cav:
                reg = {"frame": b, "xy_ranges": [cav[0], cav[1], cav[3], cav[4]], "z_range": [cav[2], cav[5]]}
        rf = sc.region_frame(reg) if reg else None
    except Exception:  # noqa: BLE001
        return None
    if rf is None:
        return None
    llo, lhi, fp, fq = rf
    return _np.asarray(llo, float), _np.asarray(lhi, float), _np.asarray(fp, float), Rm(fq)


def _rf_world(rf, fx, fy, fz=0.5):
    """World point at fractions (fx, fy, fz) of a frame-attached region's local box."""
    llo, lhi, fp, Rf = rf
    return fp + Rf @ (llo + _np.array((fx, fy, fz)) * (lhi - llo))


def _rf_inside(rf, o, tol=1e-4):
    llo, lhi, fp, Rf = rf
    L = (_np.asarray(o, float) - fp) @ Rf
    return bool(_np.all((L >= llo - tol) & (L <= lhi + tol)))


def _origin_of(b):
    sc = world.scene
    try:
        return _np.asarray(sc.origin(b), float)
    except Exception:  # noqa: BLE001
        lo, hi, _ = _target_box(b)
        return (lo + hi) / 2


def _cmp(v, op, t):
    return {"<": v < t, "<=": v <= t, ">": v > t, ">=": v >= t, "==": abs(v - t) < 1e-6}.get(op, False)


def derive_goal(name, chk):
    """A goal pose for ``name`` from the check itself when Level 1 has none: candidate spots for its origin
    (containment: inside the target box, centre first; distance <= d: around b within d; distance >= d: a free
    spot >= d + 5 cm from b, nearest first; height: a support that puts the origin on the right side of h), each
    resting on the support found under it (current orientation), kept only if the predicate holds there and the
    object fits (voxel collision check). Returns [x, y, z, qx, qy, qz, qw] or None."""
    m, args, op, val = chk.get("measure"), chk.get("args") or {}, chk.get("op"), chk.get("value")
    b = args.get("b")
    p, q = world.pose(name)
    p = _np.asarray(p, float)
    L = local_points(name)
    Pw = L @ Rm(q).T
    dzb = float(Pw[:, 2].min())                     # lowest point below the origin
    ext = Pw.max(0) - Pw.min(0)
    hx, hy = max(0.005, 0.4 * ext[0]), max(0.005, 0.4 * ext[1])
    cxy = Pw[:, :2].mean(0)                         # footprint centre offset from the origin
    ign = ("/World/Doab", obj_path(name))
    sc = world.scene
    surf_z = float(_np.asarray(getattr(sc, "surface", (0, 0, 0)), float).reshape(-1)[2]) if sc is not None else 0.0
    cands, pred = [], None
    ztop = float(p[2] + ext[2] + 0.3)
    if m == "containment" and b is not None:
        lo, hi, how = _target_box(b)
        # a frame-attached region (organizer compartment, cavity) follows its body's ROTATION too: spots are
        # sampled in the region's own frame and tested with the rotated inside check (the evaluator's convention);
        # lo / hi become the rotated region's world AABB (support search window). World-axis offsets put a turned
        # body's compartment off the body (7af68b32 g3: organizer at 90 deg, part released over nothing).
        rf = _region_frame_of(b, args)
        if rf is not None:
            _cw = _np.array([_rf_world(rf, a_, b_, c_) for a_ in (0, 1) for b_ in (0, 1) for c_ in (0, 1)])
            lo, hi = _cw.min(0), _cw.max(0)
        c = (lo + hi) / 2
        span = hi - lo
        for n in (1, 3, 5):
            for i in range(n):
                for j in range(n):
                    fx = 0.5 if n == 1 else 0.15 + 0.7 * i / (n - 1)
                    fy = 0.5 if n == 1 else 0.15 + 0.7 * j / (n - 1)
                    cands.append(tuple(float(v) for v in _rf_world(rf, fx, fy)[:2]) if rf is not None else
                                 (lo[0] + fx * span[0], lo[1] + fy * span[1]))
        ztop = max(ztop, float(hi[2]) + ext[2] + 0.05)
        pred = (lambda o: _rf_inside(rf, o)) if rf is not None else \
            (lambda o: bool(_np.all(o >= lo - 1e-4) and _np.all(o <= hi + 1e-4)))
    elif m == "distance" and b is not None and isinstance(val, (int, float)):
        ob = _origin_of(b)
        if op in ("<", "<="):
            rings = [(0.0, 1)] + [(f * val, 12) for f in (0.4, 0.7, 0.9)]
            pred = lambda o: _cmp(float(_np.linalg.norm(o - ob)), op, float(val))
        else:
            rings = [(val + d, 16) for d in (0.05, 0.10, 0.20, 0.35)]
            pred = lambda o: _cmp(float(_np.linalg.norm(o - ob)), op, float(val))
        for r, n in rings:
            for k in range(n):
                a = 2 * math.pi * k / n
                cands.append((ob[0] + r * math.cos(a), ob[1] + r * math.sin(a)))
        if op in (">", ">="):
            cands.sort(key=lambda xy: math.dist(xy, p[:2]))
        ztop = max(ztop, float(ob[2]) + ext[2] + 0.3)
    elif m == "height" and isinstance(val, (int, float)) and b is None:
        for r, n in ((0.0, 1), (0.12, 8), (0.25, 12), (0.4, 16), (0.6, 20)):
            for k in range(n):
                a = 2 * math.pi * k / n
                cands.append((p[0] + r * math.cos(a), p[1] + r * math.sin(a)))
        pred = lambda o: _cmp(float(o[2] - surf_z), op, float(val))
        ztop = max(ztop, surf_z + float(val) + ext[2] + 0.3)
    else:
        return None, f"cannot derive a target from measure {m!r}"
    tried, dbg = 0, []
    for (x, y) in cands:
        tried += 1
        fx, fy = x + cxy[0], y + cxy[1]          # footprint centre for origin (x, y)
        zs = find_support(fx, fy, hx, hy, ztop, ztop - 2.0, ign)
        if zs is None:
            continue
        o = _np.array((x, y, zs - dzb + 0.004))
        if not pred(o):
            if len(dbg) < 3:
                dbg.append(("pred", [round(v, 3) for v in o]))
            continue
        # the object itself must fit there (its voxels clear of everything but the support it rests on)
        tmp = Carry.__new__(Carry)
        tmp.name, tmp.gs, tmp.rels, tmp.widths, tmp.ign = name, [], [], [], ign
        tmp.L, tmp.last_hit = L, None
        keys = _np.floor(L / Carry.VOX).astype(int)
        uk, inv = _np.unique(keys, axis=0, return_inverse=True)
        inv = inv.ravel()
        tmp.vox = [((L[inv == i].min(0) + L[inv == i].max(0)) / 2,
                    _np.maximum((L[inv == i].max(0) - L[inv == i].min(0)) / 2, 0.003)) for i in range(len(uk))]
        if not tmp.clear(tuple(o), q, lift_z=zs + 0.006):
            if len(dbg) < 6:
                dbg.append(("hit", [round(v, 3) for v in o], str(tmp.last_hit).rsplit("/", 1)[-1]))
            continue
        log(f"planner: derived target for {name} from {m} {op} {val} ({b}): origin {[round(v, 3) for v in o]} "
            f"(candidate {tried}/{len(cands)})")
        return [float(o[0]), float(o[1]), float(o[2])] + [float(v) for v in q], None
    extra = ""
    if m == "containment" and b is not None:
        lo, hi, how = _target_box(b)
        extra = f"; target box {[round(v, 3) for v in lo]}..{[round(v, 3) for v in hi]} ({how})"
    return None, f"no free spot satisfying {m} {op} {val} ({b}) among {len(cands)} candidates{extra}; {dbg}"


def settle(name, tmax=4.0):
    """Start states built from goal poses can be unsettled (a part leaning or falling): plan only once the object
    is at rest (< 2 mm and 1 deg over 0.2 s), waiting up to tmax s."""
    p0, q0 = world.pose(name)
    moved = 0.0
    for _ in range(int(tmax / 0.2)):
        world.wait(0.2)
        p1, q1 = world.pose(name)
        d = math.dist(p0, p1)
        moved += d
        if d < 0.002 and qang(q0, q1) < 1.0:
            break
        p0, q0 = p1, q1
    if moved > 0.005:
        log(f"planner: {name} was not at rest at the start: settled after moving {moved:.3f} m")
        status(object=name, status="settled", moved=round(moved, 4))


def pick_place(step, attempts=4, _keep_margin=False):
    try:
        return _pick_place(step, attempts, _keep_margin)
    finally:
        _TIP_TRIM[0] = 0.0


def _pick_place(step, attempts=4, _keep_margin=False):
    if not _keep_margin:
        _M[:] = MARGINS[0]
        _GRIP[0] = "squeeze"
    name, goal = step["object"], step["goal"]
    if not resolve_name(name):
        status(object=name, status="no_grasp", detail="object not found on the stage")
        return False
    ign = ("/World/Doab", obj_path(name))
    settle(name)
    if goal is None:
        goal, why_ = None, "no check"
        for chk in step.get("derive") or []:
            try:
                goal, why_ = derive_goal(name, chk)
            except Exception as exc:  # noqa: BLE001
                goal, why_ = None, f"derive error {type(exc).__name__}: {exc}"
            if goal:
                break
        if goal is None:
            status(object=name, status="no_path", detail=f"no Level 1 goal pose; {why_}")
            return False
        step["goal"] = goal
        status(object=name, status="derived_goal", goal=[round(v, 4) for v in goal])
    p0, q0 = world.pose(name)
    m = obj_mass(name) or 0.5
    P = world_points(name)
    ext = P.max(0) - P.min(0)
    nhor = float(max(ext[0], ext[1]))
    need_two = nhor > 0.30 or m > 3.0
    tried = set()
    n_nopath = 0
    for att in range(attempts):
        p0, q0 = world.pose(name)
        yo = goal_object_pose(name, q0, goal, exact=False)
        # goal variants, best first: exact goal orientation (also turned 180 deg about Z), then released from 2 / 4 cm
        # above its resting height (place-then-drop: a part laid flat whose lower pad would hit the support), then
        # yaw-only (keeps a top-down grasp top-down)
        gvar = [(True, fl, dr, goal_object_pose(name, q0, goal, exact=True, flip=fl, drop=dr))
                for dr in (0.0, 0.02, 0.04, 0.075) for fl in (False, True)]
        if yo[3] >= 5.0:
            gvar += [(False, fl, 0.0, goal_object_pose(name, q0, goal, exact=False, flip=fl)) for fl in (False, True)]
        cands = grasp_candidates(name)
        _com_now = world_points(name).mean(0)
        if not cands:
            status(object=name, status="no_grasp", detail=f"no parallel-jaw slice fits the 85 mm stroke: {_GDBG.get(name)}")
            return False
        valid, why, nchk = [], {}, 0
        for c in cands:
            key = (c["kind"], round(c["yaw"], 1), round(c["tcp"][0], 3), round(c["tcp"][1], 3))
            if key in tried:
                continue
            ok, r = False, ""
            for vi, (exf, flf, drf, gv) in enumerate(gvar):
                ok, r0 = grasp_ok(c, ign, (gv[0], gv[1]), name)
                r = r or r0
                if not ok:
                    wv = _VDBG.setdefault(vi, {})
                    wv[r0] = wv.get(r0, 0) + 1
                if ok:
                    c = dict(c, exact=exf, flip=flf, drop=drf, var=vi, score=c["score"] + 0.05 * vi,
                             pinned=(r0 == "pinned"))
                    break
            if not ok and c["kind"] == "side" and len(_SIDE_DBG) < 6:
                _SIDE_DBG.append((round(c["yaw"]), round(c.get("depth", 0), 3), [round(x, 3) for x in c["tcp"]],
                                  round(c["width"], 3), round(c["w_open"], 3), r))
            if ok:
                valid.append(c)
            nchk = nchk + 1
            # enough: 40 valid grasps of which one reaches the exact goal orientation (or 600 checked)
            # l2d: a two-gripper part also needs a pair over its COM among them (else keep checking, cap 600)
            if (len(valid) >= 40 and any(v.get("exact") for v in valid) and
                    any(not v.get("pinned") for v in valid) and
                    (not need_two or _com_pair(valid, _com_now) is not None)) or nchk >= 600:
                break
            else:
                why[r] = why.get(r, 0) + 1
        valid.sort(key=lambda c: (bool(c.get("tipsup")), bool(c.get("pinned")), c["score"]))
        if valid:
            log(f"l2d: pinned grasps {sum(1 for v in valid if v.get('pinned'))}/{len(valid)}, chosen pinned={bool(valid[0].get('pinned'))}")
        if not valid and MARGINS.index(tuple(_M)) + 1 < len(MARGINS):
            _M[:] = MARGINS[MARGINS.index(tuple(_M)) + 1]
            log(f"planner: no collision-free grasp; margins shrunk to inflate {_M[0]} m, pad clearance {_M[1]} m")
            _PTS.pop("__none__", None)
            return _pick_place(step, attempts - att, _keep_margin=True)
        if not valid:
            log("planner: side-grasp rejects (yaw, depth, tcp, width, open, why):", _SIDE_DBG)
            status(object=name, status="no_grasp", detail=f"{len(cands)} geometric grasps, all collide: {sorted(why.items(), key=lambda kv: -kv[1])[:4]}")
            return False
        chosen = None
        if need_two:
            _memo = {}

            def _same(c_, ref):
                key_ = (id(c_), ref.get("var", 0))
                if key_ not in _memo:
                    gv_ = gvar[ref.get("var", 0)][3]
                    _memo[key_] = grasp_ok(c_, ign, (gv_[0], gv_[1]), name)[0]
                return _memo[key_]
            pair = pick_two_pair(valid, _same, com=world_points(name).mean(0))
            if pair and len(grippers) < 2:
                status(object=name, status="need_two", detail=f"span {nhor:.3f} m, mass {m:.2f} kg")
                return False
            chosen = pair
        if not chosen:
            chosen = [valid[0]]
        if not chosen[0].get("exact"):
            log("planner: exact-orientation variants rejected:",
                {vi: sorted(d.items(), key=lambda kv: -kv[1])[:3] for vi, d in _VDBG.items() if gvar[vi][0]})
        for c in chosen:
            tried.add((c["kind"], round(c["yaw"], 1), round(c["tcp"][0], 3), round(c["tcp"][1], 3)))
        gs = list(grippers[:len(chosen)])
        if len(chosen) == 1 and len(grippers) > 1 and not _IDLE_UP:  # keep the idle gripper out of the way
            _IDLE_UP.append(1)
            for gr in grippers[1:]:
                gr.move_to((gr.target_pos[0], gr.target_pos[1], gr.target_pos[2] + 0.25), speed=0.3)
        # squeeze per finger: weight-based, capped at 25 N (the drive overshoots to ~2x: 40 N gave 85 N sustained on
        # leg_frame_a, over the 60 N guard); a long part held once gets the cap, and hold mode after a slip
        force = min(25.0, max(15.0, m * 9.81 * 2.0 / (2 * _MU * len(gs))))
        if need_two and len(gs) == 1:
            force = 25.0
        elif m < 0.02 and float(ext[2]) < 0.025:
            # a few-gram thin part (pencil, tag): the hold target sits F/k past first contact; 15 N (3.75 mm) drives
            # the pads into the light body until the pinch squeezes it out. 5 N still holds ~150x its weight
            force = 5.0
        bites = [c.get("bite") for c in chosen if c.get("bite") is not None]
        if bites and len(gs) == 1:
            # l2d 2026-11-15 (3 mm wrench, 1.7 mm bite: closed width 0 on 15/23 squeezes): the hold target sits
            # min(F/k, 3 mm) past first contact; past the bite the pad overlap is shallower vertically than
            # horizontally, PhysX pushes the part down / the pad up and the pad rides over it. Keep the target within
            # half the bite, but never below 3x the force friction needs to carry the part.
            f_bite = 0.5 * min(bites) * _DRIVE_K
            f_need = 3.0 * m * 9.81 / (2 * _MU)
            if f_bite < force:
                force = max(f_bite, f_need, 1.0)
                log(f"l2d: thin bite {min(bites) * 1000:.1f} mm -> squeeze {force:.1f} N")
        log(f"planner: {name} mass {m:.3f} kg span {nhor:.3f} grasps {len(valid)} chosen "
            + str([(c['kind'], round(c['yaw'], 1), [round(x, 3) for x in c['tcp']], round(c['width'], 3)) for c in chosen])
            + f" force {force:.1f} exact-goal-orientation {chosen[0].get('exact')} flip180 {chosen[0].get('flip')} (yaw-only tilt err {yo[3]:.1f})")
        pa0 = world.pose(name)[0]
        _TIP_TRIM[0] = (_M[0] + TIP_TRIM_M) if any(c.get("tipsup") for c in chosen) else 0.0
        if any(c.get("tipsup") for c in chosen):
            log(f"fg10: tip-on-support grasp (support top {_GDBG.get(name, {}).get('fg_support_top')}, tip clear {TIP_CLEAR_M * 1000:.1f} mm)")
        if not all([free_gripper_to(gr, c["tcp"], c["q"], c["w_open"], ign, c["approach"]) for gr, c in zip(gs, chosen)]):
            n_nopath += 1
            continue   # candidate(s) already in `tried`: the next attempt picks another grasp
        move_all(gs, [(c["tcp"], c["q"]) for c in chosen], SPEED_SLOW)
        for gr in gs:
            try:   # after a slip: hold by position (harness --grip-mode hold) instead of a force squeeze
                gr.close(wait=False, force=force, mode=_GRIP[0])
            except TypeError:
                gr.close(wait=False, force=force)
        world.run_until_done(gs)
        world.wait(0.3)
        widths = [gr.width() for gr in gs]
        p_g, q_g = world.pose(name)
        log(f"planner: object moved {math.dist(pa0, p_g):.4f} m during approach+close")
        rels = []
        for gr in gs:
            tp, tq = gr.tcp()
            rels.append((tuple(Rm(q_g).T @ (_np.asarray(tp) - _np.asarray(p_g))), qn(qmul(qinv(q_g), tq))))
        car = Carry(name, gs, rels, [max(w, 0.0) + 0.0 for w in widths])
        for gr in gs:
            gr.ang_speed = 0.25 if (need_two and len(gs) == 1) else 0.6  # rad/s while holding: slow turns keep the grip
        # lift 3 cm slowly and check the object comes along
        lift = (p_g[0], p_g[1], p_g[2] + 0.03)
        carry_to(car, lift, q_g, SPEED_TOUCH)
        world.wait(0.2)
        pz = world.pose(name)[0][2]
        # thin walls (4 mm tray rim): pads close to ~0.85x the wall, so a fixed 4 mm 'holding' floor reads a real
        # hold as a slip; use half the planned grasp width (>= 1.5 mm, <= 4 mm). Pads meeting still read ~0.
        held = all(gr.holding(min_width=min(0.004, max(0.0015, 0.5 * c['width']))) for gr, c in zip(gs, chosen)) \
            and abs((pz - p_g[2]) - 0.03) < 0.012
        log(f"planner: closed widths {[round(w, 4) for w in widths]} lift dz {pz - p_g[2]:.4f} held {held}")
        wide = [round(w_, 4) for w_, c_ in zip(widths, chosen) if w_ > c_["width"] + max(0.006, 0.2 * c_["width"])]
        if held and wide:
            log(f"fg11: wide close {wide} vs planned {[round(c_['width'], 4) for c_ in chosen]}: something else is between the pads -> retry")
            for gr in gs:
                gr.open(width=min(STROKE, gr.width() + 0.02))
            world.wait(0.5)
            for gr in gs:
                _escape_up(gr, ("/World/Doab",), soft=(obj_path(name),))
            status(object=name, status="slip_retry", attempt=att, detail=f"wide_close {wide}")
            continue
        if not held:
            for gr in gs:
                gr.open(width=min(STROKE, gr.width() + 0.02))
            for gr in gs:
                _escape_up(gr, ("/World/Doab",), soft=(obj_path(name),))
            gripped = all(w_ > c_["width"] - 0.015 for w_, c_ in zip(widths, chosen))  # pads on the part, not past it
            if abs(pz - p_g[2]) < 0.025 and gripped:
                # gripped but it would not come up (or only a little): is a joint holding it?
                att_j = attachments(name)
                if att_j:
                    log("planner: held by joints:", att_j[:4])
                    status(object=name, status="attached", joint="/".join(att_j[0][0].rsplit("/", 2)[-2:]),
                           detail=f"lift {pz - p_g[2]:.4f} m; joints {att_j[:4]}")
                    return False
            _GRIP[0] = "hold"
            status(object=name, status="slip_retry", attempt=att)
            continue
        # plan with the object pose as it is now (held), to the reachable goal pose
        p_h, q_h = world.pose(name)
        rid = car.riders(p_h, q_h)
        if rid:
            log("planner: riding along with the object (ignored in its collision checks):", rid[:6])
        p2, q2, dyaw, tilt_err = goal_object_pose(name, q_h, goal, exact=bool(chosen[0].get("exact")),
                                                  flip=bool(chosen[0].get("flip")), drop=chosen[0].get("drop", 0.0))
        place = (p2[0], p2[1], p2[2] + 0.008)
        wps, how, H = plan_transit(car, p_h, q_h, place, q2)
        if wps is None:
            status(object=name, status="no_path", detail="no straight transit height and RRT-Connect failed")
            _release(car)
            return False
        log(f"planner: path {how} H {H} waypoints {[tuple(round(v, 3) for v in w[0]) for w in wps]}")
        pf, qf = p_h, q_h
        regrasp = False
        for wp, wq in wps:
            sp = SPEED_CARRY if math.dist(pf, wp) > 0.05 else SPEED_SLOW
            carry_to(car, wp, wq, sp, pf, qf)
            pf, qf = wp, wq
            off = obj_offset(name, car)
            if off > 0.03:
                _release(car)
                if att + 1 < attempts:
                    # regrasp from wherever it came to rest (a long part that tipped over may now lie as wanted)
                    _GRIP[0] = "hold"
                    status(object=name, status="slip_retry", attempt=att, detail=f"{off:.3f} m off in transit; regrasp")
                    world.wait(0.5)
                    regrasp = True
                    break
                status(object=name, status="slipped", detail=f"object {off:.3f} m off the grasp in transit")
                return False
        if regrasp:
            continue
        # descend: fast to 5 cm above, then in 4 mm steps watching for contact
        above = (place[0], place[1], place[2] + 0.05)
        if math.dist(pf, above) > 1e-4:
            carry_to(car, above, q2, SPEED_SLOW, pf, qf)
        rel0 = obj_offset(name, car)
        z = above[2]
        while z > place[2] + 1e-6:
            z = max(place[2], z - 0.004)
            carry_to(car, (place[0], place[1], z), q2, SPEED_TOUCH)
            if obj_offset(name, car) - rel0 > 0.003:
                log(f"planner: contact {z - place[2]:.4f} m above the place height")
                break
        world.wait(0.2)
        pb, qb = world.pose(name)
        log("planner: before release", [round(v, 4) for v in pb], "goal", [round(v, 4) for v in goal[:3]])
        _release(car)
        world.wait(0.5)
        pa, qa = world.pose(name)
        err = math.dist(pa[:2], p2[:2])
        status(object=name, status="placed", xy_err=round(err, 4), dz=round(pa[2] - p2[2], 4),
               tilt_err_deg=round(tilt_err, 1), path=how, grippers=len(gs))
        return True
    if n_nopath and n_nopath == attempts:   # never grasped: an empty gripper found no clear path, not a slip
        status(object=name, status="no_path", detail=f"{attempts} attempts: no clear path for an empty gripper to the grasp")
        return False
    status(object=name, status="slipped", detail=f"{attempts} grasp attempts did not lift the object")
    return False


def _grip_shift(car, p0, q0, tcps):
    """Where each gripper's grip point (TCP fixed to the object at pose p0, q0) is now, minus the TCP."""
    p1, q1 = world.pose(car.name)
    R0, R1 = Rm(q0), Rm(q1)
    out = []
    for t in tcps:
        loc = R0.T @ (_np.asarray(t) - _np.asarray(p0))
        out.append(R1 @ loc + _np.asarray(p1) - _np.asarray(t))
    return out


def _recentre(car, p0, q0):
    """After opening, the part settles (e.g. onto the lower pad of a jaw that closes vertically: GX011416 g1 roller
    rode on it and was dragged out with the back-off into the palm). Follow the grip point along each jaw axis so both
    pads are clear of the part again before pulling back. Moves <= 2 cm, along the line the pads already span."""
    tcps = [tuple(gr.tcp()[0]) for gr in car.gs]
    moved = False
    for gr, t, d in zip(car.gs, tcps, _grip_shift(car, p0, q0, tcps)):
        jaw = Rm(gr.tcp()[1])[:, 1]
        sj = float(d @ jaw)
        if 0.002 < abs(sj) <= 0.02:
            gr.move_to(tuple(_np.asarray(t) + jaw * sj), speed=SPEED_TOUCH, wait=False)
            moved = True
    if moved:
        world.run_until_done(car.gs)
    return moved


def _release(car):
    p0, q0 = world.pose(car.name)
    for gr in car.gs:
        gr.open(width=min(STROKE, gr.width() + 0.02), wait=False)
    world.run_until_done(car.gs)
    world.wait(0.3)
    if _recentre(car, p0, q0):
        log("planner: release: pads re-centred on the settled part")
    # back off 5 cm along the approach axis in 1 cm steps, watching that the part does not come along
    for step in range(5):
        pa, qa = world.pose(car.name)
        for gr in car.gs:
            tp, tq = gr.tcp()
            gr.move_to(tuple(_np.asarray(tp) + Rm(tq)[:, 2] * 0.01), speed=SPEED_TOUCH, wait=False)
        world.run_until_done(car.gs)
        drag = math.dist(world.pose(car.name)[0], pa)
        if drag > 0.004:
            log(f"planner: release: part follows the back-off ({drag:.4f} m, step {step}); re-centring")
            _recentre(car, pa, qa)
    # then up 12 cm -- only along collision-checked moves (a blind rise put the palm into a robot arm above the goal
    # spot: 16a5 g18, 7af6 g4, b972 g12). All columns clear: every gripper rises at once, as before the checked
    # escape (the one-by-one rise shifted the next operation 2.4 s later: 1ddaa g0 fingertip twist then
    # went 122 N instead of needs_tool). A blocked column: per-gripper escape (sideways / RRT / stay).
    soft = tuple(car.ign[1:])
    ups = []
    for gr in car.gs:
        p, q = tuple(gr.target_pos), tuple(gr.target_quat)
        fc = _Free(max(gr.width(), 0.0), ("/World/Doab",))
        if not fc.clear(p, q):
            fc = _Free(max(gr.width(), 0.0), ("/World/Doab",) + soft)
        up = (p[0], p[1], p[2] + 0.12)
        ups.append((up, q) if fc.seg_clear(p, up, q) else None)
    if all(ups):
        for gr, (up, q) in zip(car.gs, ups):
            gr.move_to(up, q, speed=SPEED_SLOW, wait=False)
        world.run_until_done(car.gs)
    else:
        for gr in car.gs:
            _escape_up(gr, ("/World/Doab",), soft=soft)


def mechanism_step(step):
    """Hook for mechanism primitives (screws, snaps, hinges) built separately as level2/primitives.py:
    primitives.run(step, world=..., grippers=..., log=...) -> bool."""
    try:
        import primitives  # noqa: F401
    except ImportError:
        status(check=step.get("check_index"), status="mechanism_unsupported", detail="no primitives.py")
        return False
    ok = bool(primitives.run(step, world=world, grippers=grippers, log=log))
    r = getattr(primitives.run, "last", None) or {}
    status(check=step.get("check_index"), status="mechanism_done" if ok else "mechanism_failed",
           prim_status=r.get("status"), detail=str(r.get("reason", ""))[:300])
    return ok


_placed = 0
for _st in PLAN["steps"]:
    try:
        if _st["kind"] == "pick_place":
            if _placed and not PLAN.get("all_objects"):
                continue   # the group passes on any one of its checks: one placed object is enough
            _placed += bool(pick_place(_st))
        elif _st["kind"] == "mechanism":
            if _placed and not PLAN.get("all_objects"):
                continue
            _placed += bool(mechanism_step(_st))
    except Exception as _exc:  # noqa: BLE001
        import traceback as _tb
        status(object=_st.get("object"), status="error", detail=_tb.format_exc()[-1500:])
for _gr in grippers:
    _tp = _gr.target_pos
    _gr.move_to((_tp[0], _tp[1], _tp[2] + 0.05), speed=SPEED_SLOW, wait=False)
world.run_until_done()
