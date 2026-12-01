# mkd6.py IN OUT : snap welds of the 4 adhesion mechanisms -> D6 (PhysicsJoint): trans x/y + rot x/y/z locked, trans z limited
# (tape side: no pull-off; push-in free -> carried by flap/backing contact), collisionEnabled on; backing cubes get PhysxCollisionAPI
# restOffset 0.1 mm (= the mated adhesive gap: 2.7 mm anchor - 2.0 flap - 0.6 backing half thickness). DIAGNOSTIC variant.
import sys
from pxr import Usd, UsdPhysics, Sdf, Gf
st = Usd.Stage.Open(sys.argv[1])
for mech in ("bottom_adhesion_near", "bottom_adhesion_far", "top_adhesion_near", "top_adhesion_far"):
    p = f"/root/Mechanisms/{mech}/snapped_0"
    old = st.GetPrimAtPath(p)
    attrs = {a.GetName(): a.Get() for a in old.GetAttributes() if a.HasAuthoredValue()}
    rels = {r.GetName(): r.GetTargets() for r in old.GetRelationships()}
    cd = old.GetCustomData(); schemas = old.GetMetadata("apiSchemas")
    st.RemovePrim(p)
    j = UsdPhysics.Joint.Define(st, p); prim = j.GetPrim()
    for k, v in rels.items(): prim.CreateRelationship(k).SetTargets(v)
    for k in ("physics:breakForce", "physics:breakTorque", "physics:excludeFromArticulation", "physics:jointEnabled",
              "physics:localPos0", "physics:localPos1", "physics:localRot0", "physics:localRot1"):
        a = old if False else None
        v = attrs[k]
        tn = {"physics:breakForce": Sdf.ValueTypeNames.Float, "physics:breakTorque": Sdf.ValueTypeNames.Float,
              "physics:excludeFromArticulation": Sdf.ValueTypeNames.Bool, "physics:jointEnabled": Sdf.ValueTypeNames.Bool,
              "physics:localPos0": Sdf.ValueTypeNames.Point3f, "physics:localPos1": Sdf.ValueTypeNames.Point3f,
              "physics:localRot0": Sdf.ValueTypeNames.Quatf, "physics:localRot1": Sdf.ValueTypeNames.Quatf}[k]
        prim.CreateAttribute(k, tn, custom=False).Set(v)
    prim.CreateAttribute("physics:collisionEnabled", Sdf.ValueTypeNames.Bool, custom=False).Set(True)
    prim.SetCustomData(cd)
    for dof in ("transX", "transY", "rotX", "rotY", "rotZ"):
        l = UsdPhysics.LimitAPI.Apply(prim, dof); l.CreateLowAttr(1.0); l.CreateHighAttr(-1.0)
    l = UsdPhysics.LimitAPI.Apply(prim, "transZ"); l.CreateLowAttr(-0.01); l.CreateHighAttr(0.0)
for b in ("bottom_tape_backing", "top_tape_backing"):
    c = st.GetPrimAtPath(f"/root/Objects/{b}/{b}")
    c.AddAppliedSchema("PhysxCollisionAPI")
    c.CreateAttribute("physxCollision:restOffset", Sdf.ValueTypeNames.Float, custom=False).Set(1.0e-4)
    c.CreateAttribute("physxCollision:contactOffset", Sdf.ValueTypeNames.Float, custom=False).Set(2.0e-3)
st.GetRootLayer().Export(sys.argv[2])
