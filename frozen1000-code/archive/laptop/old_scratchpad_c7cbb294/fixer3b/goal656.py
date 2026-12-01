import json, sys, math
from pxr import Usd, UsdGeom, Gf
b, gin, gout = sys.argv[1:4]
m = json.load(open(b + "/manifest.json")); st = Usd.Stage.Open(b + "/" + m["stage"])
tray = [p for p in st.Traverse() if p.GetName() == "tray" and "tool_case" in str(p.GetPath())]
print("tray prims", [str(p.GetPath()) for p in tray])
X = UsdGeom.Xformable(tray[0]).ComputeLocalToWorldTransform(0)
# driver in the bay: x = 46 mm (26 mm bay 33..59 mm), its long axis (driver +x) along tray +y, collider span
# -77..+101 mm centred on y=0 -> origin y = -12 mm; handle (20 mm tall, centred on the origin) on the floor (6 mm) + 0.5 mm
loc = Gf.Vec3d(0.046, -0.012, 0.006 + 0.010 + 0.0005)
pw = X.Transform(loc)
R = X.ExtractRotationQuat()  # tray world rotation (no scale assumed)
qz = Gf.Quatd(math.cos(math.pi / 4), Gf.Vec3d(0, 0, math.sin(math.pi / 4)))  # driver x -> tray y
q = (R * qz).GetNormalized()
g = json.load(open(gin)); old = g["poses"]["precision_driver"]
g["poses"]["precision_driver"] = [round(pw[0], 6), round(pw[1], 6), round(pw[2], 6), round(q.GetImaginary()[0], 6), round(q.GetImaginary()[1], 6), round(q.GetImaginary()[2], 6), round(q.GetReal(), 6)]
print("old", old, "new", g["poses"]["precision_driver"], "tray origin", X.ExtractTranslation())
json.dump(g, open(gout, "w"), indent=1)
