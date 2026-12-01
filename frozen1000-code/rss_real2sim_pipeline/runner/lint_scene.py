#!/usr/bin/env python3
"""lint_scene.py -- advisory checker for a RoboSimStudio real2sim twin, run by the build agent from its twin folder.

It encodes the failures the delivery gates (Isaac export + rest check, grain check) and the operators keep finding
by hand, and prints each finding with WHAT is wrong, WHICH objects, the MEASURED number and the specific FIX.

    python lint_scene.py                 # in the twin folder: uses the live page (./ctl eval), a few seconds
    python lint_scene.py --build         # no page: builds scene.py itself (slow: minutes for soft scenes)
    python lint_scene.py --static        # no page, no build: scene.py / task.json / physics settings only
    python lint_scene.py --rules lint.json   # re-judge saved facts (threshold tuning)

Writes lint.json (facts + findings) beside scene.py unless --no-write; never changes scene.py, task.json or the
page's state (the page probe only reads). Exit code is always 0: it is advisory.

Rules (thresholds in THRESH; severity error > warn > info; only error/warn need a fix or a REPORT.md note):
  soft_gap            two soft pieces face to face (>= 10 nodes) closer than 0.75 mm as built (error; 0.75-0.9 mm
                      a note; Isaac keeps 1.0 mm between soft pieces); pairs of SuperDex shells are skipped,
                      edge-to-edge touches are a note
  soft_contact_small  flat soft layers stacked (< 4 mm) on VBD with particle_self_contact_radius < 0.9 mm: the settle
                      re-packs them to that distance; error from 4 layers in one pile, warn for 2-3
  soft_contact_large  VBD radius > 2.5 mm with pieces over one another (warn); piles of >= 3 layers held > 2.5 mm
                      apart by a big particle radius (note)
  soft_mesh           zero-area triangles or edges < 0.3 mm (error); edges < 1 mm in >= 5 % of triangles or > 20 %
                      slivers (warn); fewer (note)
  soft_in_rigid       a sponge/foam piece with >= 10 % of its nodes >= 3 mm inside a rigid collider, or a VBD/XPBD
                      sheet with >= 25 % >= 8 mm inside (warn); SuperDex bag shells are skipped
  roll_on_soft        a free body whose colliders are all round (sphere, lying capsule/cylinder) resting on a soft
                      piece (error: the builder settles it into the cloth, Isaac pushes it out and it rolls)
  rigid_in_soft       free bodies starting > 0.5 mm inside the soft piece under them (note)
  tip_edge            a free body (or a joined group / articulated asset as one) standing in contact on a base
                      whose margin is < 3 deg from tipping (COM >= 8 mm up), with nothing within 5 mm to lean on and
                      < 3 mm margin even counting its bottom points within 5 mm (warn; error when already outside)
  floating            a free body > 10 mm above what is under it, touching nothing beside it (warn; 3-10 mm or
                      wedged: note); nothing under it at all (warn)
  rigid_overlap       RoboSimStudio's own overlap rows > 1 mm at the start, joined pairs excluded (error)
  screw_seat          a threaded screw, or a loose one with mated=, whose seat is > 3 mm from any collision
                      geometry of its host (warn)
  soft_on_mujoco      cloth/paper/rod/bag/tape routed to MuJoCo (error)
  mech_no_check       a mechanism with no task.json mechanism_state check (note; was warn, noisy on incidental joins)
  mech_check_unknown  a mechanism_state check naming a mechanism the scene does not define (error)
  mech_commented      a mechanism call commented out in scene.py (warn)
  mech_missing        the task text speaks of screwing/snapping/plugging/sealing/sticking/pressing but the scene
                      has no mechanism (warn)
  screw_loose_no_seat a screw built loose without mated= that the task must seat (warn)
  seal_gap            a seal built closed whose two lips are > 7.5 mm apart at a seal point as built (warn; a bag's two
                      layers are built 2 x its particle_radius apart, which --static uses). Isaac holds each point with
                      a FixedJoint between two 2 g strips at the exported offset and the bag shell pulls them apart:
                      043d8f03 (particle_radius 6 mm, lips 12 mm apart as built, 6-13 mm at export) slipped 7 mm /
                      0.17 rad, and an earlier build of it at 4 mm (8 mm apart) failed its closed seals too; the closed seals
                      of the 8 delivered scenes that passed Isaac were built <= 7 mm apart
  liquid              liquid/dough (MPM particles): not exportable, a visual snapshot in Isaac (warn)
  grains_in_soft      a grain heap whose container is a bag/soft piece (warn)
  soft_rest_offset    a flat soft piece lying exactly at Isaac's 0.5 mm rest offset over a rigid surface (note)
  scene_load          scene.py does not load/build the way the exporter builds it (error); with a live page, scene.py
                      is also loaded fresh here, so a page still serving an older build does not hide the error
  doc_mismatch        REPORT.md/FIDELITY.md give a material value (tri_ke, density, ...) that scene.py does not use (warn)
  rigid_on_soft_tall  a tall, narrow rigid thing stands only on a soft piece (liner, mat, cloth) (warn)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

THRESH = {
    "isaac_soft_sep_mm": 1.0,       # Isaac: two soft pieces rest restOffset_a + restOffset_b = 2 x 0.5 mm apart
    "soft_gap_mm": 0.9,             # flag a face-to-face soft-soft gap below this (as built)
    "soft_gap_minor_mm": 0.75,      # below this a soft_gap is an error, else a note
    "face_min_points": 10,          # a tight soft pair is face to face with this many nodes < 1 mm apart vertically
                                    # (crumpled tissues touching at 3 nodes passed; failing stacks had 12..2900)
    "skip_superdex_shells": 1,      # 1: pairs of SuperDex surface pieces are not judged by soft_gap (they passed)
    "stack_near_mm": 4.0,           # soft layers this close (and over one another) count as stacked
    "layer_max_z_mm": 12.0,         # a soft piece taller than this is not a layer of a stack (crumpled, rolled)
    "vbd_radius_min_mm": 0.9,       # VBD particle_self_contact_radius below this packs stacked layers too tight
    "stack_min_layers": 4,          # soft_contact_small is an error from this many layers in one pile (warn below)
    "fix_radius_mm": 1.1,           # the fix: radius ~1.1 mm, margin ~1.5x
    "soft_radius_max_mm": 2.5,      # a soft contact distance above this keeps layers apart that Isaac lets collapse
    "pile_min_points": 50,          # layers of a pile overlap face to face over this many nodes (within reach)
    "rest_offset_lo_mm": 0.45,      # a flat soft piece this close to a rigid surface sits at Isaac's 0.5 mm rest
    "rest_offset_hi_mm": 0.55,      # offset exactly and may never move there ("not simulated")
    "mesh_min_edge_mm": 1.0,
    "mesh_zero_area_m2": 1e-10,
    "mesh_sliver_q": 0.1,           # triangle quality 4 sqrt(3) A / sum(l^2): 1 equilateral, 0 degenerate
    "mesh_sliver_share": 0.02,      # noted
    "mesh_sliver_share_warn": 0.2,  # warned (a 6.7 % sliver cloth passed Isaac; zero-area / sub-0.3 mm edges did not)
    "mesh_short_share": 0.05,       # share of triangles with an edge < 1 mm that makes it a warning
    "soft_in_rigid_mm": 3.0,        # a sponge/foam piece with >= 10 % of its nodes this deep inside a rigid collider
    "soft_in_rigid_deep_mm": 8.0,   # a VBD/XPBD sheet with >= 25 % of its nodes this deep
    "rigid_in_soft_mm": 0.5,
    "soft_tall_com_mm": 15.0,       # rigid_on_soft_tall: COM this high over a soft-only support ...
    "soft_tall_ratio": 1.0,         # ... and COM height / sqrt(contact area) at least this (narrow and tall)
    "doc_rel_tol": 0.02,            # doc_mismatch: values within 2 % match
    "tip_deg": 3.0,
    "tip_margin5_mm": 3.0,          # ... unless the bottom points within 5 mm give it this much margin
    "tip_min_com_h_mm": 8.0,        # ignore flat things (COM this low over the support cannot tip far)
    "float_gap_mm": 3.0,            # a free body this far above what is under it starts in the air (note)
    "float_warn_mm": 10.0,          # ... and this far is a warning (the rest bar is 20 mm of drift)
    "rigid_overlap_mm": 1.0,
    "screw_seat_gap_mm": 3.0,
    "seal_gap_mm": 7.5,             # a closed seal's lips (node centroids per point) this far apart as built: warn
    "seal_gap_static_mm": 7.5,      # --static: 2 x the bag's particle_radius (the as-built layer gap) above this
}

MECH_KINDS = ("snap", "join", "screw", "seal", "stick", "plug", "button", "switch")
SOFT_DOMAINS = {"cloth", "paper", "bag", "tape", "rod", "soft", "brush"}

# ============================================================================================ probe (runs in the page)
# >>> probe
def _rsslint_probe(sim, scene, want_geometry=True):
    """Facts about the built scene, as plain JSON-able data. Read-only: nothing is stepped, set or reset."""
    import time as _t

    import numpy as np

    t0 = _t.time()
    out = {"version": 1, "errors": []}
    m = sim.model

    def err(where, e):
        out["errors"].append(f"{where}: {type(e).__name__}: {e}"[:300])

    # ---- specs, arrangement, islands, mechanisms
    specs = {}
    for s in getattr(scene, "_specs", []) or []:
        name = getattr(s, "name", None)
        if not name:
            continue
        mat = getattr(s, "material", None)
        d = {"cls": type(s).__name__, "entity": str(getattr(s, "entity", "") or ""),
             "mat_cls": type(mat).__name__ if mat is not None else ""}
        sim_req = getattr(s, "sim", None)
        dom = getattr(sim_req, "domain", None) if sim_req is not None else None
        d["domain"] = dom
        if mat is not None:
            for k in ("particle_radius", "thickness", "contact_padding", "contact_threshold", "cord_radius"):
                v = getattr(mat, k, None)
                if isinstance(v, (int, float)):
                    d[k] = float(v)
        for k in ("state", "initial_state", "a", "b", "type", "containers", "on"):
            v = getattr(s, k, None)
            if isinstance(v, (str, int, float)) or (isinstance(v, tuple) and all(isinstance(x, str) for x in v)):
                d[k] = v
        if getattr(s, "mated", None) is not None:
            d["mated"] = True
        specs[name] = d
    out["specs"] = specs
    arr = getattr(scene, "physics", None)
    try:
        out["arrangement"] = {
            "substeps": getattr(arr, "substeps", None),
            "backends": [[dom, b.solver, {k: (v if isinstance(v, (int, float, str, bool)) else repr(v))
                                          for k, v in (b.params or ())}, b.substeps] for dom, b in arr.backends],
        }
    except Exception as e:  # noqa: BLE001
        err("arrangement", e)
    try:
        prog = sim.pipeline.program
        isl = []
        for i in prog.islands:
            b = i.backend
            isl.append({"name": i.name, "solver": getattr(b, "solver", None),
                        "params": {k: (v if isinstance(v, (int, float, str, bool)) else repr(v))
                                   for k, v in (getattr(b, "params", None) or ())},
                        "nodes": [[n.name, n.domain] for n in i.nodes]})
        out["islands"] = isl
    except Exception as e:  # noqa: BLE001
        err("islands", e)
    mechs = []
    _mc = getattr(getattr(sim, "scene", None), "mechanisms", None)
    _items = getattr(_mc, "items", None)
    for mm in (list(_items.values()) if isinstance(_items, dict) else list(_mc or [])):
        sp = getattr(mm, "spec", None)
        try:
            mechs.append({"name": sp.name, "type": sp.type, "a": sp.a, "b": sp.b, "state": sp.initial_state,
                          "mated": sp.mated is not None, "body_a": int(getattr(mm, "body_a", -1)),
                          "body_b": int(getattr(mm, "body_b", -1)),
                          "rel_pose": [float(x) for x in np.asarray(getattr(mm, "rel_pose", np.zeros(7))).reshape(-1)[:7]]})
        except Exception as e:  # noqa: BLE001
            err("mechanism", e)
            continue
        # a seal: how far apart its two lips are at each point, as built (Isaac joins two strips at that offset)
        try:
            pts = list(getattr(mm, "points", None) or [])
            if sp.type == "seal" and pts and getattr(m, "particle_count", 0):
                _pq = m.particle_q.numpy()
                mechs[-1]["seal_gap_mm"] = [round(float(np.linalg.norm(
                    _pq[np.asarray(pt.a_nodes, int)].mean(0) - _pq[np.asarray(pt.b_nodes, int)].mean(0))) * 1000, 2)
                    for pt in pts]
                mechs[-1]["seal_joined"] = bool(getattr(pts[0], "joined", sp.initial_state == sp.states[0]))
        except Exception as e:  # noqa: BLE001
            err("seal_gap", e)
    out["mechanisms"] = mechs
    if not want_geometry:
        out["seconds"] = round(_t.time() - t0, 2)
        return out

    # ---- geometry helpers
    def qrot(q, v):  # q xyzw, v [...,3]
        q = np.asarray(q, float)
        u, w = q[:3], q[3]
        v = np.asarray(v, float)
        t = 2.0 * np.cross(u, v)
        return v + w * t + np.cross(u, t)

    def xform(p, v):
        return qrot(p[3:7], v) + np.asarray(p[:3], float)

    def compose(a, b):
        a = np.asarray(a, float); b = np.asarray(b, float)
        pos = qrot(a[3:7], b[:3]) + a[:3]
        x1, y1, z1, w1 = a[3:7]; x2, y2, z2, w2 = b[3:7]
        q = np.array([w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
                      w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2])
        return np.concatenate([pos, q])

    try:
        import newton
        from scipy.spatial import ConvexHull, cKDTree
    except Exception as e:  # noqa: BLE001
        err("imports", e)
        return out
    G = newton.GeoType
    collide = int(newton.ShapeFlags.COLLIDE_SHAPES)
    n_shapes = int(m.shape_count)
    stype = m.shape_type.numpy() if n_shapes else np.zeros(0, int)
    sflags = m.shape_flags.numpy() if n_shapes else np.zeros(0, int)
    sbody = m.shape_body.numpy() if n_shapes else np.zeros(0, int)
    sscale = m.shape_scale.numpy() if n_shapes else np.zeros((0, 3))
    sxf = m.shape_transform.numpy() if n_shapes else np.zeros((0, 7))
    ssrc = list(getattr(m, "shape_source", None) if getattr(m, "shape_source", None) is not None else [None] * n_shapes)
    body_q = m.body_q.numpy() if m.body_count else np.zeros((0, 7))  # as built
    if m.body_count:
        # articulation links: model.body_q is not forward-kinematics-evaluated; do it on a scratch state (the
        # sim's own state is not touched)
        try:
            _st = m.state()
            newton.eval_fk(m, m.joint_q, m.joint_qd, _st)
            _bq = _st.body_q.numpy()
            if np.isfinite(_bq).all():
                body_q = _bq
        except Exception as e:  # noqa: BLE001
            err("eval_fk", e)
    body_com = m.body_com.numpy() if m.body_count else np.zeros((0, 3))
    body_mass = m.body_mass.numpy() if m.body_count else np.zeros(0)
    pq = m.particle_q.numpy() if getattr(m, "particle_count", 0) else np.zeros((0, 3))  # as built (after build settle)

    # who owns what
    h = sim.handles
    body_owner, shape_owner, static_names = {}, {}, set()
    for name, oh in list((getattr(h, "objects", None) or {}).items()):
        for b in tuple(int(x) for x in (getattr(oh, "bodies", None) if getattr(oh, "bodies", None) is not None else ())) or ((getattr(oh, "body", -1),) if getattr(oh, "body", -1) >= 0 else ()):
            body_owner[int(b)] = name
        for s in np.asarray(getattr(oh, "shapes", None) if getattr(oh, "shapes", None) is not None else [], int).reshape(-1):
            shape_owner[int(s)] = name
    for name, oh in list((getattr(h, "statics", None) or {}).items()):
        static_names.add(name)
        for s in np.asarray(getattr(oh, "shapes", None) if getattr(oh, "shapes", None) is not None else [], int).reshape(-1):
            shape_owner[int(s)] = name
    robot_shapes = set()
    try:
        robot_shapes = {int(s) for s in np.asarray(getattr(h, "robot_shapes", None) if getattr(h, "robot_shapes", None) is not None else [], int).reshape(-1)}
    except Exception:  # noqa: BLE001
        pass
    blabel = list(getattr(m, "body_label", None) if getattr(m, "body_label", None) is not None else [])

    def body_name(b):
        if b < 0:
            return "world"
        return body_owner.get(b) or (blabel[b] if b < len(blabel) else f"body{b}")

    # free bodies: the child of a FREE joint
    jt = m.joint_type.numpy() if m.joint_count else np.zeros(0, int)
    jc = m.joint_child.numpy() if m.joint_count else np.zeros(0, int)
    free = {int(c) for t, c in zip(jt, jc) if int(t) == int(newton.JointType.FREE)}

    # shape -> local triangle soup (convex primitives through their hull)
    def prim_points(t, sc):
        r = float(sc[0])
        if t == int(G.BOX):
            g = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
            return g * np.asarray(sc[:3], float)
        if t in (int(G.SPHERE), int(G.ELLIPSOID)):
            th, ph = np.meshgrid(np.linspace(0, np.pi, 9), np.linspace(0, 2 * np.pi, 16, endpoint=False))
            p = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1).reshape(-1, 3)
            return p * (np.asarray(sc[:3], float) if t == int(G.ELLIPSOID) else r)
        if t in (int(G.CAPSULE), int(G.CYLINDER), int(G.CONE)):
            hh = float(sc[1])
            ang = np.linspace(0, 2 * np.pi, 16, endpoint=False)
            ring = np.stack([np.cos(ang), np.sin(ang), np.zeros_like(ang)], -1)
            if t == int(G.CYLINDER):
                return np.concatenate([ring * r + [0, 0, hh], ring * r - [0, 0, hh]])
            if t == int(G.CONE):
                return np.concatenate([ring * r - [0, 0, hh], [[0, 0, hh]]])
            pts = [ring * r + [0, 0, hh], ring * r - [0, 0, hh]]
            for a in (np.pi / 6, np.pi / 3):
                pts += [ring * r * np.cos(a) + [0, 0, hh + r * np.sin(a)], ring * r * np.cos(a) - [0, 0, hh + r * np.sin(a)]]
            pts += [[[0, 0, hh + r]], [[0, 0, -hh - r]]]
            return np.concatenate(pts)
        return None

    def shape_local_tris(s):
        t = int(stype[s])
        sc = sscale[s]
        if t in (int(G.MESH), int(G.CONVEX_MESH)):
            src = ssrc[s] if s < len(ssrc) else None
            if src is None:
                return None, None
            v = np.asarray(src.vertices, float) * np.asarray(sc, float)
            idx = np.asarray(src.indices, int).reshape(-1, 3) if getattr(src, "indices", None) is not None else None
            # a free body's mesh collides as its convex hull (MuJoCo, and the Isaac export's convexHull approximation)
            if idx is None or not len(idx) or t == int(G.CONVEX_MESH) or int(sbody[s]) >= 0:
                try:
                    idx = ConvexHull(v).simplices
                except Exception:  # noqa: BLE001
                    return v, np.zeros((0, 3), int)
            return v, idx
        p = prim_points(t, sc)
        if p is None:
            return None, None
        try:
            return p, ConvexHull(p).simplices
        except Exception:  # noqa: BLE001
            return p, np.zeros((0, 3), int)

    # world geometry of every colliding shape
    shape_world = {}  # s -> (verts world, tris)
    plane_z = []
    for s in range(n_shapes):
        if not int(sflags[s]) & collide:
            continue
        t = int(stype[s])
        b = int(sbody[s])
        pose = compose(body_q[b], sxf[s]) if b >= 0 else np.asarray(sxf[s], float)
        if t == int(G.PLANE):
            plane_z.append((float(pose[2]), s))
            continue
        v, idx = shape_local_tris(s)
        if v is None:
            continue
        shape_world[s] = (xform(pose, v), idx)

    # soft pieces
    soft = []
    dh = getattr(h, "deformables", None) or {}
    island_of = {}
    for i in out.get("islands", []):
        for nm, dom in i["nodes"]:
            island_of[nm] = i
    tets_all = None
    try:
        tets_all = m.tet_indices.numpy().reshape(-1, 4) if getattr(m, "tet_count", 0) else None
    except Exception:  # noqa: BLE001
        tets_all = None
    tri_all = []
    for name, dhd in dh.items():
        parts = np.asarray(getattr(dhd, "particles", []), np.int64).reshape(-1)
        if not len(parts):
            continue
        tris = np.asarray(getattr(dhd, "triangles", []), np.int64).reshape(-1, 3)
        sp = specs.get(name, {})
        kind = "surface"
        if float(getattr(dhd, "point_radius", 0) or 0) > 0 or getattr(dhd, "surface", None) is not None:
            kind = "particles"
        elif float(getattr(dhd, "tube_radius", 0) or 0) > 0 or "Rod" in sp.get("cls", ""):
            kind = "rope"
        elif "Soft" in sp.get("cls", "") or "Sponge" in sp.get("cls", ""):
            kind = "volume"
        if tris.size and tris.max() < len(parts) and tris.min() >= 0 and not np.isin(tris, parts).all():
            tris = parts[tris]  # local indices
        isl = island_of.get(name) or {}
        prm = isl.get("params", {})
        d = {"name": name, "kind": kind, "cls": sp.get("cls"), "domain": sp.get("domain") or next(
            (dom for nm, dom in isl.get("nodes", []) if nm == name), None),
             "solver": isl.get("solver"), "island": isl.get("name"), "n_pts": int(len(parts)),
             "n_tris": int(len(tris)), "particle_radius_mm": round(1000 * float(sp.get("particle_radius", 0) or 0), 3)}
        if isl.get("solver") == "vbd":
            r = prm.get("particle_self_contact_radius")
            d["vbd_radius_mm"] = round(1000 * float(r), 3) if isinstance(r, (int, float)) else None
            mg = prm.get("particle_self_contact_margin")
            d["vbd_margin_mm"] = round(1000 * float(mg), 3) if isinstance(mg, (int, float)) else None
        if isl.get("solver") == "superdex":
            mp = prm.get("mirror_padding")
            d["mirror_padding_mm"] = round(1000 * float(mp), 3) if isinstance(mp, (int, float)) else None
        if len(parts):
            p = pq[parts]
            d["z_range_mm"] = [round(1000 * float(p[:, 2].min()), 2), round(1000 * float(p[:, 2].max()), 2)]
            d["bbox"] = [[round(float(x), 4) for x in p.min(0)], [round(float(x), 4) for x in p.max(0)]]
            d["finite"] = bool(np.isfinite(p).all())
        if tris.size and kind in ("surface", "volume"):
            a, b, c = pq[tris[:, 0]], pq[tris[:, 1]], pq[tris[:, 2]]
            e = np.stack([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)], 1)
            area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
            q = 4 * np.sqrt(3) * area / np.maximum((e ** 2).sum(1), 1e-20)
            # judge the rest shape too: a crumpled settle makes good triangles look bad in 3D
            d["min_edge_mm"] = round(1000 * float(e.min()), 3)
            d["median_edge_mm"] = round(1000 * float(np.median(e)), 3)
            d["n_zero_area"] = int((area < 1e-10).sum())
            d["sliver_share"] = round(float((q < 0.1).mean()), 4)
            d["min_q"] = round(float(q.min()), 4)
            d["n_short_edges"] = int((e.min(1) < 1e-3).sum())
            tri_all.append((name, tris))
        elif kind == "volume" and tets_all is not None:
            mine = np.zeros(len(pq), bool); mine[parts] = True
            tt = tets_all[mine[tets_all].all(1)]
            if len(tt):
                ed = np.concatenate([np.linalg.norm(pq[tt[:, i]] - pq[tt[:, j]], axis=1)
                                     for i, j in ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))])
                d["min_edge_mm"] = round(1000 * float(ed.min()), 3)
                d["median_edge_mm"] = round(1000 * float(np.median(ed)), 3)
        soft.append(d)
    out["soft"] = soft

    # ---- soft-soft gaps (point -> triangle, both ways), as built
    def pt_tri_dist(p, a, b, c):
        """Distance from points p[k] to triangles (a[k], b[k], c[k]) (Ericson, vectorized)."""
        ab, ac, ap = b - a, c - a, p - a
        d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
        bp = p - b
        d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
        cp = p - c
        d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
        va = d3 * d6 - d5 * d4
        vb = d5 * d2 - d1 * d6
        vc = d1 * d4 - d3 * d2
        denom = np.where(np.abs(va + vb + vc) < 1e-30, 1e-30, va + vb + vc)
        v = vb / denom
        w = vc / denom
        res = a + ab * v[:, None] + ac * w[:, None]
        # regions
        m1 = (d1 <= 0) & (d2 <= 0); res[m1] = a[m1]
        m2 = (d3 >= 0) & (d4 <= d3); res[m2] = b[m2]
        m3 = (d6 >= 0) & (d5 <= d6); res[m3] = c[m3]
        m4 = (vc <= 0) & (d1 >= 0) & (d3 <= 0) & ~(m1 | m2 | m3)
        t = d1 / np.where(np.abs(d1 - d3) < 1e-30, 1e-30, d1 - d3)
        res[m4] = (a + ab * t[:, None])[m4]
        m5 = (vb <= 0) & (d2 >= 0) & (d6 <= 0) & ~(m1 | m2 | m3 | m4)
        t = d2 / np.where(np.abs(d2 - d6) < 1e-30, 1e-30, d2 - d6)
        res[m5] = (a + ac * t[:, None])[m5]
        m6 = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0) & ~(m1 | m2 | m3 | m4 | m5)
        t = (d4 - d3) / np.where(np.abs((d4 - d3) + (d5 - d6)) < 1e-30, 1e-30, (d4 - d3) + (d5 - d6))
        res[m6] = (b + (c - b) * t[:, None])[m6]
        return np.linalg.norm(p - res, axis=1), p - res

    pairs = {}
    # look as far as the largest soft contact distance reaches (a 9 mm VBD radius keeps layers 9 mm apart)
    _rmax = max([float(x.get("vbd_radius_mm") or 0) for x in soft] + [0.0]) / 1000.0
    near = float(min(max(0.005, 2 * _rmax + 0.001), 0.025))
    if len(tri_all) >= 2:
        owner = np.full(len(pq), -1, np.int64)
        for k, (name, tris) in enumerate(tri_all):
            owner[np.unique(tris)] = k
        T = np.concatenate([t for _, t in tri_all])
        To = np.concatenate([np.full(len(t), k) for k, (_, t) in enumerate(tri_all)])
        cen = pq[T].mean(1)
        rad = np.linalg.norm(pq[T] - cen[:, None, :], axis=2).max(1)
        tree = cKDTree(cen)
        pts = np.unique(T)
        rmax = float(rad.max()) + near
        # only points that have another piece's triangle centre within reach
        for lo in range(0, len(pts), 20000):
            P = pts[lo:lo + 20000]
            cand = tree.query_ball_point(pq[P], rmax)
            pi, ti = [], []
            for k, c in enumerate(cand):
                if c:
                    c = np.asarray(c)
                    c = c[To[c] != owner[P[k]]]
                    if len(c):
                        pi.append(np.full(len(c), P[k])); ti.append(c)
            if not pi:
                continue
            pi = np.concatenate(pi); ti = np.concatenate(ti)
            keep = np.linalg.norm(pq[pi] - cen[ti], axis=1) <= rad[ti] + near
            pi, ti = pi[keep], ti[keep]
            if not len(pi):
                continue
            dd, dv = pt_tri_dist(pq[pi], pq[T[ti, 0]], pq[T[ti, 1]], pq[T[ti, 2]])
            # face to face (one layer over another) rather than edge to edge: the separation is mostly vertical
            vert = np.abs(dv[:, 2]) >= 0.7 * np.maximum(dd, 1e-12)
            oa, ob = owner[pi], To[ti]
            for x, y, dist, vv in zip(oa, ob, dd, vert):
                key = (min(x, y), max(x, y))
                cur = pairs.get(key)
                if cur is None:
                    pairs[key] = [float(dist), 0, 0, 0]
                    cur = pairs[key]
                elif dist < cur[0]:
                    cur[0] = float(dist)
                if dist < 1e-3:
                    cur[1] += 1
                    cur[2] += int(vv)
                if dist < near:
                    cur[3] += int(vv)
    out["soft_pairs"] = sorted(
        [{"a": tri_all[a][0], "b": tri_all[b][0], "gap_mm": round(1000 * g, 3), "n_close": n, "n_close_vertical": nv,
          "n_near_vertical": nn} for (a, b), (g, n, nv, nn) in pairs.items() if g < near], key=lambda r: r["gap_mm"])[:400]

    # ---- support queries: highest surface under points (rigid colliders + soft triangles)
    tri_w, tri_owner = [], []  # owner: ("shape", s) as code s>=0, soft k -> -(k+2)
    for s, (v, idx) in shape_world.items():
        if len(idx):
            tri_w.append(v[idx]); tri_owner.append(np.full(len(idx), s))
    for k, (name, tris) in enumerate(tri_all):
        tri_w.append(pq[tris]); tri_owner.append(np.full(len(tris), -(k + 2)))
    if tri_w:
        TW = np.concatenate(tri_w); TO = np.concatenate(tri_owner)
    else:
        TW = np.zeros((0, 3, 3)); TO = np.zeros(0, int)
    lo_xy = TW[:, :, :2].min(1); hi_xy = TW[:, :, :2].max(1)
    big = ((hi_xy - lo_xy).max(1) > 0.05) if len(TW) else np.zeros(0, bool)
    big_idx = np.flatnonzero(big)
    small_idx = np.flatnonzero(~big)
    stree = cKDTree(((lo_xy + hi_xy) / 2)[small_idx]) if len(small_idx) else None

    def surfaces_below(xy, exclude_owner):
        """[(z, owner)] of every triangle above/below xy (vertical line through it), not owned by exclude_owner."""
        cand = list(big_idx)
        if stree is not None:
            cand += list(small_idx[stree.query_ball_point(xy, 0.0355)])
        if not cand:
            return np.zeros(0), np.zeros(0, int)
        cand = np.asarray(cand)
        cand = cand[~np.isin(TO[cand], list(exclude_owner))]
        inb = (lo_xy[cand] <= xy + 1e-9).all(1) & (hi_xy[cand] >= xy - 1e-9).all(1)
        cand = cand[inb]
        if not len(cand):
            return np.zeros(0), np.zeros(0, int)
        A, B, C = TW[cand, 0], TW[cand, 1], TW[cand, 2]
        v0, v1 = (B - A)[:, :2], (C - A)[:, :2]
        v2 = xy - A[:, :2]
        den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
        ok = np.abs(den) > 1e-14
        den = np.where(ok, den, 1.0)
        u = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / den
        w = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / den
        inside = ok & (u >= -1e-9) & (w >= -1e-9) & (u + w <= 1 + 1e-9)
        z = A[:, 2] + u * (B - A)[:, 2] + w * (C - A)[:, 2]
        return z[inside], TO[cand][inside]

    def owner_label(o):
        o = int(o)
        if o <= -2:
            return tri_all[-o - 2][0], "soft"
        b = int(sbody[o])
        if o in robot_shapes:
            return "robot", "robot"
        if b < 0:
            return shape_owner.get(o, f"static shape {o}"), "static"
        return body_name(b), ("free" if b in free else "rigid")

    # bodies joined by a holding mechanism move as one: analyse the union; one held to the world or a static part
    # (or a link of an articulation) is anchored and not analysed
    parent = {}

    def find(x):
        while parent.get(x, x) != x:
            x = parent[x]
        return x

    anchored, held = set(), {}
    for mm in mechs:
        if mm["state"] in ("snapped", "joined", "seated", "threaded", "plugged", "stuck", "closed", "pressed",
                           "released", "on", "off"):
            a_, b_ = mm["body_a"], mm["body_b"]
            for b in (a_, b_):
                if b >= 0:
                    held[b] = mm["name"]
            if a_ in free and b_ in free:
                parent[find(a_)] = find(b_)
            else:
                for b in (a_, b_):
                    if b >= 0:
                        anchored.add(b)
    # an articulated asset (a free base with jointed links: a cot on its legs, a box with its lid) is one group too
    jp = m.joint_parent.numpy() if m.joint_count else np.zeros(0, int)
    for t, pa, ch in zip(jt, jp, jc):
        if int(t) != int(newton.JointType.FREE) and int(pa) >= 0 and int(ch) >= 0:
            parent[find(int(ch))] = find(int(pa))
    groups = {}
    for b in range(int(m.body_count)):
        groups.setdefault(find(b), []).append(b)
    groups = {r: mem for r, mem in groups.items() if any(bb in free for bb in mem)}
    anchored_roots = {find(b) for b in anchored}

    # all colliding sample points per other shape, for "lateral neighbour" tests
    allpts, allown = [], []
    for s, (v, idx) in shape_world.items():
        pts_s = v if not len(idx) else np.concatenate([v, v[idx].mean(1)])
        allpts.append(pts_s); allown.append(np.full(len(pts_s), s))
    allpts = np.concatenate(allpts) if allpts else np.zeros((0, 3))
    ptree = cKDTree(allpts) if len(allpts) else None
    allown = np.concatenate(allown) if allown else np.zeros(0, int)

    bodies = []
    shapes_of = {}
    for s in shape_world:
        shapes_of.setdefault(int(sbody[s]), []).append(s)
    for root, members in groups.items():
        if root in anchored_roots or any(bb < 0 or bb >= len(body_q) for bb in members):
            continue
        ss = [s for bb in members for s in shapes_of.get(bb, [])]
        if not ss or any(s in robot_shapes for s in ss):
            continue
        V = np.concatenate([shape_world[s][0] for s in ss])
        if not np.isfinite(V).all():
            continue
        ms = np.array([max(float(body_mass[bb]), 1e-9) for bb in members])
        com = sum(w * xform(body_q[bb], body_com[bb]) for w, bb in zip(ms, members)) / ms.sum()
        zmin = float(V[:, 2].min())
        types = sorted({str(G(int(stype[s])).name) for s in ss})
        b = members[0]
        nm_ = list(dict.fromkeys(body_name(bb) for bb in members))
        rec = {"name": " + ".join(nm_[:4]) + (f" (+{len(nm_) - 4})" if len(nm_) > 4 else ""), "body": int(b), "mass": round(float(ms.sum()), 5),
               "shape_types": types, "held_by": " + ".join(sorted({held[bb] for bb in members if bb in held})) or None,
               "group": len(nm_) > 1, "lowest_z": round(zmin, 5), "com": [round(float(x), 5) for x in com],
               "size_mm": [round(1000 * float(x), 1) for x in (V.max(0) - V.min(0))]}
        names_here = set(nm_)
        # round shapes lying down: every collision shape a sphere, or a capsule/cylinder with a horizontal axis
        rnd = True
        for s in ss:
            t = int(stype[s])
            if t == int(G.SPHERE):
                continue
            if t in (int(G.CAPSULE), int(G.CYLINDER)):
                ax = qrot(compose(body_q[b], sxf[s])[3:7], [0, 0, 1])
                if abs(ax[2]) < 0.35:
                    continue
            rnd = False
        rec["round"] = bool(rnd)
        excl = set(ss) | {-(k + 2) for k, (nm_, _) in enumerate(tri_all) if nm_ in names_here}
        # inside a soft piece (a product in its bag): soft surface both just above and just below it
        zc, oc = surfaces_below(com[:2], excl)
        zmax = float(V[:, 2].max())
        above = {int(o) for z_, o in zip(zc, oc) if o <= -2 and zmax - 0.002 <= z_ <= zmax + 0.03}
        below = {int(o) for z_, o in zip(zc, oc) if o <= -2 and zmin - 0.03 <= z_ <= zmin + 0.004}
        if above and below:
            rec["in_soft"] = tri_all[-min(above & below or above) - 2][0]
        # bottom vertices (within 5 mm of the lowest), each with the surface under it
        low = V[V[:, 2] <= zmin + 0.005]
        if len(low) > 64:  # the 16 lowest and 48 spread over the rest (a big scene has thousands of bodies)
            o_ = np.argsort(low[:, 2])
            rest_ = o_[16:]
            low = low[np.concatenate([o_[:16], rest_[np.linspace(0, len(rest_) - 1, 48).astype(int)]])]
        gaps, owners = [], []
        for p in low:
            z, o = surfaces_below(p[:2], excl)
            sel = z <= p[2] + 0.004  # a surface up to 4 mm above the point: it starts inside that thing
            for pz, _ in plane_z:
                z = np.append(z, pz); o = np.append(o, -1)
                sel = np.append(sel, pz <= p[2] + 0.004)
            if sel.any():
                k = int(np.argmax(np.where(sel, z, -np.inf)))
                gaps.append(p[2] - z[k]); owners.append(int(o[k]))
            else:
                gaps.append(np.inf); owners.append(-99)
        gaps = np.asarray(gaps)
        if np.isfinite(gaps).any():
            gmin = float(gaps.min())
            touch = gaps <= gmin + 0.0012
            sup_owner = owners[int(np.argmin(gaps))]
            lab, knd = owner_label(sup_owner) if (sup_owner >= 0 or sup_owner <= -2) else ("floor plane", "static")
            rec["support"] = {"on": lab, "kind": knd, "gap_mm": round(1000 * gmin, 2)}
            kinds = {owner_label(o)[1] if (o >= 0 or o <= -2) else "static" for o, t in zip(owners, touch) if t}
            rec["support"]["kinds"] = sorted(kinds)
            cp = low[touch][:, :2]
            area = 0.0
            margin = None
            if len(cp) >= 3:
                try:
                    hull = ConvexHull(cp)
                    area = float(hull.volume)
                    if area > 1e-7:
                        eq = hull.equations  # n.x + d <= 0 inside
                        margin = float(-(eq[:, :2] @ com[:2] + eq[:, 2]).max())
                except Exception:  # noqa: BLE001
                    pass
            if margin is None:  # a line or a point: the distance of the COM from it, as a negative margin
                if len(cp) >= 2:
                    a0 = cp[np.argmax(np.linalg.norm(cp - cp[0], axis=1))]
                    a1 = cp[np.argmax(np.linalg.norm(cp - a0, axis=1))]
                    dvec = a1 - a0
                    L = np.linalg.norm(dvec)
                    if L > 1e-6:
                        n = np.array([-dvec[1], dvec[0]]) / L
                        margin = -abs(float((com[:2] - a0) @ n))
                    else:
                        margin = -float(np.linalg.norm(com[:2] - a0))
                else:
                    margin = -float(np.linalg.norm(com[:2] - cp[0])) if len(cp) else None
            # the same with every bottom point within 5 mm of touching: a body that rocks a degree onto another of
            # its own points (a brush onto its handle) is not tipping over
            m5 = None
            cp5 = low[gaps <= gmin + 0.005][:, :2]
            if len(cp5) >= 3:
                try:
                    h5 = ConvexHull(cp5)
                    if h5.volume > 1e-7:
                        m5 = float(-(h5.equations[:, :2] @ com[:2] + h5.equations[:, 2]).max())
                except Exception:  # noqa: BLE001
                    pass
            rec["support"]["margin5_mm"] = None if m5 is None else round(1000 * m5, 2)
            sup_z = float((low[touch][:, 2]).mean())
            hcom = float(com[2] - sup_z)
            rec["support"].update({"contact_area_mm2": round(area * 1e6, 2),
                                   "margin_mm": None if margin is None else round(1000 * margin, 2),
                                   "com_h_mm": round(1000 * hcom, 2),
                                   "tip_deg": None if margin is None or hcom <= 1e-6 else round(
                                       float(np.degrees(np.arctan2(margin, hcom))), 2)})
            # penetration into a soft piece it lies on (touching points only)
            soft_under = [g for g, o, t in zip(gaps, owners, touch) if o <= -2 and t]
            if soft_under:
                rec["support"]["into_soft_mm"] = round(-1000 * float(min(soft_under)), 2)
        else:
            rec["support"] = {"on": "nothing", "kind": "none", "gap_mm": None}
        # lateral neighbours: other colliders within reach (5 mm) of this body's points above its base: it can lean on them
        if ptree is not None:
            up = V[V[:, 2] > zmin + 0.003]
            if len(up):
                if len(up) > 400:
                    up = up[np.random.default_rng(1).choice(len(up), 400, replace=False)]
                hits = ptree.query_ball_point(up, 0.005)
                nb, tc = set(), set()
                for pt_, hh in zip(up, hits):
                    for j in hh:
                        s2 = int(allown[j])
                        if s2 not in excl and allpts[j, 2] > zmin + 0.002:  # beside it, not the floor under it
                            nm2 = owner_label(s2)[0]
                            nb.add(nm2)
                            if np.linalg.norm(allpts[j] - pt_) <= 0.0015:
                                tc.add(nm2)
                rec["leans_on"] = sorted(nb - names_here)[:8]   # within 5 mm beside it: it can lean on them
                rec["touches"] = sorted(tc - names_here)[:8]    # within 1.5 mm: held there (in a hole, against a wall)
        bodies.append(rec)
    out["bodies"] = bodies
    # soft pieces lying flat at exactly Isaac's soft rest offset above a rigid surface never move there ("not simulated")
    for k, (name, tris) in enumerate(tri_all):
        idx = np.unique(tris)
        P = pq[idx]
        if len(P) > 60:
            P = P[np.random.default_rng(2).choice(len(P), 60, replace=False)]
        g = []
        for p in P:
            z, o = surfaces_below(p[:2], {-(k + 2)})
            sel = (z <= p[2] + 1e-4) & (o >= 0)
            if sel.any():
                g.append(p[2] - z[sel].max())
        rec_s = next((x for x in soft if x["name"] == name), None)
        if rec_s is not None and g:
            g = np.asarray(g)
            rec_s["rigid_gap_mm"] = [round(1000 * float(g.min()), 3), round(1000 * float(np.median(g)), 3),
                                     round(1000 * float(g.max()), 3)]
            rec_s["on_rigid_share"] = round(float(len(g)) / len(P), 3)

    # ---- soft pieces starting inside a rigid collider (a cushion built 23 mm into its chair seat)
    hulls = []
    for s_, (v, idx) in shape_world.items():
        t = int(stype[s_])
        if t in (int(G.MESH),) and int(sbody[s_]) < 0:
            continue  # a static triangle mesh is not solid inside
        if s_ in robot_shapes or len(v) < 4:
            continue
        try:
            hulls.append((s_, v.min(0), v.max(0), ConvexHull(v).equations))
        except Exception:  # noqa: BLE001
            continue
    for k, (name, tris) in enumerate(tri_all):
        idx = np.unique(tris)
        P = pq[idx]
        if len(P) > 300:
            P = P[np.random.default_rng(4).choice(len(P), 300, replace=False)]
        lo, hi = P.min(0), P.max(0)
        worst, who, n_in = 0.0, None, 0
        for s_, a0, a1, eq in hulls:
            if (a1 < lo).any() or (a0 > hi).any():
                continue
            d = P @ eq[:, :3].T + eq[:, 3]  # <= 0 inside every face
            depth = -d.max(1)
            inside = depth > 0
            if inside.any():
                n_in += int(inside.sum())
                if depth.max() > worst:
                    worst, who = float(depth.max()), owner_label(s_)[0]
        rec_s = next((x for x in soft if x["name"] == name), None)
        if rec_s is not None and who is not None:
            rec_s["inside_rigid"] = {"depth_mm": round(1000 * worst, 2), "in": who, "points": n_in, "of": int(len(P))}

    # ---- screws: is any host collision geometry near the seat?
    screws = []
    for mm in mechs:
        if mm["type"] != "screw":
            continue
        a, b = mm["body_a"], mm["body_b"]
        rec = {"name": mm["name"], "state": mm["state"], "mated": mm["mated"], "part": mm["b"], "into": mm["a"]}
        try:
            host_shapes = [s for s in shape_world if int(sbody[s]) == a] if a >= 0 else [
                s for s in shape_world if shape_owner.get(s) == str(mm["a"]).partition("/")[0]]
            seat_world = compose(body_q[a], mm["rel_pose"]) if a >= 0 else np.asarray(mm["rel_pose"], float)
            sc = [s for s in shapes_of.get(b, [])]
            if sc and host_shapes:
                # the screw's own points moved from where it is to its seat
                inv_b = np.asarray(body_q[b], float)
                pts = []
                for s in sc:
                    v = shape_world[s][0]
                    # world -> b local -> seat world
                    q = inv_b[3:7] * np.array([-1, -1, -1, 1])
                    loc = qrot(q, v - inv_b[:3])
                    pts.append(xform(seat_world, loc))
                P = np.concatenate(pts)
                if len(P) > 300:
                    P = P[np.random.default_rng(3).choice(len(P), 300, replace=False)]
                HT = np.concatenate([shape_world[s][0][shape_world[s][1]] for s in host_shapes if len(shape_world[s][1])]
                                    or [np.zeros((0, 3, 3))])
                if 0 < len(HT) * len(P) <= 6_000_000:
                    pi = np.repeat(np.arange(len(P)), len(HT)); ti = np.tile(np.arange(len(HT)), len(P))
                    dmin = float(pt_tri_dist(P[pi], HT[ti, 0], HT[ti, 1], HT[ti, 2])[0].min())
                else:
                    HP = np.concatenate([shape_world[s][0] for s in host_shapes])
                    dmin = float(cKDTree(HP).query(P)[0].min())
                rec["seat_collision_gap_mm"] = round(1000 * dmin, 2)
            rec["host_collision_shapes"] = len(host_shapes)
        except Exception as e:  # noqa: BLE001
            err(f"screw {mm['name']}", e)
        screws.append(rec)
    out["screws"] = screws

    # ---- RoboSimStudio's own overlap rows
    try:
        from robosimstudio.scene.snapshot import penetration_rows

        out["penetration"] = [r for r in penetration_rows(sim) if float(r.get("depth_mm", 0)) > 0.3][:30]
    except Exception as e:  # noqa: BLE001
        err("penetration", e)
    out["seconds"] = round(_t.time() - t0, 2)
    return out
# <<< probe


# ============================================================================================ source / task checks
def _calls(src: str, kinds: tuple[str, ...]):
    """(kind, name, call text, line) for each rss.<kind>( call in the uncommented source."""
    for mm in re.finditer(r"rss\.(" + "|".join(kinds) + r")\(", src):
        line_start = src.rfind("\n", 0, mm.start()) + 1
        if src[line_start:mm.start()].lstrip().startswith("#"):
            continue
        depth, i = 0, mm.end() - 1
        while i < len(src):
            ch = src[i]
            depth += (ch == "(") - (ch == ")")
            i += 1
            if depth == 0:
                break
        call = src[mm.start():i]
        nm = re.match(r"rss\.\w+\(\s*(?:name\s*=\s*)?f?['\"]([^'\"]+)['\"]", call)
        yield mm.group(1), (nm.group(1) if nm else None), call, src.count("\n", 0, mm.start()) + 1


TASK_MECH_WORDS = [
    (r"\b(un)?screw(s|ed|ing)?\b(?!\s*driver)|\bbolts?\b|\btwist(s|ed)? (the |a )?(cap|lid)\b|\b(cap|lid) (is )?screwed\b", "screw"),
    (r"\bsnap(s|ped|ping)?\b|\bclip(s|ped)? (it |them )?(on|in|into|onto)\b|\blatch(es|ed)?\b|\bpress[- ]fit\b|\bclick(s|ed)? (in|into|on)\b", "snap"),
    (r"\b(un)?plug(s|ged|ging)?\b|\bconnector\b", "plug"),
    (r"\bzip[- ]?lock\b|\breseal|\bseal(s|ed|ing)? (the )?(bag|pouch)\b", "seal"),
    (r"\b(sticker|label)s? (on|onto)\b|\bpeel(s|ed|ing)?\b|\bstick(s|ing)? (the |a )?(label|sticker|tape)\b", "stick"),
    (r"\bpress(es|ed)? (the )?(power |start |)button\b|\bswitch(es|ed)? (it |the \w+ )?(on|off)\b|\btoggle\b", "button/switch"),
]


def source_findings(src: str, task: dict | None, facts: dict) -> list[dict]:
    F = []
    mechs = facts.get("mechanisms")
    from_source = mechs is None
    if from_source:  # the scene did not load: the source's calls (f-string names become patterns)
        mechs = [{"name": n, "type": k, "state": None} for k, n, _, _ in _calls(src, MECH_KINDS) if n]
    names = {m["name"] for m in mechs}
    checks = []
    if task:
        checks = [c for c in ((task.get("success") or {}).get("checks") or []) if isinstance(c, dict)]
    mstate = [c for c in checks if c.get("measure") == "mechanism_state"]
    checked = {str((c.get("args") or {}).get("a")) for c in mstate}
    # --- lesson 7: every mechanism has its check; no commented-out mechanism
    def _covered(n):
        if "{" in n:
            pat = "^" + re.sub(r"\\\{[^}]*\\\}", ".+", re.escape(n)) + "$"
            return any(re.match(pat, c) for c in checked)
        return n in checked

    if task is not None:
        miss = sorted(n for n in names if not _covered(n))
        if miss:
            F.append(f_(
                "mech_no_check", "note", miss,
                f"{len(miss)} of {len(names)} mechanism(s) have no task.json mechanism_state check: {', '.join(miss[:8])}",
                "Add a check per mechanism the task operates: {\"measure\": \"mechanism_state\", \"args\": {\"a\": "
                "\"<name>\"}, \"op\": \"==\", \"value\": \"<end state>\"}. A mechanism the task never operates: say so "
                "in REPORT.md (or drop it).", measured={"unchecked": len(miss)}, lesson=7))
        unknown = sorted(n for n in checked if n not in names and n != "None")
        if unknown and not from_source:
            F.append(f_("mech_check_unknown", "error", unknown,
                        f"task.json checks mechanism_state of {', '.join(unknown)}, which scene.py does not define "
                        f"(it has: {', '.join(sorted(names)) or 'none'})",
                        "Use the exact name given to rss.snap/screw/... in scene.py, or add the mechanism.", lesson=7))
    for ln, line in enumerate(src.splitlines(), 1):
        if re.match(r"^\s*#.*\brss\.(" + "|".join(MECH_KINDS) + r")\(", line):
            F.append(f_("mech_commented", "warn", [], f"line {ln}: a mechanism call is commented out: {line.strip()[:120]}",
                        "Either make it work (fix its parts/poses and check rest + Isaac) or delete it and say in REPORT.md "
                        "why the mechanism is not modelled; a commented-out mechanism is rejected at review.", lesson=7))
    # --- task operates a mechanism the scene lacks
    if task is not None and not names:
        text = " ".join([str(task.get("instruction", ""))] + [str(p.get("description", "")) + " " + str(p.get("action", ""))
                                                               for p in task.get("phases") or [] if isinstance(p, dict)]
                        + [str(x) for x in (task.get("final_state") or [])]).lower()
        hits = sorted({k for pat, k in TASK_MECH_WORDS if re.search(pat, text)})
        if hits:
            F.append(f_("mech_missing", "warn", [], f"the task text speaks of {', '.join(hits)} but scene.py has no "
                        "mechanism (rss.snap/join/screw/seal/stick/plug/button/switch)",
                        "Model the join the task operates (prompt section 4b) and check it in task.json, or explain in "
                        "REPORT.md why it cannot be modelled.", measured={"words": hits}, lesson=7))
    # --- loose screws without a seat that must end seated
    for k, n, call, ln in _calls(src, ("screw",)):
        if re.search(r"state\s*=\s*['\"]loose['\"]", call) and not re.search(r"\bmated\s*=", call):
            want = next((c.get("value") for c in mstate if (c.get("args") or {}).get("a") == n), None)
            if want in ("seated", "threaded"):
                F.append(f_("screw_loose_no_seat", "warn", [n], f"screw {n} is built loose without mated= and the task "
                            f"wants it {want}: its seat is where it lies now, beside the part, so it can never seat",
                            "Give mated=(x, y, z, qx, qy, qz, qw): the screw's seated pose in the host's frame.", lesson=5))
    # --- lesson 6: soft kinds next to joins must be on a soft solver
    soft_mujoco = []
    for name, sp in (facts.get("specs") or {}).items():
        dom = spec_domain(sp)
        if dom in ("cloth", "paper", "rod", "bag", "tape"):
            solver = _solver_for(facts, name, dom)
            if solver == "mujoco":
                soft_mujoco.append((name, dom))
    if not facts.get("specs"):  # static fallback: the audit's text rule
        if re.search(r"rss\.(" + "|".join(MECH_KINDS) + r")\(", src) and re.search(r"rss\.(rod|paper|sheet|cloth|tape|bag)\(|ClothSpec|RodSpec", src):
            if "MUJOCO_500HZ" in src and not re.search(r"with_backend\(\s*['\"](rod|paper|cloth|\*)['\"]|\(\s*['\"](rod|paper|cloth|sheet)['\"]\s*,\s*rss\.backend\(", src):
                soft_mujoco.append(("(soft kinds)", "?"))
    if soft_mujoco:
        F.append(f_("soft_on_mujoco", "error", [n for n, _ in soft_mujoco],
                    f"{len(soft_mujoco)} soft thing(s) are routed to MuJoCo, which cannot simulate them: "
                    + ", ".join(f"{n} ({d})" for n, d in soft_mujoco[:8]),
                    "Route the soft kinds to a soft solver, e.g. physics = rss.MUJOCO_500HZ.with_backend('rod', "
                    "rss.backend('superdex', substeps=2)).with_backend('cloth', rss.backend('vbd', ...)).with_backend("
                    "'paper', ...) (or a backends=(('rod', rss.backend(...)),) tuple); a soft part of a join goes on "
                    "SuperDex.", lesson=6))
    # --- lesson 8: liquids / grains in soft containers
    specs = facts.get("specs") or {}
    liq = [n for n, sp in specs.items() if spec_domain(sp) in ("liquid", "dough", "water")]
    if not specs:
        liq = [n for k, n, _, _ in _calls(src, ("liquid", "dough", "water")) if n] or (["(liquid)"] if re.search(r"rss\.(liquid|dough)\(", src) else [])
    if liq:
        F.append(f_("liquid", "warn", liq, f"{len(liq)} liquid/dough body(ies): {', '.join(liq[:6])}. The Isaac export "
                    "carries MPM liquids only as a frozen visual snapshot (and a bagged or cupped liquid sinks in the "
                    "grain check)", "Liquid tasks are out of scope: leave the liquid out (an empty or rigid-filled "
                    "container) or, if the clip is about the liquid, say in REPORT.md that the scene is not exportable.",
                    lesson=8))
    for n, sp in specs.items():
        if spec_domain(sp) == "granular":
            cont = sp.get("containers") or ()
            soft_cont = [c for c in (cont if isinstance(cont, (list, tuple)) else [cont])
                         if spec_domain(specs.get(c, {})) in SOFT_DOMAINS]
            if soft_cont:
                F.append(f_("grains_in_soft", "warn", [n] + soft_cont, f"grain heap {n} is held by soft container(s) "
                            f"{', '.join(soft_cont)}: the grain check steps grains against rigid colliders only, so they "
                            "fall through", "Hold the grains in a rigid container (slabs), or leave them out and say so.",
                            lesson=8))
    return F


def spec_domain(sp: dict) -> str | None:
    """A spec's domain: stated, else from its class, its entity name (an MPM body's "heap"/"liquid"/"dough",
    often renamed "oat_heap"), or its material's class."""
    if sp.get("domain"):
        return sp["domain"]
    ent = (sp.get("entity") or "").lower()
    if sp.get("cls") == "ParticleBodySpec" or any(k in ent for k in ("heap", "liquid", "dough", "water")):
        for k, d in (("liquid", "liquid"), ("water", "liquid"), ("honey", "liquid"), ("dough", "dough"), ("heap", "granular")):
            if k in ent or k in (sp.get("mat_cls") or "").lower():
                return d
        return "granular" if "Granular" in (sp.get("mat_cls") or "") else ("liquid" if "Liquid" in (sp.get("mat_cls") or "") else "granular")
    return _cls_domain(sp.get("cls", "")) or _cls_domain(sp.get("mat_cls", ""))


