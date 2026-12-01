import sys, numpy as np
for fn in sys.argv[1:]:
    L=open(fn).read().splitlines()
    v=np.array([list(map(float,l.split()[1:4])) for l in L if l.startswith("v ")])
    f=np.array([[int(x.split("/")[0])-1 for x in l.split()[1:]] for l in L if l.startswith("f ")])
    a=v[f[:,1]]-v[f[:,0]]; b=v[f[:,2]]-v[f[:,0]]; c=np.cross(a,b); ar=np.linalg.norm(c,axis=1)/2
    e=np.concatenate([np.linalg.norm(v[f[:,i]]-v[f[:,(i+1)%3]],axis=1) for i in range(3)])
    # aspect: longest edge^2 / (2*area)
    le=np.max(np.stack([np.linalg.norm(v[f[:,i]]-v[f[:,(i+1)%3]],axis=1) for i in range(3)]),axis=0)
    asp=le**2/(2*ar+1e-30)
    used=len(np.unique(f))
    print(fn.split("/")[-1], "nv",len(v),"used",used,"nf",len(f), "area %.6g"%ar.sum(), "minA %.3g"%ar.min(), "minEdge %.3fmm"%(e.min()*1e3), "maxEdge %.2fmm"%(e.max()*1e3),
          "maxAspect %.1f"%asp.max(), "neg",(c[:,2]<0).sum(), "z",v[:,2].min(),v[:,2].max(), "bbox",np.round(v.min(0),4),np.round(v.max(0),4))
