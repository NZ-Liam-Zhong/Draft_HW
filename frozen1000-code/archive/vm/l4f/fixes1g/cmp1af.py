import json,sys,numpy as np
a,b=json.load(open(sys.argv[1])),json.load(open(sys.argv[2]))
pa,pb=a.get("poses",{}),b.get("poses",{})
dp=max([float(np.linalg.norm(np.array(pa[k][:3])-np.array(pb[k][:3]))) for k in pa if k in pb] or [0])
da=a.get("deformable_points",{}); db=b.get("deformable_points",{})
dd=max([float(np.abs(np.array(da[k])-np.array(db[k])).max()) for k in da if k in db] or [0])
print("keys_only_A",sorted(set(pa)-set(pb))[:8],"only_B",sorted(set(pb)-set(pa))[:8],"def_only_A",sorted(set(da)-set(db)),"def_only_B",sorted(set(db)-set(da)),"max_pose_dpos_m %.5f max_def_dpt_m %.5f"%(dp,dd))
