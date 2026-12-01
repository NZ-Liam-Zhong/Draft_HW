# rings.py obj scale : connected components that look like rings/tubes; least-squares circle fits of inner/outer loops
import sys, numpy as np
f=sys.argv[1]; s=float(sys.argv[2])
V=[];F=[]
for l in open(f):
    if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
    elif l.startswith('f '): F.append([int(t.split('/')[0])-1 for t in l.split()[1:]])
V=np.array(V)*s; par=list(range(len(V)))
def find(a):
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
for fc in F:
    for x in fc[1:]: par[find(x)]=find(fc[0])
comps={}
for i in range(len(V)): comps.setdefault(find(i),[]).append(i)
def fit(P):
    A=np.c_[2*P[:,0],2*P[:,1],np.ones(len(P))]; b=(P[:,:2]**2).sum(1); c=np.linalg.lstsq(A,b,rcond=None)[0]
    return c[:2], np.sqrt(c[2]+c[0]**2+c[1]**2)
for k,ix in comps.items():
    P=V[ix]; lo,hi=P.min(0),P.max(0); ext=hi-lo
    if len(ix)<24 or ext[0]>.02 or ext[1]>.02 or abs(ext[0]-ext[1])>.25*max(ext[:2]): continue
    c0=(lo+hi)[:2]/2; r=np.linalg.norm(P[:,:2]-c0,axis=1)
    inner=P[r<r.min()+.3*(r.max()-r.min())]; outer=P[r>r.max()-.3*(r.max()-r.min())]
    ci,ri=fit(inner); co,ro=fit(outer)
    print(f"n={len(ix)} z[{lo[2]:.5f},{hi[2]:.5f}] inner c=({ci[0]:.5f},{ci[1]:.5f}) r={ri:.5f}  outer c=({co[0]:.5f},{co[1]:.5f}) r={ro:.5f}")
