import sys, numpy as np
from collections import Counter
def run(f):
    sys.argv=["x",f]; g={}
    exec(open("h.py").read().split("\nfor k, P in S.items():")[0], g)
    G,S=g["G"],g["S"]; out={}
    for k in ("block5","tray","bottle_lying","cardbox"):
        P=S[k]; G["local_points"]=lambda n,P=P:P
        out[k]=Counter((c["kind"],round(c["yaw"]),round(c["width"],3)) for c in G["grasp_candidates"](k))
    return out
a=run("cand.py"); b=run("planner_lib.py")
for k in a: print(k, "lost", dict(a[k]-b[k]), "gained", dict(b[k]-a[k]))
