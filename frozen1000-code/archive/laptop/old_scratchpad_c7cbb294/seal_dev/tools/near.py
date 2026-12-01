import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); seals = sys.argv[2].split(",")
cache = UsdGeom.XformCache(0)
bodies = []
for p in st.Traverse():
    if p.HasAPI(UsdPhysics.RigidBodyAPI):
        bodies.append((str(p.GetPath()), np.array(cache.GetLocalToWorldTransform(p).ExtractTranslation())))
names = [b[0] for b in bodies]; X = np.array([b[1] for b in bodies])
for s in seals:
    for k in range(3):
        for side in ("bottom", "top"):
            path = f"/root/Mechanisms/{s}/{side}_{k}"
            i = names.index(path); d = np.linalg.norm(X - X[i], axis=1)
            own = [j for j in np.argsort(d)[1:40] if not names[j].startswith(f"/root/Mechanisms/{s}/")][:3]
            print(path, " ".join(f"{names[j].replace(chr(47)+chr(114)+chr(111)+chr(111)+chr(116),chr(126))}@{d[j]*1e3:.1f}mm" for j in own))
