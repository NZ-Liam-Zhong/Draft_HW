import sys, numpy as np
exec(open("h.py").read().split("\nfor k, P in S.items():")[0])
G["_DBGW"]=True
P=S["pack"]; G["local_points"]=lambda name,P=P:P
ws=G["_wedge_side"]
def wrap(*a):
    r=ws(*a); print("-> wedge", r); return r
G["_wedge_side"]=wrap
c=G["grasp_candidates"]("pack")
