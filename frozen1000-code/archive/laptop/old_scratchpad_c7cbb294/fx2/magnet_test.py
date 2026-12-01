"""magnet_test.py --bundle B --rt DIR --out OUT.json : functional test of the screwdriver_magnet snap (fixer2, 2026-11-13).
The screwdriver is made kinematic (the test's 'hand') and held tip-down; mech_runtime stepped every physics step.
 A pickup: tiny_screw starts 2.5 mm below its on-tip pose and tilted 0.5 rad (inside pos_tol 3 mm / rot_tol 1.6 rad)
   -> must snap and hang on the tip.
 B carry: the driver moves 80 mm up and 60 mm sideways over 1.2 s -> the screw must stay on the tip (< 1.5 mm).
 C pull-off: 0.5 N down on the screw (2.5x the 0.2 N magnet) -> must let go (separate) and fall.
 D control: driver held 12 mm from a screw (outside pos_tol) for 0.5 s -> must NOT snap."""
import argparse, json, math, sys
from pathlib import Path
ap = argparse.ArgumentParser()
for k in ("--bundle", "--rt", "--out"): ap.add_argument(k, required=True)
a = ap.parse_args()
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
import numpy as np, carb
from pxr import Usd, UsdGeom, UsdPhysics, UsdUtils, Gf, PhysicsSchemaTools
from omni.physx import get_physx_interface, get_physx_simulation_interface
sys.path.insert(0, a.rt)
import mech_runtime
bundle = Path(a.bundle).resolve(); manifest = json.loads((bundle / "manifest.json").read_text())
stage = Usd.Stage.Open(str(bundle / manifest["stage"]))
DRV, SCR = "/root/Objects/screwdriver", "/root/Objects/tiny_screw"
pd, ps = stage.GetPrimAtPath(DRV), stage.GetPrimAtPath(SCR)
UsdPhysics.RigidBodyAPI(pd).CreateKinematicEnabledAttr(True)
p0 = np.array(manifest["body_poses_xyz_xyzw"][DRV][:3]) + np.array([0, 0, 0.10])
def set_pose(prim, p, q=(0, 0, 0, 1)):
    xf = UsdGeom.Xformable(prim); ops = {o.GetOpName(): o for o in xf.GetOrderedXformOps()}
    ops["xformOp:translate"].Set(Gf.Vec3d(*map(float, p)))
    ops["xformOp:orient"].Set(type(ops["xformOp:orient"].Get())(float(q[3]), float(q[0]), float(q[1]), float(q[2])))
# Hand-over as in the clip ("the screwdriver's magnetic tip takes the screw from the left fingertips"): the screw is
# held in the air by the omitted fingers (gravity off on it = held), tilted 0.5 rad; the driver comes down onto its head.
from pxr import PhysxSchema
PhysxSchema.PhysxRigidBodyAPI.Apply(ps).CreateDisableGravityAttr(True)
s0 = np.array(manifest["body_poses_xyz_xyzw"][SCR][:3]) + np.array([0, 0, 0.05])
tilt = 0.5
set_pose(ps, s0, (math.sin(tilt / 2), 0, 0, math.cos(tilt / 2)))
p0 = s0 + np.array([0, 0, 0.03])                           # the driver starts 30 mm above it, tip down (armed: apart)
set_pose(pd, p0)
W = 1e-4 * 9.81
physx, sim = get_physx_interface(), get_physx_simulation_interface()
rt = mech_runtime.MechanismRuntime(stage, manifest, physx, None, bundle)
SID = UsdUtils.StageCache.Get().Insert(stage).ToLongInt(); sim.attach_stage(SID)
SCR_INT = PhysicsSchemaTools.sdfPathToInt(SCR)
hz = float(manifest.get("physics_hz") or 120); dt = 1 / hz; t = 0.0
def pos(path):
    g = physx.get_rigidbody_transformation(path); return np.array(g["position"]), np.array(g["rotation"])
