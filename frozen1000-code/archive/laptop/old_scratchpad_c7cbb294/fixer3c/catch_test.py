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
lever = max(0.05, float(hi[2] - lo[2]))
push_mode = "side"
# fixer3c 2026-11-13: a lid sitting concentric on its base (horizontal centre offset < 10% of the lid's larger
# horizontal half-size) has no meaningful "outward" direction: the old normalise pushed along float noise and shoved the
# whole free case around. Then push at the midpoint of the lid's FREE edge (the top edge farthest from its hinge axis),
# along the lid normal (its thinnest oriented-bbox axis, sign away from the base), with F = 2 x cap / (torque lever of that
# force about the hinge). Off-centre covers keep the original side push unchanged (fixer3b f3b/catch_lid.py, generalised).
if np.linalg.norm(out_dir) < 0.1 * max(hi[0] - lo[0], hi[1] - lo[1]) / 2:
    from pxr import UsdPhysics, Gf
    hj = next(p for p in stage.Traverse() if p.IsA(UsdPhysics.RevoluteJoint) and a.cover in
              [str(x) for x in UsdPhysics.Joint(p).GetBody0Rel().GetTargets() + UsdPhysics.Joint(p).GetBody1Rel().GetTargets()])
    J = UsdPhysics.RevoluteJoint(hj); side = 1 if str(J.GetBody1Rel().GetTargets()[0]) == a.cover else 0
    lp, lr = (J.GetLocalPos1Attr(), J.GetLocalRot1Attr()) if side else (J.GetLocalPos0Attr(), J.GetLocalRot0Attr())
    XL = UsdGeom.Xformable(stage.GetPrimAtPath(a.cover)).ComputeLocalToWorldTransform(0)
    ai = "XYZ".index(J.GetAxisAttr().Get())
    hw = np.array(XL.Transform(Gf.Vec3d(*lp.Get())))
    axw = np.array(XL.TransformDir(Gf.Rotation(lr.Get()).TransformDir(Gf.Vec3d(*[float(i == ai) for i in range(3)])))); axw /= np.linalg.norm(axw)
    wb = bc.ComputeWorldBound(stage.GetPrimAtPath(a.cover)); M = wb.GetMatrix(); r = wb.GetRange()
    cs = [np.array(M.Transform(Gf.Vec3d(x, y, z))) for x in (r.GetMin()[0], r.GetMax()[0]) for y in (r.GetMin()[1], r.GetMax()[1]) for z in (r.GetMin()[2], r.GetMax()[2])]
    ext = np.array(r.GetMax()) - np.array(r.GetMin()); k = int(np.argmin(ext))
    n = np.array(M.TransformDir(Gf.Vec3d(*[float(i == k) for i in range(3)]))); n /= np.linalg.norm(n)
    if n.dot((lo + hi) / 2 - (np.array(hb.GetMin()) + np.array(hb.GetMax())) / 2) < 0: n = -n
    def perp(c):
        v = c - hw; v = v - axw * v.dot(axw); return float(np.linalg.norm(v))
    ht = max(c.dot(n) for c in cs); topc = sorted([c for c in cs if c.dot(n) > ht - 1e-6], key=perp)[-2:]
    top = (topc[0] + topc[1]) / 2
    lever = abs(float(axw.dot(np.cross(top - hw, n))))
    out_dir = n; push_mode = "lid_free_edge_normal"
    print("catch_test: concentric lid -> free-edge push; hinge_w", np.round(hw, 3), "axis_w", np.round(axw, 3), "edge_w", np.round(top, 3), "normal", np.round(n, 3), "lever", round(lever, 3), flush=True)
else:
    out_dir = out_dir / np.linalg.norm(out_dir)
F = 2.0 * cap / lever
physx, sim = get_physx_interface(), get_physx_simulation_interface()
rt = mech_runtime.MechanismRuntime(stage, manifest, physx, None, bundle)
SID = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
sim.attach_stage(SID)
from pxr import PhysicsSchemaTools
COVER_INT = PhysicsSchemaTools.sdfPathToInt(a.cover)
hz = float(manifest.get("physics_hz") or 120); dt = 1 / hz; t = 0.0
res = {"snap": a.snap, "cap_torque_nm": cap, "push_force_n": round(F, 2), "lever_m": round(lever, 3), "push_mode": push_mode, "phases": {}}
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
