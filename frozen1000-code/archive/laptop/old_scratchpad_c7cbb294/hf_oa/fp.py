import numpy as np, sys
from shapely.geometry import MultiPoint
a=dict(np.load(sys.argv[1]))
bags=sorted(k for k in a if k.endswith('_bag__points'))
P={k:MultiPoint([tuple(p) for p in a[k][:,:2]]).convex_hull for k in bags}
for i,k in enumerate(bags):
  for l in bags[i+1:]:
    ar=P[k].intersection(P[l]).area
    if ar>1e-6:
      zk=a[k][:,2];zl=a[l][:,2]
      print(k[:8],l[:8],'overlap cm2',round(ar*1e4,1),'z',round(zk.min(),4),round(zk.max(),4),'|',round(zl.min(),4),round(zl.max(),4))
