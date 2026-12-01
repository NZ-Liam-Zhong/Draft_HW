import json, math, sys
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics, Gf, Sdf
closed = sys.argv[1] == "closed"
art = sys.argv[2] == "art"
out = sys.argv[3]
import os; os.makedirs(out, exist_ok=True)
st = Usd.Stage.CreateNew(out + "/scene.usda")
UsdGeom.SetStageUpAxis(st, "Z"); UsdGeom.SetStageMetersPerUnit(st, 1.0)
root = UsdGeom.Xform.Define(st, "/root"); st.SetDefaultPrim(root.GetPrim())
UsdPhysics.Scene.Define(st, "/root/PhysicsScene")
g = UsdGeom.Cube.Define(st, "/root/Static/table"); g.CreateSizeAttr(2.0)
UsdGeom.Xformable(g).AddTranslateOp().Set(Gf.Vec3d(0,0,-0.01)); UsdGeom.Xformable(g).AddScaleOp().Set(Gf.Vec3f(1,1,0.01))
UsdPhysics.CollisionAPI.Apply(g.GetPrim())
if art:
    b = UsdGeom.Xform.Define(st, "/root/Robots/arm"); UsdPhysics.ArticulationRootAPI.Apply(b.GetPrim())
    l = UsdGeom.Xform.Define(st, "/root/Robots/arm/base"); l.AddTranslateOp().Set(Gf.Vec3d(0.5,0.5,0.1))
    UsdPhysics.RigidBodyAPI.Apply(l.GetPrim()); UsdPhysics.MassAPI.Apply(l.GetPrim()).CreateMassAttr(1.0)
    c = UsdGeom.Cube.Define(st, "/root/Robots/arm/base/c"); c.CreateSizeAttr(0.1); UsdPhysics.CollisionAPI.Apply(c.GetPrim())
    j = UsdPhysics.FixedJoint.Define(st, "/root/Robots/arm/fix"); j.CreateBody1Rel().SetTargets(["/root/Robots/arm/base"])
    j.CreateLocalPos0Attr(Gf.Vec3f(0.5,0.5,0.1))
n = 8; r = 0.002; R = 0.03
if closed:
    nodes = [(R*math.cos(a), R*math.sin(a), r) for a in np.linspace(0, 2*math.pi, n, endpoint=False)]
    segs = [(i, (i+1) % n) for i in range(n)]
else:
    nodes = [(0.01*i, 0, r) for i in range(n+1)]
    segs = [(i, i+1) for i in range(n)]
nodes = np.array(nodes)
def qz(d):
    d = d/np.linalg.norm(d); z = np.array([0,0,1.])
    c = np.cross(z, d); w = 1 + d @ z
    q = np.array([*c, w]); return q/np.linalg.norm(q)
def rot(q, v):
    x,y,zz,w = q; u = np.array([x,y,zz]); v=np.asarray(v,float)
    return v + 2*np.cross(u, np.cross(u, v) + w*v)
def qmul(a,b):
    ax,ay,az,aw=a; bx,by,bz,bw=b
    return np.array([aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz])
conj = lambda q: np.array([-q[0],-q[1],-q[2],q[3]])
poses = {}; P=[]
UsdGeom.Scope.Define(st, "/root/Rods"); rx=UsdGeom.Xform.Define(st, "/root/Rods/rod"); rx.GetPrim().SetCustomDataByKey("rss:rod_chain", True)
for k,(i,j) in enumerate(segs):
    a,b = nodes[i], nodes[j]; x = (a+b)/2; q = qz(b-a); L = np.linalg.norm(b-a)
    p = f"/root/Rods/rod/seg_{k:03d}"
    xf = UsdGeom.Xform.Define(st, p); xf.AddTranslateOp().Set(Gf.Vec3d(*x)); xf.AddOrientOp().Set(Gf.Quatf(q[3],*q[:3]))
    UsdPhysics.RigidBodyAPI.Apply(xf.GetPrim()); m = UsdPhysics.MassAPI.Apply(xf.GetPrim()); m.CreateMassAttr(1e-3)
    m.CreateDiagonalInertiaAttr(Gf.Vec3f(1e-7,1e-7,1e-8))
    cap = UsdGeom.Capsule.Define(st, p+"/c"); cap.CreateRadiusAttr(r); cap.CreateHeightAttr(L); cap.CreateAxisAttr("Z")
    UsdPhysics.CollisionAPI.Apply(cap.GetPrim())
    poses[p] = [*map(float,x), *map(float,q)]; P.append((p,x,q,L))
joints = list(zip(range(len(segs)-1), range(1,len(segs))))
if closed: joints.append((len(segs)-1, 0))
for a,b in joints:
    pa,xa,qa,La = P[a]; pb,xb,qb,Lb = P[b]
    node = xb + rot(qb, [0,0,-Lb/2])
    jp = UsdPhysics.Joint.Define(st, f"/root/Rods/rod/j_{a}_{b}")
    jp.CreateBody0Rel().SetTargets([pa]); jp.CreateBody1Rel().SetTargets([pb])
    jp.CreateLocalPos0Attr(Gf.Vec3f(*rot(conj(qa), node-xa))); rr = qmul(conj(qa), qb)
    jp.CreateLocalRot0Attr(Gf.Quatf(rr[3],*rr[:3]))
    jp.CreateLocalPos1Attr(Gf.Vec3f(0,0,-Lb/2)); jp.CreateLocalRot1Attr(Gf.Quatf(1,0,0,0))
    if closed and (a,b)==(len(segs)-1,0): jp.GetPrim().SetCustomDataByKey("rss:rod_loop", True)
    for t in ("transX","transY","transZ"):
        l = UsdPhysics.LimitAPI.Apply(jp.GetPrim(), t); l.CreateLowAttr(1.0); l.CreateHighAttr(-1.0)
    for t in ("rotX","rotY","rotZ"):
        d = UsdPhysics.DriveAPI.Apply(jp.GetPrim(), t); d.CreateTypeAttr("force"); d.CreateStiffnessAttr(1e-4); d.CreateDampingAttr(1e-6); d.CreateTargetPositionAttr(0.0)
st.GetRootLayer().Save()
json.dump({"stage":"scene.usda","physics_hz":480,"body_poses_xyz_xyzw":poses}, open(out+"/manifest.json","w"))
