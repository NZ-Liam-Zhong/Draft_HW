import sys,os
os.chdir(sys.argv[1]); sys.path.insert(0, sys.argv[1])
from robosimstudio_real2sim_agent.scenefile import run_scene_file
sim = run_scene_file(sys.argv[1]+"/scene.py").sim
m = sim.model; mj = m.mujoco
print("eq count", int(mj.equality_constraint_count) if not hasattr(mj.equality_constraint_count,'numpy') else mj.equality_constraint_count)
for k in ['equality_constraint_type','equality_constraint_joint1','equality_constraint_joint2','equality_constraint_polycoef','equality_constraint_enabled','equality_constraint_label']:
    v=getattr(mj,k); print(k, v.numpy() if hasattr(v,'numpy') else v)
import numpy as np; mm=m.joint_mimic_joint.numpy(); print("mimic joints", mm.tolist()); print("mimic coeffs nonzero rows", [(i, m.joint_mimic_coeffs.numpy()[i].tolist()) for i in range(len(mm)) if mm[i]>=0])
print("labels", [l.split('/')[-1] for l in m.joint_label])
