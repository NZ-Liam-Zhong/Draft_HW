"""f7c soft-plug rig (2026-11-15): pull a soft plug's film out of its body and push it back, runtime _SoftJoin stepped.

    <isaac python> plug_test.py --bundle B --mech NAME --out r.json [--rt DIR] [--iters N] [--hold-body] [--pull-mm 30]
Grip = the film nodes within --grip-mm of the node farthest from the patch, DRIVEN (tensor API positions+velocities).
Phases: settle 0.5 s, pull (grip along the pull-out direction -R insert_axis, --pull-mm over 3 s, cosine), hold 0.5 s,
back (to start over 3 s), settle 1.0 s. Samples every 0.05 s: state, force_n, pull_out_n, gap_m.
--iters sets the film's solverPositionIterationCount (PhysX honours E h only when converged, fx7c rt/cal)."""
import argparse, json, math, os, sys, time
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument("--bundle", required=True); ap.add_argument("--mech", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--rt", required=True); ap.add_argument("--iters", type=int, default=None)
ap.add_argument("--hold-body", action="store_true"); ap.add_argument("--pull-mm", type=float, default=30.0)
ap.add_argument("--reseat", action="store_true", help="after settle2: drive the patch node back to 1.5 mm out on the axis over 2 s, stop driving when seated, settle 1 s")
ap.add_argument("--seat-mm", type=float, default=1.5); ap.add_argument("--grip-mm", type=float, default=8.0); ap.add_argument("--pull-s", type=float, default=3.0)
a = ap.parse_args()
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
import numpy as np
import carb
from pxr import Usd, UsdGeom, UsdPhysics, UsdUtils, Sdf
from omni.physx import get_physx_interface, get_physx_simulation_interface
sys.path.insert(0, a.rt)
import mech_runtime
bundle = Path(a.bundle).resolve()
manifest = json.loads((bundle / "manifest.json").read_text())
stage = Usd.Stage.Open(str(bundle / manifest["stage"]))
d = next(m for m in manifest["mechanisms"] if m.get("name") == a.mech)
soft = d["params"]["soft"]; sheet = soft["path"]
body = d["bodies"][0] if soft.get("side") == "b" else d["bodies"][1]
sp = stage.GetPrimAtPath(sheet)
M = UsdGeom.Xformable(sp).ComputeLocalToWorldTransform(0); Mn = np.array([[M[i][j] for j in range(4)] for i in range(4)])
P = np.asarray(sp.GetAttribute("points").Get(), float) @ Mn[:3, :3] + Mn[3, :3]
patch = [int(v) for v in stage.GetPrimAtPath(soft["attachment"]).GetAttribute("omniphysics:vtxIndicesSrc0").Get()]
u = P.mean(0) - P[patch].mean(0); u /= np.linalg.norm(u)  # along the film, away from the patch
proj = (P - P[patch].mean(0)) @ u
edge = np.flatnonzero(proj >= proj.max() - a.grip_mm / 1000)  # the film's far end, full width
c0 = P[edge].mean(0)
if a.iters:
    sp.AddAppliedSchema("PhysxBaseDeformableBodyAPI")
    sp.CreateAttribute("physxDeformableBody:solverPositionIterationCount", Sdf.ValueTypeNames.UInt).Set(int(a.iters))
if a.hold_body:
    UsdPhysics.RigidBodyAPI(stage.GetPrimAtPath(body)).CreateKinematicEnabledAttr(True)
physx, sim = get_physx_interface(), get_physx_simulation_interface()
rt = mech_runtime.MechanismRuntime(stage, manifest, physx, None, bundle)
sk = rt.sticks.get(a.mech)
res = {"bundle": str(bundle), "mech": a.mech, "rt": a.rt, "iters": a.iters, "hold_body": a.hold_body, "grip_nodes": int(len(edge)),
       "patch": patch, "unsupported": rt.unsupported, "init": sk.report() if sk else None, "samples": []}
cache = UsdUtils.StageCache.Get(); sid = cache.Insert(stage).ToLongInt()
carb.settings.get_settings().set_bool("/physics/suppressReadback", True)
sim.attach_stage(sid)
import omni.physics.tensors as tensors, warp as wp
sim.simulate(1e-6, 0.0); sim.fetch_results()
sv = tensors.create_simulation_view("warp", stage_id=sid)
dv = sv.create_surface_deformable_body_view(sheet)
X0 = dv.get_simulation_nodal_positions().numpy()[0]
nmatch = int(np.sum(np.linalg.norm(X0[:len(P)] - P, axis=1) < 2e-3))
res["order_match"] = nmatch
assert dv.count == 1 and nmatch == len(P), "sim nodes != USD points order"
wpts = lambda: dv.get_simulation_nodal_positions().numpy()[0][:len(P)].astype(float)
if sk is not None:
    sk._points = wpts
bp = physx.get_rigidbody_transformation(body)
qb = tuple(map(float, bp["rotation"])) if bp and bp.get("ret_val") else (0, 0, 0, 1)
Rb = np.array(mech_runtime._rot_mat(qb))
pull_dir = (Rb @ np.asarray(d["params"]["insert_axis"], float))  # rss: insert_axis points OUT of the socket (_patch_seats: out = d . axis)
pull_dir /= np.linalg.norm(pull_dir)
res["pull_dir_world"] = pull_dir.round(4).tolist()
hz = float(manifest.get("physics_hz") or 120); dt = 1 / hz
local = P[edge] - c0; prev = c0.copy(); idx = wp.array(np.array([0], dtype=np.uint32), dtype=wp.uint32, device="cuda:0")
off = pull_dir * a.pull_mm / 1000
t, tw = 0.0, time.time()
anc_local = np.asarray(sk.local, float).mean(0) if sk is not None else None
seat_from = None
def _oside():
    if sk is None: return None
    bp_ = physx.get_rigidbody_transformation(body); pb_ = np.asarray(bp_["position"], float); R_ = np.array(mech_runtime._rot_mat(tuple(map(float, bp_["rotation"]))))
    dd = (wpts()[patch].mean(0) - pb_) @ R_ - anc_local; ax = np.asarray(d["params"]["insert_axis"], float); ax = ax / np.linalg.norm(ax)
    o = float(dd @ ax); return [round(o * 1000, 2), round(float(np.linalg.norm(dd - o * ax)) * 1000, 2)]
for ph, dur in [("settle", 0.5), ("pull", a.pull_s), ("hold", 0.5), ("back", a.pull_s), ("settle2", 1.0)] + ([("reseat", 2.0), ("seated", 1.0)] if a.reseat else []):
    n = int(round(dur * hz)); print('PHASE', ph, 't', round(t, 3), 'wall', round(time.time() - tw, 1), flush=True)
    for i in range(n):
        f = (i + 1) / n
        if ph in ("reseat", "seated"):
            if ph == "reseat" and sk is not None and not sk.joined:
                bp_ = physx.get_rigidbody_transformation(body); pb_ = np.asarray(bp_["position"], float); R_ = np.array(mech_runtime._rot_mat(tuple(map(float, bp_["rotation"]))))
                goal = pb_ + R_ @ (anc_local + a.seat_mm / 1000 * np.asarray(d["params"]["insert_axis"], float))
                if seat_from is None:
                    seat_from = wpts()[patch].mean(0)
                ptgt = seat_from + (goal - seat_from) * (0.5 - 0.5 * math.cos(math.pi * f))
                X = dv.get_simulation_nodal_positions().numpy().copy(); V = dv.get_simulation_nodal_velocities().numpy().copy()
                X[0, patch] = ptgt; V[0, patch] = 0.0
                dv.set_simulation_nodal_positions(wp.array(X.astype(np.float32), dtype=wp.float32, device="cuda:0"), idx)
                dv.set_simulation_nodal_velocities(wp.array(V.astype(np.float32), dtype=wp.float32, device="cuda:0"), idx)
            sim.simulate(dt, t); sim.fetch_results(); t += dt
            rt.step(t)
            if sk is not None and sk.joined and "seat_trace" not in res:
                res["seat_trace"] = []
            if "seat_trace" in res and len(res["seat_trace"]) < int(0.4 * hz):
                bp_ = physx.get_rigidbody_transformation(body); pb_ = np.asarray(bp_["position"], float); R_ = np.array(mech_runtime._rot_mat(tuple(map(float, bp_["rotation"]))))
                loc = (wpts()[patch].mean(0) - pb_) @ R_
                res["seat_trace"].append({"t": round(t, 4), "node_from_anchor_mm": ((loc - anc_local) * 1000).round(3).tolist(),
                                          "held_mm": ((np.asarray(sk._held).mean(0) - anc_local) * 1000).round(3).tolist(), "force_n": sk.last.get("force_n")})
            if i % max(1, int(round(0.05 * hz))) == 0 or i == n - 1:
                r = sk.report() if sk else {}
                res["samples"].append({"t": round(t, 3), "phase": ph, "state": r.get("state"), "force_n": r.get("force_n"), "pull_out_n": r.get("pull_out_n"),
                                       "gap_m": r.get("gap_m"), "grip_off_mm": None, "seat_out_side_mm": _oside(), "patch_xyz": wpts()[patch].mean(0).round(5).tolist(),
                                       "att_on": bool(stage.GetPrimAtPath(soft["attachment"]).GetAttribute("omniphysics:attachmentEnabled").Get())})
            continue
        tgt = c0 + (off * (0.5 - 0.5 * math.cos(math.pi * f)) if ph == "pull" else off if ph == "hold" else
                    off * (0.5 + 0.5 * math.cos(math.pi * f)) if ph == "back" else 0 * off)
        X = dv.get_simulation_nodal_positions().numpy().copy(); V = dv.get_simulation_nodal_velocities().numpy().copy()
        X[0, edge] = tgt + local; V[0, edge] = (tgt - prev) / dt; prev = np.array(tgt, float)
        dv.set_simulation_nodal_positions(wp.array(X.astype(np.float32), dtype=wp.float32, device="cuda:0"), idx)
        dv.set_simulation_nodal_velocities(wp.array(V.astype(np.float32), dtype=wp.float32, device="cuda:0"), idx)
        sim.simulate(dt, t); sim.fetch_results(); t += dt
        rt.step(t)
        if i % max(1, int(round(0.05 * hz))) == 0 or i == n - 1 or t < 0.05:
            r = sk.report() if sk else {}
            Xn = wpts()
            res["samples"].append({"t": round(t, 3), "phase": ph, "state": r.get("state"), "force_n": r.get("force_n"),
                                   "pull_out_n": r.get("pull_out_n"), "gap_m": r.get("gap_m"), "torque_nm": r.get("torque_nm"),
                                   "grip_off_mm": round(float((tgt - c0) @ pull_dir) * 1000, 2),
                                   "patch_xyz": Xn[patch].mean(0).round(5).tolist(),
                                   "att_on": bool(stage.GetPrimAtPath(soft["attachment"]).GetAttribute("omniphysics:attachmentEnabled").Get())})
res["final"] = sk.report() if sk else None
res["wall_s"] = round(time.time() - tw, 1); res["finite"] = bool(np.isfinite(wpts()).all())
by = {}
for s in res["samples"]:
    by.setdefault(s["phase"], []).append(s)
res["summary"] = {ph: {"state_end": v[-1]["state"], "force_max": max((x["force_n"] or 0) for x in v), "gap_end": v[-1]["gap_m"]} for ph, v in by.items()}
Path(a.out).write_text(json.dumps(res, indent=1, default=str))
print(json.dumps(res["summary"]))
app.close()
