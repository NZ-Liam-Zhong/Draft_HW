import json, sys
from pxr import Usd, UsdGeom, UsdPhysics, Gf
b = sys.argv[1]; m = json.load(open(b + "/manifest.json")); st = Usd.Stage.Open(b + "/" + m["stage"])
J = UsdPhysics.RevoluteJoint(st.GetPrimAtPath("/root/Robots/tool_case_articulation/joint_case_hinge"))
for i, (br, lp, lr) in enumerate(((J.GetBody0Rel(), J.GetLocalPos0Attr(), J.GetLocalRot0Attr()), (J.GetBody1Rel(), J.GetLocalPos1Attr(), J.GetLocalRot1Attr()))):
    body = br.GetTargets()[0]; X = UsdGeom.Xformable(st.GetPrimAtPath(body)).ComputeLocalToWorldTransform(0)
    R = Gf.Rotation(lr.Get()); axl = R.TransformDir(Gf.Vec3d(1, 0, 0))
    print("body%d" % i, body, "pos_w", [round(x, 4) for x in X.Transform(Gf.Vec3d(lp.Get()))], "axis_w", [round(x, 3) for x in X.TransformDir(axl)], "body origin", [round(x, 4) for x in X.ExtractTranslation()])
