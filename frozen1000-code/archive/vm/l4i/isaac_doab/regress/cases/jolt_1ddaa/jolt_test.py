"""Spontaneous-crack check (fixer 1zb, 2026-11-14; L2h report: 1ddaa g0 screws crack with nothing touching them).
A seated screw must not crack unless a loosening torque >= crack_torque is applied about its axis to the SCREW. Knocking
the parts it holds (a failed grasp shoving the tray, the frame) is not such a torque.

    <isaac python> jolt_test.py --bundle B --twin T --rt RTDIR --phase none|tray|frame_push|frame_twist|screw_below|screw_above --out OUT.json
Start state (empty goal), settle 1 s, then one phase for 0.3 s (forces on the body COM), then 1.5 s free.
Records every PhysX JOINT_BREAK (path, t) and each screw's runtime state before/after.
JT_NOTHREAD=1: disable the screws' non-seated joints (thread turn/gear/carrier slide) first -> isolates the thread coupling.
pass = no screw leaves "seated" and no seated (twist-lock) joint breaks."""
import argparse, json, os, sys
from pathlib import Path
ap = argparse.ArgumentParser()
for k in ("--bundle", "--twin", "--rt", "--out", "--phase"): ap.add_argument(k, required=True)
ap.add_argument("--doab", default=os.path.expanduser("~/rss/isaac_doab"),
                help="toolkit under test (level1.py, doab_eval.py); run_suite passes {doab}")
ap.add_argument("--force", type=float, default=30.0); ap.add_argument("--torque", type=float, default=3.0)
a = ap.parse_args()
sys.path.insert(0, os.path.abspath(os.path.expanduser(a.doab)))
import level1
assert Path(level1.__file__).resolve().parent == Path(a.doab).expanduser().resolve(), level1.__file__
app = level1.start_app()
import numpy as np, carb
from pxr import UsdUtils, PhysicsSchemaTools, UsdPhysics
from omni.physx import get_physx_interface, get_physx_simulation_interface
sys.path.insert(0, a.rt)
import mech_runtime, doab_eval as de
assert Path(de.__file__).resolve().parent == Path(a.doab).expanduser().resolve(), de.__file__
bundle, twin = Path(a.bundle).resolve(), Path(a.twin).resolve()
manifest = json.loads((bundle / "manifest.json").read_text())
stage = level1.open_stage(bundle / manifest["stage"], use_context=False)
screws = [d for d in manifest["mechanisms"] if d.get("type") == "screw"]
seated_j = {j for d in screws for j in d["states"].get("seated", {}).get("joints", [])}
if os.environ.get("JT_NOTHREAD") == "1":
    for d in screws:
        for s, st in d["states"].items():
            if s == "seated": continue
            for j in st.get("joints", []):
                if j not in seated_j: UsdPhysics.Joint(stage.GetPrimAtPath(j)).GetJointEnabledAttr().Set(False)
physx, sim = get_physx_interface(), get_physx_simulation_interface()
rt = mech_runtime.MechanismRuntime(stage, manifest, physx, None, bundle)
SID = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
sim.attach_stage(SID)
from omni.physx.bindings._physx import SimulationEvent
hz = float(manifest.get("physics_hz") or 120); dt = 1 / hz; t = [0.0]; breaks = []
def _items(item):
    for g in ("get_dict", "get_dict_copy"):
        try: return dict(getattr(item, g)())
        except Exception: pass
    try: return {k: item[k] for k in item.get_keys()}
    except Exception: return {}
def _on(ev):
    if ev.type == int(SimulationEvent.JOINT_BREAK):
        for v in _items(ev.payload).values():
            if isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, int) for x in v):
                p = str(PhysicsSchemaTools.decodeSdfPath(v[0], v[1])); breaks.append({"joint": p, "t": round(t[0], 3)}); rt.joint_broken(p)
sub = physx.get_simulation_event_stream_v2().create_subscription_to_pop(_on)
def body(name):
    for p in stage.Traverse():
        if p.GetName() == name and p.HasAPI(UsdPhysics.RigidBodyAPI): return str(p.GetPath())
    raise SystemExit(f"no rigid body {name}")
def step(n, f=None):
    for _ in range(n):
        if f:
            for path, (F, T) in f().items():
                i = PhysicsSchemaTools.sdfPathToInt(path)
                if F is not None:
                    pos = physx.get_rigidbody_transformation(path)["position"]
                    sim.apply_force_at_pos(SID, i, carb.Float3(*map(float, F)), carb.Float3(*map(float, pos)))
                if T is not None: sim.apply_torque(SID, i, carb.Float3(*map(float, T)))
        sim.simulate(dt, t[0]); sim.fetch_results(); t[0] += dt; rt.step(t[0])
step(int(1.0 * hz))
res = {"bundle": str(bundle), "runtime": a.rt, "phase": a.phase, "nothread": os.environ.get("JT_NOTHREAD") == "1",
       "force_n": a.force, "torque_nm": a.torque, "before": {d["name"]: rt.state(d["name"]) for d in screws},
       "breaks_settle": list(breaks)}
breaks.clear()
F = {"none": lambda: {},
     "tray": lambda: {body("tray_top"): ((a.force, 0.0, 0.0), None)},
     "frame_push": lambda: {body("leg_frame_a"): ((a.force, a.force, 0.0), None)},
     "frame_twist": lambda: {body("leg_frame_a"): (None, (0.0, 0.0, a.torque))}}.get(a.phase)
# positive controls: a torque about the axis ON ONE SCREW (frame_screw_top), 0.8x / 1.5x its crack torque
SC = next((d for d in screws if d["name"] == "frame_screw_top_thread"), None)
if a.phase in ("screw_below", "screw_above"):
    import math as _m
    k = 0.8 if a.phase == "screw_below" else 1.5
    A_, B_ = SC["bodies"]; ct = float(SC["break"]["torque"]); axb = np.array(SC["params"]["axis"], float)
    def F():
        q = np.array(physx.get_rigidbody_transformation(A_)["rotation"], float)
        return {B_: (None, tuple(de.qmat(q) @ axb * k * ct))}
step(int(0.3 * hz), F); step(int(1.5 * hz))
res["after"] = {d["name"]: rt.state(d["name"]) for d in screws}
# diagnostics: the runtime's own screw records (events with axial/lateral/tilt at each transition)
res["screw_events"] = {n: list(getattr(sc, "events", []))[-8:] for n, sc in (getattr(rt, "screws", {}) or {}).items()}
res["screw_last"] = {n: dict(getattr(sc, "last", {}) or {}) for n, sc in (getattr(rt, "screws", {}) or {}).items()}
res["breaks"] = breaks
res["seated_breaks"] = [b for b in breaks if b["joint"] in seated_j]
if a.phase == "screw_above":  # must crack THAT screw (and only it)
    res["pass"] = res["after"][SC["name"]] != "seated" and all(res["after"][n] == "seated" for n in res["before"] if n != SC["name"])
else:
    res["pass"] = not res["seated_breaks"] and all(res["after"][n] == "seated" for n, s in res["before"].items() if s == "seated")
json.dump(res, open(a.out, "w"), indent=1)
print("JOLT_TEST", json.dumps({k: res[k] for k in ("phase", "nothread", "pass", "before", "after", "seated_breaks")}), flush=True)
app.close()
