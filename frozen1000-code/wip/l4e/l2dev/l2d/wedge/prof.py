import sys, time, numpy as np
sys.argv=["x","planner_lib.py"]; exec(open("harness.py").read().split("for k, P in S.items():")[0])
orig = G["_wedge_side"]; st = {"n":0,"t":0.0,"pts":0}
def spy(*a):
    t=time.time(); r=orig(*a); st["t"]+=time.time()-t; st["n"]+=1; st["pts"]+=len(a[0]); return r
G["_wedge_side"]=spy
for k in ["tray","bottle_lying","can_up"]:
    P=S[k]; G["local_points"]=lambda n,P=P:P; t=time.time(); G["grasp_candidates"](k); print(k, round(time.time()-t,2), st); st.update(n=0,t=0.0,pts=0)
