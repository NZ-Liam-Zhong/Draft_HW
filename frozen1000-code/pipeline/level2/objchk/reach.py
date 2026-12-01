#!/usr/bin/env python3
"""Static reachability check (l2op object-level checks (1), 2026-11-20 s535).

For each task object (goal.json 'poses') at its START pose (released scene.usda) and its GOAL pose
(released level1 goal, other goal-posed objects and deformable goal points applied too), ask:
can one of the scene's YAM arms put its grasp site on a top or side grasp of the object, inside joint
limits, without the arm colliding with the static scene / other objects / the other arm?

Robot: the twin's YAM bimanual robot as exported in scene.usda. Kinematics + collision capsules from the
robosimstudio MJCF (yam_bimanual_arms.xml); the MJCF->world transform is fitted (Kabsch) on the 12 usda link
origins at the usda joint states, residual reported (must be < 1 mm, else ROBOT_MISMATCH).
IK: damped least squares on the grasp site (full pose), joint limits clipped, several seeds.
Collision: robot capsules vs world-space trimesh of every PhysicsCollisionAPI prim not on the active arm
(closest-point distance < radius, plus containment for watertight meshes). Arm links need full clearance;
finger / wrist geoms ignore the grasped object and may graze others by FINGER_GRAZE.
No physics, deterministic -> one run per scene.
Usage: reach.py --usda scene.usda --goal level1_goal.json [--goal-dir dir_with_npy] --out reach.json
"""
import argparse, json, math, sys, time
from collections import Counter
from pathlib import Path
import numpy as np

MJCF = "/home/test/rss/robosimstudio/assets/embodiments/yam/yam_bimanual_arms.xml"
POS_TOL, ROT_TOL = 0.005, math.radians(5.0)
FINGER_GRAZE = 0.002     # m: finger/wrist capsules may graze non-target bodies by this much (table contact)
TIP_CLEAR = 0.001        # m: v3 fingertip clearance above the object support (lowest object point)
MIN_OVERLAP = 0.004      # m: v3 finger length that must still overlap the object after the lift
FINGER_REACH = 0.03      # m: deepest the grasp site goes below the object's top / beyond its near face
SEEDS = 6
DROPS = (0.01, 0.02, 0.03)  # m: release heights tried above a goal pose (top grasps)


def quat_xyzw_to_R(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def T_of(p, R):
    T = np.eye(4); T[:3, :3] = R; T[:3, 3] = p; return T


# ---------------------------------------------------------------- scene (usda)
def load_scene(usda):
    from pxr import Usd, UsdGeom, UsdPhysics
    import trimesh
    st = Usd.Stage.Open(str(usda)); xc = UsdGeom.XformCache()
    prims = list(st.Traverse())
    byname = {}
    for p in prims:
        byname.setdefault(p.GetName(), []).append(p)

    def W(p):
        return np.array(xc.GetLocalToWorldTransform(p)).T

    def body_of(p):  # nearest rigid-body / deformable ancestor (or self); else the top-level child of /root
        q = p
        while q and q.GetPath().pathElementCount > 1:
            api = [str(a) for a in q.GetAppliedSchemas()]
            if q.HasAPI(UsdPhysics.RigidBodyAPI) or any("Deformable" in a for a in api):
                return q
            q = q.GetParent()
        path = p.GetPath()
        return st.GetPrimAtPath(path.GetPrefixes()[min(2, len(path.GetPrefixes()) - 1)])

    geoms = []  # dicts: body path, prim path, mesh (world), deformable flag
    for p in prims:
        if not p.HasAPI(UsdPhysics.CollisionAPI):
            continue
        t = p.GetTypeName(); M = W(p); m = None
        try:
            if t == "Mesh":
                g = UsdGeom.Mesh(p); pts = np.array(g.GetPointsAttr().Get() or [], float)
                cnt = np.array(g.GetFaceVertexCountsAttr().Get() or [], int); idx = np.array(g.GetFaceVertexIndicesAttr().Get() or [], int)
                if len(pts) < 3:
                    continue
                faces = []; k = 0
                for c in cnt:
                    for j in range(1, c - 1):
                        faces.append((idx[k], idx[k + j], idx[k + j + 1]))
                    k += c
                m = trimesh.Trimesh(pts, np.array(faces) if faces else None, process=False)
                if not faces:
                    m = trimesh.convex.convex_hull(pts)
            elif t == "Cube":
                s = UsdGeom.Cube(p).GetSizeAttr().Get() or 2.0; m = trimesh.creation.box((s, s, s))
            elif t == "Sphere":
                m = trimesh.creation.icosphere(2, UsdGeom.Sphere(p).GetRadiusAttr().Get() or 1.0)
            elif t in ("Capsule", "Cylinder"):
                G = UsdGeom.Capsule(p) if t == "Capsule" else UsdGeom.Cylinder(p)
                r = G.GetRadiusAttr().Get(); h = G.GetHeightAttr().Get(); ax = G.GetAxisAttr().Get() or "Z"
                m = trimesh.creation.capsule(h, r) if t == "Capsule" else trimesh.creation.cylinder(r, h)
                if ax == "X":
                    m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))
                elif ax == "Y":
                    m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
            else:
                continue
        except Exception as e:  # noqa
            print(f"warn: geom {p.GetPath()}: {e}", file=sys.stderr); continue
        m = m.copy(); m.apply_transform(M)
        b = body_of(p)
        api = [str(a) for a in b.GetAppliedSchemas()]
        geoms.append({"body": str(b.GetPath()), "bname": b.GetName(), "prim": str(p.GetPath()), "mesh": m,
                      "local": W(b), "deform": any("Deformable" in a for a in api), "type": t})
    return st, byname, W, geoms


