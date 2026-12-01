"""door.py <twin>: build the cabinet twin (with its settle), then push each door open with a hinge torque, hold, and
push it closed; print the hinge angle over time. A copy of the scene; nothing is saved."""
import sys, os, types, json, math
from pathlib import Path
import numpy as np
twin = Path(sys.argv[1]).resolve()
sys.dont_write_bytecode = True; sys.path.insert(0, str(twin)); os.chdir(twin)
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio.paths as _p
_r = _p._candidate_roots; _p._candidate_roots = lambda: [twin, *_r()]
from robosimstudio_real2sim_agent.scenefile import run_scene_file
(twin / "run").mkdir(exist_ok=True)
loaded = run_scene_file(twin / "scene.py", build=lambda sc, **kw: sc.build(**kw))
sim = loaded.sim; m = sim.model
keys = [str(k) for k in (getattr(m, "joint_label", None) or getattr(m, "joint_key", None) or [])]
qstart = m.joint_q_start.numpy(); dstart = m.joint_qd_start.numpy()
idx = {n: i for i, k in enumerate(keys) for n in ("left_hinge", "right_hinge") if k.endswith(n)}
print("hinges:", {n: keys[i] for n, i in idx.items()})
st = getattr(sim, "state", None) or getattr(sim, "state_0", None)
ctl = getattr(sim, "control", None)
def q(n): return float(st.joint_q.numpy()[qstart[idx[n]]])
def run(n, torque, steps):
    jf = np.zeros(m.joint_dof_count, dtype=np.float32); jf[dstart[idx[n]]] = torque
    ctl.joint_f.assign(jf)
    out = []
    for k in range(steps):
        sim.step()
        if k % 50 == 49: out.append(round(math.degrees(q(n)), 1))
    jf[:] = 0; ctl.joint_f.assign(jf)
    return out
res = {}
for n, sign in (("left_hinge", -1), ("right_hinge", +1)):
    r = {"start_deg": round(math.degrees(q(n)), 1)}
    r["opening (push 3 N m, 1.5 s)"] = run(n, sign * 3.0, 750)
    r["coasting (no push, 1 s)"] = run(n, 0.0, 500)
    r["closing (push back 3 N m, 2 s)"] = run(n, -sign * 3.0, 1000)
    r["after close (no push, 1 s)"] = run(n, 0.0, 500)
    r["finite"] = bool(np.isfinite(st.body_q.numpy()).all())
    res[n] = r
print("@@DOOR@@" + json.dumps(res))
