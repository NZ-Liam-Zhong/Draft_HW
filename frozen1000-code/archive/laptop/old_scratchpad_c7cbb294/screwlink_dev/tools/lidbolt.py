"""lidbolt.py <out.usda> <case: link|free> <q> : the library's own screw cycle (tests/test_mechanism_cpu.py TestTheScrew,
same 20 g bolt, 2 mm pitch, 8 mm thread, 0.02 N m crack) on a bolt screwed into a HINGED LID that is a link,
the lid held open at q [rad] by its hinge drive.  case link: the bolt is itself a link of the asset (on a revolute
to the lid);  case free: the bolt is a free body built on the opened lid.  Prints one JSON line."""
import json, math, sys
import numpy as np
OUT, CASE, Q = sys.argv[1], sys.argv[2], float(sys.argv[3])
from pxr import Gf, Usd, UsdGeom, UsdPhysics
st = Usd.Stage.CreateNew(OUT); UsdGeom.SetStageUpAxis(st, UsdGeom.Tokens.z); UsdGeom.SetStageMetersPerUnit(st, 1.0)
root = UsdGeom.Xform.Define(st, "/Box"); st.SetDefaultPrim(root.GetPrim())
UsdPhysics.ArticulationRootAPI.Apply(root.GetPrim())
def body(path, at, mass):
    x = UsdGeom.Xform.Define(st, path); x.AddTranslateOp().Set(Gf.Vec3d(*at))
    UsdPhysics.RigidBodyAPI.Apply(x.GetPrim()); UsdPhysics.MassAPI.Apply(x.GetPrim()).CreateMassAttr(mass); return x
def cube(path, half):
    c = UsdGeom.Cube.Define(st, path); c.CreateSizeAttr(2.0); c.AddScaleOp().Set(Gf.Vec3f(*half)); UsdPhysics.CollisionAPI.Apply(c.GetPrim())
body("/Box/base", (0, 0, 0.03), 0.5); cube("/Box/base/geom", (0.05, 0.04, 0.03))
body("/Box/lid", (0, 0, 0.064), 0.05); cube("/Box/lid/geom", (0.05, 0.04, 0.004))
h = UsdPhysics.RevoluteJoint.Define(st, "/Box/lid_hinge"); h.CreateAxisAttr("Y")
h.CreateBody0Rel().SetTargets(["/Box/base"]); h.CreateBody1Rel().SetTargets(["/Box/lid"])
h.CreateLocalPos0Attr(Gf.Vec3f(-0.05, 0, 0.034)); h.CreateLocalPos1Attr(Gf.Vec3f(-0.05, 0, 0.0))
h.CreateLowerLimitAttr(-120.0); h.CreateUpperLimitAttr(0.0)
if CASE == "link":
    body("/Box/bolt", (0.02, 0, 0.078), 0.02)
    c = UsdGeom.Cylinder.Define(st, "/Box/bolt/geom"); c.CreateRadiusAttr(0.005); c.CreateHeightAttr(0.02); c.CreateAxisAttr("Z")
    UsdPhysics.CollisionAPI.Apply(c.GetPrim())
    j = UsdPhysics.RevoluteJoint.Define(st, "/Box/bolt_spin"); j.CreateAxisAttr("Z")
    j.CreateBody0Rel().SetTargets(["/Box/lid"]); j.CreateBody1Rel().SetTargets(["/Box/bolt"])
    j.CreateLocalPos0Attr(Gf.Vec3f(0.02, 0, 0.014)); j.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
st.GetRootLayer().Save()

import warp as wp
import robosimstudio as rss
from robosimstudio.core.math import compose_xforms
def scene(extra):
    sc = rss.Scene(cell="void", name=f"lidbolt_{CASE}", physics=rss.MUJOCO_500HZ)
    sc.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.3, 0.3, 0.02)))
    sc.add(rss.articulated(name="box", asset=OUT, at=(0.0, 0.0, 0.0), fixed_base=True,
                           joints=(rss.JointSpec(name="lid_hinge", q=Q, target_ke=200.0, target_kd=2.0),)))
    extra(sc); return sc
part = "box/bolt"
if CASE == "free":
    probe = scene(lambda sc: None).build()
    lid = next(i for i, l in enumerate(map(str, probe.model.body_label)) if l.endswith("/lid"))
    at = compose_xforms(probe.pipeline.state_0.body_q.numpy()[lid].astype(np.float64), np.r_[0.02, 0, 0.014, 0, 0, 0, 1.0])
    del probe; part = "bolt"
    add = lambda sc: (sc.add(rss.cylinder(name="bolt", radius=0.005, half_height=0.01, at=tuple(map(float, at[:3])),
                                         quat=tuple(map(float, at[3:7])), mass=0.02)),
                      sc.add(rss.screw("bolt_screw", "bolt", "box/lid", pitch=0.002, thread_len=0.008, crack_torque=0.02)))