def robot_fit(byname, W):
    """MJCF world -> usda world transform (Kabsch on link origins at usda joint states)."""
    import mujoco
    m = mujoco.MjModel.from_xml_path(MJCF); d = mujoco.MjData(m)
    if "left_link_1" not in byname or "right_link_1" not in byname:
        return None
    for side in ("left", "right"):
        for i in range(1, 7):
            j = byname.get(f"{side}_joint{i}")
            v = j[0].GetAttribute("state:angular:physics:position").Get() if j else None
            d.qpos[m.joint(f"{side}_joint{i}").qposadr[0]] = math.radians(v or 0.0)
    mujoco.mj_forward(m, d)
    A, B = [], []
    for side in ("left", "right"):
        for i in range(1, 7):
            n = f"{side}_link_{i}"
            A.append(d.xpos[m.body(n).id].copy()); B.append(W(byname[n][0])[:3, 3])
    A, B = np.array(A), np.array(B); ca, cb = A.mean(0), B.mean(0)
    U, S, Vt = np.linalg.svd((A - ca).T @ (B - cb))
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); R = Vt.T @ D @ U.T; t = cb - R @ ca
    resid = float(np.max(np.linalg.norm(A @ R.T + t - B, axis=1)))
    return {"model": m, "data": d, "T": T_of(t, R), "resid_m": resid, "q0": d.qpos.copy()}


