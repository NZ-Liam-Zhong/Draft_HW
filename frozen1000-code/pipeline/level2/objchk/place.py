#!/usr/bin/env python3
"""Automatic robot placement (l2op object-level checks, 2026-11-20 s586; user-approved 19:12Z).

For one released scene: choose a base pose for the scene's own YAM bimanual robot (the whole robot moves as one
rigid unit: both arms + its exported mount/pedestal prims; same model, same mount height, planar x/y/yaw only)
that maximises the number of task-object (start, goal) states that reach v3 (reach.py, unchanged) finds REACHABLE.
Nothing is written to any scene file: the move is applied in memory (reach.py's robot fit and robot geoms are
offset by the placement transform), the scene stays as released.

Method
 1. control run: reach.py at the released pose (delta = identity) -> 'before' (also records task-object points).
 2. candidate grid around the task centroid c: rotate the robot about c by dyaw (16 values), then move it
    along / across the c-robot line by dr / dl. Each candidate must be collision-free at a home pose
    (released arm joints q0, or all-zero joints): robot hardware prims (sampled surface points) + both arms'
    MJCF collision geoms (incl. base + shoulder) + a support column under a mount without a pedestal, vs every
    non-robot collision prim of the released scene. Contacts that exist at the released pose (e.g. the mount
    resting on the table edge) are allowed at the same depth + 2 mm, nothing deeper / new.
 3. pre-score (cheap): sum over task-object states of w(shoulder distance) (1 at <= 0.55 m, 0 at >= 0.75 m,
    from the reach_all_final distribution: REACHABLE p90 673 mm, OUT_OF_REACH p50 867 mm).
 4. the top K distinct candidates get a full reach.py run; the best by (#REACHABLE, #REACHABLE+in-order) wins,
    and must beat the control strictly, else the released pose is kept (controls never get worse).
Usage: place.py --usda .. --twin .. --goal .. [--goal-dir ..] --out place.json --sid .. [--k 4]
"""
import argparse, copy, json, math, re, sys, time
from collections import Counter
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reach as R  # noqa: E402

ROBOT_HW = re.compile(r"^robot_(mount|pedestal|stand|base|plate|riser|column|cart|table)\w*$|^(left|right)_arm_geom_\d+$")
ARM_PATH = re.compile(r"/(left|right)_arm(/|$)")
DYAW = (0, 15, -15, 30, -30, 45, -45, 60, -60, 90, -90, 120, -120, 150, -150, 180)
DR = (-0.30, -0.20, -0.10, 0.0, 0.10)       # m: change of the robot's distance to the task centroid
DL = (-0.20, -0.10, 0.0, 0.10, 0.20)        # m: sideways shift
D_FULL, D_ZERO = 0.55, 0.75                 # m: pre-score weight ramp on min shoulder distance
ALLOW = 0.002                               # m: extra depth allowed over the released pose's own contacts
PT_R = 0.003                                # m: radius given to sampled hardware surface points

_CACHE = {}
DELTA = np.eye(4)
REC = []


def is_robot(g):
    return bool(ARM_PATH.search(g["body"]) or ROBOT_HW.match(g["bname"]))


def _load_scene_cached(usda):
    if usda not in _CACHE:
        _CACHE[usda] = _real_load(usda)
    st, byname, W, geoms = _CACHE[usda]
    if np.allclose(DELTA, np.eye(4)):
        return st, byname, W, geoms
    out = []
    for g in geoms:
        if is_robot(g):
            m = g["mesh"].copy(); m.apply_transform(DELTA); g = dict(g, mesh=m)
        out.append(g)
    return st, byname, W, out


def _robot_fit_moved(byname, W):
    rob = _real_fit(byname, W)
    if rob is not None:
        rob["T"] = DELTA @ rob["T"]
    return rob


def _grasp_rec(pts, tip_ext=0.0):
    REC.append(np.asarray(pts).copy())
    return _real_grasp(pts, tip_ext)


_real_load, _real_fit, _real_grasp = R.load_scene, R.robot_fit, R.grasp_candidates
R.load_scene, R.robot_fit, R.grasp_candidates = _load_scene_cached, _robot_fit_moved, _grasp_rec


