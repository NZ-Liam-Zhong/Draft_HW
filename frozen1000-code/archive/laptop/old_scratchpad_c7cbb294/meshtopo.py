import sys, numpy as np
from collections import Counter
def load(p):
    V=[];F=[]
    for l in open(p):
        s=l.split()
        if not s: continue
        if s[0]=='v': V.append(list(map(float,s[1:4])))
        elif s[0]=='f':
            idx=[int(t.split('/')[0])-1 for t in s[1:]]
            for k in range(1,len(idx)-1): F.append([idx[0],idx[k],idx[k+1]])
    return np.array(V),np.array(F)
for p in sys.argv[1:]:
    V,F=load(p)
    E=Counter()
    for t in F:
        for a,b in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0])): E[tuple(sorted((a,b)))]+=1
    c=Counter(E.values())
    # components
    par=list(range(len(V)))
    def f(x):
        while par[x]!=x: par[x]=par[par[x]]; x=par[x]
        return x
    for (a,b) in E: par[f(a)]=f(b)
    comps=len(set(f(i) for i in set(F.ravel())))
    L=[np.linalg.norm(V[a]-V[b]) for a,b in E]
    ext=V.max(0)-V.min(0)
    chi=len(set(F.ravel()))-len(E)+len(F)
    # dihedral angles
    from collections import defaultdict
    ef=defaultdict(list)
    for i,t in enumerate(F):
        for a,b in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0])): ef[tuple(sorted((a,b)))].append(i)
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); area=np.linalg.norm(n,axis=1); n/=area[:,None]
    ang=[np.degrees(np.arccos(np.clip(abs(np.dot(n[x[0]],n[x[1]])),-1,1))) for x in ef.values() if len(x)==2]
    ang=np.array(ang)
    print(p, 'V',len(V),'F',len(F),'edges by face count',dict(c),'components',comps,'euler',chi,'edge len mm min/med/max %.1f/%.1f/%.1f'%(1e3*min(L),1e3*np.median(L),1e3*max(L)),'extent mm',np.round(ext*1e3,1),'area m2 %.4f'%(area.sum()/2), 'dihedral>30deg',int((ang>30).sum()),'>60',int((ang>60).sum()),'>85',int((ang>85).sum()))