# ---------------------------------------------------------------- robot
class Arm:
    def __init__(self, rob, side):
        import mujoco
        self.mj = mujoco; m = rob["model"]; self.m = m; self.d = mujoco.MjData(m); self.side = side
        self.d.qpos[:] = rob["q0"]
        self.T = rob["T"]; self.Ti = np.linalg.inv(self.T)
        self.jn = [f"{side}_joint{i}" for i in range(1, 7)]
        self.qadr = np.array([m.joint(n).qposadr[0] for n in self.jn]); self.dadr = np.array([m.joint(n).dofadr[0] for n in self.jn])
        self.lo = np.array([m.joint(n).range[0] for n in self.jn]); self.hi = np.array([m.joint(n).range[1] for n in self.jn])
        for fj, v in ((f"{side}_left_finger", 0.0475), (f"{side}_right_finger", -0.0475)):  # open
            self.d.qpos[m.joint(fj).qposadr[0]] = v
        self.site = m.site(f"{side}_grasp_site").id
        mujoco.mj_kinematics(m, self.d)
        # gripper axes in site frame: approach = site z (link_6 -> site), closing = finger to finger
        Rs = self.d.site_xmat[self.site].reshape(3, 3); ps = self.d.site_xpos[self.site]
        l6 = self.d.xpos[m.body(f"{side}_link_6").id]
        a = Rs.T @ (ps - l6); self.a_loc = a / np.linalg.norm(a)
        # closing axis: between the two finger pad bodies (fingers open)
        fl = self.d.xpos[m.body(f"{side}_lf_down").id]; fr = self.d.xpos[m.body(f"{side}_rf_down").id]
        c = Rs.T @ (fl - fr); c -= c.dot(self.a_loc) * self.a_loc; self.c_loc = c / np.linalg.norm(c)
        # robot collision geoms of this arm (group 3), tagged link vs hand
        self.geoms = []
        arm_root = m.body(f"{side}_arm").id
        for g in range(m.ngeom):
            if int(m.geom_group[g]) != 3 or int(m.geom_type[g]) not in (2, 3, 6):  # sphere, capsule, box (finger pads)
                continue
            b = m.geom_bodyid[g]; bb = b
            while bb not in (0, arm_root):
                bb = m.body_parentid[bb]
            if bb != arm_root:
                continue
            bn = m.body(b).name
            hand = not any(bn == f"{side}_link_{i}" for i in range(1, 6)) and bn != f"{side}_arm"
            if bn in (f"{side}_arm", f"{side}_link_1"):
                continue  # base + shoulder sit on the robot mount and do not move with the grasp
            self.geoms.append((g, bn, hand))
        self.open_width = self._open_width()
        sh = self.d.xpos[m.body(f"{side}_link_1").id]; self.shoulder_w = (self.T @ np.r_[sh, 1])[:3]
        self.fj = [m.joint(f"{side}_left_finger").qposadr[0], m.joint(f"{side}_right_finger").qposadr[0]]
        self.gap0 = self.open_width - 2 * 0.0475  # pad gap with both finger joints at 0

    def set_open(self, width):
        """pre-grasp opening: object width + 2 x 10 mm (capped at full open), as a real pre-grasp would."""
        q = float(np.clip((width + 0.02 - self.gap0) / 2, 0.0, 0.0475))
        self.d.qpos[self.fj[0]] = q; self.d.qpos[self.fj[1]] = -q

    def _open_width(self):
        """inner gap between the two finger pads (box geoms) along the closing axis, fingers open; and how far the
        finger tips reach beyond the grasp site along the approach axis."""
        m, d = self.m, self.d
        Rs = d.site_xmat[self.site].reshape(3, 3); ps = d.site_xpos[self.site]; cw = Rs @ self.c_loc; aw = Rs @ self.a_loc
        lo, hi, tip = [], [], 0.0
        for g, bn, hand in self.geoms:
            if not hand:
                continue
            sz = m.geom_size[g]; ty = int(m.geom_type[g]); Rg = d.geom_xmat[g].reshape(3, 3)
            half = np.abs(Rg).dot(sz if ty == 6 else np.array([sz[0], sz[0], sz[0] + (sz[1] if ty == 3 else 0)]))
            ext_a = float((d.geom_xpos[g] - ps).dot(aw) + np.abs(aw).dot(half)); tip = max(tip, ext_a)
            if ty == 6 and ("_lf_" in bn or "_rf_" in bn):
                s = float((d.geom_xpos[g] - ps).dot(cw)); hc = float(np.abs(cw).dot(half))
                (hi if s > 0 else lo).append(s - hc if s > 0 else s + hc)
        self.tip_ext = tip
        return float(min(hi) - max(lo)) if hi and lo else float("nan")

    def set_q(self, q):
        self.d.qpos[self.qadr] = q; self.mj.mj_kinematics(self.m, self.d); self.mj.mj_comPos(self.m, self.d)

    def ik(self, p_t, R_t, q_seed, iters=150):
        """targets in MJCF frame. returns q, pos_err, rot_err."""
        mj, m, d = self.mj, self.m, self.d
        q = np.clip(q_seed.copy(), self.lo, self.hi)
        jp = np.zeros((3, m.nv)); jr = np.zeros((3, m.nv)); lam = 1e-2
        for _ in range(iters):
            self.set_q(q)
            p = d.site_xpos[self.site]; R = d.site_xmat[self.site].reshape(3, 3)
            ep = p_t - p
            Re = R_t @ R.T; ang = math.acos(max(-1, min(1, (np.trace(Re) - 1) / 2)))
            if ang < 1e-6:
                er = np.zeros(3)
            else:
                er = ang / (2 * math.sin(ang)) * np.array([Re[2, 1] - Re[1, 2], Re[0, 2] - Re[2, 0], Re[1, 0] - Re[0, 1]]) \
                    if ang < math.pi - 1e-3 else np.zeros(3) + 0.5
            if np.linalg.norm(ep) < POS_TOL * 0.2 and ang < ROT_TOL * 0.2:
                break
            mj.mj_jacSite(m, d, jp, jr, self.site)
            J = np.vstack([jp[:, self.dadr], jr[:, self.dadr] * 0.2]); e = np.concatenate([ep, er * 0.2])
            dq = J.T @ np.linalg.solve(J @ J.T + lam * np.eye(6), e)
            n = np.linalg.norm(dq)
            if n > 0.3:
                dq *= 0.3 / n
            q = np.clip(q + dq, self.lo, self.hi)
        self.set_q(q)
        p = d.site_xpos[self.site]; R = d.site_xmat[self.site].reshape(3, 3)
        Re = R_t @ R.T; ang = math.acos(max(-1, min(1, (np.trace(Re) - 1) / 2)))
        return q, float(np.linalg.norm(p_t - p)), float(ang)

    def capsules_world(self):
        """[(p0, p1, r, body, hand)] in usda world."""
        mj, m, d = self.mj, self.m, self.d; out = []
        for g, bn, hand in self.geoms:
            c = d.geom_xpos[g]; R = d.geom_xmat[g].reshape(3, 3); sz = m.geom_size[g]; ty = int(m.geom_type[g])
            if ty == 3:
                r, hl, ax = sz[0], sz[1], R[:, 2]
            elif ty == 6:  # box -> segment along its longest half-axis, radius = middle half-size
                o = np.argsort(sz); ax = R[:, o[2]]; hl = sz[o[2]] - sz[o[1]]; r = sz[o[1]]
            else:
                r, hl, ax = sz[0], 0.0, R[:, 2]
            p0 = c - ax * hl; p1 = c + ax * hl
            out.append(((self.T @ np.r_[p0, 1])[:3], (self.T @ np.r_[p1, 1])[:3], r, bn, hand))
        return out


