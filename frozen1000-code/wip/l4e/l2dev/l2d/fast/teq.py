import sys, numpy as np
def run(f):
    sys.argv=["x",f]; g={}
    exec(open("harness.py").read().split("for k, P in S.items():")[0], g)
    G, S = g["G"], g["S"]
    rs=np.random.RandomState(5); P=rs.rand(4000,3)*0.028-0.014; ax=rs.randint(0,3,4000); P[np.arange(4000),ax]=rs.randint(0,2,4000)*0.028-0.014; S["cube28"]=P
    out={}
    for k,P in S.items():
        G["local_points"]=lambda n,P=P:P; out[k]=[(c["kind"],c["yaw"],np.round(c["tcp"],9).tolist(),round(c["w_open"],9),round(c["score"],9)) for c in G["grasp_candidates"](k)]
    return out
A1,A2=sys.argv[1],sys.argv[2]; a=run(A1); b=run(A2)
for k in a: print(k, len(a[k]), len(b[k]), a[k]==b[k])