def _cls_domain(cls: str) -> str | None:
    for k, d in (("Cloth", "cloth"), ("Paper", "paper"), ("Bag", "bag"), ("Rod", "rod"), ("Tape", "tape"),
                 ("Soft", "soft"), ("Sponge", "soft"), ("Heap", "granular"), ("Granular", "granular"),
                 ("Liquid", "liquid"), ("Dough", "dough"), ("Water", "water")):
        if k in cls:
            return d
    return None


def _solver_for(facts: dict, name: str, dom: str) -> str | None:
    for i in facts.get("islands") or []:
        if any(n == name for n, _ in i["nodes"]):
            return i["solver"]
    arr = facts.get("arrangement") or {}
    table = {d: s for d, s, _, _ in arr.get("backends") or []}
    return table.get(dom, table.get("*"))


def f_(rule, severity, objects, what, fix, measured=None, lesson=None):
    return {"rule": rule, "severity": severity, "objects": list(objects)[:30], "what": what, "fix": fix,
            "measured": measured or {}, "lesson": lesson}


# ============================================================================================ geometry rules
def geometry_findings(facts: dict, T: dict) -> list[dict]:
    F = []
    soft = {s["name"]: s for s in facts.get("soft") or []}
    pairs = facts.get("soft_pairs") or []
    # --- lesson 1: soft-soft spacing
    def _superdex_shells(p):
        a, b = soft.get(p["a"], {}), soft.get(p["b"], {})
        return all(x.get("solver") == "superdex" and x.get("kind") == "surface" for x in (a, b))

    # SuperDex shells (bags, cloth on SuperDex) touching each other passed Isaac in every validation scene (019fdcba,
    # 019ff5ed): SuperDex keeps its own ~1 mm threshold at run time. VBD layers, SuperDex foam and mixed pairs did not.
    tight_all = [p for p in pairs if p["gap_mm"] < T["soft_gap_mm"]
                 and not (T["skip_superdex_shells"] and _superdex_shells(p))]
    # face to face (layers) is what Isaac blasts apart; pieces touching edge to edge only get a nudge
    tight = [p for p in tight_all if p.get("n_close_vertical", T["face_min_points"]) >= T["face_min_points"]]
    edge = [p for p in tight_all if p not in tight]
    if edge and not tight:
        names = sorted({x for p in edge for x in (p["a"], p["b"])})
        F.append(f_("soft_gap", "info", names, f"{len(edge)} pair(s) of soft pieces touch edge to edge closer than "
                    f"{T['soft_gap_mm']} mm (worst {edge[0]['a']} / {edge[0]['b']}: {edge[0]['gap_mm']:.2f} mm); Isaac "
                    "nudges them ~1 mm apart", "Usually harmless; leave 1 mm between them if they are meant to rest "
                    "still.", measured={"pairs": len(edge)}, lesson=1))
    if tight:
        worst = tight[0]
        names = sorted({x for p in tight for x in (p["a"], p["b"])})
        # 0.75-0.9 mm: a strap on a tablecloth at 0.8 mm passed; below 0.75 mm every validation case failed
        sev = "error" if worst["gap_mm"] < T["soft_gap_minor_mm"] else "info"
        radii = sorted({soft[n].get("vbd_radius_mm") for n in names if soft.get(n, {}).get("vbd_radius_mm") is not None})
        F.append(f_("soft_gap", sev, names,
                    f"{len(tight)} pair(s) of soft pieces are closer than {T['soft_gap_mm']} mm as built (worst "
                    f"{worst['a']} / {worst['b']}: {worst['gap_mm']:.2f} mm); Isaac keeps "
                    f"{T['isaac_soft_sep_mm']:.1f} mm between soft pieces, so they start overlapping there and are "
                    "blasted apart" + (f" (VBD contact radius {radii} mm)" if radii else ""),
                    f"Space the layers to >= {T['fix_radius_mm']} mm + thickness apart, AND raise the soft solver's "
                    f"contact distance so the settle keeps that spacing: rss.backend('vbd', particle_self_contact_radius="
                    f"{T['fix_radius_mm'] / 1000:.4f}, particle_self_contact_margin={1.5 * T['fix_radius_mm'] / 1000:.4f}, ...);"
                    " pieces that interleave (two stacks < ~5 mm apart, a loose piece inside a stack's footprint): move "
                    "them apart.",
                    measured={"pairs": len(tight), "worst_gap_mm": worst["gap_mm"],
                              "worst": [worst["a"], worst["b"]]}, lesson=1))
    # stacked pieces on a too-small VBD radius (the settle will pack them to it)
    def _flat(x):  # a layer: a sheet lying roughly flat (crumpled tissues or a rolled fabric are not layers)
        zr = x.get("z_range_mm") or [0, 0]
        return (zr[1] - zr[0]) <= T["layer_max_z_mm"]

    stacked = {}
    for p in pairs:
        if (p["gap_mm"] < T["stack_near_mm"] and p.get("n_near_vertical", 1) >= 1
                and all(_flat(soft.get(x, {})) for x in (p["a"], p["b"]))):
            stacked.setdefault(p["a"], []).append(p)
            stacked.setdefault(p["b"], []).append(p)
    small = sorted(n for n in stacked if soft.get(n, {}).get("vbd_radius_mm") is not None
                   and soft[n]["vbd_radius_mm"] < T["vbd_radius_min_mm"])
    # the largest pile of such pieces stacked on one another (connected by face-to-face pairs)
    comp, best = {}, 0
    for n in small:
        comp[n] = n

    def _f(x):
        while comp[x] != x:
            x = comp[x]
        return x

    for p in pairs:
        if p["a"] in comp and p["b"] in comp and p["gap_mm"] < T["stack_near_mm"]:
            comp[_f(p["a"])] = _f(p["b"])
    sizes = {}
    for n in small:
        sizes[_f(n)] = sizes.get(_f(n), 0) + 1
    best = max(sizes.values(), default=0)
    if small:
        r = min(soft[n]["vbd_radius_mm"] for n in small)
        F.append(f_("soft_contact_small", "error" if best >= T["stack_min_layers"] else "warn", small,
                    f"{len(small)} stacked soft piece(s) run on VBD with particle_self_contact_radius {r:g} mm "
                    f"(< {T['vbd_radius_min_mm']} mm), the largest pile {best} layers: the settle re-packs layers to "
                    f"that distance, whatever the authored gap, and Isaac needs {T['isaac_soft_sep_mm']:.1f} mm",
                    f"particle_self_contact_radius={T['fix_radius_mm'] / 1000:.4f}, particle_self_contact_margin="
                    f"{1.5 * T['fix_radius_mm'] / 1000:.4f} on that backend, and re-pitch the layers to thickness + "
                    f"{T['fix_radius_mm']} mm (more for bundles).", measured={"radius_mm": r, "pieces": len(small), "largest_pile": best},
                    lesson=1))
    # layers held apart by a large contact distance (a VBD radius of several mm, or bags with a 4 mm particle radius
    # stacked 4 mm apart): RoboSimStudio keeps the gap, Isaac (0.5 mm per piece) lets the pile collapse
    def _rad(n):
        x = soft.get(n, {})
        return x.get("vbd_radius_mm") if x.get("vbd_radius_mm") is not None else x.get("particle_radius_mm")

    wide = [p for p in pairs if p.get("n_near_vertical", 99) >= T["pile_min_points"] and p["gap_mm"] >= T["soft_radius_max_mm"]
            and p["gap_mm"] <= 2 * max(_rad(p["a"]) or 0, _rad(p["b"]) or 0) + 1.0]
    comp2 = {}

    def _g(x):
        comp2.setdefault(x, x)
        while comp2[x] != x:
            x = comp2[x]
        return x

    for p in wide:
        comp2[_g(p["a"])] = _g(p["b"])
    piles = {}
    for n in list(comp2):
        piles.setdefault(_g(n), []).append(n)
    big_pile = max(piles.values(), key=len, default=[])
    # VBD with a radius of several mm: any two of its pieces lying over one another (plan overlap, within reach)
    vbd_big = set(n for n in stacked if (soft.get(n, {}).get("vbd_radius_mm") or 0) > T["soft_radius_max_mm"])
    bigs = [x for x in soft.values() if (x.get("vbd_radius_mm") or 0) > T["soft_radius_max_mm"] and x.get("bbox")]
    for i_, x in enumerate(bigs):
        for y in bigs[i_ + 1:]:
            (a0, a1), (b0, b1) = x["bbox"], y["bbox"]
            ov = all(a0[k] < b1[k] and b0[k] < a1[k] for k in (0, 1))
            dz = max(b0[2] - a1[2], a0[2] - b1[2], 0) * 1000
            if ov and dz <= 2 * x["vbd_radius_mm"] + 1:
                vbd_big |= {x["name"], y["name"]}
    vbd_big = sorted(vbd_big)
    if len(big_pile) >= 3 or vbd_big:
        names = sorted(set(big_pile if len(big_pile) >= 3 else []) | set(vbd_big))
        dmax = max((_rad(n) or 0) for n in names)
        # SuperDex piles held apart by a big particle radius passed in one scene (cb12f671) and failed in another
        # (0c35d268): a note there; a VBD radius of several mm is a warning
        F.append(f_("soft_contact_large", "warn" if vbd_big else "info", names,
                    f"{len(names)} stacked soft piece(s) are held {dmax:g} mm apart by their contact distance "
                    "(VBD particle_self_contact_radius or the material's particle_radius): RoboSimStudio keeps the "
                    "layers that far apart, Isaac (0.5 mm per piece) does not, so the pile collapses and slides at "
                    "the start", f"Use a contact radius of ~{T['fix_radius_mm']} mm and lay the layers at thickness "
                    "+ ~1.1 mm (re-pitch the pile).", measured={"max_radius_mm": dmax, "pile": len(names)}, lesson=1))
    # --- lesson 2: soft mesh quality (pieces with the same mesh problem are one finding)
    mesh_found = {}
    for s in facts.get("soft") or []:
        if s.get("kind") not in ("surface", "volume") or s.get("min_edge_mm") is None:
            continue
        bad = []
        if s.get("n_zero_area"):
            bad.append(f"{s['n_zero_area']} zero-area triangles")
        if s["min_edge_mm"] < T["mesh_min_edge_mm"]:
            bad.append(f"shortest edge {s['min_edge_mm']:.2f} mm ({s.get('n_short_edges', '?')} triangles with an edge < 1 mm)")
        if (s.get("sliver_share") or 0) > T["mesh_sliver_share"]:
            bad.append(f"{100 * s['sliver_share']:.1f} % sliver triangles")
        if bad:
            short_share = (s.get("n_short_edges") or 0) / max(s.get("n_tris") or 1, 1)
            sev = ("error" if s.get("n_zero_area") or s["min_edge_mm"] < 0.3 else
                   "warn" if (s["min_edge_mm"] < T["mesh_min_edge_mm"] and short_share >= T["mesh_short_share"])
                   or (s.get("sliver_share") or 0) > T["mesh_sliver_share_warn"] else "info")
            key = ("; ".join(bad), s.get("cls"), s.get("n_tris"), sev)
            if key in mesh_found:
                mesh_found[key]["objects"].append(s["name"])
                continue
            F.append(f_("soft_mesh", sev, [s["name"]],
                        f"soft mesh of {s['name']} ({s.get('cls')}, {s['n_tris']} triangles, median edge "
                        f"{s.get('median_edge_mm')} mm): " + "; ".join(bad) + ". Isaac crushes or throws such meshes "
                        "(edges below the contact distance, degenerate triangles go non-finite)",
                        "Use a coarse, evenly shaped mesh: a grid (cells=) or a re-triangulated outline with edges "
                        ">= ~2x the contact radius (several mm), no slivers; keep holes/outline coarse.",
                        measured={k: s.get(k) for k in ("min_edge_mm", "median_edge_mm", "n_zero_area", "sliver_share")},
                        lesson=2))
            mesh_found[key] = F[-1]
    for s in facts.get("soft") or []:
        g = s.get("rigid_gap_mm")
        zr = s.get("z_range_mm") or [0, 99]
        if (g and s.get("kind") == "surface" and (zr[1] - zr[0]) < 0.5 and (s.get("on_rigid_share") or 0) > 0.9
                and T["rest_offset_lo_mm"] <= g[0] and g[2] <= T["rest_offset_hi_mm"]):
            F.append(f_("soft_rest_offset", "info", [s["name"]], f"{s['name']} lies flat {g[1]:.2f} mm above a rigid "
                        "surface, exactly Isaac's soft rest offset (0.5 mm): it may never move there, and the check "
                        "fails it as 'not simulated'", "Raise it to ~1.2 mm above the surface (one number in its "
                        "pose).", measured={"gap_mm": g[1]}, lesson=1))
    def _deep(x):
        r = x.get("inside_rigid") or {}
        share = r.get("points", 0) / max(r.get("of", 1), 1)
        if x.get("kind") == "volume":  # a sponge / foam pad / cushion built into its seat
            return share >= 0.10 and r.get("depth_mm", 0) >= T["soft_in_rigid_mm"]
        if x.get("solver") == "superdex":
            return False  # SuperDex bag shells wrap their contents and sit a few mm into the worktop: they passed
        # a cloth draped over an edge or hung on a rail has a few nodes in (pushed out harmlessly)
        return share >= 0.25 and r.get("depth_mm", 0) >= T["soft_in_rigid_deep_mm"]

    ins = [x for x in soft.values() if _deep(x)]
    if ins:
        w = max(ins, key=lambda x: x["inside_rigid"]["depth_mm"])
        F.append(f_("soft_in_rigid", "warn", [x["name"] for x in ins],
                    f"{len(ins)} soft piece(s) start inside a rigid collider (worst {w['name']}: "
                    f"{w['inside_rigid']['points']} of {w['inside_rigid']['of']} sampled nodes up to "
                    f"{w['inside_rigid']['depth_mm']:.1f} mm inside {w['inside_rigid']['in']}): Isaac shoves them out at the "
                    "start", f"Move it out of {w['inside_rigid']['in']} to rest on its surface (by the depth), or "
                    "shrink/reshape the collider that it overlaps.", measured={"depth_mm": w["inside_rigid"]["depth_mm"]},
                    lesson=4))
    # --- rigid bodies
    in_soft_notes = []
    for b in facts.get("bodies") or []:
        sup = b.get("support") or {}
        gap = sup.get("gap_mm")
        if b.get("in_soft"):
            continue  # a product inside its bag/wrapper: the soft shell holds it; the soft rules judge the shell
        if sup.get("kind") == "none" or gap is None:
            F.append(f_("floating", "warn", [b["name"]], f"{b['name']} has nothing under it (it starts in the air "
                        "over empty space)", "Seat it on its support (or the floor) at the height of what it rests on.",
                        measured={"gap_mm": None}, lesson=4))
            continue
        if gap > T["float_gap_mm"]:
            touching = bool(b.get("touches"))  # wedged in a hole or against a wall: something holds it
            F.append(f_("floating", "warn" if gap > T["float_warn_mm"] and not touching else "info", [b["name"]], f"{b['name']} starts {gap:.1f} mm above {sup.get('on')} "
                        "(nothing touches it): it drops at the start, and a part held in the hand at t=0 has nothing "
                        "to hold it", f"Lower it by {gap:.1f} mm onto {sup.get('on')}, or rest it on the worktop.",
                        measured={"gap_mm": gap}, lesson=4))
            continue
        on_soft = "soft" in (sup.get("kinds") or []) or sup.get("kind") == "soft"
        if on_soft and b.get("round"):
            F.append(f_("roll_on_soft", "error", [b["name"]], f"{b['name']} ({'/'.join(b['shape_types'])}) rests on "
                        f"soft {sup.get('on')} on a round side: the builder "
                        "settles it into the cloth, Isaac pushes it out and it rolls away",
                        "Model its real shape so it rests stably (a headed bolt, a flat side, a hull of the real mesh), "
                        "or rest it on a rigid surface; never pin it.",
                        measured={"contact_area_mm2": sup.get("contact_area_mm2"),
                                  "into_soft_mm": sup.get("into_soft_mm")}, lesson=3))
        elif on_soft and (sup.get("into_soft_mm") or 0) > T["rigid_in_soft_mm"]:
            in_soft_notes.append((b["name"], sup.get("on"), sup["into_soft_mm"]))
        if (set(sup.get("kinds") or [sup.get("kind")]) == {"soft"} and not b.get("round") and not b.get("leans_on")
                and (sup.get("com_h_mm") or 0) >= T["soft_tall_com_mm"] and (sup.get("contact_area_mm2") or 0) > 0
                and sup["com_h_mm"] / (sup["contact_area_mm2"] ** 0.5) >= T["soft_tall_ratio"]):
            F.append(f_("rigid_on_soft_tall", "warn", [b["name"]], f"{b['name']} stands only on soft {sup.get('on')} "
                        f"(centre of mass {sup['com_h_mm']:.0f} mm up on {sup['contact_area_mm2']:.0f} mm2 of contact, "
                        "nothing rigid under or beside it): Isaac's cloth gives under it and it drifts or topples "
                        "(a rigid stack on a liner drifted 115 mm)",
                        "Give it rigid support: rest it on the worktop/tray under the liner (a thin rigid plate under the "
                        "soft piece where it stands, or the soft piece cut around its footprint), or lay it on a broad face; "
                        "never pin it.", measured={"com_h_mm": sup["com_h_mm"],
                        "contact_area_mm2": sup["contact_area_mm2"]}, lesson=3))
        tip = sup.get("tip_deg")
        m5 = sup.get("margin5_mm")
        if (tip is not None and sup.get("com_h_mm", 0) >= T["tip_min_com_h_mm"] and tip < T["tip_deg"]
                and (sup.get("gap_mm") or 0) <= 1.0  # standing on it, not dropping onto it
                and (m5 is None or m5 < T["tip_margin5_mm"])  # rocking onto its own other points is not tipping
                and (sup.get("margin_mm") or 0) >= -5.0  # far outside: the support was misread, not a real tip
                and not b.get("round") and not b.get("leans_on")):
            F.append(f_("tip_edge", "error" if tip < 0 else "warn", [b["name"]],
                        f"{b['name']} stands on a narrow base ({sup.get('contact_area_mm2')} mm2 of contact): its "
                        f"centre of mass is {sup.get('margin_mm')} mm from the support edge, {tip:.1f} deg from "
                        "tipping, with nothing beside it to lean on; Isaac tips it over",
                        "Lay it on a broad face, lean it against what it leans on in the clip (touching), or widen its "
                        "real base; never pin it.", measured={"tip_deg": tip, "margin_mm": sup.get("margin_mm")},
                        lesson=4))
    if in_soft_notes:
        w = max(in_soft_notes, key=lambda x: x[2])
        F.append(f_("rigid_in_soft", "info", [n for n, _, _ in in_soft_notes],
                    f"{len(in_soft_notes)} rigid thing(s) start inside the soft piece under them (worst {w[0]}: "
                    f"{w[2]:.1f} mm into {w[1]}); the builder settles rigid bodies without the cloth, Isaac pushes "
                    "them out at the start", "Fine for flat, broad things; a round or narrow one can roll or tip when "
                    "pushed out: give it a stable shape or rest it on a rigid surface.",
                    measured={"worst_mm": w[2]}, lesson=3))
    joined = {frozenset((str(m.get("a", "")).split("/")[0], str(m.get("b", "")).split("/")[0]))
              for m in facts.get("mechanisms") or []}
    pen = [r for r in facts.get("penetration") or [] if float(r.get("depth_mm", 0)) > T["rigid_overlap_mm"]
           and frozenset(r.get("between", [])) not in joined and len(set(r.get("between", []))) == 2]
    if pen:
        objs = sorted({x for r in pen for x in r.get("between", [])})
        w = pen[0]
        F.append(f_("rigid_overlap", "error", objs, f"{len(pen)} overlapping pair(s) at the start (worst "
                    f"{' / '.join(w.get('between', []))}: {w['depth_mm']} mm)", "Separate them (move by the overlap);"
                    " ./ctl check --object ... must PASS penetration.", measured={"worst_mm": w["depth_mm"]}, lesson=4))
    for s in facts.get("screws") or []:
        if s.get("state") == "threaded" or (s.get("state") == "loose" and s.get("mated")):
            g = s.get("seat_collision_gap_mm")
            if s.get("host_collision_shapes") == 0 or (g is not None and g > T["screw_seat_gap_mm"]):
                F.append(f_("screw_seat", "warn", [s["name"], s.get("into")],
                            f"screw {s['name']}: at its seat, the nearest collision geometry of {s.get('into')} is "
                            f"{g if g is not None else 'absent'} mm away: the seat lies on visual-only geometry (a boss, "
                            "lid or skirt with no collision proxy), so the screw has nothing to rest on there",
                            "Give the host a collision part where the screw seats (a box/cylinder boss under the head), or"
                            " put the seat on modelled geometry; check the seat pose from the host's own geometry.",
                            measured={"seat_collision_gap_mm": g}, lesson=5))
    # --- a seal built closed with its lips held apart (043d8f03: Isaac's strip joints slipped 7 mm / 0.17 rad)
    specs = facts.get("specs") or {}
    for mm in facts.get("mechanisms") or []:
        if mm.get("type") != "seal":
            continue
        closed = mm.get("seal_joined")
        if closed is None:
            closed = str(mm.get("state") or "") in ("closed", "sealed", "joined", "on")
        if not closed:
            continue
        gaps = mm.get("seal_gap_mm")
        r = (specs.get(mm.get("a")) or {}).get("particle_radius")
        if gaps:
            worst, bar, how = max(gaps), T["seal_gap_mm"], "as built"
        elif isinstance(r, (int, float)):
            worst, bar, how = 2000.0 * r, T["seal_gap_static_mm"], "estimated as 2 x its particle_radius (no build)"
        else:
            continue
        if worst > bar:
            F.append(f_("seal_gap", "warn", [mm["name"], mm.get("a")],
                        f"seal {mm['name']} starts closed but its lips are {worst:.1f} mm apart at its widest point "
                        f"({how}; bar {bar:g} mm" + (f", points {', '.join(f'{g:.1f}' for g in gaps)} mm" if gaps else "")
                        + "): Isaac holds each point with a joint between two strips at that offset and the bag shell "
                        "pulls them apart at rest (egoinfinity 043d8f03: closed seals built 12 mm apart slipped 7 mm)",
                        "Build the bag so its closed lips touch: a bag's two layers are built 2 x particle_radius apart, "
                        f"so use particle_radius <= 3 mm on a sealed bag (this one: "
                        f"{(r or 0) * 1000:.1f} mm) and fill it with real contents rather than a thick contact radius; "
                        "the closed seals that passed were built <= 7 mm apart.",
                        measured={"worst_mm": round(worst, 2), "particle_radius_mm": round((r or 0) * 1000, 2)},
                        lesson=7))
    return F