# ---------------------------------------------------------------- collision
class World:
    def __init__(self, geoms):
        import trimesh
        self.g = []
        for x in geoms:
            mesh = x["mesh"]
            self.g.append(dict(x, lo=mesh.bounds[0], hi=mesh.bounds[1], wt=bool(mesh.is_watertight),
                               pq=None))
        self.trimesh = trimesh

    def hits(self, caps, ignore_bodies, target_bodies):
        """returns list of (robot geom body, scene body name, depth)"""
        out = []
        for p0, p1, r, rb, hand in caps:
            graze = FINGER_GRAZE if hand else 0.0
            n = max(2, int(np.linalg.norm(p1 - p0) / max(r, 0.004)) + 1)
            pts = np.linspace(p0, p1, n)
            lo = pts.min(0) - r; hi = pts.max(0) + r
            for g in self.g:
                if g["body"] in ignore_bodies or (hand and g["body"] in target_bodies):
                    continue
                if np.any(hi < g["lo"]) or np.any(lo > g["hi"]):
                    continue
                if g["pq"] is None:
                    g["pq"] = self.trimesh.proximity.ProximityQuery(g["mesh"])
                _, dist, _ = g["pq"].on_surface(pts)
                depth = float(np.max(r - dist))
                inside = g["wt"] and bool(np.any(g["mesh"].contains(pts)))
                if inside or depth > graze:
                    out.append((rb, g["bname"], 1.0 if inside else depth))
                    break
        return out


