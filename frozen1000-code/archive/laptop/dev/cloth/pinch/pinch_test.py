"""Pinch-and-lift test for an exported RSS scene's cloth in Isaac 6.2 / PhysX.

Two kinematic finger boxes land on the top of a cloth sheet near one edge, close toward each other (the sheet
buckles up between them and is pinched), lift, hold, lower. Headless by default; ``--render`` also captures
RTX frames from a fixed camera aimed at the pinch (needs a host with RTX/Vulkan).

    <isaac python> pinch_test.py <isaac out dir> --out <dir> [--cloth left_mat] [--gpu N] [--render]
        [--set material_attr=value ...]  (overrides on the cloth's physics material, e.g. surfaceBendStiffness=0.05)

Writes <out>/pinch.json (+ <out>/frames/*.png with --render).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import time
from pathlib import Path

import numpy as np

# Pinch geometry, in the stage's world frame [m].
FINGER_HALF = (0.010, 0.005, 0.020)  # x along the edge, y across it (closing direction), z
OPEN_GAP = 0.050      # finger centre-to-centre distance at start (along y)
CLOSE_GAP = 0.0155    # centre-to-centre when closed: 5.5 mm between the faces (a buckled ridge: two layers squeezed)
EDGE_INSET = 0.035    # centre of the pinch, inside the edge
PRESS = 0.0015        # fingertips this far into the sheet's contact layer
LIFT = 0.08
T_LAND, T_CLOSE, T_LIFT, T_HOLD, T_LOWER, T_END = 0.3, 1.3, 2.3, 3.3, 4.3, 4.8


def finger_plan(t):
    """(gap, lift) at time t."""
    def ramp(a, b):
        return min(1.0, max(0.0, (t - a) / (b - a)))
    gap = OPEN_GAP + (CLOSE_GAP - OPEN_GAP) * (0.5 - 0.5 * math.cos(math.pi * ramp(T_LAND, T_CLOSE)))
    up = 0.5 - 0.5 * math.cos(math.pi * ramp(T_CLOSE, T_LIFT))
    down = 0.5 - 0.5 * math.cos(math.pi * ramp(T_HOLD, T_LOWER))
    return gap, LIFT * (up - down)


def tri_metrics(x, rest, tri):
    """Per-triangle in-plane stretch (singular values of the 2D deformation gradient against the rest triangle),
    and per-edge fold (dihedral) angles. Returns a dict of summary numbers."""
    def frame(p):
        e1 = p[:, 1] - p[:, 0]
        e2 = p[:, 2] - p[:, 0]
        n = np.cross(e1, e2)
        a2 = np.linalg.norm(n, axis=1)
        u = e1 / np.maximum(np.linalg.norm(e1, axis=1, keepdims=True), 1e-12)
        v = np.cross(n / np.maximum(a2[:, None], 1e-12), u)
        return np.stack([np.stack([(e1 * u).sum(1), (e1 * v).sum(1)], 1),
                         np.stack([(e2 * u).sum(1), (e2 * v).sum(1)], 1)], 2), a2, n
    P, a_now, n_now = frame(x[tri])
    R, a_rest, _ = frame(rest[tri])
    ok = a_rest > 1e-14
    F = P[ok] @ np.linalg.inv(R[ok])
    sv = np.linalg.svd(F, compute_uv=False)
    area_ratio = a_now[ok] / a_rest[ok]
    # dihedral (fold) angle per interior edge: 0 = flat, 180 = folded flat onto itself
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    f = np.tile(np.arange(len(tri)), 3)
    es = np.sort(e, 1)
    order = np.lexsort((es[:, 1], es[:, 0]))
    es, f = es[order], f[order]
    same = (es[1:] == es[:-1]).all(1)
    i = np.flatnonzero(same)
    n = n_now / np.maximum(np.linalg.norm(n_now, axis=1, keepdims=True), 1e-12)
    nr_rest = frame(rest[tri])[2]
    nr = nr_rest / np.maximum(np.linalg.norm(nr_rest, axis=1, keepdims=True), 1e-12)
    ang = np.degrees(np.arccos(np.clip((n[f[i]] * n[f[i + 1]]).sum(1), -1, 1)))
    ang_rest = np.degrees(np.arccos(np.clip((nr[f[i]] * nr[f[i + 1]]).sum(1), -1, 1)))
    fold = np.abs(ang - ang_rest)  # change of fold angle from the rest shape
    elen = np.linalg.norm(x[es[i, 0]] - x[es[i, 1]], axis=1)
    return {
        "stretch_max": float(sv[:, 0].max()), "compress_min": float(sv[:, 1].min()),
        "area_ratio_min": float(area_ratio.min()), "area_ratio_max": float(area_ratio.max()),
        "tris_area_below_0.25": int((area_ratio < 0.25).sum()),
        "tris_stretch_over_1.5": int((sv[:, 0] > 1.5).sum()),
        "fold_deg_max": float(fold.max()) if len(fold) else 0.0,
        "edges_fold_over_60": int((fold > 60).sum()), "edges_fold_over_120": int((fold > 120).sum()),
        "crease_len_m_over_60": float(elen[fold > 60].sum()), "crease_len_m_over_120": float(elen[fold > 120].sum()),
    }


def main(argv=None, app=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("isaac_dir", nargs="?")
    ap.add_argument("--out", default=None)
    ap.add_argument("--cloth", default="left_mat")
    ap.add_argument("--edge", default="-y", help="which edge of the sheet's bounding box: -y, +y, -x, +x")
    ap.add_argument("--gpu", type=int, default=0)
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--set", action="append", default=[], help="physics material override attr=value")
    ap.add_argument("--body-set", action="append", default=[], help="deformable body attr=type:value")
    ap.add_argument("--finger-friction", type=float, default=1.5)
    ap.add_argument("--fix-material", action="store_true",
                    help="remove UsdPhysics.MaterialAPI from every deformable material (else PhysX ignores them)")
    ap.add_argument("--res", default="1280x720")
    ap.add_argument("--mode", default="attach", choices=["attach", "slide", "scrunch"],
                    help="slide: a thin lower jaw slides under the edge and an upper jaw closes on it (default); "
                         "scrunch: two fingers on top of the sheet push a fold up between them")
    ap.add_argument("--jaw-gap", type=float, default=0.003, help="slide: jaw face gap when closed [m]")
    ap.add_argument("--close-gap", type=float, default=None, help="finger centre distance when closed [m]")
    ap.add_argument("--press", type=float, default=PRESS, help="fingertips this far into the sheet's contact layer [m]")
    ap.add_argument("--batch", default=None, help="file: one run per line (its own args); one Isaac app for all")
    a = ap.parse_args(argv)
    if a.batch:
        import shlex
        import subprocess  # noqa: F401

        lines = [l.strip() for l in open(a.batch) if l.strip() and not l.startswith("#")]
        first = shlex.split(lines[0]) + (["--render"] if a.render else []) + ["--gpu", str(a.gpu), "--res", a.res]
        os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
        os.environ["CUDA_VISIBLE_DEVICES"] = str(a.gpu)
        from isaacsim import SimulationApp

        cfg = {"headless": True, "active_cuda_gpus": [0], "physics_gpu": 0, "multi_gpu": False}
        if a.render:
            w, h = map(int, a.res.split("x"))
            cfg.update(width=w, height=h, renderer="RaytracedLighting", anti_aliasing=3)
        app = SimulationApp(cfg)
        for line in lines:
            argv1 = shlex.split(line) + (["--render"] if a.render else []) + ["--gpu", str(a.gpu), "--res", a.res]
            print(f"[batch] {line}", flush=True)
            main(argv1, app=app)
        app.close()
        return
    global CLOSE_GAP, T_CLOSE, T_LIFT, T_HOLD, T_LOWER, T_END
    if a.mode in ("slide", "attach"):
        T_CLOSE, T_LIFT, T_HOLD, T_LOWER, T_END = 1.4, 2.4, 3.4, 4.4, 4.9
    if a.close_gap:
        CLOSE_GAP = a.close_gap
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
    os.environ["CUDA_VISIBLE_DEVICES"] = str(a.gpu)
    own_app = app is None
    if own_app:
        from isaacsim import SimulationApp

        cfg = {"headless": True, "active_cuda_gpus": [0], "physics_gpu": 0, "multi_gpu": False}
        if a.render:
            w, h = map(int, a.res.split("x"))
            cfg.update(width=w, height=h, renderer="RaytracedLighting", anti_aliasing=3)
        app = SimulationApp(cfg)
    record: dict = {}
    report: dict = {"isaac_dir": a.isaac_dir, "cloth": a.cloth, "overrides": a.set, "body_overrides": a.body_set}
    try:
        import omni.usd
        from omni.physx import get_physx_interface, get_physx_simulation_interface
        from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade, UsdUtils

        manifest = json.loads((Path(a.isaac_dir) / "manifest.json").read_text())
        stage_file = str(Path(a.isaac_dir) / manifest["stage"])
        if a.render:
            ctx = omni.usd.get_context()
            ctx.open_stage(stage_file)
            for _ in range(5):
                app.update()
            stage = ctx.get_stage()
        else:
            stage = Usd.Stage.Open(stage_file)
        hz = float(manifest.get("physics_hz") or 120)
        # The cloth: its body prim and its simulation mesh (a hierarchy's simMesh child, or the mesh itself).
        body = None
        for p in stage.Traverse():
            if "OmniPhysicsDeformableBodyAPI" in p.GetAppliedSchemas() and p.GetName() == a.cloth:
                body = p
        if body is None:
            raise RuntimeError(f"no deformable named {a.cloth}")
        sim_prim = body if body.GetAttribute("points") else next(
            c for c in body.GetChildren() if "OmniPhysicsSurfaceDeformableSimAPI" in c.GetAppliedSchemas())
        skin_prim = next((c for c in body.GetChildren() if c.GetName() == "skinMesh"), None)
        rest = np.array(sim_prim.GetAttribute("omniphysics:restShapePoints").Get(), float)
        tri = np.array(sim_prim.GetAttribute("omniphysics:restTriVtxIndices").Get(), np.int64).reshape(-1, 3)
        x0 = np.array(sim_prim.GetAttribute("points").Get(), float)
        report.update(sim_mesh=str(sim_prim.GetPath()), points=len(x0), triangles=len(tri),
                      skin_points=len(skin_prim.GetAttribute("points").Get()) if skin_prim else 0)
        # Material overrides (on the bound physics material).
        rel = (body.GetRelationship("material:binding:physics") or sim_prim.GetRelationship("material:binding:physics"))
        mat_prim = stage.GetPrimAtPath(rel.GetTargets()[0]) if rel and rel.GetTargets() else None
        if a.fix_material:
            fixed = []
            for p in stage.Traverse():
                if "OmniPhysicsDeformableMaterialAPI" in p.GetAppliedSchemas() and p.HasAPI(UsdPhysics.MaterialAPI):
                    p.RemoveAPI(UsdPhysics.MaterialAPI)
                    fixed.append(str(p.GetPath()))
            report["material_api_removed"] = fixed
        for kv in a.set:
            k, v = kv.split("=")
            name = k if ":" in k else f"omniphysics:{k}"
            if name.startswith("physxDeformableMaterial:"):
                mat_prim.AddAppliedSchema("PhysxSurfaceDeformableMaterialAPI")
            attr = mat_prim.GetAttribute(name) or mat_prim.CreateAttribute(name, Sdf.ValueTypeNames.Float)
            attr.Set(float(v))
        for kv in a.body_set:
            k, tv = kv.split("=")
            typ, v = tv.split(":")
            for api in ("PhysxBaseDeformableBodyAPI", "PhysxSurfaceDeformableBodyAPI"):
                body.AddAppliedSchema(api)
            cast = {"Float": float, "UInt": int, "Bool": lambda s: s.lower() in ("1", "true")}[typ]
            body.CreateAttribute(k, getattr(Sdf.ValueTypeNames, typ)).Set(cast(v))
        if mat_prim:
            report["material"] = {p.GetName(): p.Get() for p in mat_prim.GetAttributes()
                                  if p.GetName().startswith(("omniphysics:", "physxDeformableMaterial:"))}
        # Pinch site: middle of the chosen edge of the sheet's bounding box, EDGE_INSET inside.
        lo, hi = x0.min(0), x0.max(0)
        axis = {"-y": 1, "+y": 1, "-x": 0, "+x": 0}[a.edge]
        sign = -1.0 if a.edge.startswith("-") else 1.0
        along = 1 - axis
        c = 0.5 * (lo + hi)
        centre = c.copy()
        centre[axis] = (lo[axis] + EDGE_INSET) if sign < 0 else (hi[axis] - EDGE_INSET)
        # top of the sheet under the pinch
        near = np.linalg.norm((x0 - centre)[:, :2], axis=1) < 0.03
        top = float(x0[near, 2].max()) if near.any() else float(x0[:, 2].max())
        rest_off = 0.002
        ro = sim_prim.GetAttribute("physxCollision:restOffset")
        if ro and ro.Get() is not None:
            rest_off = float(ro.Get())
        z0 = top + rest_off - a.press + FINGER_HALF[2]
        half = list(FINGER_HALF)
        if axis == 0:
            half[0], half[1] = half[1], half[0]
        # Finger material: grippy pads.
        fm = UsdShade.Material.Define(stage, "/PinchTest/finger_material")
        fmapi = UsdPhysics.MaterialAPI.Apply(fm.GetPrim())
        fmapi.CreateStaticFrictionAttr(a.finger_friction)
        fmapi.CreateDynamicFrictionAttr(a.finger_friction)
        def ramp(t, a_, b_):
            r = min(1.0, max(0.0, (t - a_) / (b_ - a_)))
            return 0.5 - 0.5 * math.cos(math.pi * r)

        def jaw_pos(k, t, lift):
            jaw = slide_jaws[k]
            p = centre.copy()
            if k == 0:  # lower jaw: from outside the edge to 25 mm under it, at table level
                c_out, c_in = edge + sign * (jaw["half"][1] + 0.005), edge - sign * (0.025 - jaw["half"][1])
                p[axis] = c_out + (c_in - c_out) * ramp(t, T_LAND, 1.0)
                p[2] = jaw["z"] + lift
            elif a.mode == "attach":  # resting on the sheet from the start (the attachment is made there)
                p[axis] = edge - sign * jaw["half"][1]
                p[2] = jaw["z_closed"] + lift
            else:  # upper jaw: over the first 24 mm of the sheet, comes down onto the lower one
                p[axis] = edge - sign * jaw["half"][1]
                p[2] = jaw["z_closed"] + 0.03 * (1.0 - ramp(t, 1.0, T_CLOSE)) + lift
            return p

        fingers = []
        edge = lo[axis] if sign < 0 else hi[axis]
        table_z = float(x0[:, 2].min()) - rest_off
        slide_jaws = []
        if a.mode == "slide":
            # (half along, half across, half z), and the jaw's centre across the edge (inward = -sign)
            lower = dict(half=(0.012, 0.020, 0.0006), z=table_z + 0.0009)
            upper = dict(half=(0.012, 0.012, 0.010))
            upper["z_closed"] = lower["z"] + lower["half"][2] + a.jaw_gap + upper["half"][2]
            slide_jaws = [lower, upper]
        if a.mode == "attach":
            # The usual Isaac way to grasp a deformable: the jaw's contact patch is attached to it (no friction
            # needed). One jaw on the first 24 mm of the edge, resting on the sheet; the vertices under it ride along.
            upper = dict(half=(0.012, 0.012, 0.010))
            upper["z_closed"] = top + rest_off + upper["half"][2]
            slide_jaws = [upper, upper]
        for k, s in enumerate((-1.0, 1.0)):
            if a.mode == "attach" and k == 0:
                continue
            if a.mode in ("slide", "attach"):
                jaw = slide_jaws[k]
                half = [jaw["half"][0], jaw["half"][1], jaw["half"][2]]
                if axis == 0:
                    half[0], half[1] = half[1], half[0]
            path = f"/PinchTest/finger_{k}"
            body_x = UsdGeom.Xform.Define(stage, path)
            t_op = body_x.AddTranslateOp()
            cube = UsdGeom.Cube.Define(stage, path + "/box")
            cube.CreateSizeAttr(2.0)
            UsdGeom.Xformable(cube).AddScaleOp().Set(Gf.Vec3f(*half))
            p = centre.copy()
            p[axis] += s * 0.5 * OPEN_GAP
            p[2] = z0 + 0.03  # start above, land at T_LAND
            if a.mode in ("slide", "attach"):
                p = jaw_pos(k, 0.0, 0.0)
            t_op.Set(Gf.Vec3d(*map(float, p)))
            cube.CreateDisplayColorAttr([Gf.Vec3f(0.85, 0.35, 0.1)])
            UsdPhysics.CollisionAPI.Apply(cube.GetPrim())
            rb = UsdPhysics.RigidBodyAPI.Apply(body_x.GetPrim())
            rb.CreateKinematicEnabledAttr(True)
            UsdShade.MaterialBindingAPI.Apply(cube.GetPrim()).Bind(fm, UsdShade.Tokens.weakerThanDescendants, "physics")
            fingers.append((path, t_op, s))
        if a.mode == "attach":
            jc = jaw_pos(1, 0.0, 0.0)
            e_al = np.abs((x0 - centre)[:, along])
            inward = (edge - x0[:, axis]) * (-sign)
            sel = np.flatnonzero((inward >= -0.001) & (inward < 0.022) & (e_al < 0.012))
            att = stage.DefinePrim("/PinchTest/grip_attachment", "OmniPhysicsVtxXformAttachment")
            att.CreateRelationship("omniphysics:src0").SetTargets([sim_prim.GetPath()])
            att.CreateRelationship("omniphysics:src1").SetTargets([Sdf.Path("/PinchTest/finger_1")])
            att.CreateAttribute("omniphysics:vtxIndicesSrc0", Sdf.ValueTypeNames.IntArray).Set([int(i) for i in sel])
            att.CreateAttribute("omniphysics:localPositionsSrc1", Sdf.ValueTypeNames.Point3fArray).Set(
                [Gf.Vec3f(*map(float, x0[i] - jc)) for i in sel])
            att.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool).Set(True)
            report["attached_vertices"] = int(len(sel))
        report["mode"] = a.mode
        report["pinch"] = {"centre": centre.round(4).tolist(), "axis": "xy"[axis], "edge": a.edge,
                           "finger_bottom_z": round(z0 - FINGER_HALF[2], 5), "sheet_top_z": round(top, 5)}

        cam_path = "/PinchTest/camera"
        _t = centre + np.array([0, 0, 0.045])
        _e = _t.copy(); _e[axis] += sign * 0.26; _e[along] += 0.16; _e[2] += 0.12
        _e2 = _t.copy(); _e2[axis] += sign * 0.20; _e2[along] += 0.42; _e2[2] += 0.28
        record = {"cameras": {"close": [_e.tolist(), _t.tolist()], "wide": [_e2.tolist(), (_t - [0, 0, 0.03]).tolist()]},
                  "fingers": {}, "shots": {}}
        mesh_prims = [p_ for p_ in stage.Traverse() if p_.IsA(UsdGeom.Mesh)
                      and str(p_.GetPath()).startswith("/root/Deformables/")]

        def record_shot(tag):
            record["shots"][tag] = {
                "points": {str(p_.GetPath()): np.array(p_.GetAttribute("points").Get(), np.float32)
                           for p_ in mesh_prims},
                "fingers": {path: list(op.Get()) for path, op, _s in fingers}}

        for path, op, _s in fingers:
            box = stage.GetPrimAtPath(path + "/box")
            if box:
                record["fingers"][path] = list(UsdGeom.Xformable(box).GetOrderedXformOps()[0].Get())
        if a.render:
            cam = UsdGeom.Camera.Define(stage, cam_path)
            cam.CreateFocalLengthAttr(18.0)
            cam.CreateHorizontalApertureAttr(20.955)
            cam.CreateClippingRangeAttr(Gf.Vec2f(0.01, 50))
            # Camera: in front of and above the pinch, looking at the lifted edge (fixed per cloth, same for
            # every variant: it depends only on the sheet's bounding box, which every variant shares).
            target = centre + np.array([0, 0, 0.045])
            eye = target + np.array([0.0, 0.0, 0.0])
            eye[axis] += sign * 0.26
            eye[along] += 0.16
            eye[2] += 0.12
            m = Gf.Matrix4d().SetLookAt(Gf.Vec3d(*eye), Gf.Vec3d(*target), Gf.Vec3d(0, 0, 1)).GetInverse()
            xf = UsdGeom.Xformable(cam)
            xf.ClearXformOpOrder()
            xf.AddTransformOp().Set(m)
            # A second, wider view.
            cam2 = UsdGeom.Camera.Define(stage, cam_path + "_wide")
            cam2.CreateFocalLengthAttr(18.0)
            cam2.CreateHorizontalApertureAttr(20.955)
            cam2.CreateClippingRangeAttr(Gf.Vec2f(0.01, 50))
            eye2 = target.copy()
            eye2[axis] += sign * 0.20
            eye2[along] += 0.42
            eye2[2] += 0.28
            m2 = Gf.Matrix4d().SetLookAt(Gf.Vec3d(*eye2), Gf.Vec3d(*(target - [0, 0, 0.03])), Gf.Vec3d(0, 0, 1)).GetInverse()
            xf2 = UsdGeom.Xformable(cam2)
            xf2.ClearXformOpOrder()
            xf2.AddTransformOp().Set(m2)
            import omni.replicator.core as rep

            w, h = map(int, a.res.split("x"))
            rps = {n: rep.create.render_product(p, (w, h)) for n, p in (("close", cam_path), ("wide", cam_path + "_wide"))}
            annots = {}
            for n, rp in rps.items():
                an = rep.AnnotatorRegistry.get_annotator("rgb")
                an.attach([rp])
                annots[n] = an
            (out / "frames").mkdir(exist_ok=True)

        physx, sim = get_physx_interface(), get_physx_simulation_interface()
        if a.render:
            stage_id = omni.usd.get_context().get_stage_id()
        else:
            stage_id = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
        sim.attach_stage(stage_id)

        def capture(tag):
            from PIL import Image

            import omni.replicator.core as rep

            for _ in range(4):
                app.update()
            try:
                rep.orchestrator.step(rt_subframes=16, delta_time=0.0, pause_timeline=True)
            except TypeError:
                rep.orchestrator.step(rt_subframes=16)
            for n, an in annots.items():
                d = an.get_data()
                print(f"[capture] {tag} {n} {type(d).__name__} {getattr(d, 'shape', None)}", flush=True)
                if d is not None and getattr(d, "size", 0):
                    Image.fromarray(np.asarray(d)[..., :3]).save(out / "frames" / f"{tag}_{n}.png")

        dt = 1.0 / hz
        n_steps = int(T_END * hz)
        grip = None
        series = []
        worst = {}
        t0 = time.time()
        t = 0.0
        shots = {"t0_start": 0.0, "t1_closed": T_CLOSE, "t2_lifted": T_LIFT + 0.05, "t3_hold_end": T_HOLD,
                 "t4_lowered": T_END - 0.01}
        done_shots = set()
        step_times = []
        for k in range(n_steps + 1):
            gap, lift = finger_plan(t)
            land = min(1.0, t / T_LAND)
            for path, op, s in fingers:
                if a.mode in ("slide", "attach"):
                    p = jaw_pos(0 if s < 0 else 1, t, lift)
                else:
                    p = centre.copy()
                    p[axis] += s * 0.5 * gap
                    p[2] = z0 + 0.03 * (1.0 - land) + lift
                op.Set(Gf.Vec3d(*map(float, p)))
            for tag, ts in shots.items():
                if tag not in done_shots and t >= ts:
                    record_shot(tag)
                    if a.render:
                        capture(tag)
                    done_shots.add(tag)
            ts0 = time.time()
            sim.simulate(dt, t)
            sim.fetch_results()
            step_times.append(time.time() - ts0)
            t += dt
            if k % int(hz / 20) == 0 or k == n_steps:
                x = np.array(sim_prim.GetAttribute("points").Get(), float)
                fin = bool(np.isfinite(x).all())
                if grip is None and t >= T_CLOSE:
                    # the vertices between the fingers when they have closed
                    d = np.abs((x - centre)[:, axis])
                    e = np.abs((x - centre)[:, along])
                    grip = np.flatnonzero((d < 0.5 * CLOSE_GAP) & (e < FINGER_HALF[0] + 0.002))
                    if a.mode in ("slide", "attach"):
                        inward = (edge - x0[:, axis]) * (-sign)
                        grip = np.flatnonzero((inward >= -0.001) & (inward < 0.022) & (e < 0.012))
                    grip_z0 = x0[grip, 2].mean() if len(grip) else float("nan")
                fpos = physx.get_rigidbody_transformation(fingers[0][0])
                row = {"t": round(t, 3), "finite": fin, "finger_lift": round(lift, 4),
                       "finger_z": round(float(fpos["position"][2]), 4) if fpos and fpos.get("ret_val") else None}
                if fin:
                    row["max_z_rise"] = round(float((x[:, 2] - x0[:, 2]).max()), 4)
                    if grip is not None and len(grip):
                        row["grip_rise"] = round(float(x[grip, 2].mean() - grip_z0), 4)
                    if T_CLOSE <= t <= T_HOLD + 0.01 or k == n_steps:
                        m = tri_metrics(x, rest, tri)
                        for key, v in m.items():
                            better_small = key in ("compress_min", "area_ratio_min")
                            if key not in worst or (v < worst[key] if better_small else v > worst[key]):
                                worst[key] = v
                        if abs(t - T_HOLD) < 0.5 / 20 + 1e-9 or (t >= T_HOLD and "at_hold_end" not in report):
                            report["at_hold_end"] = m
                series.append(row)
                if not fin:
                    break
        wall = time.time() - t0
        x = np.array(sim_prim.GetAttribute("points").Get(), float)
        hold = [r for r in series if T_LIFT + 0.1 <= r["t"] <= T_HOLD]
        grip_rise = [r.get("grip_rise") for r in hold if r.get("grip_rise") is not None]
        report.update(
            finite=bool(np.isfinite(x).all()) and all(r["finite"] for r in series),
            n_grip_vertices=int(len(grip)) if grip is not None else 0,
            lift_m=LIFT,
            grip_rise_hold_mean_m=float(np.mean(grip_rise)) if grip_rise else None,
            grip_rise_hold_end_m=grip_rise[-1] if grip_rise else None,
            max_rise_hold_m=max((r.get("max_z_rise", 0) for r in hold), default=None),
            worst_during_grasp=worst,
            ms_per_step=round(1e3 * float(np.mean(step_times)), 3),
            ms_per_step_p95=round(1e3 * float(np.percentile(step_times, 95)), 3),
            wall_s=round(wall, 2), physics_hz=hz,
            final_lowest_z=float(x[:, 2].min()) if np.isfinite(x).all() else None,
            series=series,
        )
        gr = report["grip_rise_hold_end_m"]
        report["held"] = gr is not None and gr > 0.5 * LIFT
        report["slip_m"] = None if gr is None else round(LIFT - gr, 4)
        sim.detach_stage()
    except Exception as exc:  # noqa: BLE001
        import traceback

        report["error"] = f"{type(exc).__name__}: {exc}"
        report["traceback"] = traceback.format_exc()
    try:
        import pickle

        with open(out / "record.pkl", "wb") as fh:
            pickle.dump(record, fh)
    except Exception as exc:  # noqa: BLE001
        report["record_error"] = str(exc)
    (out / "pinch.json").write_text(json.dumps(report, indent=1))
    print(json.dumps({k: v for k, v in report.items() if k not in ("series", "traceback")}, indent=1), flush=True)
    if "traceback" in report:
        print(report["traceback"])
    if own_app:
        app.close()


if __name__ == "__main__":
    main()
