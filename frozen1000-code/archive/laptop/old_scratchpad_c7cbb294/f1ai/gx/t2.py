import numpy as np, json, sys
from foldopt import *
d=np.load(sys.argv[1]); R=d['vertices'].astype(float); T=d['tets'].astype(int)
g=float(sys.argv[2]); zc=0.014+g/2
for spec in sys.argv[3:]:
  bl,al,xm=map(float,spec.split(','))
  X,info,free=fold_cont(R,T,al,bl,xm,zc)
  rep=report(R,T,X)
  print(spec,'free',int(free.sum()),info, json.dumps({k:(round(v,3) if isinstance(v,float) else v) for k,v in rep.items()}),flush=True)
  np.save(f'fold_{sys.argv[1][:8]}_{spec}.npy',X)
