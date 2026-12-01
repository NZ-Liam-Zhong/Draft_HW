"""split_weld.py SRC DST [MECH,...|all]: diagnostic copy of a bundle whose screws' seated weld is split into
seated_0 = a RevoluteJoint about the screw axis (holds position + bending; breakForce = the pull, no breakTorque) and
seated_1 = a D6 joint locking only the twist about the axis (breakTorque = crack torque): PhysX then breaks the
seated state on the AXIAL torque only (RoboSimStudio's crack_torque semantics)."""
import sys, json, math, shutil
from pxr import Usd, UsdPhysics, Gf, Sdf
src, dst = sys.argv[1:3]; sel = sys.argv[3] if len(sys.argv) > 3 else "all"
shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst)
man = json.load(open(dst + "/manifest.json")); st = Usd.Stage.Open(dst + "/" + man["stage"])
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz)
def conj(q): return (-q[0], -q[1], -q[2], q[3])
def rot(q, v): return qmul(qmul(q, (*v, 0.0)), conj(q))[:3]
def from_two(u, v):
    c = sum(x*y for x, y in zip(u, v)); w = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
    if c < -0.999999: return (0.0, 1.0, 0.0, 0.0) if abs(u[0]) < 0.9 else (0.0, 0.0, 1.0, 0.0)
    q = (*w, 1.0 + c); n = math.sqrt(sum(x*x for x in q)); return tuple(x / n for x in q)
def gq(r): im = r.GetImaginary(); return (im[0], im[1], im[2], r.GetReal())
def qg(q): return Gf.Quatf(float(q[3]), float(q[0]), float(q[1]), float(q[2]))
n = 0
for d in man["mechanisms"]:
    if d.get("type") != "screw" or not (sel == "all" or d["name"] in sel.split(",")): continue
    js = d["states"]["seated"]["joints"]; jp = js[0]; old = st.GetPrimAtPath(jp); J = UsdPhysics.Joint(old)
    axis = d["params"]["axis"]; nrm = math.sqrt(sum(x*x for x in axis)); axis = [x / nrm for x in axis]
    r0, r1 = gq(J.GetLocalRot0Attr().Get()), gq(J.GetLocalRot1Attr().Get())
    p0, p1 = J.GetLocalPos0Attr().Get(), J.GetLocalPos1Attr().Get()
    # the axis in frame-0 coordinates: frame 0 is in body0 (the hole = a) whose axis is params.axis
    ax0 = rot(conj(r0), axis); qx = from_two((1.0, 0.0, 0.0), ax0)
    b0 = list(J.GetBody0Rel().GetTargets()); b1 = list(J.GetBody1Rel().GetTargets())
    en = J.GetJointEnabledAttr().Get(); bf = J.GetBreakForceAttr().Get() if J.GetBreakForceAttr().HasAuthoredValue() else None
    bt = J.GetBreakTorqueAttr().Get() if J.GetBreakTorqueAttr().HasAuthoredValue() else None
    cd = old.GetCustomData()
    st.RemovePrim(jp)
    def mk(path, typ):
        j = typ.Define(st, path)
        j.CreateExcludeFromArticulationAttr(True); j.CreateJointEnabledAttr(bool(en) if en is not None else True)
        if b0: j.CreateBody0Rel().SetTargets(b0)
        j.CreateBody1Rel().SetTargets(b1)
        j.CreateLocalPos0Attr(p0); j.CreateLocalRot0Attr(qg(qmul(r0, qx)))
        j.CreateLocalPos1Attr(p1); j.CreateLocalRot1Attr(qg(qmul(r1, qx)))
        return j
    rv = mk(jp, UsdPhysics.RevoluteJoint); rv.CreateAxisAttr("X")
    if bf is not None: rv.CreateBreakForceAttr(float(bf))
    tw = mk(jp[:-1] + "1", UsdPhysics.Joint)
    lim = UsdPhysics.LimitAPI.Apply(tw.GetPrim(), "rotX"); lim.CreateLowAttr(1.0); lim.CreateHighAttr(-1.0)  # locked
    if bt is not None: tw.CreateBreakTorqueAttr(float(bt))
    for k, v in cd.items():
        if k.startswith("rss:break_torque"): tw.GetPrim().SetCustomDataByKey(k, v)
        elif k.startswith("rss:"): rv.GetPrim().SetCustomDataByKey(k, v)
    d["states"]["seated"]["joints"] = [jp, jp[:-1] + "1"]
    n += 1
st.GetRootLayer().Save(); json.dump(man, open(dst + "/manifest.json", "w"), indent=1)
print("split", n)
