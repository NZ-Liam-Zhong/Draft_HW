import json,numpy as np,trimesh
L=json.load(open("recovered_layout.json"))
def M(n,dz=0): m=trimesh.load(n+".obj",force="mesh"); m.apply_translation(np.array(L[n]["origin"])+[0,0,dz]); return m
T=M("ring_tray")
for k in range(1,8):
    R=M(f"ring_{k}",.0004); P=R.sample(4000); ins=T.contains(P)
    sd=trimesh.proximity.signed_distance(T,P[ins]) if ins.any() else np.zeros(1)
    c=R.bounds.mean(0)
    # tray top heights in an annulus around the ring footprint (r 6..10 mm)
    hs=[]
    for a in np.linspace(0,2*np.pi,24,endpoint=False):
        for r in (.004,.007,.0095):
            loc,_,_=T.ray.intersects_location([[c[0]+r*np.cos(a),c[1]+r*np.sin(a),1]],[[0,0,-1]])
            if len(loc): hs.append(loc[:,2].max())
    hs=np.array(hs)
    print(k,"inside %d/4000 maxpen %.2f mm"%(ins.sum(),1000*sd.max()),"zlo %.4f"%R.bounds[0,2],"tray top under footprint min/med/max %.4f %.4f %.4f"%(hs.min(),np.median(hs),hs.max()), "convex parts?")
