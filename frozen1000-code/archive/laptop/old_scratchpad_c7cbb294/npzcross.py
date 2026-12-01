import numpy as np,sys
from scipy.spatial.transform import Rotation as Rot
r=dict(np.load(sys.argv[1]))
H=np.array([.0416,.02405,.0078])
names=[f'stock_{i:02d}' for i in range(31) if f'stock_{i:02d}_keyholder__pose' in r]
# include working keyholder too
bad=0
for b in names:
    P=r[b+'_bag__points']
    for h in names+(['keyholder'] if 'keyholder__pose' in r else []):
        if h==b: continue
        p=r[h+'_keyholder__pose'] if h!='keyholder' else r['keyholder__pose']
        R=Rot.from_quat(p[3:]).as_matrix(); L=(P-p[:3])@R
        d=H-np.abs(L); inside=(d>0).all(1); out=np.linalg.norm(np.maximum(-d,0),axis=1)
        if inside.any() or out.min()<.001:
            bad+=1; print(b,'bag vs',h,'holder: inside',int(inside.sum()),'minclr %.2f mm'%(1000*out.min()))
    # bag vs bag
    for o in names:
        if o<=b: continue
        Q=r[o+'_bag__points']
        dd=np.min(np.linalg.norm(P[:,None]-Q[None],axis=2))
        if dd<.0015: print(b,'bag vs',o,'bag: min point dist %.2f mm'%(1000*dd))
print('bad pairs',bad)