# ---------------------------------------------------------------- grasps
def grasp_candidates(pts, tip_ext=0.0):
    """pts: object collision points (world). yields (name, site_pos, approach, closing, width)."""
    c = pts.mean(0)
    X = pts - c
    # horizontal principal axes (gripper approaches are world-aligned: top = -z, side = horizontal)
    H = X[:, :2]; ev, evec = np.linalg.eigh(H.T @ H)
    h1 = np.r_[evec[:, 1], 0.0]; h2 = np.r_[evec[:, 0], 0.0]; z = np.array([0, 0, 1.0])
    ext = {k: (X @ v).max() - (X @ v).min() for k, v in (("h1", h1), ("h2", h2), ("z", z))}
    lo = {k: (X @ v).min() for k, v in (("h1", h1), ("h2", h2), ("z", z))}
    hi = {k: (X @ v).max() for k, v in (("h1", h1), ("h2", h2), ("z", z))}
    ctr = c + sum(v * (lo[k] + hi[k]) / 2 for k, v in (("h1", h1), ("h2", h2), ("z", z)))
    axes = {"h1": h1, "h2": h2, "z": z}
    out = []
    top_depth = min(ext["z"] / 2, FINGER_REACH)
    for cn in ("h1", "h2"):
        for s in (1, -1):
            hz = max(ext["z"] / 2 - top_depth, tip_ext + 0.0005 - ext["z"] / 2)  # site height above centre
            out.append((f"top_c{cn}{'+' if s > 0 else '-'}", ctr + z * hz, -z, s * axes[cn], ext[cn]))
    for an in ("h1", "h2"):
        other = "h2" if an == "h1" else "h1"
        for s in (1, -1):
            a = s * axes[an]; depth = min(ext[an] / 2, FINGER_REACH)
            p = ctr - a * (ext[an] / 2 - depth)
            for cn in ("z", other):
                out.append((f"side_a{an}{'+' if s > 0 else '-'}_c{cn}", p, a, axes[cn], ext[cn]))
    return out


PITCHES = (30, 45, 60, 75, 90)    # deg from vertical: oblique top grasps tilted toward the arm (reach at range)


def pitched_candidates(pts, toward, tip_ext=0.0):
    """oblique top grasps: approach = -z tilted by PITCHES toward `toward` (the arm's shoulder, world);
    closing axis horizontal, perpendicular to the tilt plane. site on the object's vertical axis at the
    top-grasp height. yields the same tuples as grasp_candidates (name prefix 'top', so goal drops apply)."""
    c = pts.mean(0); z = np.array([0, 0, 1.0])
    u = np.r_[(toward - c)[:2], 0.0]
    if np.linalg.norm(u) < 1e-6:
        return []
    u /= np.linalg.norm(u); cl = np.cross(z, u)
    zl, zh = pts[:, 2].min(), pts[:, 2].max(); ez = zh - zl
    X = pts - c; w = float((X @ cl).max() - (X @ cl).min())
    ctr = np.r_[c[0] + 0.5 * ((X @ cl).max() + (X @ cl).min()) * cl[0], c[1] + 0.5 * ((X @ cl).max() + (X @ cl).min()) * cl[1], (zl + zh) / 2]
    hz = max(ez / 2 - min(ez / 2, FINGER_REACH), tip_ext + 0.0005 - ez / 2)
    out = []
    for pd in PITCHES:
        p = math.radians(pd); av = -z * math.cos(p) - u * math.sin(p)
        out.append((f"top_p{pd}_ch", ctr + z * hz, av, cl, w))
        bv = np.cross(av, cl); wb = float((X @ bv).max() - (X @ bv).min())  # pinch along the tilted near/far axis
        out.append((f"top_p{pd}_cb", ctr + z * hz, av, bv, wb))
    return out


