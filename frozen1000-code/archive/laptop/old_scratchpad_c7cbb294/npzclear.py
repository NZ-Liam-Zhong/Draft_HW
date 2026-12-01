import numpy as np,sys
from scipy.spatial.transform import Rotation as Rot
r=dict(np.load(sys.argv[1]))
H=np.array([.0416,.02405,.0078])
for i in range(31):
    n=f'stock_{i:02d}'
    if n+'_keyholder__pose' not in r: continue
    p=r[n+'_keyholder__pose']; R=Rot.from_quat(p[3:]).as_matrix()
    L=(r[n+'_bag__points']-p[:3])@R
    d=H-np.abs(L); inside=(d>0).all(1)
    out=np.linalg.norm(np.maximum(-d,0),axis=1)
    c=r[n+'_bag__points'].mean(0)
    print(n,'pose',np.round(p[:3],4),'up',np.round(R[:,2],2),'bag centroid off %.1f mm'%(1000*np.linalg.norm(c-p[:3])),'inside',int(inside.sum()),'minclr %.2f'%(1000*out[~inside].min()),'n<1mm',int(((out<.001)&~inside).sum()))
