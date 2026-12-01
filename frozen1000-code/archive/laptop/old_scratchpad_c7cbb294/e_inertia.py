FACTOR = 1.0


def edit(stage):
    import math
    from pxr import Gf, Usd, UsdPhysics
    sc = [p for p in stage.Traverse() if p.IsA(UsdPhysics.Scene)][0]
    hz = sc.GetAttribute("physxScene:timeStepsPerSecond").Get(); dt = 1.0 / hz
    kmax = {}
    for c in [p for p in stage.Traverse() if p.GetCustomDataByKey("rss:rod_chain")]:
        for j in Usd.PrimRange(c):
            if j.IsA(UsdPhysics.Joint) and j.GetTypeName() == "PhysicsJoint":
                ks = [(UsdPhysics.DriveAPI(j, t).GetStiffnessAttr().Get() or 0.0) * 180 / math.pi for t in ("rotX", "rotY", "rotZ")]
                for rel in ("physics:body0", "physics:body1"):
                    for b in j.GetRelationship(rel).GetTargets():
                        kmax[str(b)] = max(kmax.get(str(b), 0.0), max(ks))
    n = 0; worst = 0
    for b, k in kmax.items():
        m = UsdPhysics.MassAPI(stage.GetPrimAtPath(b)); I = m.GetDiagonalInertiaAttr().Get()
        floor = FACTOR * k * dt * dt
        worst = max(worst, k / min(I) * dt * dt)
        if min(I) < floor:
            m.GetDiagonalInertiaAttr().Set(Gf.Vec3f(*[max(float(x), floor) for x in I])); n += 1
    return {"hz": hz, "bodies_raised": n, "of": len(kmax), "worst_k_dt2_over_I": worst}
