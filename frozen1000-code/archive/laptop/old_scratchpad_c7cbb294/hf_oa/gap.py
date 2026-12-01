import numpy as np, sys
from scipy.spatial import cKDTree
a=dict(np.load(sys.argv[1]))
bags=[k for k in a if k.endswith('_bag__points') and k.startswith('stock')]
out=[]
for L_ in bags:
  for H_ in bags:
    if L_==H_: continue
    L=a[L_];H=a[H_]
    if np.linalg.norm(L[:,:2].mean(0)-H[:,:2].mean(0))>.2 or H[:,2].mean()<=L[:,2].mean(): continue
    t=cKDTree(L[:,:2]); d,i=t.query(H[:,:2],k=4)
    m=d[:,0]<.008
    if not m.any(): continue
    # upper bag's bottom layer = its lowest points; compare its lowest point vs lower top nearby
    hb=H[:,2]<H[:,2].min()+.004
    mm=m&hb
    if not mm.any(): continue
    gap=(H[mm,2]-L[i[mm],2].max(1)).min()
    out.append((round(gap*1000,1),L_[:8],H_[:8]))
for o in sorted(out)[:40]: print(o)
