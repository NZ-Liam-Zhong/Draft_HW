import json,sys,numpy as np;d=json.load(open(sys.argv[1]));t=d["times"]
for b,s in d["series"].items():
  if None in s: continue
  s=np.array(s); dd=np.linalg.norm(s-s[0],axis=1)
  print(b[-34:], "t0",s[0].round(4), [round(float(dd[i])*1000,2) for i in range(0,len(t),8)])
for k in sys.argv[2:]: print(k, d["final"].get(k))