# ============================================================================================ running it
def page_up(twin: Path) -> bool:
    ctl = twin / "ctl"
    if not ctl.exists():
        return False
    try:
        r = subprocess.run([str(ctl), "--json", "status"], cwd=twin, capture_output=True, text=True, timeout=30)
        j = json.loads(r.stdout or "{}")
        return bool(j.get("ok")) and j.get("serving", "scene") != "nothing"
    except Exception:  # noqa: BLE001
        return False


def probe_source() -> str:
    text = Path(__file__).read_text()
    return text.split("# >>> probe", 1)[1].split("# <<< probe", 1)[0]


def facts_from_page(twin: Path) -> dict:
    code = (probe_source() + "\nimport json as _rsslint_json\n"
            "print('@@RSSLINT@@' + _rsslint_json.dumps(_rsslint_probe(sim, scene), default=str))\n"
            "del _rsslint_probe, _rsslint_json\n")
    r = subprocess.run([str(twin / "ctl"), "--json", "eval", "-"], cwd=twin, input=code, capture_output=True,
                       text=True, timeout=600)
    try:
        reply = json.loads(r.stdout)
    except ValueError:
        raise RuntimeError(f"./ctl eval gave no JSON: {r.stdout[-300:]} {r.stderr[-300:]}")
    if not reply.get("ok"):
        raise RuntimeError(f"./ctl eval failed: {str(reply.get('error'))[:500]}")
    for line in (reply.get("stdout") or "").splitlines():
        if line.startswith("@@RSSLINT@@"):
            return json.loads(line[len("@@RSSLINT@@"):])
    raise RuntimeError("the page probe printed nothing")


