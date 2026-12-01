# comps.py obj cx cy r [scale]: connected components with bbox near (cx,cy) (in scaled units)
import sys, numpy as np
f=sys.argv[1]; cx,cy,r=map(float,sys.argv[2:5]); s=float(sys.argv[5]) if len(sys.argv)>5 else 1
V=[];F=[];grp=[];cur='?'
for l in open(f):
    if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
    elif l[:2] in ('o ','g ','usemtl '[:2]): cur=l.split()[1] if len(l.split())>1 else '?'
    elif l.startswith('usemtl'): cur=l.split()[1]
    elif l.startswith('f '): F.append([int(t.split('/')[0])-1 for t in l.split()[1:]]); grp.append(cur)
V=np.array(V)*s
par=list(range(len(V)))
def find(a):
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
for fc in F:
    for x in fc[1:]: par[find(x)]=find(fc[0])
comp={}
for i,fc in enumerate(F): comp.setdefault(find(fc[0]),[set(),set()]); comp[find(fc[0])][0].update(fc); comp[find(fc[0])][1].add(grp[i])
for k,(vs,g) in comp.items():
    v=V[list(vs)]; lo,hi=v.min(0),v.max(0); c=(lo+hi)/2
    if abs(c[0]-cx)<r and abs(c[1]-cy)<r: print(sorted(g),len(vs),'lo',lo.round(5),'hi',hi.round(5))
