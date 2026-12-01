"""probe.py <twin> [secs=1.5] : build headless (as the live page does), describe every screw (its bodies, the joints
that hold the screw body), step `secs` at rest and print the screw's state/travel/turn and the motion of the screw
relative to its host, plus finiteness."""
import json, math, os, sys, time, types
from pathlib import Path
import numpy as np
twin = Path(sys.argv[1]).resolve(); SECS = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
sys.path.insert(0, str(twin)); os.chdir(twin)
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio.paths as _paths
_roots = _paths._candidate_roots; _paths._candidate_roots = lambda: [twin, *_roots()]
(twin / "run").mkdir(exist_ok=True)
import robosimstudio, robosimstudio.scene.mechanisms as SM
print("lib:", robosimstudio.__file__, "| mechanisms:", SM.__file__, flush=True)
from robosimstudio_real2sim_agent.scenefile import run_scene_file
from robosimstudio.core.mechanisms import relative_pose
t0 = time.time()
try:
    sim = run_scene_file(twin / "scene.py").sim
except Exception as e:
    import traceback; traceback.print_exc(); print("BUILD_FAIL", type(e).__name__, str(e)[:400]); sys.exit(3)
print("built in", round(time.time() - t0, 1), "s", flush=True)
try:
    print("problems:", sim.pipeline.program.problems())
except Exception as e:
    print("problems: n/a", e)
m_ = sim.model; labels = [str(l) for l in m_.body_label]; jl = [str(l) for l in m_.joint_label]
jp = m_.joint_parent.numpy(); jc = m_.joint_child.numpy(); jt = m_.joint_type.numpy(); ja = m_.joint_articulation.numpy()
import newton
TN = {}
for k in dir(newton.JointType):
    if k.isupper():
        try: TN[int(getattr(newton.JointType, k))] = k
        except Exception: pass
try:
    M = sim.mechanisms; screws = [m for m in M if m.is_screw]
except RuntimeError:
    M = None; screws = []
hz = int(sim.pipeline.control_hz)
I = np.r_[0, 0, 0, 0, 0, 0, 1.0]
for m in screws:
    a, b = m.body_a, m.body_b
    print(f"screw {m.name}: host a={a} {labels[a] if a>=0 else 'world'} | screw b={b} {labels[b]} | state={m.state} "
          f"axis={np.round(m.axis,3).tolist()} friction_dofs={m.friction_dofs} mass={float(m_.body_mass.numpy()[b]):.4f}")
    for j in range(len(jl)):
        if jc[j] == b or jp[j] == b:
            print(f"   joint {j} {jl[j]} {TN.get(int(jt[j]), jt[j])} parent={labels[jp[j]] if jp[j]>=0 else 'world'} "
                  f"child={labels[jc[j]]} artic={ja[j]}")
q0 = sim.pipeline.state_0.body_q.numpy().copy()
rel0 = {m.name: relative_pose(q0[m.body_a] if m.body_a >= 0 else I, q0[m.body_b]) for m in screws}
n = int(round(SECS * hz)); blk = max(1, n // 6); k = 0
if os.environ.get("FIRSTNAN"):
    for k in range(1, 31):
        sim.run(1); q = sim.pipeline.state_0.body_q.numpy(); bad = np.flatnonzero(~np.isfinite(q).all(axis=1))
        sp = np.linalg.norm(np.nan_to_num(sim.pipeline.state_0.body_qd.numpy()[:, :3], nan=1e9), axis=1); w = int(np.argmax(sp))
        print(f"step {k}: nonfinite {len(bad)} {[labels[i] for i in bad[:6]]} | fastest {labels[w]} {sp[w]:.3g}", flush=True)
        if len(bad): break
    k = 0
while k < n:
    s = min(blk, n - k); sim.run(s); k += s
    q = sim.pipeline.state_0.body_q.numpy()
    fin = bool(np.isfinite(q).all())
    for m in screws:
        rel = relative_pose(q[m.body_a] if m.body_a >= 0 else I, q[m.body_b])
        dp = float(np.linalg.norm(rel[:3] - rel0[m.name][:3])) if fin else float("nan")
        dq = abs(float(np.dot(rel[3:7], rel0[m.name][3:7]))); ang = 2 * math.acos(min(1.0, dq)) if fin else float("nan")
        r = dict(t=round(k / hz, 3), name=m.name, state=m.state, travel_mm=round(1e3*float(m.travel), 3),
                 thread_travel_mm=round(1e3*float(getattr(m, 'thread_travel', 0.0)), 3), turn=round(float(m.turn), 4),
                 rel_mm=round(1e3*dp, 3), rel_rad=round(ang, 4), finite=fin, events=list(m.events)[-3:])
        print(json.dumps(r), flush=True)
d = np.linalg.norm(np.nan_to_num(q[:, :3] - q0[:, :3], nan=1e9), axis=1); i = int(np.argmax(d))
print("finite", fin, "max body drift mm", round(1e3*float(d[i]), 3), labels[i])
for j in np.argsort(-d)[:6]:
    owner = next((getattr(e, "name", "?") for e in getattr(sim, "entities", []) or [] if hasattr(e, "range") and e.range.bodies[0] <= j < e.range.bodies[1]), "?")
    print(f"  drift {1e3*float(d[j]):.3f} mm body {j} {labels[j]} at {np.round(q0[j][:3],3).tolist()} entity {owner}")
print("PROBE_DONE")