def load_scene(twin: Path, build: bool):
    import types

    sys.dont_write_bytecode = True
    scene_py = twin / "scene.py"
    sys.path.insert(0, str(twin))
    os.chdir(twin)
    sys.modules.setdefault("scene", types.ModuleType("scene"))
    import robosimstudio.paths as _paths

    _roots = _paths._candidate_roots
    _paths._candidate_roots = lambda: [twin, *_roots()]
    from robosimstudio_real2sim_agent.scenefile import run_scene_file

    # a twin copied without its run/ folder (page state) whose scene.py writes a log there would not build (the
    # exporter makes the same empty folder: caryx EM1-0956)
    try:
        (twin / "run").mkdir(exist_ok=True)
    except OSError:
        pass
    if build:
        return run_scene_file(scene_py, build=lambda sc, **kw: sc.build(**{**kw, "warmup": False}))
    return run_scene_file(scene_py, build=lambda sc, **kw: None)


DOC_PARAMS = ("tri_ke", "tri_ka", "tri_kd", "edge_ke", "edge_kd", "bend_ke", "bend_kd", "stretch_ke", "stretch_kd",
              "areal_density", "density", "youngs_modulus", "young_modulus", "k_mu", "k_lambda", "k_damp")
_NUM = r"([0-9][0-9_,]*(?:\.[0-9]+)?(?:[eE][-+]?[0-9]+)?)"