def run_reach(a, delta, out):
    global DELTA
    DELTA = delta; REC.clear()
    argv = ["reach.py", "--usda", a.usda, "--twin", a.twin, "--goal", a.goal, "--out", str(out), "--sid", a.sid]
    if a.goal_dir:
        argv += ["--goal-dir", a.goal_dir]
    old = sys.argv; sys.argv = argv
    try:
        R.main()
    finally:
        sys.argv = old; DELTA = np.eye(4)
    return json.loads(Path(out).read_text()), [p.copy() for p in REC]


def score(res):
    rows = [r for r in res.get("objects", []) if r["verdict"] not in ("DEFORMABLE_SKIPPED", "NOT_FOUND")]
    c = Counter(r["verdict"] for r in rows)
    return {"n": len(rows), "reachable": c["REACHABLE"], "in_order": c["REACHABLE"] + c["BLOCKED_BY_TASK_OBJECTS"],
            "counts": dict(c), "verdict": res.get("verdict")}


def Rz(deg, about):
    t = math.radians(deg); c, s = math.cos(t), math.sin(t)
    T = np.eye(4); T[:2, :2] = [[c, -s], [s, c]]
    P = np.eye(4); P[:2, 3] = about[:2]; Pi = np.eye(4); Pi[:2, 3] = -np.asarray(about[:2])
    return P @ T @ Pi


def arm_spheres(rob, q, T):
    """both arms, ALL collision geoms (group 3) incl. base + shoulder, at joints q (dict side->6) -> [(c, r)] world."""
    import mujoco
    m = rob["model"]; d = mujoco.MjData(m); d.qpos[:] = rob["q0"]
    for side in ("left", "right"):
        for i in range(6):
            d.qpos[m.joint(f"{side}_joint{i + 1}").qposadr[0]] = q[side][i]
    mujoco.mj_kinematics(m, d)
    out = []
    for g in range(m.ngeom):
        if int(m.geom_group[g]) != 3 or int(m.geom_type[g]) not in (2, 3, 6):
            continue
        c = d.geom_xpos[g]; Rg = d.geom_xmat[g].reshape(3, 3); sz = m.geom_size[g]; ty = int(m.geom_type[g])
        if ty == 3:
            r, hl, ax = sz[0], sz[1], Rg[:, 2]
        elif ty == 6:
            o = np.argsort(sz); ax = Rg[:, o[2]]; hl = sz[o[2]] - sz[o[1]]; r = sz[o[1]]
        else:
            r, hl, ax = sz[0], 0.0, Rg[:, 2]
        n = max(2, int(2 * hl / max(r, 0.004)) + 1)
        for p in np.linspace(c - ax * hl, c + ax * hl, n):
            out.append(((T @ np.r_[p, 1])[:3], float(r)))
    return out


def hw_points(geoms):
    import trimesh
    out = []
    for g in geoms:
        if not is_robot(g) or ARM_PATH.search(g["body"]):
            continue
        m = g["mesh"]; n = int(min(1500, max(60, m.area / 0.0004)))
        pts = np.vstack([m.vertices, trimesh.sample.sample_surface_even(m, n, seed=0)[0]]) if m.area > 0 else m.vertices
        out += [(p, PT_R) for p in pts]
    return out


def column(geoms, z_floor):
    """support column under a mount that has no exported pedestal: spheres r 0.05 from the mount bottom to the floor."""
    hw = [g for g in geoms if is_robot(g) and not ARM_PATH.search(g["body"])]
    if not hw or any("pedestal" in g["bname"] or "stand" in g["bname"] for g in hw):
        return []
    lo = np.min([g["mesh"].bounds[0] for g in hw], 0); hi = np.max([g["mesh"].bounds[1] for g in hw], 0)
    c = (lo + hi) / 2; zt = lo[2] - 0.055; zb = z_floor + 0.06
    return [(np.array([c[0], c[1], z]), 0.05) for z in np.arange(zt, zb, -0.04)] if zt > zb else []


