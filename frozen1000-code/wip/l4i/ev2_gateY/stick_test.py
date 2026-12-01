"""Scripted peel + re-lay of a stick in Isaac with the level-2 mech_runtime stick rule (round 3, 2026-11-13).

    <isaac python> stick_test.py --bundle B --stick NAME --out result.json [--restick] [--edge-mm 4]
A kinematic 'grip' (no collider) is attached to the sheet's +x edge nodes (a pinch), then moved: settle 0.5 s,
peel (up 40 mm and back 50 mm over 2 s), hold 0.5 s, re-lay (back down onto the start over 2 s), let go, settle 1.5 s.
The runtime (mech_runtime._Stick) is stepped every physics step; state / bond count are sampled every 0.1 s.
"""
import argparse, json, math, os, sys, time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--bundle", required=True); ap.add_argument("--stick", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--restick", action="store_true"); ap.add_argument("--edge-mm", type=float, default=4.0)
ap.add_argument("--rt", default=str(Path.home() / "rss/isaac_doab/level2"))
ap.add_argument("--hold-body", action="store_true", help="hold the stick's body still (a hand pressing it down) while peeling")
ap.add_argument("--drive", action="store_true", help="drive the grip nodes directly (tensor API node positions+velocities) instead of a vtx-xform attachment")
ap.add_argument("--no-bonds", action="store_true", help="control: stick attachment disabled, runtime not stepped (free sheet)")
ap.add_argument("--free-x", type=float, default=None, help="test: at peel start rewrite the stick attachment keeping only bonds with rest x < this; runtime not stepped")
ap.add_argument("--recreate", action="store_true", help="with --free-x: disable the old attachment and author a NEW attachment prim with the kept bonds")
ap.add_argument("--split", action="store_true", help="with --free-x: at load split the stick attachment into one attachment prim per bond; release = disable that prim")
ap.add_argument("--peel-up", type=float, default=0.04); ap.add_argument("--peel-back", type=float, default=0.05)
a = ap.parse_args()
if a.restick:
    os.environ["RSS_STICK_RESTICK"] = "1"
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics, UsdUtils, Gf, Sdf
from omni.physx import get_physx_interface, get_physx_simulation_interface
sys.path.insert(0, a.rt)
import mech_runtime
bundle = Path(a.bundle).resolve()
manifest = json.loads((bundle / "manifest.json").read_text())
stage = Usd.Stage.Open(str(bundle / manifest["stage"]))
d = next(m for m in manifest["mechanisms"] if m.get("name") == a.stick)
sheet = d["bodies"][0]
sp = stage.GetPrimAtPath(sheet)
M = UsdGeom.Xformable(sp).ComputeLocalToWorldTransform(0)
Mn = np.array([[M[i][j] for j in range(4)] for i in range(4)])
P = np.asarray(sp.GetAttribute("points").Get(), float) @ Mn[:3, :3] + Mn[3, :3]
edge = np.flatnonzero(P[:, 0] >= P[:, 0].max() - a.edge_mm / 1000)
c0 = P[edge].mean(0)
g = UsdGeom.Xform.Define(stage, "/root/PeelGrip")
top = UsdGeom.Xformable(g); op = top.AddTranslateOp(); op.Set(Gf.Vec3d(*c0))
UsdPhysics.RigidBodyAPI.Apply(g.GetPrim()).CreateKinematicEnabledAttr(True)
UsdPhysics.MassAPI.Apply(g.GetPrim()).CreateMassAttr(0.01)
if not a.drive:
    grip = stage.DefinePrim("/root/PeelGrip/pinch", "OmniPhysicsVtxXformAttachment")
    grip.CreateRelationship("omniphysics:src0").SetTargets([Sdf.Path(sheet)])
    grip.CreateRelationship("omniphysics:src1").SetTargets([Sdf.Path("/root/PeelGrip")])
    grip.CreateAttribute("omniphysics:vtxIndicesSrc0", Sdf.ValueTypeNames.IntArray).Set([int(i) for i in edge])
    grip.CreateAttribute("omniphysics:localPositionsSrc1", Sdf.ValueTypeNames.Point3fArray).Set([Gf.Vec3f(*map(float, p - c0)) for p in P[edge]])
    gen = grip.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool); gen.Set(True)
else:
    class _G:
        def Set(self, v): pass
    gen = _G()
if a.hold_body:
    UsdPhysics.RigidBodyAPI(stage.GetPrimAtPath(d["bodies"][1])).CreateKinematicEnabledAttr(True)