else:
    add = lambda sc: sc.add(rss.screw("bolt_screw", "box/bolt", "box/lid", pitch=0.002, thread_len=0.008, crack_torque=0.02))
res = dict(case=CASE, q=Q)
try:
    sim = scene(add).build(device="cpu")
except Exception as e:
    print(json.dumps(dict(res, error=f"{type(e).__name__}: {str(e)[:300]}"))); sys.exit(0)
m = sim.mechanisms["bolt_screw"]; hz = int(sim.pipeline.control_hz); b = m.body_b; a = m.body_a
I_ax = float(m.axis_b @ np.asarray(sim.model.body_inertia.numpy()[b]).reshape(3, 3) @ m.axis_b)
@wp.kernel
def drive(bb: int, p: wp.array[float], body_qd: wp.array[wp.spatial_vector], body_f: wp.array[wp.spatial_vector]):
    ax = wp.vec3(p[7], p[8], p[9]); tau = p[1]
    if p[2] != 0.0:
        w = wp.dot(wp.spatial_bottom(body_qd[bb]), ax)
        tau = tau + wp.clamp(p[5] + p[4] * (p[3] - w), -p[6], p[6])
    wp.atomic_add(body_f, bb, wp.spatial_vector(ax * p[0], ax * tau))
P = wp.zeros(10, dtype=float, device="cpu"); gain = 0.9 * I_ax / sim.pipeline.sim_dt
sim.pipeline.hooks.rigid_force.append(lambda state, dt: wp.launch(drive, 1, inputs=[b, P, state.body_qd], outputs=[state.body_f], device="cpu"))
sim.pipeline.invalidate_graph()
from robosimstudio.core.math import quat_to_mat
def push(force=0.0, torque=0.0, spin=None, max_torque=0.04):
    q = sim.pipeline.state_0.body_q.numpy(); ax = quat_to_mat(q[a][3:7]) @ m.axis
    ff = 0.0 if not spin else math.copysign(float(m.spec.thread_friction), spin)
    P.assign(np.asarray([force, torque, 0.0 if spin is None else 1.0, spin or 0.0, gain, ff, max_torque, *ax], dtype=np.float32))
sim.reset(); push(); q0 = sim.pipeline.state_0.body_q.numpy().copy(); sim.run(hz)
q1 = sim.pipeline.state_0.body_q.numpy()
res["rest_drift_mm"] = round(1e3 * float(np.linalg.norm(q1[:, :3] - q0[:, :3], axis=1).max()), 3)
res["rest_state"] = m.state
push(torque=0.01); sim.run(hz // 2); res["half_crack_state"] = m.state; res["half_crack_torque_read"] = round(float(m.torque), 4)
for k in range(41):
    applied = (0.5 + k / 40.0) * 0.02; push(torque=applied); sim.run(1)
    if m.state != "seated": break
res["cracked_at_x"] = round(applied / 0.02, 3); res["after_crack"] = m.state
push(spin=4 * math.pi); start = None; last = None
for _ in range(8 * hz):
    sim.run(1)
    if m.state != "threaded": break
    if start is None and m.travel > 0.001: start = (m.travel, m.turn)
    last = (m.travel, m.turn)
res["per_turn_over_pitch"] = round(((last[0] - start[0]) / ((last[1] - start[1]) / (2 * math.pi))) / 0.002, 4) if start and last and last[1] != start[1] else None
res["after_turn_out"] = m.state; res["unthreads"] = m.unthreads; res["travel_out_mm"] = round(1e3 * float(m.travel), 2)
push(force=1.5 * 0.02 * 9.81, spin=0.0)
for _ in range(3 * hz):
    sim.run(1)
    if m.travel > 0.013: break
res["armed"] = bool(m.armed)
push(spin=0.0)
for _ in range(hz):
    sim.run(1)
    if m.state == "threaded": break
res["reengage"] = (m.state, m.engages)
sim.run(hz // 2); res["held_after_engage"] = m.state; res["travel_vs_thread_mm"] = round(1e3 * float(m.travel - m.thread_travel), 3)
push(spin=-4 * math.pi)
for _ in range(8 * hz):
    sim.run(1)
    if m.state == "seated": break
res["seated_again"] = (m.state, m.seats)
push(); sim.run(hz // 2); res["final"] = m.state
res["events"] = [e[1:] for e in m.events]
res["finite"] = bool(np.isfinite(sim.pipeline.state_0.body_q.numpy()).all())
print(json.dumps(res), flush=True)
