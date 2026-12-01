import json,numpy as np,trimesh
L=json.load(open("recovered_layout.json"))
def M(n,dz=0): m=trimesh.load(n+".obj",force="mesh"); m.apply_translation(np.array(L[n]["origin"])+[0,0,dz]); return m
T=M("ring_tray"); parts=T.split(only_watertight=False); print("tray components",len(parts))
H=[p.convex_hull for p in parts]
out={}
for k in range(1,8):
    R=M(f"ring_{k}",.0004); P=R.vertices
    pen_mesh=0; pen_hull=0
    for h in H:
        ins=h.contains(P)
        if ins.any(): pen_hull=max(pen_hull, trimesh.proximity.signed_distance(h,P[ins]).max())
    # lift needed to clear the real mesh top under every ring vertex (ray up from below? use rays down from each vertex xy)
    loc,ri,_=T.ray.intersects_location(np.c_[P[:,:2],np.ones(len(P))],np.tile([0,0,-1.],(len(P),1)))
    top=np.full(len(P),-1.); np.maximum.at(top,ri,loc[:,2])
    need=(top-P[:,2]).max()
    out[k]=need; print(k,"hull pen %.2f mm"%(1000*pen_hull),"mesh-top lift %.2f mm"%(1000*need))
