import sys, os, numpy as np
os.chdir(sys.argv[1]); sys.path.insert(0, sys.argv[1])
from robosimstudio_real2sim_agent.scenefile import run_scene_file
sim = run_scene_file("scene.py").sim
m = sim.model; mj = m.mujoco
bl = list(m.body_label); sb = m.shape_body.numpy(); sl=list(m.shape_label)
for name in ("tumbler_lid_sticker", "tumbler_blue_lid", "wrapped_tumbler"):
    b = [i for i,l in enumerate(bl) if l.endswith(name)][0]
    idx = np.where(sb == b)[0]
    print(name, "mass", round(float(m.body_mass.numpy()[b]),4), "pose", np.round(m.body_q.numpy()[b][:3],4))
    for k in idx:
        print("   ", sl[k].split('/')[-1], "type", int(m.shape_type.numpy()[k]), "flags", int(m.shape_flags.numpy()[k]),
              "scale", np.round(m.shape_scale.numpy()[k],4), "mu", round(float(m.shape_material_mu.numpy()[k]),3),
              "mu_tor", round(float(m.shape_material_mu_torsional.numpy()[k]),4), "gap", round(float(m.shape_gap.numpy()[k]),4),
              "margin", round(float(m.shape_margin.numpy()[k]),4), "condim", int(mj.condim.numpy()[k]), "group", int(m.shape_collision_group.numpy()[k]))
print("contact pairs filtered?", m.shape_contact_pair_count)
eq = mj.equality_constraint_type.numpy(); print("equalities", eq, mj.equality_constraint_body1.numpy(), mj.equality_constraint_body2.numpy())
print("joints", [l.split('/')[-1] for l in m.joint_label][-6:], m.joint_type.numpy()[-6:])
