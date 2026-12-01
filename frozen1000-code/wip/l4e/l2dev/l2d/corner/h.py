import sys, numpy as np
exec(open("../fast/harness.py").read().split("for k, P in S.items():")[0])
def rbox(dx,dy,dz,n=4000,seed=5):
    rs=np.random.RandomState(seed); A=np.array([dx*dy,dx*dy,dx*dz,dx*dz,dy*dz,dy*dz]); f=rs.choice(6,n,p=A/A.sum())
    P=(rs.rand(n,3)-0.5)*[dx,dy,dz]; ax=np.array([2,2,1,1,0,0])[f]; sg=np.array([-1,1,-1,1,-1,1])[f]
    P[np.arange(n),ax]=sg*np.array([dx,dy,dz])[ax]/2; P[:,2]+=dz/2; return P
S["pack"]=rbox(.139,.217,.024); S["cardbox"]=rbox(.23,.40,.24); S["chip"]=rbox(.032,.034,.004,seed=9)
for k, P in S.items():
    G["local_points"] = lambda name, P=P: P
    G["_GDBG"].clear()
    c = G["grasp_candidates"](k)
    rej = {a: b for a, b in G["_GDBG"][k].items() if a in ("wedge","thin_bite")}
    print(f"{k:13s} n={len(c):4d} rej={rej} top={[ (x['kind'], round(x['yaw']), round(x['width'],3)) for x in c[:4]]}")
