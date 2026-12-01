import numpy as np, sys
out=sys.argv[1]
H=0.0094; zs=0.7678
def mapax(s, a, L):
    # s signed distance from case centre (orig arc length); returns (horizontal, f)
    sg=np.sign(s); s=abs(s); d=np.sqrt(max(L*L-H*H,0))
    if s<=a: return sg*s,1.0
    if s<=a+L: t=(s-a)/L; return sg*(a+t*d),1-t
    return sg*(a+d+(s-a-L)),0.0
starts={1:(0.07,0.055),2:(0.18,0.055),3:(0.18,-0.045)}
cases={1:(-0.126,0.255),2:(-0.016,0.255),3:(0.094,0.255)}
c=-0.006
for i in (1,2,3):
    P=np.load(f'/tmp/bag_{i}_start.npy').astype(float)
    bx,by=starts[i]; cx,cy=cases[i]
    top=P[:,2]>0.7519
    W=P.copy()
    for k,p in enumerate(P):
        u=p[0]-bx-c; v=p[1]-by
        xs,fx=mapax(u,0.028,0.013 if u>0 else 0.039-0.028) if True else None
        ys,fy=mapax(v,0.0245,0.013)
        f=min(fx,fy); sgn=1 if top[k] else -1
        W[k]=[cx+xs, cy+ys, p[2]+(zs-0.7519)+sgn*(H-0.001)*f]
    np.save(f'{out}/bag{i}_goal.npy',W.astype(np.float32))
    print(i,top.sum(),np.round(W.min(0),4),np.round(W.max(0),4))