def collide(spheres, world):
    """per scene body: max penetration depth (r - dist; contained points count as r + 1 cm)."""
    if not spheres:
        return {}
    C = np.array([s[0] for s in spheres]); Rr = np.array([s[1] for s in spheres])
    lo = C - Rr[:, None]; hi = C + Rr[:, None]; out = {}
    for g in world:
        sel = np.all(hi >= g["lo"], 1) & np.all(lo <= g["hi"], 1)
        if not sel.any():
            continue
        if g.get("pq") is None:
            g["pq"] = __import__("trimesh").proximity.ProximityQuery(g["mesh"])
        _, dist, _ = g["pq"].on_surface(C[sel])
        dep = Rr[sel] - dist
        if g["wt"]:
            ins = g["mesh"].contains(C[sel]); dep = np.where(ins, Rr[sel] + 0.01, dep)
        dmax = float(dep.max())
        if dmax > 0:
            out[g["bname"]] = max(out.get(g["bname"], 0.0), dmax)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--usda", required=True); ap.add_argument("--goal", required=True)
    ap.add_argument("--goal-dir"); ap.add_argument("--out", required=True); ap.add_argument("--sid", default="")
    ap.add_argument("--twin", required=True); ap.add_argument("--k", type=int, default=6); ap.add_argument("--max-check", type=int, default=150)
    a = ap.parse_args(); t0 = time.time(); outd = Path(a.out).parent
    res = {"sid": a.sid, "tool": "place.py", "reach_md5": __import__("hashlib").md5(Path(R.__file__).read_bytes()).hexdigest(),
           "method": "planar x/y/yaw of the whole robot (arms + mount prims), same height; home-pose collision gate; "
                     "shoulder-distance pre-score; top-K (K=6, filled past the released pre-score) full reach v3 runs; keep released pose unless strictly better"}
    base, rec = run_reach(a, np.eye(4), outd / f"reach_{a.sid}_base.json")
    res["before"] = score(base); res["before"]["wall_s"] = base.get("wall_s")
    print("BEFORE", res["before"], flush=True)
    if base.get("verdict") in ("NO_ROBOT", "ROBOT_MISMATCH") or not rec:
        res["verdict"] = "NOT_PLACED"; res["why"] = f"base verdict {base.get('verdict')}, {len(rec)} object states"
        Path(a.out).write_text(json.dumps(res, indent=1)); print("VERDICT", res["verdict"]); return
    st, byname, W, geoms = _CACHE[a.usda]
    rob = _real_fit(byname, W)
    m, d = rob["model"], rob["data"]
    import mujoco
    mujoco.mj_kinematics(m, d)
    sh = {s: (rob["T"] @ np.r_[d.xpos[m.body(f"{s}_link_1").id], 1])[:3] for s in ("left", "right")}
    centers = [p.mean(0) for p in rec]
    c = np.mean(centers, 0); m0 = (sh["left"] + sh["right"]) / 2
    hw = sorted({g["bname"] for g in geoms if is_robot(g) and not ARM_PATH.search(g["body"])})
    res.update(task_centroid=[round(float(x), 3) for x in c], shoulder_mid=[round(float(x), 3) for x in m0], robot_hw_prims=hw,
               n_object_states=len(rec))
    world = [dict(g, lo=g["mesh"].bounds[0], hi=g["mesh"].bounds[1], wt=bool(g["mesh"].is_watertight), pq=None)
             for g in geoms if not is_robot(g) and not g["deform"]]
    big = [g for g in world if (g["hi"][0] - g["lo"][0]) > 2.5 and (g["hi"][1] - g["lo"][1]) > 2.5 and (g["hi"][2] - g["lo"][2]) < 0.3
           and g["hi"][2] < m0[2] - 0.2]
    z_floor = max([float(g["hi"][2]) for g in big], default=0.0); res["z_floor"] = round(z_floor, 3)
    q0 = {s: [rob["q0"][m.joint(f"{s}_joint{i}").qposadr[0]] for i in range(1, 7)] for s in ("left", "right")}
    homes = {"q_released": q0, "q_zero": {s: [0.0] * 6 for s in ("left", "right")}}

    def robot_spheres(delta, home):
        moved = [dict(g, mesh=g["mesh"].copy().apply_transform(delta)) for g in geoms if is_robot(g) and not ARM_PATH.search(g["body"])]
        return arm_spheres(rob, homes[home], delta @ rob["T"]) + hw_points(moved) + column(moved, z_floor)

    baseline = {h: collide(robot_spheres(np.eye(4), h), world) for h in homes}
    res["baseline_contacts_mm"] = {h: {k: round(v * 1000, 1) for k, v in b.items()} for h, b in baseline.items()}
    u0 = np.r_[(c - m0)[:2], 0.0]; d0 = float(np.linalg.norm(u0))
    cands = []
    for dy in DYAW:
        Rc = Rz(dy, c); m1 = (Rc @ np.r_[m0, 1])[:3]
        u = np.r_[(c - m1)[:2], 0.0]; u /= max(np.linalg.norm(u), 1e-9); lat = np.cross([0, 0, 1.0], u)
        for dr in DR:
            if d0 + dr < 0.15:
                continue
            for dl in DL:
                Tt = np.eye(4); Tt[:3, 3] = -u * dr + lat * dl
                D = Tt @ Rc
                shn = {s: (D @ np.r_[p, 1])[:3] for s, p in sh.items()}
                ps = 0.0
                for oc in centers:
                    dist = min(np.linalg.norm(oc - p) for p in shn.values())
                    ps += float(np.clip((D_ZERO - dist) / (D_ZERO - D_FULL), 0, 1))
                cands.append({"dyaw": dy, "dr": dr, "dl": dl, "D": D, "prescore": round(ps, 2)})
    cands.sort(key=lambda x: (-x["prescore"], abs(x["dr"]) + abs(x["dl"]) + abs(x["dyaw"]) / 180))
    res["n_candidates"] = len(cands)
    base_ps = next(x["prescore"] for x in cands if x["dyaw"] == 0 and x["dr"] == 0 and x["dl"] == 0)
    chosen, n_checked, rejected = [], 0, Counter()
    for x in cands:
        if len(chosen) >= a.k:
            break
        if x["dyaw"] == 0 and x["dr"] == 0 and x["dl"] == 0:
            continue
        if n_checked >= a.max_check:
            break  # s621 K fix: no early stop at the released pre-score; fill K diverse collision-free candidates
        if any(abs(x["dyaw"] - y["dyaw"]) < 25 and abs(x["dr"] - y["dr"]) < 0.15 and abs(x["dl"] - y["dl"]) < 0.15 for y in chosen):
            continue
        n_checked += 1; ok_home = None; why = {}
        for h in homes:
            hit = collide(robot_spheres(x["D"], h), world)
            bad = {k: v for k, v in hit.items() if v > baseline[h].get(k, 0.0) + ALLOW}
            if not bad:
                ok_home = h; break
            why[h] = {k: round(v * 1000, 1) for k, v in sorted(bad.items(), key=lambda kv: -kv[1])[:3]}
        if ok_home is None:
            rejected[next(iter(why["q_released"]))] += 1; continue
        x["home"] = ok_home; chosen.append(x)
    res["n_collision_checked"] = n_checked; res["rejected_by_body"] = dict(rejected.most_common(8))
    res["control_prescore"] = base_ps
    tried = []
    best = {"label": "released", "score": res["before"], "D": np.eye(4)}
    for i, x in enumerate(chosen):
        r, _ = run_reach(a, x["D"], outd / f"reach_{a.sid}_c{i}.json")
        s = score(r); s["wall_s"] = r.get("wall_s")
        lab = f"c{i}"
        tried.append({"label": lab, "dyaw_deg": x["dyaw"], "dr_m": x["dr"], "dl_m": x["dl"], "home": x["home"],
                      "prescore": x["prescore"], **s})
        print("CAND", tried[-1], flush=True)
        if (s["reachable"], s["in_order"]) > (best["score"]["reachable"], best["score"]["in_order"]):
            best = {"label": lab, "score": s, "D": x["D"], "x": x}
    res["tried"] = tried
    D = best["D"]
    res["after"] = best["score"]; res["chosen"] = best["label"]
    yaw = math.degrees(math.atan2(D[1, 0], D[0, 0]))
    res["placement_delta"] = {"dx_m": round(float(D[0, 3]), 3), "dy_m": round(float(D[1, 3]), 3), "yaw_deg": round(yaw, 1),
                              "matrix": [[round(float(v), 5) for v in row] for row in D]}
    if "x" in best:
        res["placement_delta"].update(dyaw_about_centroid=best["x"]["dyaw"], dr_m=best["x"]["dr"], dl_m=best["x"]["dl"], home=best["x"]["home"])
        res["new_shoulder_mid"] = [round(float(v), 3) for v in (D @ np.r_[m0, 1])[:3]]
    gain = res["after"]["reachable"] - res["before"]["reachable"]
    res["verdict"] = "IMPROVED" if gain > 0 else ("KEPT_RELEASED" if tried else "NO_FREE_PLACEMENT")
    res["gain_reachable"] = gain; res["wall_s"] = round(time.time() - t0, 1)
    Path(a.out).write_text(json.dumps(res, indent=1))
    print("VERDICT", res["verdict"], f"before {res['before']['reachable']}/{res['before']['n']} after {res['after']['reachable']}/{res['after']['n']}",
          res["placement_delta"], f"{res['wall_s']} s")


if __name__ == "__main__":
    main()