def _nums(text: str, pat: str) -> list[float]:
    out = []
    for m in re.finditer(pat, text):
        try:
            out.append(float(m.group(1).replace("_", "").replace(",", "")))
        except ValueError:
            pass
    return out


def doc_findings(docs: str, src: str, T: dict) -> list[dict]:
    """A material value the notes give (tri_ke 30000) that scene.py does not use anywhere (it has 500)."""
    if not docs:
        return []
    code = "\n".join(l for l in src.splitlines() if not l.lstrip().startswith("#"))
    bad = []
    for p in DOC_PARAMS:
        # in the notes: 'tri_ke 30000', 'tri_ke=3e4', 'tri_ke: 30,000', 'tri_ke 30000 -> 500' (both values count)
        lb = r"(?<![A-Za-z0-9_])(?<!areal )(?<!areal_)"  # 'areal density' in prose is areal_density, not density
        dv = _nums(docs, lb + p + r"`?\s*(?:=|:|is|of|at|to)?\s*`?" + _NUM)
        dv += _nums(docs, lb + p + r"[^\n]{0,40}?(?:->|\u2192|\bto\b)\s*`?" + _NUM)
        sv = _nums(code, r"(?<![A-Za-z0-9_])" + p + r"\s*=\s*" + _NUM)
        if not dv or not sv:
            continue
        close = lambda a, b: abs(a - b) <= T["doc_rel_tol"] * max(abs(a), abs(b), 1e-12)
        if not any(close(d, v) for d in dv for v in sv):
            bad.append(f"{p}: notes say {', '.join(f'{d:g}' for d in sorted(set(dv))[:4])}, scene.py has "
                       f"{', '.join(f'{v:g}' for v in sorted(set(sv))[:4])}")
    if not bad:
        return []
    return [f_("doc_mismatch", "warn", [], "REPORT.md/FIDELITY.md describe material values scene.py does not use: "
               + "; ".join(bad[:6]), "Make the notes say what the code does (and why a value changed), or put the "
               "documented value back if the change was an experiment.", measured={"params": len(bad)}, lesson=None)]


