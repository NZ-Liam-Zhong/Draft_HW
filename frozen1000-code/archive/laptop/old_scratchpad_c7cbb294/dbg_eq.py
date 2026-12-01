"""Equality constraints MuJoCo got for a rod's anchors, and where the anchored end goes."""
import json, sys
from pathlib import Path
import numpy as np, newton, mujoco
import rss_isaac_export.roundtrip as rt

out = Path(sys.argv[1]); rod = sys.argv[2]
man = json.loads((out / "manifest.json").read_text())
hz = float(man["physics_hz"])
b = newton.ModelBuilder(up_axis=newton.Axis.Z)
newton.solvers.SolverMuJoCo.register_custom_attributes(b)
b.add_usd(rt._rod_chains_as_articulations(out / man["stage"], hz), collapse_fixed_joints=False)
m = b.finalize(device="cpu")
jl = list(m.joint_label); bl = list(m.body_label)
jt = m.joint_type.numpy(); ja = m.joint_articulation.numpy(); jp = m.joint_parent.numpy(); jc = m.joint_child.numpy()
for j, l in enumerate(jl):
    if rod in l and ("anchor" in l or "joint_000" in l or j == 0):
        print("joint", l, "type", int(jt[j]), "art", int(ja[j]), "parent", int(jp[j]), "child", bl[jc[j]],
              "X_p", m.joint_X_p.numpy()[j], "X_c", m.joint_X_c.numpy()[j])
roots = [j for j, l in enumerate(jl) if int(jc[j]) == bl.index(f"/root/Rods/{rod}/seg_000")]
print("joints on seg_000:", [(jl[j], int(jt[j]), int(ja[j])) for j in roots])
s = newton.solvers.SolverMuJoCo(m, nconmax=8192, njmax=16384, enable_multiccd=True, use_mujoco_cpu=True)
mm = s.mj_model
print("neq", mm.neq)
for e in range(mm.neq):
    n1 = mujoco.mj_id2name(mm, mujoco.mjtObj.mjOBJ_BODY, mm.eq_obj1id[e]) or ""
    n2 = mujoco.mj_id2name(mm, mujoco.mjtObj.mjOBJ_BODY, mm.eq_obj2id[e]) or ""
    if rod in n1 + n2:
        print(" eq", e, mm.eq_type[e], n1, n2, "active", mm.eq_active0[e], "solref", mm.eq_solref[e], "data", np.round(mm.eq_data[e], 4))
i0 = bl.index(f"/root/Rods/{rod}/seg_000")
st0, st1 = m.state(), m.state()
newton.eval_fk(m, m.joint_q, m.joint_qd, st0)
p0 = st0.body_q.numpy()[i0].copy()
print("seg_000 start", p0, "manifest", man["body_poses_xyz_xyzw"][f"/root/Rods/{rod}/seg_000"])
ctl = m.control()
for k in range(int(hz)):
    st0.clear_forces()
    c = m.collide(st0)
    s.step(st0, st1, ctl, c, 1.0 / hz)
    st0, st1 = st1, st0
    if k % 120 == 0 or k == int(hz) - 1:
        print(k, np.round(st0.body_q.numpy()[i0], 4))
