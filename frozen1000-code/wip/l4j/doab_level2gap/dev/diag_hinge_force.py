# diag_hinge_force.py: evidence for a hinge that does not move when pushed. Runs mech_prims.hinge_arc on the joint
# $DIAG_JOINT (child body of the articulation $DIAG_BODY) towards $DIAG_TARGET and logs after every gripper move:
# sim time, joint value, pad contact force (N), palm contacts. Also dumps the joint's limits / drive / break force and
# every other joint attached to the moving body.
import json as _json, os as _os, sys as _sys
_sys.path[:0] = [_os.path.expanduser("~/rss/isaac_doab/level2"), _os.path.expanduser("~/rss/l2gap_dev/code")]
import primitives as P  # noqa: E402
import mech_prims as MP  # noqa: E402
from pxr import UsdPhysics  # noqa: E402
J, ROOT = _os.environ["DIAG_JOINT"], _os.environ.get("DIAG_BODY", "")
root = world.paths.get(ROOT, "")  # noqa: F821
body, jprim = None, None
for p in world._stage.Traverse():  # noqa: F821
    if p.GetName() == J and p.IsA(UsdPhysics.RevoluteJoint) and (not root or str(p.GetPath()).startswith(root + "/") or str(p.GetPath()).startswith(root.rsplit("/", 1)[0] + "/") and root.rsplit("/", 1)[0] != "/root/Robots"):
        body, jprim = str(UsdPhysics.Joint(p).GetBody1Rel().GetTargets()[0]), p
info = {"joint": str(jprim.GetPath()), "body": body}
for an in ("physics:lowerLimit", "physics:upperLimit", "physics:breakForce", "physics:breakTorque",
           "drive:angular:physics:stiffness", "drive:angular:physics:damping", "drive:angular:physics:targetPosition",
           "drive:angular:physics:maxForce", "physxJoint:jointFriction", "physics:jointEnabled", "physics:collisionEnabled"):
    a = jprim.GetAttribute(an)
    if a and a.HasAuthoredValue():
        info[an] = a.Get()
others = []
for p in world._stage.Traverse():  # noqa: F821
    if p.IsA(UsdPhysics.Joint) and p != jprim and not str(p.GetPath()).startswith("/World/Doab"):
        J_ = UsdPhysics.Joint(p)
        b0 = [str(x) for x in J_.GetBody0Rel().GetTargets()]
        b1 = [str(x) for x in J_.GetBody1Rel().GetTargets()]
        if body in b0 or body in b1:
            others.append({"joint": str(p.GetPath()), "type": p.GetTypeName(), "b0": b0, "b1": b1,
                           "enabled": J_.GetJointEnabledAttr().Get()})
info["other_joints_on_body"] = others
prim, is1 = P._joint_of(world, body, ("PhysicsRevoluteJoint",))  # noqa: F821
jg = P._JointGeo(world, prim, is1)  # noqa: F821
trace = []
orig = g.move_to  # noqa: F821
def mv(*a, **k):
    r = orig(*a, **k)
    trace.append({"t": round(world.t, 2), "joint": round(jg.value(), 4), "pad_force_n": round(g.contact_force(), 2),  # noqa: F821
                  "palm_steps": g.palm_stats.get("steps", 0)})  # noqa: F821
    return r
g.move_to = mv  # noqa: F821
info["value0"] = round(jg.value(), 4)
r = MP.hinge_arc(g, world, body, float(_os.environ.get("DIAG_TARGET", "1.0")), max_sim_s=40.0)  # noqa: F821
info["result"] = {k: r.get(k) for k in ("status", "reason", "value", "steps")}
info["trace"] = trace[-40:]
info["contacts_last"] = {k: str(v)[:200] for k, v in list((getattr(world._s, "finger_mon", None).last_forces or {}).items())[:6]} if getattr(world._s, "finger_mon", None) else None  # noqa: F821
log("DIAGHF " + _json.dumps(info, default=str))  # noqa: F821