def judge(facts: dict, src: str, task: dict | None, T: dict, docs: str = "") -> list[dict]:
    F = source_findings(src, task, facts) + geometry_findings(facts, T) + doc_findings(docs, src, T)
    if facts.get("load_error"):
        F.append(f_("scene_load", "error", [], f"scene.py did not load/build here: {facts['load_error']}",
                    "The exporter builds scene.py the same way (run_scene_file + scene.build): fix the error, or the "
                    "export fails and the scene is not delivered.", lesson=None))
    order = {"error": 0, "warn": 1, "info": 2}
    # one finding per (rule, severity) for the per-object rules: the first (worst-ordered) speaks, the rest are listed
    merged, seen = [], {}
    for f in F:
        key = (f["rule"], f["severity"])
        if f["rule"] in PER_OBJECT and key in seen:
            g = seen[key]
            g["objects"] = (g["objects"] + [o for o in f["objects"] if o not in g["objects"]])[:40]
            g["measured"]["count"] = g["measured"].get("count", 1) + 1
            continue
        if f["rule"] in PER_OBJECT:
            seen[key] = f
        merged.append(f)
    for f in merged:
        n = f["measured"].get("count", 1)
        if n > 1:
            f["what"] += f" -- and {n - 1} more like it (objects below)"
    return sorted(merged, key=lambda f: (order.get(f["severity"], 3), f["rule"]))


