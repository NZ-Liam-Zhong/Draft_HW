import json,numpy as np
g=json.load(open('goal.json')); F=0.7606
for i in (1,2,3):
    S=np.load(f'bag_{i}_start.npy'); P=np.load(f'bag_{i}_goal.npy').copy()
    Fc=np.load(f'bag_{i}_faces.npy').reshape(-1,3)
    E=np.unique(np.sort(np.r_[Fc[:,[0,1]],Fc[:,[1,2]],Fc[:,[0,2]]],1),axis=0)
    L0=np.linalg.norm(S[E[:,0]]-S[E[:,1]],axis=1)
    cx,cy,cz=g["poses"][f"case_{i}"][:3]; gap=0.002
    lo=np.array([cx-0.026-gap,cy-0.0215-gap,cz-gap]); hi=np.array([cx+0.023+gap,cy+0.0215+gap,cz+0.0146+gap])
    for it in range(3000):
        d=P[E[:,1]]-P[E[:,0]]; l=np.linalg.norm(d,axis=1)+1e-12
        err=(l-L0)/l; w=np.where(l>L0,0.5,0.25)
        corr=(d*(err*w)[:,None]); acc=np.zeros_like(P); cnt=np.zeros(len(P))
        np.add.at(acc,E[:,0],corr); np.add.at(acc,E[:,1],-corr); np.add.at(cnt,E[:,0],1); np.add.at(cnt,E[:,1],1)
        P+=acc/np.maximum(cnt,1)[:,None]; P[:,2]-=2e-6
        inside=np.all((P>lo)&(P<hi),axis=1)
        if inside.any():
            Q=P[inside]; D=np.c_[Q-lo,hi-Q]; k=D.argmin(1)
            for q,kk in zip(Q,k):
                a=kk%3; q[a]=lo[a] if kk<3 else hi[a]
            P[inside]=Q
        P[:,2]=np.maximum(P[:,2],F+0.0012)
    l=np.linalg.norm(P[E[:,1]]-P[E[:,0]],axis=1); st=l/L0-1
    print(i,'strain',np.percentile(st,[1,50,99]).round(3),'above',int(((P[:,2]>hi[2]-1e-4)&(abs(P[:,0]-cx)<0.015)&(abs(P[:,1]-cy)<0.015)).sum()),'below',int(((P[:,2]<lo[2]+1e-4)&(abs(P[:,0]-cx)<0.015)&(abs(P[:,1]-cy)<0.015)).sum()),P.min(0).round(4),P.max(0).round(4))
    np.save(f'bag_{i}_goal.npy',P)
