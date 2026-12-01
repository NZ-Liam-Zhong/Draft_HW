import pickle,numpy as np
for k in (1,2,3):
    d=pickle.load(open(f"/tmp/pocketdump/plastic_box_{k}.pkl","rb"))
    L=d["L"]; c=np.array([0,0,0.0065])
    up=L[L[:,2]>0.0065]; dn=L[L[:,2]<0.0065]
    r_up=np.linalg.norm(up[:,:2],axis=1); r_dn=np.linalg.norm(dn[:,:2],axis=1)
    print("box",k,"n film",len(L),"up",len(up),"nearest-up xy r",np.round(np.sort(r_up)[:5],4),"z",np.round(up[np.argsort(r_up)[:5],2],4))
    print("   nearest-down xy r",np.round(np.sort(r_dn)[:3],4), "film local bbox",np.round(L.min(0),3),np.round(L.max(0),3))
    # fraction of footprint grid cells covered above / below
    g=np.linspace(-0.024,0.024,7); cov_u=cov_d=0
    for x in g:
        for y in g:
            cov_u+=(np.linalg.norm(up[:,:2]-[x,y],axis=1)<0.012).any(); cov_d+=(np.linalg.norm(dn[:,:2]-[x,y],axis=1)<0.012).any()
    print("   footprint cells covered above",cov_u,"/49 below",cov_d,"/49")