PER_OBJECT = {"floating", "tip_edge", "roll_on_soft", "rigid_on_soft_tall", "screw_seat", "soft_mesh", "soft_rest_offset", "mech_commented",
              "screw_loose_no_seat", "seal_gap"}


def report(findings: list[dict], facts: dict, mode: str) -> str:
    n = {k: sum(f["severity"] == k for f in findings) for k in ("error", "warn", "info")}
    lines = [f"lint_scene ({mode}): {n['error']} error(s), {n['warn']} warning(s), {n['info']} note(s)"]
    if facts.get("errors"):
        lines.append("  (probe problems: " + "; ".join(facts["errors"][:3]) + ")")
    for f in findings:
        lines.append(f"\n[{f['severity'].upper()}] {f['rule']}: {f['what']}")
        if f["objects"]:
            lines.append(f"  objects: {', '.join(map(str, f['objects'][:12]))}" + (" ..." if len(f["objects"]) > 12 else ""))
        lines.append(f"  fix: {f['fix']}")
    if not findings:
        lines.append("no findings")
    lines.append("\nFix every ERROR and WARN, or explain in REPORT.md (## Lint) why it is right as it is.")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("twin", nargs="?", default=".", help="twin folder (default: here)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--build", action="store_true", help="build scene.py here instead of asking the live page")
    g.add_argument("--static", action="store_true", help="no page, no build: source, task.json and settings only")
    g.add_argument("--rules", metavar="LINT_JSON", help="re-judge the facts saved in a lint.json")
    ap.add_argument("--out", default=None, help="where to write lint.json (default: the twin folder)")
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="override a threshold")
    args = ap.parse_args(argv)
    T = dict(THRESH)
    for kv in args.set:
        k, v = kv.split("=", 1)
        T[k] = float(v)
    twin = Path(args.twin).resolve()
    t0 = time.time()
    try:
        src = (twin / "scene.py").read_text(errors="replace")
    except FileNotFoundError:
        print(f"lint_scene: no scene.py in {twin}")
        return 0
    try:
        task = json.loads((twin / "task.json").read_text())
    except FileNotFoundError:
        task = None
    except ValueError as e:
        task = None
        print(f"lint_scene: task.json does not parse ({e})")
    facts, mode, attempt = {}, "", ""
    try:
        if args.rules:
            facts = json.loads(Path(args.rules).read_text())["facts"]
            mode = "saved facts"
        elif args.static:
            loaded = load_scene(twin, build=False)
            facts = _rsslint_probe_static(loaded.scene)
            mode = "static (no geometry checks)"
        elif not args.build and page_up(twin):
            attempt = "page"
            facts = facts_from_page(twin)
            mode = "live page"
            # 2026-11-09: the page keeps serving its last good build when scene.py no longer builds (raw_ac17: a
            # zero-length rod leg passed lint and failed the export): load scene.py fresh the exporter's way too
            try:
                r = subprocess.run([sys.executable, "-c", "import sys; sys.argv=['lint_scene']; "
                                    "from pathlib import Path; import importlib.util as u; "
                                    f"s=u.spec_from_file_location('ls', {str(Path(__file__).resolve())!r}); "
                                    "m=u.module_from_spec(s); s.loader.exec_module(m); "
                                    f"m.load_scene(Path({str(twin)!r}), build=False); print('@@LOADOK@@')"],
                                   cwd=twin, capture_output=True, text=True, timeout=300)
                if "@@LOADOK@@" not in r.stdout:
                    err = [l for l in (r.stderr or "").strip().splitlines() if l.strip()]
                    where = [l.strip() for l in err if "scene.py" in l]
                    facts["load_error"] = ((err[-1] if err else f"exit {r.returncode}")[:400]
                                           + (f" ({where[-1]})" if where else "")
                                           + " -- the live page is still serving an older build")
            except subprocess.TimeoutExpired:
                pass  # a slow load is not an error
        else:
            if not args.build:
                print("lint_scene: no live page here; building scene.py (this can take minutes for soft scenes)")
            loaded = load_scene(twin, build=True)
            facts = _rsslint_probe(loaded.sim, loaded.scene)
            mode = "built here"
    except Exception as e:  # noqa: BLE001  advisory: report what we could
        import traceback

        tb = [l for l in traceback.format_exc().splitlines() if str(twin) in l or "scene.py" in l]
        facts = facts or {"errors": [f"{type(e).__name__}: {e}"[:400]]}
        if not args.rules and attempt != "page":
            facts["load_error"] = f"{type(e).__name__}: {e}"[:400] + (f" ({tb[-1].strip()})" if tb else "")
        mode = mode or ("source only (the page probe failed)" if attempt == "page" else "source only (the scene did not load)")
    docs = "\n".join((twin / n).read_text(errors="replace") for n in ("REPORT.md", "FIDELITY.md") if (twin / n).exists())
    findings = judge(facts, src, task, T, docs)
    print(report(findings, facts, mode))
    print(f"\n({time.time() - t0:.1f} s)")
    if not args.no_write:
        out = Path(args.out) if args.out else twin / "lint.json"
        try:
            out.write_text(json.dumps({"mode": mode, "seconds": round(time.time() - t0, 1), "thresholds": T,
                                       "findings": findings, "facts": facts}, indent=1, default=str))
        except OSError as e:
            print(f"lint_scene: could not write {out}: {e}")
    return 0