physx, sim = get_physx_interface(), get_physx_simulation_interface()
rt = mech_runtime.MechanismRuntime(stage, manifest, physx, None, bundle)
sk = rt.sticks.get(a.stick)
split = []
if a.split and sk is not None:
    old = stage.GetPrimAtPath(sk.att_path)
    vi = list(old.GetAttribute("omniphysics:vtxIndicesSrc0").Get()); lp = list(old.GetAttribute("omniphysics:localPositionsSrc1").Get())
    for k, (v_, l_) in enumerate(zip(vi, lp)):
        nw = stage.DefinePrim(sk.att_path + "_b%03d" % k, old.GetTypeName())
        for rel in ("omniphysics:src0", "omniphysics:src1"):
            nw.CreateRelationship(rel).SetTargets(old.GetRelationship(rel).GetTargets())
        for an in old.GetAttributes():
            if an.GetName().startswith("omniphysics:") and an.Get() is not None and an.GetName() not in ("omniphysics:vtxIndicesSrc0", "omniphysics:localPositionsSrc1"):
                nw.CreateAttribute(an.GetName(), an.GetTypeName()).Set(an.Get())
        nw.CreateAttribute("omniphysics:vtxIndicesSrc0", Sdf.ValueTypeNames.IntArray).Set([int(v_)])
        nw.CreateAttribute("omniphysics:localPositionsSrc1", Sdf.ValueTypeNames.Point3fArray).Set([l_])
        nw.GetAttribute("omniphysics:attachmentEnabled").Set(True)
        split.append((int(v_), nw))
    old.GetAttribute("omniphysics:attachmentEnabled").Set(False)
if a.no_bonds and sk is not None:
    stage.GetPrimAtPath(sk.att_path).GetAttribute("omniphysics:attachmentEnabled").Set(False); sk = None
res = {"bundle": str(bundle), "stick": a.stick, "grip_nodes": int(len(edge)), "restick_forced": a.restick,
       "unsupported": rt.unsupported, "init": sk.report() if sk else None, "samples": []}
cache = UsdUtils.StageCache.Get(); sid = cache.Insert(stage).ToLongInt()
if a.drive:
    import carb
    carb.settings.get_settings().set_bool("/physics/suppressReadback", True)
sim.attach_stage(sid)
drv = None
if a.drive:
    import omni.physics.tensors as tensors, carb
    sim.simulate(1e-6, 0.0); sim.fetch_results()
    sv = tensors.create_simulation_view("warp", stage_id=sid)
    dv = sv.create_surface_deformable_body_view(sheet)
    X0 = dv.get_simulation_nodal_positions().numpy()[0]
    nmatch = int(np.sum(np.linalg.norm(X0[:len(P)] - P, axis=1) < 2e-3))
    print("DRIVE count", dv.count, "nodes", X0.shape, "usd", P.shape, "order-match", nmatch, flush=True)
    assert dv.count == 1 and nmatch == len(P), "sim nodes != USD points order"
    def _wpts():
        return dv.get_simulation_nodal_positions().numpy()[0][:len(P)].astype(float)
    if sk is not None:
        sk._points = _wpts   # runtime readout from the GPU nodes (USD readback suppressed in drive mode)
    drv = {"view": dv, "local": P[edge] - c0, "prev": c0.copy()}
    res_drive = {"count": int(dv.count), "order_match": nmatch}
