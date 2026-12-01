# fx7c: dihedral survey of surface deformables in a bundle: dih.py scene.usda
import sys, numpy as np
from pxr import Usd
st = Usd.Stage.Open(sys.argv[1])
for p in st.Traverse():
    a = p.GetAttribute("omniphysics:restShapePoints")
    if not a or not a.HasAuthoredValue(): continue
    P = np.array(a.Get(), float); T = np.array(p.GetAttribute("omniphysics:restTriVtxIndices").Get(), int).reshape(-1, 3)
    n = np.cross(P[T[:,1]]-P[T[:,0]], P[T[:,2]]-P[T[:,0]]); n /= np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-18)
    from collections import defaultdict
    E = defaultdict(list)
    for f,t in enumerate(T):
        for i in range(3): E[tuple(sorted((t[i],t[(i+1)%3])))].append(f)
    cnt = np.bincount([len(v) for v in E.values()])
    ang = np.array([np.degrees(np.arccos(np.clip(n[v[0]]@n[v[1]],-1,1))) for v in E.values() if len(v)==2])
    rb = p.GetAttribute("omniphysics:restBendAnglesDefault"); rb = rb.Get() if rb else None
    print(p.GetPath(), len(P), len(T), "edgeval", cnt.tolist(), "dih>90/150/170", (ang>90).sum(), (ang>150).sum(), (ang>170).sum(), "max %.1f" % ang.max() if len(ang) else "", rb)
