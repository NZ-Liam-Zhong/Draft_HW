"""f5_mass.py SCENE_USDA [--dry] : un-block value-blocked physics:centerOfMass / physics:diagonalInertia (written by the old
rigid-fallback producer, baked into native_package/scene.usdz) by authoring the UsdPhysics schema fallbacks in the root
layer: centerOfMass (-inf,-inf,-inf), diagonalInertia (0,0,0) = computed from the colliders. Only these two attributes, only
on prims where they resolve blocked. Same patch as fixer2h's a176_mass.py, generalised. (fixer5, 2026-11-13)"""
import sys, json
from pxr import Usd, Gf
st = Usd.Stage.Open(sys.argv[1]); inf = float("inf"); done = []
for p in st.Traverse():
    for n, v in (("physics:centerOfMass", Gf.Vec3f(-inf, -inf, -inf)), ("physics:diagonalInertia", Gf.Vec3f(0, 0, 0))):
        a = p.GetAttribute(n)
        if a and a.GetResolveInfo().ValueIsBlocked():
            done.append([str(p.GetPath()), n])
            if "--dry" not in sys.argv:
                a.Set(v)
                p.SetCustomDataByKey("fixer5_mass", "centerOfMass/diagonalInertia were value-blocked in the usdz; schema fallbacks (auto from collider) authored")
if done and "--dry" not in sys.argv: st.GetRootLayer().Save()
left = [[str(p.GetPath()), n] for p in st.Traverse() for n in ("physics:centerOfMass", "physics:diagonalInertia")
        if p.GetAttribute(n) and p.GetAttribute(n).GetResolveInfo().ValueIsBlocked()]
print(json.dumps({"patched": done, "still_blocked": [] if "--dry" in sys.argv else left}))
