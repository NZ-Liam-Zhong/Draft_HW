"""Regression case for the threaded screw's thread friction (fixer 1r, 2026-11-14). RoboSimStudio carries
``thread_friction_nm`` while threaded as MuJoCo frictionloss on the screw's rotational dofs: a COULOMB torque. A
threaded screw therefore (a) stays put under gravity alone, (b) does not turn under a loosening torque below the
friction, and (c) turns under one well above it.

    <isaac python> thread_friction_test.py --bundle B --twin T --goal G --rt DIR --out OUT.json [--screws a,b]
The goal seats the screws. Each one is cracked (its twist lock broken, as PhysX breaks it; no torque) and then:
  hold   1.0 s  no torque                         -> turns < 10 deg   (wind-out under gravity: 019fd5fb screw_08)
  below  1.0 s  0.5 x thread_friction about axis  -> turns < 10 deg   (Coulomb: below the friction, no turn)
  (below again with the torque reversed)
  above  0.5 s  2 x thread_friction about axis, then reversed -> turns > 20 deg one way (it turns out; the other
                way drives the head onto what it clamps)
pass = every screw does all three. Run each screw in its own process (a crack can free a shared nut)."""
import argparse, json, math, os, sys
from pathlib import Path
ap = argparse.ArgumentParser()
for k in ("--bundle", "--twin", "--goal", "--rt", "--out"): ap.add_argument(k, required=True)
ap.add_argument("--screws", default="")
ap.add_argument("--rethread", action="store_true", help="also: unthread it, put it back at the thread entry, and check "
                "that engaging the thread does not yank it (re-thread case)")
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
# DIAG (fixer 1z): TF_NOCOLLIDE=a,b disables the colliders under those body paths (head/clamp contact test)
from pxr import UsdPhysics as _UP, Usd as _Usd
for _b in [x for x in os.environ.get("TF_NOCOLLIDE", "").split(",") if x]:
    _n = 0
    for _p in _Usd.PrimRange(stage.GetPrimAtPath(_b)):
        if _p.HasAPI(_UP.CollisionAPI): _UP.CollisionAPI(_p).GetCollisionEnabledAttr().Set(False); _n += 1
    print("TF_NOCOLLIDE", _b, _n, flush=True)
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
def step(n, torque_of=None, each=None):
    for _ in range(n):
        if torque_of:
            for path, tq in torque_of().items():
                sim.apply_torque(SID, PhysicsSchemaTools.sdfPathToInt(path), carb.Float3(*map(float, tq)))
        sim.simulate(dt, t[0]); sim.fetch_results(); t[0] += dt; rt.step(t[0])
        if each: each()
def pose(path):
    got = physx.get_rigidbody_transformation(path)
    if got and got.get("ret_val"): return np.array(got["position"], float), np.array(got["rotation"], float)
    p, q = pre.usd_pose(path); return np.array(p, float), np.array(q, float)
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return np.array([aw*bx + ax*bw + ay*bz - az*by, aw*by - ax*bz + ay*bw + az*bx, aw*bz + ax*by - ay*bx + az*bw,
                     aw*bw - ax*bx - ay*by - az*bz])
def zero_vel(path):
    from pxr import Gf, UsdPhysics
    rb = UsdPhysics.RigidBodyAPI(stage.GetPrimAtPath(path))
    (rb.GetVelocityAttr() or rb.CreateVelocityAttr()).Set(Gf.Vec3f(0, 0, 0))
    (rb.GetAngularVelocityAttr() or rb.CreateAngularVelocityAttr()).Set(Gf.Vec3f(0, 0, 0))
