import re,sys,numpy as np
f=sys.argv[1]; pat=sys.argv[2]; table=float(sys.argv[3]) if len(sys.argv)>3 else .748
name=None; L={}
for l in open(f):
    m=re.search(r'def (\w+) "(\w+)"',l)
    if m: name=m.group(2)
    s=l.strip()
    if s.startswith('point3f[] points =') and name and name.startswith(pat):
        L[name]=np.array([tuple(map(float,t.split(','))) for t in re.findall(r'\(([^()]*)\)',s)])
names=sorted(L,key=lambda n:(n==pat, n))
# vertical gap: for each point of layer k, interpolate layer k-1 z at that xy via nearest 3 pts (IDW)
prev=None
for n in names:
    P=L[n]
    if prev is None:
        g=P[:,2]-table; print(f'{n:28s} vs table: min {g.min()*1000:6.2f} mean {g.mean()*1000:6.2f} mm')
    else:
        Q=prev; out=[]
        for p in P:
            d=np.hypot(Q[:,0]-p[0],Q[:,1]-p[1]); idx=np.argsort(d)[:3]
            if d[idx[0]]>.03: continue
            w=1/(d[idx]+1e-6); out.append(p[2]-(w@Q[idx,2])/w.sum())
        out=np.array(out); print(f'{n:28s} gap to below: min {out.min()*1000:6.2f} median {np.median(out)*1000:6.2f} max {out.max()*1000:6.2f} mm  (n={len(out)})')
    prev=P
