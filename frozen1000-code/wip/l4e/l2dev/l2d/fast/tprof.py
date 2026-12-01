import sys, time, numpy as np
src_file=sys.argv[1]
sys.argv=["x",src_file]; exec(open("harness.py").read().split("for k, P in S.items():")[0])
rs=np.random.RandomState(5)
# 28 mm cube, 4000 random surface points (like white_charger 'Cube')
P=rs.rand(4000,3)*0.028-0.014; ax=rs.randint(0,3,4000); sg=rs.randint(0,2,4000)*0.028-0.014; P[np.arange(4000),ax]=sg; P[:,2]+=0.014
S2={"cube28":P,"cube44":S["cube44"],"tray":S["tray"],"can_up":S["can_up"]}
st={"n":0,"t":0.0}
orig=G.get("_wedge_side")
if orig:
    def spy(*a):
        t=time.time(); r=orig(*a); st["t"]+=time.time()-t; st["n"]+=1; return r
    G["_wedge_side"]=spy
for k,P in S2.items():
    G["local_points"]=lambda n,P=P:P; t=time.time(); c=G["grasp_candidates"](k); print(k, len(P), "cands",len(c), "t",round(time.time()-t,2), "wedge",st["n"],round(st["t"],2)); st.update(n=0,t=0.0)