def conj(q): return np.array([-q[0], -q[1], -q[2], q[3]])
res = {"bundle": str(bundle), "runtime": a.rt, "screws": {}}
step(int(0.2 * hz))
for d in screws:
    n = d["name"]; A, B = d["bodies"]
    crack = float((d.get("break") or {}).get("torque") or d["triggers"]["crack"]["torque_nm"])
    fric = float(d["params"].get("thread_friction_nm") or 0.0)
    ax_b = np.array(d["params"]["axis"], float); ax_b /= np.linalg.norm(ax_b)
    def axw():
        return de.qmat(pose(A)[1]) @ ax_b
    prev = [None]; turn = [0.0]
    def track():
        q = qmul(conj(pose(A)[1]), pose(B)[1])   # screw in the hole's frame
        if prev[0] is not None:
            dq = qmul(q, conj(prev[0]))
            if dq[3] < 0: dq = -dq
            turn[0] += 2 * math.atan2(float(dq[:3] @ ax_b), dq[3])
        prev[0] = q
    r = res["screws"][n] = {"crack_torque_nm": crack, "thread_friction_nm": fric, "start": rt.state(n), "phases": {}}
    # crack it as PhysX does, without a torque: a torque big enough to crack a gram-scale screw (I ~ 1e-9) spins it to
    # 1e6+ rad/s in the step its lock lets go, and the gear throws it metres (a screwdriver is position-driven and
    # heavy; Level 2's fingertip twist is kinematic). The twist lock is broken (disabled + reported as a break).
    from pxr import UsdPhysics
    lock = [j for j in d["states"]["seated"]["joints"]
            if stage.GetPrimAtPath(j).GetCustomDataByKey("rss:screw_twist_lock")] or d["states"]["seated"]["joints"]
    for j in lock:
        UsdPhysics.Joint(stage.GetPrimAtPath(j)).GetJointEnabledAttr().Set(False); breaks.append(j); rt.joint_broken(j)
    for _ in range(int(0.1 * hz)):
        step(1)
        if rt.state(n) != "seated": break
    r["after_crack"] = rt.state(n)
    step(int(0.25 * hz))
    # the loosening sign is not known here (a tightening torque drives the head onto what it clamps): "above" is
    # tried both ways
    for ph, secs, mult in (("hold", 1.0, 0.0), ("below", 1.0, 0.5), ("below_neg", 1.0, -0.5), ("above", 0.5, 2.0),
                           ("above_neg", 0.5, -2.0)):
        prev[0] = None; turn[0] = 0.0; seen = set()
        tq = (lambda m=mult: {B: axw() * m * fric}) if mult else None
        for _ in range(int(secs * hz)):
            step(1, tq, track); seen.add(rt.state(n))
        r["phases"][ph] = {"turn_deg": round(math.degrees(turn[0]), 2), "end": rt.state(n), "seen": sorted(seen)}
    # DIAG (fixer 1z): TF_UNSCREW=<torque Nm>: hold that loosening torque (both signs tried in turn, 3 s each) until loose;
    # records the turn, axial travel and the end state (does a cracked screw wind out when driven well above its friction?)
    if os.environ.get("TF_UNSCREW"):
        T = float(os.environ["TF_UNSCREW"]); r["unscrew"] = {}
        for sg in (1.0, -1.0):
            prev[0] = None; turn[0] = 0.0; seen = set()
            for _ in range(int(3.0 * hz)):
                step(1, (lambda s=sg: {B: axw() * s * T}), track); seen.add(rt.state(n))
                if rt.state(n) == "loose": break
            r["unscrew"][str(sg)] = {"turn_deg": round(math.degrees(turn[0]), 1), "end": rt.state(n), "seen": sorted(seen)}
            if rt.state(n) == "loose": break
        print("TF_UNSCREW", n, json.dumps(r["unscrew"]), flush=True)
    if a.rethread:
        # turn it out until loose, lift it clear (arms the thread trigger), then set it on the axis at the thread
        # entry, still, and let the runtime engage the thread: nothing may jump (rack-and-pinion vs the slide)
        for _ in range(int(4.0 * hz)):
            if rt.state(n) == "loose": break
            step(1, lambda: {B: axw() * 4.0 * fric})
        r["rethread_loose"] = rt.state(n) == "loose"
        rel = d["params"]["rel_pose"]; tl = float(d["params"].get("thread_len_m") or 0.0)
        def put(extra):
            pa, qa = pose(A); R = de.qmat(qa)
            p = pa + R @ (np.array(rel["p"], float) + ax_b * (tl + extra))
            q = qmul(qa, np.array(rel["q"], float))
            level1.set_world_pose(stage, B, p, q); zero_vel(B)
        for _ in range(int(0.1 * hz)):
            put(0.01); step(1)
        put(-0.0005); step(1)
        engaged_at = None; p0 = None; prev[0] = None; turn[0] = 0.0; maxd = 0.0
        for i in range(int(1.0 * hz)):
            if rt.state(n) != "threaded" and engaged_at is None:
                put(-0.0005)
            step(1, None, track)
            if rt.state(n) == "threaded" and engaged_at is None:
                engaged_at = i; p0 = pose(B)[0]; prev[0] = None; turn[0] = 0.0
            if p0 is not None:
                maxd = max(maxd, float(np.linalg.norm(pose(B)[0] - p0)))
        r["rethread"] = {"engaged": engaged_at is not None, "turn_deg_after": round(math.degrees(turn[0]), 2),
                         "max_move_mm": round(1e3 * maxd, 3), "end": rt.state(n)}
        r["rethread_no_jump"] = bool(engaged_at is not None and maxd < 0.002 and abs(math.degrees(turn[0])) < 30.0)
    P = r["phases"]
    r["threaded_after_crack"] = r["after_crack"] == "threaded"
    r["holds_under_gravity"] = abs(P["hold"]["turn_deg"]) < 10.0
    r["holds_below_friction"] = abs(P["below"]["turn_deg"]) < 10.0 and abs(P["below_neg"]["turn_deg"]) < 10.0
    r["turns_above_friction"] = any(abs(P[x]["turn_deg"]) > 20.0 or P[x]["end"] == "loose" for x in ("above", "above_neg"))
    keys = ("threaded_after_crack", "holds_under_gravity", "holds_below_friction", "turns_above_friction")
    if a.rethread:
        keys = keys + ("rethread_no_jump",)
    r["pass"] = all(r[x] for x in keys)
    r["events"] = (rt.report()["mechanisms"].get(n) or {}).get("events")
res["joint_breaks"] = breaks
res["pass"] = bool(screws) and all(r["pass"] for r in res["screws"].values())
Path(a.out).write_text(json.dumps(res, indent=1, default=str))
print("THREAD_FRICTION_TEST", json.dumps({"pass": res["pass"], **{n: {**{x: r[x] for x in ("threaded_after_crack", "holds_under_gravity", "holds_below_friction", "turns_above_friction", "rethread_no_jump", "rethread") if x in r}, "turns": {p: v["turn_deg"] for p, v in r["phases"].items()}} for n, r in res["screws"].items()}}), flush=True)
app.close()
