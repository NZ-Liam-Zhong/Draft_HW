import sys, numpy as np
from robosimstudio_real2sim_agent.scenefile import run_scene_file
sim = run_scene_file(sys.argv[1]).sim
m = sim.model
gc = m.mujoco.gravcomp
print("gravcomp", type(gc), getattr(gc,'shape',None), gc.numpy() if hasattr(gc,'numpy') else gc)
print("body labels tail", [l.split('/')[-1] for l in m.body_label])
print("joint_q_start", m.joint_q_start.numpy(), "qd_start", m.joint_qd_start.numpy())
print("labels", [l.split('/')[-1] for l in m.joint_label])
print("state q", sim.pipeline.state_0.joint_q.numpy().round(3))
print("target q", m.joint_target_q.numpy().round(3) if hasattr(m,'joint_target_q') else None)
print("ctrl target", sim.pipeline.control.joint_target_q.numpy().round(3) if hasattr(sim.pipeline,'control') else 'n/a')