def _rsslint_probe_static(scene) -> dict:
    """The no-build facts: specs, arrangement and mechanism specs, from the rss.Scene the file declared."""

    class _S:  # a stand-in sim with no model
        mechanisms = []

    facts = {"errors": []}
    specs = {}
    mechs = []
    for s in getattr(scene, "_specs", []) or []:
        name = getattr(s, "name", None)
        if not name:
            continue
        if type(s).__name__ == "MechanismSpec":
            mechs.append({"name": name, "type": s.type, "a": s.a, "b": s.b, "state": s.initial_state,
                          "mated": s.mated is not None, "body_a": -1, "body_b": -1})
            continue
        mat = getattr(s, "material", None)
        sim_req = getattr(s, "sim", None)
        d = {"cls": type(s).__name__, "domain": getattr(sim_req, "domain", None) if sim_req is not None else None,
             "entity": str(getattr(s, "entity", "") or ""), "mat_cls": type(mat).__name__ if mat is not None else ""}
        if mat is not None and isinstance(getattr(mat, "particle_radius", None), (int, float)):
            d["particle_radius"] = float(mat.particle_radius)
        cont = getattr(s, "containers", None)
        if isinstance(cont, tuple):
            d["containers"] = cont
        specs[name] = d
    for mspec in list(getattr(scene, "mechanisms", None) or []) if not hasattr(getattr(scene, "mechanisms", None), "items") else []:
        if getattr(mspec, "name", None) and all(m["name"] != mspec.name for m in mechs):
            mechs.append({"name": mspec.name, "type": mspec.type, "a": mspec.a, "b": mspec.b,
                          "state": mspec.initial_state, "mated": mspec.mated is not None, "body_a": -1, "body_b": -1})
    arr = getattr(scene, "physics", None)
    try:
        facts["arrangement"] = {"backends": [[d, b.solver, dict(b.params or ()), b.substeps] for d, b in arr.backends]}
    except Exception as e:  # noqa: BLE001
        facts["errors"].append(f"arrangement: {e}")
    facts["specs"] = specs
    facts["mechanisms"] = mechs
    # soft pieces' VBD radius from the arrangement (no gaps without a build)
    return facts


if __name__ == "__main__":
    sys.exit(main())