def tip_gap():
    (pdv, qd), (psv, _) = pos(DRV), pos(SCR)
    return float(np.linalg.norm(psv - (pdv + np.array([0, 0, -0.0005]))))
res = {"phases": {}}
def run(name, secs, drive=None, force=None):
    global t
    n = int(round(secs * hz)); seen = []; gaps = []; dpos = []
    for i in range(n):
        if drive is not None:
            set_pose(pd, drive(i / n))
        if force is not None:
            sim.apply_force_at_pos(SID, SCR_INT, carb.Float3(*map(float, force)), carb.Float3(*map(float, pos(SCR)[0])))
        sim.simulate(dt, t); sim.fetch_results(); t += dt; rt.step(t)
        seen.append(rt.state("screwdriver_magnet")); gaps.append(tip_gap()); dpos.append(pos(DRV)[0].tolist())
    res["phases"][name] = {"end": seen[-1], "states_seen": sorted(set(seen)), "tip_gap_end_mm": float(round(1000 * gaps[-1], 2)),
                           "tip_gap_max_mm": float(round(1000 * max(gaps), 2)), "driver_end": [float(round(x, 4)) for x in dpos[-1]],
                           "screw_end": [round(float(x), 4) for x in pos(SCR)[0]]}
touch = s0 + np.array([0, 0, 0.0005 + 0.002])              # tip 2 mm short of the on-tip pose (inside pos_tol 3 mm)
run("A_approach", 0.5, drive=lambda f: p0 + (touch - p0) * min(1.0, 1.25 * f))
run("A_pickup", 0.3, drive=lambda f: touch)
p0 = touch; p1 = touch + np.array([0.06, 0, 0.08])
run("B_carry", 1.2, drive=lambda f: p0 + (p1 - p0) * f, force=(0, 0, -10 * W))   # fingers let go: 10x its weight as load
run("B_hold", 0.4, drive=lambda f: p1, force=(0, 0, -10 * W))
run("C_pulloff", 0.6, drive=lambda f: p1, force=(0, 0, -0.5))   # 2.5x the 0.2 N magnet
run("C_after", 0.6, drive=lambda f: p1, force=(0, 0, -10 * W))
# D control: the driver hovers 15 mm above the dropped screw (outside pos_tol) -> must stay separate
sd = pos(SCR)[0]
run("D_hover_control", 0.6, drive=lambda f: p1 + (sd + np.array([0, 0, 0.015]) - p1) * min(1.0, 2 * f), force=(0, 0, -10 * W))
# D: control, a fresh screw pose 12 mm off the tip (outside pos_tol), held there by the drive of the driver only
ph = res["phases"]
res["pickup_ok"] = bool(ph["A_pickup"]["end"] == "snapped" and ph["A_pickup"]["tip_gap_end_mm"] < 1.5)
res["carry_ok"] = bool(ph["B_carry"]["states_seen"] == ["snapped"] and ph["B_carry"]["tip_gap_max_mm"] < 1.5 and abs(ph["B_carry"]["driver_end"][2] - p1[2]) < 0.005)
res["pulloff_ok"] = bool(ph["C_after"]["end"] == "separate" and ph["C_after"]["tip_gap_end_mm"] > 6)
res["note"] = "screw held in the air (gravity off = the fingers) for the hand-over; 10x its weight applied as load after"
res["no_snap_out_of_reach"] = ph["D_hover_control"]["states_seen"] == ["separate"]
res["pass"] = res["pickup_ok"] and res["carry_ok"] and res["pulloff_ok"] and res["no_snap_out_of_reach"]
res["events"] = rt.report()["mechanisms"].get("screwdriver_magnet")
Path(a.out).write_text(json.dumps(res, indent=1, default=str))
print(json.dumps({k: res[k] for k in ("pass", "pickup_ok", "carry_ok", "pulloff_ok", "no_snap_out_of_reach")}), json.dumps(ph))
app.close()
