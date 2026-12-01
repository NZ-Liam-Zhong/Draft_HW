"""Coarse, well-shaped hang-tag mesh: rounded corners r=2.2 mm, punched slot as a hole, ~7 mm interior spacing."""
import numpy as np, sys, math
from scipy.spatial import Delaunay
R=0.0022
def build(W,H,slot,h=0.010):
    (sx0,sy0,sx1,sy1)=slot
    P=[];bnd=[]
    def add(p):
        P.append(p); return len(P)-1
    # outline, CCW, corners with 2 arc segments
    outline=[]
    corners=[((W-R,R),-90),((W-R,H-R),0),((R,H-R),90),((R,R),180)]
    # straight edges between arcs
    def seg(a,b):
        L=np.linalg.norm(np.subtract(b,a)); u=np.subtract(b,a)/L; g=0.35*h  # graded next to the arcs
        n=max(1,round((L-2*g)/h)); ts=[0,g]+[g+(L-2*g)*k/n for k in range(1,n)]+[L-g]
        return [tuple(np.add(a,u*t)) for t in ts]
    arcs=[]
    for (c,a0) in corners:
        arcs.append([ (c[0]+R*math.cos(math.radians(a0+45*k)), c[1]+R*math.sin(math.radians(a0+45*k))) for k in range(3)])
    for i in range(4):
        outline += arcs[i][:-1]
        outline += seg(arcs[i][-1], arcs[(i+1)%4][0])
    oidx=[add(p) for p in outline]
    for (c,a0) in corners: add(c)  # arc centres keep corner triangles well shaped
    # slot hole: corners + midpoints on long edges
    nl=max(1,round((sx1-sx0)/0.0045))
    sl=[(sx0+(sx1-sx0)*k/nl,sy0) for k in range(nl)]+[(sx1,sy0)]+[(sx1-(sx1-sx0)*k/nl,sy1) for k in range(nl)]+[(sx0,sy1)]
    sidx=[add(p) for p in sl]
    sm=(sy0+sy1)/2; add((sx0-0.3*h,sm)); add((sx1+0.3*h,sm)); add(((sx0+sx1)/2,sy0-0.3*h))
    # interior grid
    nx=max(2,math.ceil(W/h)); ny=max(2,math.ceil(H/h))
    for i in range(1,nx):
        for j in range(1,ny):
            x=W*i/nx; y=H*j/ny
            if min(x,y,W-x,H-y)<0.55*h: continue
            if min(math.hypot(x-c[0],y-c[1]) for c,_ in corners)<0.6*h: continue
            dx=max(sx0-x,0,x-sx1); dy=max(sy0-y,0,y-sy1)
            if math.hypot(dx,dy)<0.5*h: continue
            add((x,y))
    P=np.array(P); nfix=len(oidx)+len(sidx)+7
    def tri_of(P):
        out=[]
        for t in Delaunay(P).simplices:
            c=P[t].mean(0)
            if sx0<c[0]<sx1 and sy0<c[1]<sy1: continue
            out.append(t)
        return out
    for it in range(60):  # Laplacian smoothing of the free interior points
        T0=tri_of(P); nb=[set() for _ in P]
        for t in T0:
            for k in range(3): nb[t[k]].update((t[(k+1)%3],t[(k+2)%3]))
        Q=P.copy()
        for i in range(nfix,len(P)):
            q=P[list(nb[i])].mean(0)
            dx=max(sx0-q[0],0,q[0]-sx1); dy=max(sy0-q[1],0,q[1]-sy1)
            if math.hypot(dx,dy)<0.0015 or min(q[0],q[1],W-q[0],H-q[1])<0.0015: continue
            Q[i]=q
        P=Q
    tri=Delaunay(P).simplices
    keep=[]
    for t in tri:
        c=P[t].mean(0)
        if sx0<c[0]<sx1 and sy0<c[1]<sy1: continue
        a=np.cross(P[t[1]]-P[t[0]],P[t[2]]-P[t[0]])
        if abs(a)<1e-9: continue
        if a<0: t=t[[0,2,1]]
        keep.append(t)
    T=np.array(keep)
    E=set()
    for t in T:
        for k in range(3): E.add(tuple(sorted((t[k],t[(k+1)%3]))))
    for loop in (oidx,sidx):
        for k in range(len(loop)):
            assert tuple(sorted((loop[k],loop[(k+1)%len(loop)]))) in E, ('missing boundary edge',k)
    return P,T
def quality(P,T):
    ang=[];el=[]
    for t in T:
        Q=P[t]
        for k in range(3):
            a=Q[(k+1)%3]-Q[k];b=Q[(k+2)%3]-Q[k]
            ang.append(math.degrees(math.acos(np.clip(a@b/np.linalg.norm(a)/np.linalg.norm(b),-1,1)))); el.append(np.linalg.norm(a))
    area=sum(abs(np.cross(P[t[1]]-P[t[0]],P[t[2]]-P[t[0]]))/2 for t in T)
    d=np.linalg.norm(P[:,None]-P[None],axis=2); np.fill_diagonal(d,9)
    return dict(V=len(P),F=len(T),minang=round(min(ang),1),n_lt20=sum(a<20 for a in ang),edge_min_mm=round(min(el)*1e3,2),edge_max_mm=round(max(el)*1e3,2),area=round(area,6),minvd_mm=round(d.min()*1e3,2))
def write(f,P,T):
    with open(f,'w') as o:
        o.write('# coarse hang-tag mesh: r=2.2mm corners, punched slot hole, ~7.5mm spacing (handfix 2026-11-05)\n')
        for p in P: o.write(f'v {p[0]:.8f} {p[1]:.8f} 0.00000000\n')
        for t in T: o.write(f'f {t[0]+1} {t[1]+1} {t[2]+1}\n')
if __name__=='__main__':
    src,dst=sys.argv[1],sys.argv[2]
    import glob,os
    for f in sorted(glob.glob(src+'/tag_shape_*.obj')):
        V=[list(map(float,l.split()[1:3])) for l in open(f) if l.startswith('v ')]
        W,H=max(v[0] for v in V),max(v[1] for v in V)
        s=V[16:22]; slot=(min(v[0] for v in s),min(v[1] for v in s),max(v[0] for v in s),max(v[1] for v in s))
        P,T=build(W,H,slot)
        print(os.path.basename(f),round(W,5),round(H,5),'slot',[round(x*1e3,2) for x in slot],quality(P,T))
        write(os.path.join(dst,os.path.basename(f)),P,T)
