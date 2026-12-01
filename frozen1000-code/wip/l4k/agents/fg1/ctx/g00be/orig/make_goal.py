import json,numpy as np
F=0.7606                  # white_bin floor top (bin at surface+0.0002; prior goal / stock bags)
CX0,CY0=-0.0015,0.0       # closed-case box centre offset from case origin (base x -0.026..+0.023, y +-0.0215)
HX,HY,HZ=0.0245,0.0215,0.0146
ax,ay=HX+0.002,HY+0.002
zb=F+0.0015; case_z=F+0.003; zt=case_z+HZ+0.0025; zs=zb+0.006
Hb=zs-zb; Ht=zt-zs; MIN=0.0011
Y=0.262; Xs=[-0.105,0.0,0.105]
def axmap(u,Lm,Lp,H,a):
    out=u.copy(); f=np.ones_like(u)
    for i,x in enumerate(u):
        L=Lp if x>=0 else Lm; s=1 if x>=0 else -1
        if abs(x)<=a: continue
        t=min((abs(x)-a)/(L-a),1.0); r=np.sqrt(max((L-a)**2-H**2,1e-6))
        out[i]=s*(a+t*r); f[i]=1-t
    return out,f
goal={"poses":{},"joints":{},"mechanisms":{},"deformable_points":{}}
for i,x in enumerate(Xs,1):
    W=np.load(f'bag_{i}_start.npy'); top=W[:,2]>0.7518; bot=~top
    B=W[bot]; cx=(B[:,0].min()+B[:,0].max())/2; cy=(B[:,1].min()+B[:,1].max())/2
    N=np.zeros_like(W)
    for m,H,sg in ((top,Ht,1),(bot,Hb,-1)):
        P=W[m]
        u,fx=axmap(P[:,0]-cx,cx-P[:,0].min(),P[:,0].max()-cx,H,ax)
        v,fy=axmap(P[:,1]-cy,cy-P[:,1].min(),P[:,1].max()-cy,H,ay)
        f=np.minimum(fx,fy)
        N[m]=np.c_[x+CX0+u,Y+v,zs+sg*np.maximum(H*f,MIN)]
    np.save(f'bag_{i}_goal.npy',N)
    goal["deformable_points"][f"bag_{i}"]={"file":f"bag_{i}_goal.npy","frame":"world","n":len(N)}
    goal["poses"][f"case_{i}"]=[x,Y,round(case_z,5),0,0,0,1]
    goal["poses"][f"ring_{i}"]=[x+CX0,Y,round(case_z+0.0028,5),0,0,0,1]
    goal["mechanisms"][f"case_latch_{i}"]="snapped"; goal["mechanisms"][f"bag_seal_{i}"]="closed"
    print(i,int(top.sum()),N.min(0).round(4),N.max(0).round(4))
goal["joints"]={"/root/Robots/Asset/hinge":0.0,"/root/Robots/Asset_2/hinge":0.0,"/root/Robots/Asset_3/hinge":0.0}
json.dump(goal,open('goal.json','w'),indent=1)
