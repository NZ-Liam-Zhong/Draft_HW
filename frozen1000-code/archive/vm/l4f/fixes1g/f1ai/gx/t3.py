import numpy as np, json, sys
import foldopt as fo
d=np.load(sys.argv[1]); R=d['vertices'].astype(float); T=d['tets'].astype(int)
g=float(sys.argv[2]); zc=0.014+g/2
import os
fo.FIXY=bool(os.environ.get('FIXY'))
if os.environ.get('DOWN'): fo.DOWN=True; zc=-g/2
fo.WEIGHT=sys.argv[3]; fo.POW=int(sys.argv[4])
for spec in sys.argv[5:]:
  bl,al,xm=map(float,spec.split(','))
  X,info,free=fo.fold_cont(R,T,al,bl,xm,zc)
  rep=fo.report(R,T,X); rep['extent_mm']=(np.ptp(X,0)*1000).round(1).tolist(); rep['gap']=fo.min_gap_nonadjacent(X,R,T)[0]; rep['si']=fo.surface_self_intersections(X,T)[0]
  print(spec,fo.WEIGHT,fo.POW,'free',int(free.sum()),{k:v for k,v in info.items() if k!='hist_last'}, json.dumps({k:(round(v,3) if isinstance(v,float) else v) for k,v in rep.items()}),flush=True)
  np.save(f'fold_{sys.argv[1][:8]}{os.environ.get("DOWN","")}_g{sys.argv[2]}_{fo.WEIGHT}{fo.POW}_{spec}.npy',X)