hz = float(manifest.get("physics_hz") or 120); dt = 1 / hz
phases = [("settle", 0.5), ("peel", 2.0), ("hold", 0.5), ("relay", 2.0), ("release", 1.5)]
off_peel = np.array([-a.peel_back, 0.0, a.peel_up])
t, t_wall = 0.0, time.time()
for ph, dur in phases:
    n = int(round(dur * hz))
    for i in range(n):
        f = (i + 1) / n
        if ph == "peel":
            tgt = c0 + off_peel * (0.5 - 0.5 * math.cos(math.pi * f))
        elif ph == "hold":
            tgt = c0 + off_peel
        elif ph == "relay":
            tgt = c0 + off_peel * (0.5 + 0.5 * math.cos(math.pi * f))
        else:
            tgt = c0
        if ph == "release" and i == 0:
            gen.Set(False)
        op.Set(Gf.Vec3d(*tgt))
        if drv is not None and not (ph == "release"):
            dv = drv["view"]; X = dv.get_simulation_nodal_positions().numpy().copy(); V = dv.get_simulation_nodal_velocities().numpy().copy()
            X[0, edge] = tgt + drv["local"]; V[0, edge] = (tgt - drv["prev"]) / dt
            import warp as wp
            idx = wp.array(np.array([0], dtype=np.uint32), dtype=wp.uint32, device="cuda:0")
            dv.set_simulation_nodal_positions(wp.array(X.astype(np.float32), dtype=wp.float32, device="cuda:0"), idx)
            dv.set_simulation_nodal_velocities(wp.array(V.astype(np.float32), dtype=wp.float32, device="cuda:0"), idx)
        if drv is not None:
            drv["prev"] = np.array(tgt, float)
        sim.simulate(dt, t); sim.fetch_results(); t += dt
        if a.free_x is not None:
            if ph == "peel" and i == 0:
                sk.alive[:] = P[sk.vtx, 0] < a.free_x
                if a.split:
                    keep = set(int(v_) for v_ in sk.vtx[sk.alive])
                    for v_, nw in split:
                        nw.GetAttribute("omniphysics:attachmentEnabled").Set(v_ in keep)
                    res["free_x_alive"] = int(sk.alive.sum()); continue_write = False
                elif a.recreate:
                    old = stage.GetPrimAtPath(sk.att_path); old.GetAttribute("omniphysics:attachmentEnabled").Set(False)
                    newp = sk.att_path + "_r1"; nw = stage.DefinePrim(newp, old.GetTypeName())
                    for rel in ("omniphysics:src0", "omniphysics:src1"):
                        nw.CreateRelationship(rel).SetTargets(old.GetRelationship(rel).GetTargets())
                    for an in old.GetAttributes():
                        if an.GetName().startswith("omniphysics:") and an.Get() is not None:
                            nw.CreateAttribute(an.GetName(), an.GetTypeName()).Set(an.Get())
                    sk.att = nw; sk.att_path = newp
                if not a.split:
                    sk._write()
                res["free_x_alive"] = int(sk.alive.sum())
        elif not a.no_bonds:
            rt.step(t)
        if ph == "hold" and i == n - 1:
            _X = _wpts() if drv is not None else np.asarray(sp.GetAttribute("points").Get(), float) @ Mn[:3, :3] + Mn[3, :3]
            res["hold_dump"] = {"X": _X.round(5).tolist(), "P0": P.round(5).tolist(), "edge": [int(e) for e in edge],
                                "vtx": [int(v) for v in sk.vtx] if sk else [], "alive": [bool(x) for x in sk.alive] if sk else []}
        if i % max(1, int(round(0.1 * hz))) == 0 or i == n - 1:
            r = sk.report() if sk else {}
            res["samples"].append({"t": round(t, 3), "phase": ph, "state": r.get("state"), "bonds": r.get("bonds"),
                                   "att_enabled": bool(stage.GetPrimAtPath(sk.att_path).GetAttribute("omniphysics:attachmentEnabled").Get()) if sk else None,
                                   "max_stretch_alive_m": r.get("max_stretch_alive_m"), "let_go_lift_m": r.get("let_go_lift_m"), "max_pull_alive_n": r.get("max_pull_alive_n"), "front_bonds": r.get("front_bonds"), "grip_z": round(float(tgt[2]), 4), "grip_xyz": [round(float(v), 4) for v in tgt], "grip_nodes_xyz": [round(float(v), 4) for v in (_wpts()[edge].mean(0) if drv else [0, 0, 0])],
                                   "grip_nodes_z": round(float(((drv and _wpts()[edge] if drv else np.asarray(sp.GetAttribute("points").Get(), float)[edge] @ Mn[:3, :3] + Mn[3, :3]))[:, 2].mean()), 4),
                                   "body_z": (lambda g_: round(float(g_["position"][2]), 4) if g_ and g_.get("ret_val") else None)(physx.get_rigidbody_transformation(d["bodies"][1])),
                                   "grip_body_z": (lambda g_: round(float(g_["position"][2]), 4) if g_ and g_.get("ret_val") else None)(physx.get_rigidbody_transformation("/root/PeelGrip"))})
res["final"] = sk.report() if sk else None
res["wall_s"] = round(time.time() - t_wall, 1)
pts = np.asarray(sp.GetAttribute("points").Get(), float)
res["finite"] = bool(np.isfinite(pts).all())
by = {}
for s in res["samples"]:
    by.setdefault(s["phase"], []).append(s)
res["summary"] = {ph: {"state_end": v[-1]["state"], "bonds_end": v[-1]["bonds"], "bonds_min": min((x["bonds"] or 0) for x in v)} for ph, v in by.items()}
Path(a.out).write_text(json.dumps(res, indent=1, default=str))
print(json.dumps(res["summary"]))
app.close()
