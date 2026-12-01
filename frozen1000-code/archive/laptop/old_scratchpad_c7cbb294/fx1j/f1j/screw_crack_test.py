"""Regression case for the seated screw's crack (fixer 1j, 2026-11-13): RoboSimStudio cracks a seated screw on the
LOOSENING torque ABOUT ITS AXIS (crack_torque); a bending load on it does not crack it.

    <isaac python> screw_crack_test.py --bundle B --twin T --goal G --rt DIR --out OUT.json [--screws a,b]
The goal is applied (level1.apply_goal: screws seated), the mechanism runtime is stepped every physics step and fed
PhysX's joint-break events. Each seated screw gets, in turn, torques applied to the screw body:
  rest      1.0 s  none                                  -> must stay seated
  bend      1.0 s  3 x crack_torque perpendicular to the axis -> must stay seated (a bending load)
  axial_lo  0.5 s  0.5 x crack_torque about the axis     -> must stay seated (below the crack torque)
  axial_hi  0.5 s  3 x crack_torque about the axis       -> must crack (threaded, or loose once unthreaded)
pass = every screw does all four."""
import argparse, json, math, os, sys
from pathlib import Path
ap = argparse.ArgumentParser()
for k in ("--bundle", "--twin", "--goal", "--rt", "--out"): ap.add_argument(k, required=True)
ap.add_argument("--screws", default="")
a = ap.parse_args()
sys.path.insert(0, os.path.expanduser("~/rss/isaac_doab"))
import level1
app = level1.start_app()
import numpy as np, carb
from pxr import UsdUtils, PhysicsSchemaTools
from omni.physx import get_physx_interface, get_physx_simulation_interface
sys.path.insert(0, a.rt)
import mech_runtime, doab_eval as de
bundle, twin = Path(a.bundle).resolve(), Path(a.twin).resolve()
manifest = json.loads((bundle / "manifest.json").read_text())
goal = json.loads(Path(a.goal).read_text()); goal["_dir"] = str(Path(a.goal).resolve().parent)
stage = level1.open_stage(bundle / manifest["stage"], use_context=False)
info = de.load_twin_info(twin, bundle=bundle)
pre = de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=manifest)
level1.apply_goal(stage, manifest, goal, pre)
want = [n for n, s in (goal.get("mechanisms") or {}).items() if s == "seated"]
screws = [d for d in manifest["mechanisms"] if d.get("type") == "screw" and d["name"] in want
          and (not a.screws or d["name"] in a.screws.split(","))]
physx, sim = get_physx_interface(), get_physx_simulation_interface()
rt = mech_runtime.MechanismRuntime(stage, manifest, physx, None, bundle)
SID = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
sim.attach_stage(SID)
from omni.physx.bindings._physx import SimulationEvent
breaks = []
def _items(item):
    for getter in ("get_dict", "get_dict_copy"):
        try: return dict(getattr(item, getter)())
        except Exception: pass
    try: return {k: item[k] for k in item.get_keys()}
    except Exception: return {}
def _on(ev):
    if ev.type == int(SimulationEvent.JOINT_BREAK):
        for v in _items(ev.payload).values():
            if isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, int) for x in v):
                p = str(PhysicsSchemaTools.decodeSdfPath(v[0], v[1])); breaks.append(p); rt.joint_broken(p)
sub = physx.get_simulation_event_stream_v2().create_subscription_to_pop(_on)
hz = float(manifest.get("physics_hz") or 120); dt = 1 / hz; t = [0.0]
def step(n, torque_of=None):
    for _ in range(n):
        if torque_of:
            for path, tq in torque_of().items():
                sim.apply_torque(SID, PhysicsSchemaTools.sdfPathToInt(path), carb.Float3(*map(float, tq)))
        sim.simulate(dt, t[0]); sim.fetch_results(); t[0] += dt; rt.step(t[0])
def frame(d):
    got = physx.get_rigidbody_transformation(d["bodies"][0])
    if got and got.get("ret_val"): q = np.array(got["rotation"], float)
    else: q = np.array(pre.usd_pose(d["bodies"][0])[1], float)
    ax = np.array(d["params"]["axis"], float); ax /= np.linalg.norm(ax)
    R = de.qmat(q); axw = R @ ax
    perp = np.cross(axw, [1.0, 0, 0]);
    if np.linalg.norm(perp) < 0.1: perp = np.cross(axw, [0, 1.0, 0])
    return axw, perp / np.linalg.norm(perp)
res = {"bundle": str(bundle), "screws": {}}
step(int(0.2 * hz))  # settle
for d in screws:
    n, crack = d["name"], float((d.get("break") or {}).get("torque") or d["triggers"]["crack"]["torque_nm"])
    r = res["screws"][n] = {"crack_torque_nm": crack, "start": rt.state(n), "phases": {}}
    for ph, secs, kind, k in (("rest", 1.0, None, 0), ("bend", 1.0, "perp", 3.0), ("axial_lo", 0.5, "axis", 0.5),
                              ("axial_hi", 0.5, "axis", 3.0)):
        seen = set()
        def tq():
            axw, perp = frame(d)
            return {d["bodies"][1]: (perp if kind == "perp" else axw) * k * crack}
        for _ in range(int(secs * hz)):
            step(1, tq if kind else None); seen.add(rt.state(n))
        r["phases"][ph] = {"end": rt.state(n), "seen": sorted(seen)}
    P = r["phases"]
    r["holds_at_rest"] = P["rest"]["seen"] == ["seated"]
    r["holds_under_bending"] = P["bend"]["seen"] == ["seated"]
    r["holds_below_crack"] = P["axial_lo"]["seen"] == ["seated"]
    r["cracks_over_crack"] = P["axial_hi"]["end"] in ("threaded", "loose")
    r["pass"] = all(r[k] for k in ("holds_at_rest", "holds_under_bending", "holds_below_crack", "cracks_over_crack"))
    r["events"] = (rt.report()["mechanisms"].get(n) or {}).get("events")
res["joint_breaks"] = breaks
res["pass"] = bool(screws) and all(r["pass"] for r in res["screws"].values())
Path(a.out).write_text(json.dumps(res, indent=1, default=str))
print("SCREW_CRACK_TEST", json.dumps({"pass": res["pass"], **{n: {k: r[k] for k in ("holds_at_rest", "holds_under_bending", "holds_below_crack", "cracks_over_crack")} for n, r in res["screws"].items()}}), flush=True)
app.close()
