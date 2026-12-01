import json
def _r(q, v):
    import gripper as _G
    return _G._rot(q, v)
rt = world.mechanisms
man = rt.screws
for n, sc in rt.screws.items():
    pa, qa = world.pose(sc.a); pb, qb = world.pose(sc.b)
    import gripper as G
    ax = G._rot(qa, tuple(sc.axis))
    bn = sc.b.split("/")[-1]
    log("SCREW", n, sc.state, "a", sc.a, "b", sc.b, "pb", [round(v,4) for v in pb], "qb", [round(v,4) for v in qb],
        "axis_w", [round(v,3) for v in ax], "ext", world.local_extent(sc.b), "bbox", world.bbox(sc.b), "last", sc.last, "pitch", sc.pitch, "tl", sc.tl)
for n, m in rt.mechs.items():
    log("MECH", n, m["type"], [(u.a, u.b, u.joint, u.rel, u.joined) for u in m["units"]])
log("UNSUP", rt.unsupported)
log("LATCH", getattr(rt.latches, "items", None) if rt.latches else None)
log("names", world.names())
log("g tcp", g.tcp())
from pxr import UsdPhysics
st = world._stage
for p in st.Traverse():
    if p.IsA(UsdPhysics.Joint) and not str(p.GetPath()).startswith("/World/Doab"):
        J = UsdPhysics.Joint(p)
        b0 = [str(x) for x in J.GetBody0Rel().GetTargets()]; b1 = [str(x) for x in J.GetBody1Rel().GetTargets()]
        if "Mechanisms" in str(p.GetPath()) and p.GetTypeName() == "PhysicsFixedJoint":
            continue
        ax = p.GetAttribute("physics:axis").Get() if p.GetAttribute("physics:axis") else None
        log("JOINT", p.GetPath(), p.GetTypeName(), b0, b1, ax, "en", J.GetJointEnabledAttr().Get(),
            "lim", p.GetAttribute("physics:lowerLimit").Get() if p.GetAttribute("physics:lowerLimit") else None,
            p.GetAttribute("physics:upperLimit").Get() if p.GetAttribute("physics:upperLimit") else None)
for n in world.names():
    if any(k in n for k in ("lid", "base", "screw", "driver", "phone", "trigger")):
        try:
            log("BODY", n, world.pose(n), world.bbox(n))
        except Exception as e:
            log("BODY", n, "err", e)
