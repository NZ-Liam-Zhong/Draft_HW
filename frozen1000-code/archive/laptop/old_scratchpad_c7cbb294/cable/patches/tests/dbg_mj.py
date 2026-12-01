"""dbg_mj.py <twin>: build, dump the MuJoCo model's rod joints/bodies, step one control step and report the first non-finite."""
import os, sys, types
from pathlib import Path
import numpy as np
twin = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(twin)); os.chdir(twin)
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio.paths as _paths
_r = _paths._candidate_roots; _paths._candidate_roots = lambda: [twin, *_r()]
(twin / "run").mkdir(exist_ok=True)
from robosimstudio_real2sim_agent.scenefile import run_scene_file
sim = run_scene_file(twin / "scene.py").sim
prog = sim.pipeline.program
mj = getattr(prog, "mujoco_solver", None)
mj = mj or getattr(sim.pipeline, "solver", None)
print("solver", type(mj).__name__)
m = getattr(mj, "mj_model", None)
if m is not None:
    import mujoco
    print("nbody", m.nbody, "njnt", m.njnt, "neq", m.neq, "opt.timestep", m.opt.timestep, "integrator", m.opt.integrator)
    for i in range(min(m.njnt, 6)):
        print("jnt", i, mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, i), "type", m.jnt_type[i], "stiff", m.jnt_stiffness[i],
              "dof damping", m.dof_damping[m.jnt_dofadr[i]], "armature", m.dof_armature[m.jnt_dofadr[i]])
    for b in range(1, min(m.nbody, 5)):
        print("body", b, mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, b), "mass", m.body_mass[b], "inertia", m.body_inertia[b], "parent", m.body_parentid[b])
    print("qpos0[:14]", m.qpos0[:14])
    for g in range(m.ngeom):
        nm = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or ""
        if g < 3 or "cable" in nm and g < 6:
            print("geom", g, nm, "type", m.geom_type[g], "size", m.geom_size[g], "solref", m.geom_solref[g], "solimp", m.geom_solimp[g],
                  "margin", m.geom_margin[g], "gap", m.geom_gap[g], "contype", m.geom_contype[g], m.geom_conaffinity[g], "condim", m.geom_condim[g], "priority", m.geom_priority[g])
    for e in range(m.neq):
        print("eq", e, "type", m.eq_type[e], "obj", m.eq_obj1id[e], m.eq_obj2id[e], "objtype", m.eq_objtype[e], "active0", m.eq_active0[e],
              "data", np.round(m.eq_data[e][:10], 4), "solref", m.eq_solref[e])
    try:
        print("mjw eq_active", mj.mjw_data.eq_active.numpy()[0][: m.neq])
    except Exception as ex:
        print("no mjw eq_active", ex)
    print("opt cone", m.opt.cone, "noslip", m.opt.noslip_iterations, "iters", m.opt.iterations, "o_solref", m.opt.o_solref, "enableflags", m.opt.enableflags)
labels = [str(l) for l in sim.model.body_label]
try:
    import mujoco as _mjc
    _d = getattr(mj, "mj_data", None)
    if _d is not None:
        print("cpu eq_active", _d.eq_active[: m.neq])
except Exception as ex:
    print("no cpu", ex)
N = int(os.environ.get("DBG_STEPS", "60"))
for k in range(N):
    sim.run(1).sync()
    q = sim.pipeline.state_0.body_q.numpy()
    bad = np.flatnonzero(~np.isfinite(q).all(axis=1))
    if k % 5 == 4 or len(bad):
        rod = [i for i, l in enumerate(labels) if "_edge_body_" in l]
        print("step", k + 1, "nonfinite", [labels[i] for i in bad[:4]], "host", q[labels.index("host")][:3] if "host" in labels else None,
              "rod z min/max", np.round(q[rod, 2].min(), 5) if rod else None, np.round(q[rod, 2].max(), 5) if rod else None,
              "ncon", int(mj.mjw_data.nacon.numpy()[0]) if hasattr(mj, "mjw_data") and hasattr(mj.mjw_data, "nacon") else "?")
    if len(bad):
        break
