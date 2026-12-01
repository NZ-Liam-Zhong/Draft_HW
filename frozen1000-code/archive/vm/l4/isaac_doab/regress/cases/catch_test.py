"""Regression case for the snap CATCH (articulation-internal snap as a capped D6 drive), 2026-11-13.

    <isaac python> catch_test.py --bundle B --snap NAME --cover PRIM --chassis PRIM --rt DIR --out OUT.json
Phases (mech_runtime stepped every physics step): rest 1 s (must stay snapped), push the cover open at its top edge
with a force giving 2x the catch's torque cap for 1.5 s (must let go: separate), let go 0.5 s, push it closed for 1.5 s
(must re-latch: snapped), rest 1 s (must hold)."""
import argparse, json, math, sys
from pathlib import Path
ap = argparse.ArgumentParser()
for k in ("--bundle", "--snap", "--cover", "--chassis", "--rt", "--out"): ap.add_argument(k, required=True)
a = ap.parse_args()
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
import numpy as np, carb
from pxr import Usd, UsdGeom, UsdUtils
from omni.physx import get_physx_interface, get_physx_simulation_interface
sys.path.insert(0, a.rt)
import mech_runtime
bundle = Path(a.bundle).resolve(); manifest = json.loads((bundle / "manifest.json").read_text())
stage = Usd.Stage.Open(str(bundle / manifest["stage"]))
d = next(m for m in manifest["mechanisms"] if m["name"] == a.snap)
catch = (d.get("params") or {}).get("catch") or {}
cap = float(catch.get("break_torque_nm") or d["break"]["torque"])
bc = UsdGeom.BBoxCache(0, ["default", "render", "proxy", "guide"])
cb = bc.ComputeWorldBound(stage.GetPrimAtPath(a.cover)).ComputeAlignedRange()
hb = bc.ComputeWorldBound(stage.GetPrimAtPath(a.chassis)).ComputeAlignedRange()
lo, hi = np.array(cb.GetMin()), np.array(cb.GetMax())
top = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2]])
out_dir = ((lo + hi) / 2 - (np.array(hb.GetMin()) + np.array(hb.GetMax())) / 2) * np.array([1, 1, 0])
out_dir /= np.linalg.norm(out_dir)
lever = max(0.05, float(hi[2] - lo[2]))
F = 2.0 * cap / lever
physx, sim = get_physx_interface(), get_physx_simulation_interface()
rt = mech_runtime.MechanismRuntime(stage, manifest, physx, None, bundle)
SID = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
sim.attach_stage(SID)
from pxr import PhysicsSchemaTools
COVER_INT = PhysicsSchemaTools.sdfPathToInt(a.cover)
hz = float(manifest.get("physics_hz") or 120); dt = 1 / hz; t = 0.0
res = {"snap": a.snap, "cap_torque_nm": cap, "push_force_n": round(F, 2), "lever_m": round(lever, 3), "phases": {}}
def run(name, secs, force=None):
    global t
    n = int(round(secs * hz)); states = []
    for i in range(n):
        if force is not None:
            got = physx.get_rigidbody_transformation(a.cover)
            p = np.array(got["position"]) if got and got.get("ret_val") else top
            sim.apply_force_at_pos(SID, COVER_INT, carb.Float3(*map(float, force)), carb.Float3(*map(float, top)))
        sim.simulate(dt, t); sim.fetch_results(); t += dt; rt.step(t)
        if i % 6 == 0:
            states.append(rt.state(a.snap))
    res["phases"][name] = {"end": rt.state(a.snap), "states_seen": sorted(set(states))}
run("rest", 1.0)
run("push_open", 1.5, out_dir * F)
run("let_go", 0.5)
run("push_closed", 1.5, -out_dir * F)
run("rest_after", 1.0)
ph = res["phases"]
res["holds_at_rest"] = ph["rest"]["states_seen"] == [d["break"]["from_state"]]
res["opens_over_cap"] = "separate" in ph["push_open"]["states_seen"] or ph["push_open"]["end"] != d["break"]["from_state"]
res["relatches_on_close"] = ph["rest_after"]["end"] == d["break"]["from_state"]
res["pass"] = res["holds_at_rest"] and res["opens_over_cap"] and res["relatches_on_close"]
res["events"] = rt.report()["mechanisms"].get(a.snap)
Path(a.out).write_text(json.dumps(res, indent=1, default=str)); print(json.dumps({k: res[k] for k in ("pass", "holds_at_rest", "opens_over_cap", "relatches_on_close")}), json.dumps(ph))
app.close()
