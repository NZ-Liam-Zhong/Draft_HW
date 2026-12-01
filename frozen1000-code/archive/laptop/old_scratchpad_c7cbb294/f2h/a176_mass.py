"""a176_mass.py SCENE_USDA : the towel body's physics:centerOfMass and physics:diagonalInertia are VALUE-BLOCKED in the NAS usdz
(Sdf.ValueBlock: no value, not even the schema fallback). PhysX then builds the actor from undefined mass-frame data: the
kinematic towel's pose readback came back with a component zeroed at random (x=0 or z=0), and as a dynamic body it is NaN at the
first step. Authoring the schema fallbacks (centerOfMass (-inf,-inf,-inf), diagonalInertia (0,0,0) = 'compute from the collider')
in the root layer un-blocks them. (fixer2h)"""
import sys
from pxr import Usd, Gf
st = Usd.Stage.Open(sys.argv[1]); p = st.GetPrimAtPath("/World/asset_0006"); inf = float("inf")
p.GetAttribute("physics:centerOfMass").Set(Gf.Vec3f(-inf, -inf, -inf))
p.GetAttribute("physics:diagonalInertia").Set(Gf.Vec3f(0, 0, 0))
p.SetCustomDataByKey("fixer2h_mass", "centerOfMass/diagonalInertia were value-blocked in the usdz; schema fallbacks (auto from collider) authored")
st.GetRootLayer().Save(); print(p.GetAttribute("physics:centerOfMass").Get(), p.GetAttribute("physics:diagonalInertia").Get())
