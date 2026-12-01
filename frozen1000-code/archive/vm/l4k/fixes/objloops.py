import collections, sys
V=[];F=[]
for l in open(sys.argv[1]):
    t=l.split()
    if not t: continue
    if t[0]=="v": V.append(tuple(map(float,t[1:4])))
    if t[0]=="f": F.append([int(x.split("/")[0])-1 for x in t[1:]])
E=collections.Counter()
for f in F:
    for a,b in zip(f,f[1:]+f[:1]): E[tuple(sorted((a,b)))]+=1
B=[e for e,v in E.items() if v==1]
adj=collections.defaultdict(set)
for a,b in B: adj[a].add(b); adj[b].add(a)
seen=set(); loops=[]
for v in adj:
    if v in seen: continue
    st=[v]; comp=[]
    while st:
        x=st.pop()
        if x in seen: continue
        seen.add(x); comp.append(x); st+=list(adj[x]-seen)
    loops.append(comp)
for c in loops:
    P=[V[i] for i in c]
    print("loop verts",len(c),"x",round(min(p[0] for p in P),3),round(max(p[0] for p in P),3),"y",round(min(p[1] for p in P),3),round(max(p[1] for p in P),3),"z",round(min(p[2] for p in P),4),round(max(p[2] for p in P),4))
# connected components of the whole mesh
par=list(range(len(V)))
def f(i):
    while par[i]!=i: par[i]=par[par[i]]; i=par[i]
    return i
for fc in F:
    for a in fc[1:]: par[f(a)]=f(fc[0])
print("mesh components", len({f(i) for i in range(len(V))}))
