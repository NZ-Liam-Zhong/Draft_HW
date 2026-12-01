import numpy as np, json, sys
from foldopt import *
d=np.load('weight_1.npz'); R=d['vertices'].astype(float); T=d['tets'].astype(int)
g=0.002; zc=0.014+g/2
for (bl,al) in [(-0.034,-0.003),(-0.0345,-0.0005),(-0.050,0.015),(-0.0345,0.015),(-0.050,-0.0005)]:
  for xm in [-0.0175,-0.019,-0.016,-0.021]:
    X,r,free=fold(R,T,al,bl,xm,zc)
    rep=report(R,T,X)
    print(bl,al,xm,'E=%.3g'%r.fun, r.success, json.dumps({k:(round(v,3) if isinstance(v,float) else v) for k,v in rep.items()}))
