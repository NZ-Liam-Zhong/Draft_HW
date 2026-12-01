import sys, time, numpy as np, cProfile, pstats
sys.argv=["x","planner_lib.py"]; exec(open("harness.py").read().split("for k, P in S.items():")[0])
orig=G["_wedge_side"]; ns=[]
def spy(*a):
    ns.append(len(a[0])); return orig(*a)
G["_wedge_side"]=spy
P=S["tray"]; G["local_points"]=lambda n:P
cProfile.run('G["grasp_candidates"]("tray")','/tmp/l2d_cp')
pstats.Stats('/tmp/l2d_cp').sort_stats('tottime').print_stats(8)
print("n per call: mean",np.mean(ns),"max",max(ns))
