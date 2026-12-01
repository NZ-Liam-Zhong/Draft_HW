import sys, numpy as np, newton
b = newton.ModelBuilder(up_axis=newton.Axis.Z)
newton.solvers.SolverMuJoCo.register_custom_attributes(b)
b.add_usd(sys.argv[1], collapse_fixed_joints=False)
m = b.finalize(device="cpu")
bl = list(m.body_label); sb = m.shape_body.numpy(); st = m.shape_type.numpy(); sf = m.shape_flags.numpy(); sl = list(m.shape_label)
for name in ["/root/Objects/gray_ring", "/root/Objects/stock_0_0"]:
    i = bl.index(name) if name in bl else None
    if i is None: print("missing", name); continue
    idx = np.where(sb == i)[0]
    print(name, "mass", m.body_mass.numpy()[i], "shapes", len(idx), "types", dict(zip(*np.unique(st[idx], return_counts=True))), "collide", int(((sf[idx] & 2) > 0).sum()))
    print("  e.g.", [sl[k].split('/')[-1] for k in idx[:4]])
tb = [k for k in range(len(sl)) if 'table' in sl[k].lower()][:3]
print("table shapes", [(sl[k], int(st[k]), int(sf[k]), int(sb[k])) for k in tb])
# ring position vs table top
gi = bl.index("/root/Objects/gray_ring")
print("ring z", m.body_q.numpy()[gi][:3])
