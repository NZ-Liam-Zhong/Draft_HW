MODE = "twist"  # none: the capsule's own inertia; twist: floor on the twist axis only (k_twist dt^2), bend axes own


def edit(stage):
    import math
    from pxr import Gf, Usd, UsdGeom, UsdPhysics
    sc = [p for p in stage.Traverse() if p.IsA(UsdPhysics.Scene)][0]
    dt = 1.0 / sc.GetAttribute("physxScene:timeStepsPerSecond").Get()
    kb, kt = {}, {}
    for c in [p for p in stage.Traverse() if p.GetCustomDataByKey("rss:rod_chain")]:
        for j in Usd.PrimRange(c):
            if j.IsA(UsdPhysics.Joint) and j.GetTypeName() == "PhysicsJoint":
                b = max((UsdPhysics.DriveAPI(j, t).GetStiffnessAttr().Get() or 0.0) for t in ("rotX", "rotY")) * 180 / math.pi
                t = (UsdPhysics.DriveAPI(j, "rotZ").GetStiffnessAttr().Get() or 0.0) * 180 / math.pi
                for rel in ("physics:body0", "physics:body1"):
                    for x in j.GetRelationship(rel).GetTargets():
                        kb[str(x)] = kb.get(str(x), 0.0) + b
                        kt[str(x)] = kt.get(str(x), 0.0) + t
    n = 0
    for c in [p for p in stage.Traverse() if p.GetCustomDataByKey("rss:rod_chain")]:
        for seg in c.GetChildren():
            col = seg.GetChild("collider")
            if not col:
                continue
            cap = UsdGeom.Capsule(col); r = cap.GetRadiusAttr().Get(); L = cap.GetHeightAttr().Get()
            mapi = UsdPhysics.MassAPI(seg); m = mapi.GetMassAttr().Get()
            ixx = m * (3 * r * r + L * L) / 12.0; izz = 0.5 * m * r * r
            if MODE == "twist":
                izz = max(izz, kt.get(str(seg.GetPath()), 0.0) * dt * dt)
                ixx = max(ixx, kb.get(str(seg.GetPath()), 0.0) * dt * dt)
            mapi.GetDiagonalInertiaAttr().Set(Gf.Vec3f(ixx, ixx, izz)); n += 1
    return {"mode": MODE, "capsules": n}
