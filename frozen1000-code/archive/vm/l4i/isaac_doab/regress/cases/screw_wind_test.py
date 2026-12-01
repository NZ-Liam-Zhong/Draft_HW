"""Regression case: a cracked / re-threaded screw keeps its thread friction (fixer 1c, 2026-11-13).

    <isaac python> screw_wind_test.py --bundle B --screw NAME --rt DIR --out OUT.json

usd_export writes threaded_turn's angular drive damping = 0 while the joint is disabled (value in customData
rss:drive_damping). mech_runtime must restore it when it enables the threaded joints (crack, thread) and zero it when it
disables them (unthread), else the screw is undamped and winds out under gravity (019fd5fb screw_08).
Phases (mech_runtime stepped every physics step):
  rest 0.5 s (seated) -> twist the screw about its axis with 3x the crack torque until the runtime reports
  threaded (crack, <= 1.5 s) -> let go, hold 2 s: axial wind-out -> the runtime disables then re-enables the threaded
  joints (its unthread / thread path) -> hold 1 s: wind-out again.
pass: crack seen, damping on the turn drive == rss:drive_damping while threaded and 0 while disabled, and wind-out
< 0.5 mm in each hold."""
import argparse, json, math, sys
from pathlib import Path

ap = argparse.ArgumentParser()
for k in ("--bundle", "--screw", "--rt", "--out"):
    ap.add_argument(k, required=True)
a = ap.parse_args()
from isaacsim import SimulationApp

app = SimulationApp({"headless": True})
import carb
import numpy as np
from pxr import PhysicsSchemaTools, Usd, UsdPhysics, UsdUtils
from omni.physx import get_physx_interface, get_physx_simulation_interface

sys.path.insert(0, a.rt)
import mech_runtime

bundle = Path(a.bundle).resolve()
manifest = json.loads((bundle / "manifest.json").read_text())
stage = Usd.Stage.Open(str(bundle / manifest["stage"]))
physx, sim = get_physx_interface(), get_physx_simulation_interface()
rt = mech_runtime.MechanismRuntime(stage, manifest, physx, None, bundle)
scr = rt.screws[a.screw]
d = next(m for m in manifest["mechanisms"] if m["name"] == a.screw)
crack_t = float(((d.get("triggers") or {}).get("crack") or {}).get("torque_nm") or (d.get("break") or {}).get("torque") or 0.3)
turn = [j for j in scr.j_thread if j.endswith("threaded_turn")]
SID = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
sim.attach_stage(SID)
BOLT = PhysicsSchemaTools.sdfPathToInt(scr.b)
hz = float(manifest.get("physics_hz") or 120)
dt, t = 1.0 / hz, 0.0
res = {"screw": a.screw, "crack_torque_nm": crack_t, "turn_joints": turn, "phases": {}}


def damping():
    out = []
    for j in turn:
        p = stage.GetPrimAtPath(j)
        drv = UsdPhysics.DriveAPI.Get(p, "angular")
        out.append({"enabled": bool(UsdPhysics.Joint(p).GetJointEnabledAttr().Get()),
                    "damping": float(drv.GetDampingAttr().Get()) if drv and drv.GetDampingAttr().Get() is not None else None,
                    "authored": p.GetCustomDataByKey("rss:drive_damping")})
    return out


def axial():
    return float(scr.last.get("axial_m", float("nan")))


def run(name, secs, torque=None, until=None):
    global t
    n = int(round(secs * hz))
    ax0, states = None, set()
    for i in range(n):
        if torque is not None:
            got = physx.get_rigidbody_transformation(scr.a)
            qa = tuple(got["rotation"]) if got and got.get("ret_val") else (0, 0, 0, 1)
            ax_w = np.array(mech_runtime._rot(qa, tuple(scr.axis)))
            sim.apply_torque(SID, BOLT, carb.Float3(*map(float, ax_w * torque)))
        sim.simulate(dt, t)
        sim.fetch_results()
        t += dt
        rt.step(t)
        if ax0 is None:
            ax0 = axial()
        states.add(scr.state)
        if until and scr.state == until:
            break
    res["phases"][name] = {"end": scr.state, "states_seen": sorted(states), "axial_start_m": round(ax0, 6),
                           "axial_end_m": round(axial(), 6), "wind_out_m": round(axial() - ax0, 6), "damping": damping()}


run("rest", 0.5)
for sgn in (1.0, -1.0):  # the loosening direction depends on the thread's hand
    run(f"crack_{'+' if sgn > 0 else '-'}", 1.5, torque=sgn * 3.0 * crack_t, until="threaded")
    if scr.state == "threaded":
        break
cracked = scr.state == "threaded"
run("hold_after_crack", 2.0)
scr._set(scr.j_thread, False)
res["damping_while_disabled"] = damping()
scr._set(scr.j_thread, True)
res["damping_after_rethread"] = damping()
run("hold_after_rethread", 1.0)
ph = res["phases"]


def damp_ok(rows, on):
    return bool(rows) and all(r["damping"] is not None and r["authored"] is not None and
                              abs(r["damping"] - (float(r["authored"]) if on else 0.0)) < 1e-9 for r in rows)


res["cracked"] = cracked
res["damping_restored_on_crack"] = damp_ok(ph["hold_after_crack"]["damping"], True)
res["damping_zero_when_disabled"] = damp_ok(res["damping_while_disabled"], False)
res["damping_restored_on_rethread"] = damp_ok(res["damping_after_rethread"], True)
res["no_wind_out_after_crack"] = abs(ph["hold_after_crack"]["wind_out_m"]) < 5e-4
res["no_wind_out_after_rethread"] = abs(ph["hold_after_rethread"]["wind_out_m"]) < 5e-4
res["pass"] = all(res[k] for k in ("cracked", "damping_restored_on_crack", "damping_zero_when_disabled",
                                   "damping_restored_on_rethread", "no_wind_out_after_crack", "no_wind_out_after_rethread"))
Path(a.out).write_text(json.dumps(res, indent=2, default=str))
print("SCREW_WIND " + json.dumps({k: res[k] for k in ("pass", "cracked", "damping_restored_on_crack", "damping_zero_when_disabled",
                                                     "damping_restored_on_rethread", "no_wind_out_after_crack", "no_wind_out_after_rethread")}
                                 | {"wind_out_mm": [round(ph[p]["wind_out_m"] * 1000, 3) for p in ("hold_after_crack", "hold_after_rethread")]}), flush=True)
app.close()