def R_from(a_w, c_w, arm):
    """rotation (MJCF frame) of the grasp site with site-local a_loc -> a_w, c_loc -> c_w."""
    Ri = arm.Ti[:3, :3]; a = Ri @ a_w; c = Ri @ c_w
    c = c - c.dot(a) * a; c /= np.linalg.norm(c); b = np.cross(a, c)
    al, cl = arm.a_loc, arm.c_loc; bl = np.cross(al, cl)
    return np.column_stack([a, c, b]) @ np.column_stack([al, cl, bl]).T


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--usda", required=True); ap.add_argument("--goal", required=True)
    ap.add_argument("--goal-dir"); ap.add_argument("--out", required=True); ap.add_argument("--sid", default="")
    ap.add_argument("--twin", required=True, help="released twin dir (for the evaluator's name index)")
    ap.add_argument("--doab", default=str(Path.home() / "rss/isaac_doab"), help="dir holding doab_eval.py (live)")
    ap.add_argument("--only", default="", help="comma list of goal-pose names to test")
    ap.add_argument("--group-min", type=int, default=10, help="name groups <prefix>_<n> with >= this many members: test first/middle/last only")
    a = ap.parse_args(); t0 = time.time()
    st, byname, W, geoms = load_scene(a.usda)
    goal = json.loads(Path(a.goal).read_text())
    res = {"sid": a.sid, "usda": a.usda, "tool": "reach.py", "objects": [], "notes": []}
    rob = robot_fit(byname, W)
    if rob is None:
        res["verdict"] = "NO_ROBOT"; Path(a.out).write_text(json.dumps(res, indent=1)); print("NO_ROBOT"); return
    res["robot_fit_resid_mm"] = round(rob["resid_m"] * 1000, 3)
    if rob["resid_m"] > 0.001:
        res["verdict"] = "ROBOT_MISMATCH"; Path(a.out).write_text(json.dumps(res, indent=1)); print("ROBOT_MISMATCH", rob["resid_m"]); return
    arms = {s: Arm(rob, s) for s in ("left", "right")}
    res["gripper_open_width_mm"] = round(arms["left"].open_width * 1000, 1); res["finger_tip_ext_mm"] = round(arms["left"].tip_ext * 1000, 1)
    robot_bodies = {s: {g["body"] for g in geoms if f"/{s}_arm" in g["body"]} for s in ("left", "right")}

    # task objects: goal 'poses' -> body path
    # task objects: goal 'poses' names resolved with the evaluator's own Scene index (doab_eval.Scene, as level1 does)
    sys.path.insert(0, a.doab)
    import doab_eval as de
    sc = de.Scene(Path(a.usda).parent, a.twin, st)
    res["doab_eval"] = str(Path(de.__file__).resolve())
    rigid_geom_bodies = {g["body"] for g in geoms}
    tgt = {}; deltas = {}
    for name, pose in (goal.get("poses") or {}).items():
        try:
            prim0 = sc.prim_of(name)
        except Exception as e:  # noqa
            tgt[name] = ([], pose); res["notes"].append(f"{name}: not resolvable ({e})"); continue
        subtree = sorted(b for b in sc.rigid if b.startswith(prim0 + "/")) if prim0 not in sc.rigid else []
        if sc.is_family(name) or len(subtree) > 1:
            parts = sc.parts_of(name)
            if len(parts) == 1 and parts[0] not in sc.rigid and len(sc._links(parts[0])) > 1:
                links = sc._links(parts[0])
            elif sc.is_family(name):
                links = [sc._body_of_path(p) or p for p in parts]
            else:
                links = [sc.body_of(name)] + [b for b in subtree if b != sc.body_of(name)]
        else:
            links = [sc.body_of(name) or prim0]
        P = W(st.GetPrimAtPath(links[0]))
        pose = list(pose)
        p = np.array(pose[:3], float); R = quat_xyzw_to_R(pose[3:7]) if len(pose) >= 7 else P[:3, :3]
        Rp = P[:3, :3] / np.linalg.norm(P[:3, :3], axis=0)  # strip scale
        D = T_of(p, R) @ np.linalg.inv(T_of(P[:3, 3], Rp))
        bodies = sorted({g["body"] for g in geoms if any(g["body"] == l or g["body"].startswith(l + "/") for l in links)})
        for b in bodies:
            deltas[b] = D
        tgt[name] = (bodies, pose)
    dpts = {}; goal_geoms = []
    for name, spec in (goal.get("deformable_points") or {}).items():
        f = Path(a.goal_dir or ".") / spec.get("file", "")
        if f.exists():
            try:
                dpts[sc.deformable_of(name) or name] = np.load(f).reshape(-1, 3)
            except Exception as e:  # noqa
                res["notes"].append(f"deformable {name}: {e}")
    for g in geoms:
        m = g["mesh"]
        if g["body"] in deltas:
            m = m.copy(); m.apply_transform(deltas[g["body"]])
        elif g["prim"] in dpts and len(dpts[g["prim"]]) == len(m.vertices):
            m = m.copy(); m.vertices = dpts[g["prim"]]; res["notes"].append(f"deformable {g['prim']}: goal points applied")
        elif g["prim"] in dpts:
            res["notes"].append(f"deformable {g['prim']}: goal points NOT applied (count {len(dpts[g['prim']])} vs {len(m.vertices)})")
        goal_geoms.append(dict(g, mesh=m))
    worlds = {"start": World(geoms), "goal": World(goal_geoms)}
    task_bnames = {g["bname"] for g in geoms if any(g["body"] in b for b, _ in tgt.values())}

    import re
    groups = {}
    for name in tgt:
        mm = re.match(r"^(.*?)[_-]?(\d+)$", name)
        if mm:
            groups.setdefault(mm.group(1), []).append(name)
    test = set(tgt)
    for pre, mem in groups.items():
        if len(mem) >= a.group_min:
            mem = sorted(mem, key=lambda n: int(re.search(r"(\d+)$", n).group(1)))
            keep = {mem[0], mem[len(mem) // 2], mem[-1]}
            test -= set(mem) - keep
            res["notes"].append(f"group {pre}*: {len(mem)} members, tested {sorted(keep)}")
    if a.only:
        test = set(a.only.split(",")) & set(tgt)
    for name, (bodies, pose) in tgt.items():
        if name not in test:
            continue
        for state in ("start", "goal"):
            row = {"object": name, "state": state}
            if not bodies:
                row.update(verdict="NOT_FOUND"); res["objects"].append(row); continue
            wg = [g for g in worlds[state].g if g["body"] in bodies]
            if any(g["deform"] for g in wg):
                row.update(verdict="DEFORMABLE_SKIPPED"); res["objects"].append(row); continue
            pts = np.vstack([g["mesh"].vertices for g in wg])
            cands = grasp_candidates(pts, arms["left"].tip_ext)
            if state == "goal":  # placing: a top-down release up to DROP above the goal pose counts (drop height recorded)
                cands = cands + [(f"{c[0]}_drop{int(dz * 1000)}", c[1] + np.array([0, 0, dz]), c[2], c[3], c[4])
                                 for dz in DROPS for c in cands if c[0].startswith("top")]
            row["size_mm"] = [round(float(x) * 1000, 1) for x in (pts.max(0) - pts.min(0))]
            row["shoulder_dist_mm"] = {sd: round(float(np.linalg.norm(pts.mean(0) - arm.shoulder_w)) * 1000) for sd, arm in arms.items()}
            zl, zh = float(pts[:, 2].min()), float(pts[:, 2].max())
            n_ik = n_ok = n_wide = n_nb = n_lift = 0; blockers = Counter(); robot_hits = Counter(); ok = []
            # side grasps closing along z put the lower finger under the object's support -> not a candidate
            cands = [c for c in cands if not (c[0].startswith("side") and c[0].endswith("_cz"))]
            pc = [c + (sd,) for sd, arm in arms.items() for c in pitched_candidates(pts, arm.shoulder_w, arm.tip_ext)]
            if state == "goal":
                pc = pc + [(f"{c[0]}_drop{int(dz * 1000)}", c[1] + np.array([0, 0, dz])) + c[2:] for dz in DROPS for c in pc]
            cands = cands + pc
            for cand in cands:
                cname, p, av, cv, width = cand[:5]; only_side = cand[5] if len(cand) > 5 else None
                if width > arms["left"].open_width - 0.002:
                    n_wide += 1; continue
                for side, arm in arms.items():
                    if only_side and side != only_side:
                        continue
                    arm.set_open(width if state == "start" else width - 0.018)  # placing: fingers closed on the object (+2 mm)
                    p_m = (arm.Ti @ np.r_[p, 1])[:3]; R_m = R_from(av, cv, arm)
                    best = None
                    seeds = [rob["q0"][arm.qadr], np.zeros(6) + [0, 1.0, 1.0, 0, 0, 0]] + \
                        [np.random.default_rng(i).uniform(arm.lo, arm.hi) for i in range(SEEDS - 2)]
                    for sd in seeds:
                        q, pe, re = arm.ik(p_m, R_m, sd)
                        if pe <= POS_TOL and re <= ROT_TOL:
                            best = q; break
                    if best is None:
                        continue
                    n_ik += 1
                    arm.set_q(best)
                    hits = worlds[state].hits(arm.capsules_world(), robot_bodies[side], set(bodies))
                    # v3: fingertips stop TIP_CLEAR above the object's support (its lowest point), keeping >= MIN_OVERLAP
                    # of finger on the object; the site is raised by the shortfall and re-solved (thin parts on a table)
                    if hits and cname.startswith("top"):
                        zmin = min(min(c0[2], c1[2]) - r for c0, c1, r, rb, hand in arm.capsules_world() if hand)
                        lift = (zl + TIP_CLEAR) - zmin
                        if 0 < lift and (zh - (zmin + lift)) >= min(MIN_OVERLAP, 0.5 * (zh - zl)):
                            p2_m = (arm.Ti @ np.r_[p + np.array([0, 0, lift]), 1])[:3]
                            q2, pe, re = arm.ik(p2_m, R_m, best)
                            if pe <= POS_TOL and re <= ROT_TOL:
                                arm.set_q(q2)
                                h2 = worlds[state].hits(arm.capsules_world(), robot_bodies[side], set(bodies))
                                n_lift += 1
                                if not h2:
                                    best, hits = q2, h2; cname = f"{cname}_lift{round(lift * 1000, 1)}"
                                else:
                                    arm.set_q(best)
                    if hits:
                        for rb, sb, dp in hits:
                            blockers[sb] += 1; robot_hits[rb] += 1
                        if all(sb in task_bnames for rb, sb, dp in hits):
                            n_nb += 1
                        continue
                    n_ok += 1; ok.append({"grasp": cname, "arm": side, "q": [round(float(x), 3) for x in best]})
                    break  # one arm is enough per candidate
            row.update(n_cands=len(cands), n_too_wide=n_wide, n_ik=n_ik, n_lift_tried=n_lift, n_ok=n_ok, n_ok_if_task_objects_moved=n_nb, ok=ok[:4],
                       blockers=dict(blockers.most_common(5)), robot_geoms_hit=dict(robot_hits.most_common(5)))
            if n_ok:
                row["verdict"] = "REACHABLE"
            elif n_wide == len(cands):
                row["verdict"] = "TOO_WIDE"
            elif n_ik == 0:
                row["verdict"] = "OUT_OF_REACH"
            elif n_nb:
                row["verdict"] = "BLOCKED_BY_TASK_OBJECTS"; row["blocking_body"] = blockers.most_common(1)[0][0]
            else:
                row["verdict"] = "BLOCKED"; row["blocking_body"] = blockers.most_common(1)[0][0] if blockers else None
            res["objects"].append(row)
            print(f"{name:28s} {state:5s} {row['verdict']:16s} ok {n_ok}/{len(cands)} ik {n_ik} wide {n_wide} "
                  f"{row.get('blocking_body') or ''} {dict(robot_hits.most_common(3)) if not n_ok else ''}", flush=True)
    rows = [r for r in res["objects"] if r["verdict"] not in ("DEFORMABLE_SKIPPED", "NOT_FOUND")]
    res["summary"] = dict(Counter(f"{r['state']}:{r['verdict']}" for r in res["objects"]))
    res["verdict"] = "NO_POSE_OBJECTS" if not tgt else ("ALL_REACHABLE" if rows and all(r["verdict"] == "REACHABLE" for r in rows)
                                                        else "REACHABLE_IN_ORDER" if rows and all(r["verdict"] in ("REACHABLE", "BLOCKED_BY_TASK_OBJECTS") for r in rows)
                                                        else "SOME_UNREACHABLE" if rows else "NO_RIGID_OBJECTS")
    res["wall_s"] = round(time.time() - t0, 1)
    Path(a.out).write_text(json.dumps(res, indent=1))
    print("VERDICT", res["verdict"], res["summary"], f"{res['wall_s']} s")


if __name__ == "__main__":
    main()
