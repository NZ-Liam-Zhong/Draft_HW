import json,numpy as np,trimesh
L=json.load(open("recovered_layout.json"))
def M(n,dz=0): m=trimesh.load(n+".obj",force="mesh"); m.apply_translation(np.array(L[n]["origin"])+[0,0,dz]); return m
T=M("ring_tray"); C=M("tray_context_rings")
print("tray watertight",T.is_watertight,"ctx",C.is_watertight, "ctx bodies",len(C.split(only_watertight=False)))
for k in range(1,8):
    R=M(f"ring_{k}",.0004); P=R.sample(3000)
    for nm,S in (("tray",T),("ctx",C)):
        cp,d,_=trimesh.proximity.closest_point(S,P)
        # signed: below tray top?
        print(k,nm,"min dist %.2f mm"%(1000*d.min()), "n<0.5mm %d"%(d<.0005).sum(), end=" | ")
    # tray height under the ring centre (ray down)
    c=R.bounds.mean(0); loc,_,_=T.ray.intersects_location([[c[0],c[1],1.0]],[[0,0,-1]])
    print("tray hits z",sorted(np.round(loc[:,2],4).tolist())[-3:] if len(loc) else "-", "ring zlo %.4f"%R.bounds[0,2])
