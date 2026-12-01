import pickle,numpy as np
for k in (1,2):
    d=pickle.load(open(f"/tmp/pocketdump/plastic_box_{k}.pkl","rb"))
    print("box",k,"frame",d["fr"],"colliders",d["colliders"])
    for p,v in d["parts_local"].items(): print("  part",p,np.round(v.min(0),4),np.round(v.max(0),4),len(v))
    L=d["L"]; lo,hi=d["allp"].min(0),d["allp"].max(0)
    inn=np.all((L>lo+0.001)&(L<hi-0.001),axis=1)
    print("  film pts inside:",np.round(L[inn],4)[:12])
    # film over/under the footprint
    foot=(np.abs(L[:,0])<0.027)&(np.abs(L[:,1])<0.027)
    z=L[foot,2]; print("  film over footprint z hist",np.histogram(z,bins=[-0.05,-0.01,0,0.005,0.01,0.013,0.02,0.05,0.2])[0])
    print("  world item z range",np.round(d["allw"][:,2].min(),4),np.round(d["allw"][:,2].max(),4))
