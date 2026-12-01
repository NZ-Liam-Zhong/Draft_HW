"""behave.py <twin> [screw name] : the screw's behaviour in its own scene, driven by a wrench on the screw body.

R rest 1 s | S spin in (-axis, 1 rev/s nut runner) until seated | H 0.5x crack torque (loosening) 0.5 s |
C loosening torque ramped 0.5x -> 1.5x crack over 40 control steps | O spin out (+axis, 2 rev/s) until loose |
B (after sim.reset) pull along +axis ramped 0 -> 2x break_force over 100 control steps.
Prints one JSON line per phase and BEHAVE_DONE."""
import json, math, os, sys, types
from pathlib import Path
import numpy as np
twin = Path(sys.argv[1]).resolve(); WANT = sys.argv[2] if len(sys.argv) > 2 else None
sys.path.insert(0, str(twin)); os.chdir(twin)
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio.paths as _paths
_roots = _paths._candidate_roots; _paths._candidate_roots = lambda: [twin, *_roots()]
(twin / "run").mkdir(exist_ok=True)
import robosimstudio
print("lib:", robosimstudio.__file__, flush=True)
import warp as wp
from robosimstudio_real2sim_agent.scenefile import run_scene_file
from robosimstudio.core.math import quat_to_mat
from robosimstudio.core.mechanisms import relative_pose
sim = run_scene_file(twin / "scene.py").sim
M = sim.mechanisms
m = next(x for x in M if x.is_screw and (WANT is None or x.name == WANT))
spec = m.spec; a, b = m.body_a, m.body_b; hz = int(sim.pipeline.control_hz)
labels = [str(l) for l in sim.model.body_label]
I_b = np.asarray(sim.model.body_inertia.numpy()[b], dtype=np.float64).reshape(3, 3)
i_axis = float(m.axis_b @ I_b @ m.axis_b)
print(f"screw {m.name}: {labels[a] if a >= 0 else 'world'} <- {labels[b]} state={m.state} mass={float(sim.model.body_mass.numpy()[b]):.4f} "
      f"I_axis={i_axis:.3g} pitch={spec.pitch} thread_len={spec.thread_len} crack={spec.crack_torque} break={spec.break_force} "
      f"thread_friction={spec.thread_friction} seat_pos_tol={spec.seat_pos_tol} friction_dofs={m.friction_dofs}", flush=True)
dev = sim.model.device

@wp.kernel
def drive(bb: int, p: wp.array[float], body_qd: wp.array[wp.spatial_vector], body_f: wp.array[wp.spatial_vector]):
    ax = wp.vec3(p[11], p[12], p[13])
    tau = wp.vec3(p[3], p[4], p[5])
    if p[6] != 0.0:
        w = wp.dot(wp.spatial_bottom(body_qd[bb]), ax)
        tau = tau + ax * wp.clamp(p[9] + p[8] * (p[7] - w), -p[10], p[10])
    wp.atomic_add(body_f, bb, wp.spatial_vector(wp.vec3(p[0], p[1], p[2]), tau))

P = wp.zeros(14, dtype=float, device=dev)
gain = 0.5 * i_axis / float(sim.pipeline.sim_dt)
def hook(state, dt):
    wp.launch(drive, 1, inputs=[b, P, state.body_qd], outputs=[state.body_f], device=dev)
sim.pipeline.hooks.rigid_force.append(hook); sim.pipeline.invalidate_graph()
I7 = np.r_[0, 0, 0, 0, 0, 0, 1.0]
def axis_w():
    q = sim.pipeline.state_0.body_q.numpy()
    ra = quat_to_mat(q[a][3:7]) if a >= 0 else np.eye(3)
    return ra @ m.axis
def push(force=0.0, torque=0.0, spin=None, max_torque=None):
    ax = axis_w(); mt = max_torque if max_torque is not None else 4.0 * float(spec.crack_torque or 0.05) + 0.05
    ff = 0.0
    v = [*(force * ax), *(torque * ax), 0.0 if spin is None else 1.0, spin or 0.0, gain, ff, mt, *ax]
    P.assign(np.asarray(v, dtype=np.float32))
