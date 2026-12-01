import sys, numpy as np
exec(open("h.py").read().split("\nfor k, P in S.items():")[0])
from collections import Counter
for k in ("pack","cardbox"):
    P=S[k]; G["local_points"]=lambda name,P=P:P; c=G["grasp_candidates"](k)
    tops=[x for x in c if x["kind"]=="top"]
    print(k,len(c),"top",len(tops),Counter((round(x["yaw"]),round(x["width"],3)) for x in tops).most_common(6))
    for x in tops[:3]: print("  tcp",np.round(x["tcp"],3),"yaw",x["yaw"],"w",round(x["width"],3))