def rel():
    q = sim.pipeline.state_0.body_q.numpy()
    return relative_pose(q[a] if a >= 0 else I7, q[b]), bool(np.isfinite(q).all())
def out(phase, **k):
    r, fin = rel()
    d = dict(phase=phase, state=m.state, travel_mm=round(1e3 * float(m.travel), 3), turn=round(float(m.turn), 3),
             lateral_mm=round(1e3 * float(getattr(m, "lateral", 0.0)), 3), tilt=round(float(getattr(m, "tilt", 0.0)), 4),
             finite=fin, events=[list(e) for e in m.events][-4:], **k)
    print(json.dumps(d), flush=True); return d

import dataclasses
SPEC0 = m.spec
def friction(on):
    # the nut runner is a velocity servo; MuJoCo's frictionloss on a gram-scale screw is soft, so the turning
    # phases run with the thread friction off (the mechanism rewrites it on every switch from its spec)
    m.spec = SPEC0 if on else dataclasses.replace(SPEC0, thread_friction=0.0)
    vals = sim.model.joint_friction.numpy()
    for dof, w in zip(m.friction_dofs, m.friction_weights):
        vals[dof] = (float(SPEC0.thread_friction or 0.0) * w) if (on and m.state == "threaded") else 0.0
    sim.model.joint_friction.assign(vals)
    solver = getattr(M, "solver", None)
    if solver is not None:
        import newton
        solver.notify_model_changed(int(newton.ModelFlags.JOINT_DOF_FORCE_PROPERTIES))
def turn(spin, until, secs):
    push(spin=spin); start = None; last = None; k = 0
    for k in range(int(secs * hz)):
        sim.run(1)
        if start is None and m.state == "threaded": start = (m.travel, m.turn)
        if m.state == "threaded": last = (m.travel, m.turn)
        if until(): break
    push(); per = None
    if start and last and abs(last[1] - start[1]) > 1.0:
        per = (last[0] - start[0]) / ((last[1] - start[1]) / (2 * math.pi)) / float(spec.pitch)
    return k + 1, per
MODE = os.environ.get("MODE", "all")
push(); r0, _ = rel(); sim.run(hz)
r1, fin = rel()
out("R_rest_1s", rel_mm=round(1e3 * float(np.linalg.norm(r1[:3] - r0[:3])), 3),
    rel_rad=round(2 * math.acos(min(1.0, abs(float(np.dot(r1[3:7], r0[3:7]))))), 4))
c = float(spec.crack_torque or 0.0)
if MODE == "crack" and m.state == "seated":
    push(torque=0.5 * c); r0, _ = rel(); sim.run(hz // 2); r1, _ = rel()
    out("H_half_crack_0.5s", torque_read=round(float(m.torque), 4),
        rel_rad=round(2 * math.acos(min(1.0, abs(float(np.dot(r1[3:7], r0[3:7]))))), 4))
    applied = None
    for k in range(41):
        applied = (0.5 + k / 40.0) * c; push(torque=applied); sim.run(1)
        if m.state != "seated": break
    push()
    out("C_crack_ramp", cracked_at_x=round(applied / c, 3), peak_torque_read=round(float(m.peak_torque), 4), cracks=m.cracks)
if MODE in ("out", "in") and m.state == "threaded":
    friction(False)
    sp = 4 * math.pi if MODE == "out" else -2 * math.pi
    k, per = turn(sp, lambda: m.state != "threaded", 6.0)
    friction(True)
    out("O_turned_out_2rev_s" if MODE == "out" else "I_turned_in_1rev_s", steps=k,
        travel_per_turn_over_pitch=None if per is None else round(per, 3), unthreads=m.unthreads, seats=m.seats)
if MODE == "break" and spec.break_force:
    f0 = float(spec.break_force); st0 = m.state; applied = None; trace = []
    for k in range(101):
        applied = 2.0 * f0 * k / 100.0; push(force=applied); sim.run(1)
        if k % 10 == 0: trace.append((round(applied, 2), round(float(m.force), 2)))
        if m.state != st0: break
    push()
    out("B_pull_ramp", from_state=st0, broke_at_x=round(applied / f0, 3), force_read=round(float(m.force), 3),
        breaks=m.breaks, trace_applied_read=trace)
print("BEHAVE_DONE")
