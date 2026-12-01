"""weld_probe.py SRC DST MECH [K_DEG]: diagnostic copy of a bundle where MECH's seated weld is a spring weld
(a free D6 joint with stiff drives on all 6 DOFs, no break limits), then run level1 on it logging, each physics
step, the weld's torque components (drive torque = K * angle) split into the screw-axis (axial) part and the
bending part. Usage: isaac python weld_probe.py SRC DST MECH K -- <level1 args without --bundle>"""
import sys, os, json, math, shutil
from pathlib import Path
argv = sys.argv[1:]
cut = argv.index("--")
src, dst, mech = argv[0], argv[1], argv[2]
K_DEG = float(argv[3]) if cut > 3 else 50.0          # N m per degree (USD angular drive units)
K_LIN = float(os.environ.get("WP_KLIN", "2.0e6"))   # N/m
l1args = argv[cut + 1:]
sys.path.insert(0, os.path.expanduser("~/rss/isaac_doab"))
import level1
app = level1.start_app()
from pxr import Usd, UsdPhysics, Sdf
shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst)
man = json.load(open(dst + "/manifest.json"))
st = Usd.Stage.Open(dst + "/" + man["stage"])
DESCS = [d for d in man["mechanisms"] if d.get("type") == "screw" and (mech == "all" or d["name"] in mech.split(","))]
for desc in DESCS:
  jp = desc["states"]["seated"]["joints"][0]
  prim = st.GetPrimAtPath(jp)
  prim.SetTypeName("PhysicsJoint")   # a generic joint = PhysX D6, all DOFs free
  for a in ("physics:breakTorque", "physics:breakForce"):
      if prim.HasAttribute(a): prim.RemoveProperty(a)
  for dof in ("transX", "transY", "transZ", "rotX", "rotY", "rotZ"):
      d = UsdPhysics.DriveAPI.Apply(prim, dof)
      lin = dof.startswith("trans")
      d.CreateTypeAttr("force"); d.CreateTargetPositionAttr(0.0); d.CreateTargetVelocityAttr(0.0)
      d.CreateStiffnessAttr(K_LIN if lin else K_DEG); d.CreateDampingAttr(2.0e3 if lin else K_DEG * 1e-3)
      d.CreateMaxForceAttr(1e12)
st.GetRootLayer().Save()
print("probe joints", [d["name"] for d in DESCS], "K_deg", K_DEG, flush=True)

import doab_eval as de
from pxr import UsdPhysics as UP
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz)
def conj(q): return (-q[0], -q[1], -q[2], q[3])
def rot(q, v): return qmul(qmul(q, (*v, 0.0)), conj(q))[:3]
log, frames = [], {}
out_dir = Path(l1args[l1args.index("--out") + 1]); out_dir.mkdir(parents=True, exist_ok=True)
orig = de.Scene.on_step
def on_step(self, t):
    r = orig(self, t)
    for desc in DESCS:
        measure(self, t, desc)
    return r
def measure(self, t, desc):
    stg = self.stage
    A, B = desc["bodies"]; axis = desc["params"]["axis"]; jp = desc["states"]["seated"]["joints"][0]
    J = UP.Joint(stg.GetPrimAtPath(jp))
    if not J.GetJointEnabledAttr().Get():
        log.append({"m": desc["name"], "t": t, "enabled": False}); return
    def fr(pos, rr):
        im = rr.GetImaginary(); return tuple(pos), (im[0], im[1], im[2], rr.GetReal())
    p0, r0 = fr(J.GetLocalPos0Attr().Get(), J.GetLocalRot0Attr().Get())
    p1, r1 = fr(J.GetLocalPos1Attr().Get(), J.GetLocalRot1Attr().Get())
    ga = self.physx.get_rigidbody_transformation(A) if stg.GetPrimAtPath(A).HasAPI(UP.RigidBodyAPI) else None
    gb = self.physx.get_rigidbody_transformation(B)
    if ga and ga.get("ret_val"): pa, qa = tuple(ga["position"]), tuple(ga["rotation"])
    else:
        from pxr import UsdGeom
        m = UsdGeom.Xformable(stg.GetPrimAtPath(A)).ComputeLocalToWorldTransform(0); tq = m.ExtractRotationQuat()
        pa, qa = tuple(m.ExtractTranslation()), (*tq.GetImaginary(), tq.GetReal())
    pb, qb = tuple(gb["position"]), tuple(gb["rotation"])
    f0q = qmul(qa, r0); f0p = tuple(x + y for x, y in zip(pa, rot(qa, p0)))
    f1q = qmul(qb, r1); f1p = tuple(x + y for x, y in zip(pb, rot(qb, p1)))
    e = qmul(conj(f0q), f1q)
    if e[3] < 0: e = tuple(-v for v in e)
    s = math.sqrt(e[0]**2 + e[1]**2 + e[2]**2); ang = 2 * math.atan2(s, e[3])
    rv = [0.0, 0.0, 0.0] if s < 1e-15 else [ang * c / s for c in e[:3]]       # joint frame 0
    ax_j = rot(conj(r0), axis)                                                  # screw axis in joint frame 0
    tq = [K_DEG * math.degrees(c) for c in rv]
    t_ax = sum(x * y for x, y in zip(tq, ax_j))
    t_bend = math.sqrt(max(0.0, sum(x * x for x in tq) - t_ax * t_ax))
    dpw = [y - x for x, y in zip(f0p, f1p)]
    fl = [K_LIN * c for c in rot(conj(f0q), dpw)]
    f_ax = sum(x * y for x, y in zip(fl, ax_j))
    log.append({"m": desc["name"], "t": round(t, 4), "torque_axial": t_ax, "torque_bend": t_bend,
                "torque_total": math.sqrt(sum(x * x for x in tq)), "force_axial": f_ax,
                "force_total": math.sqrt(sum(x * x for x in fl))})
de.Scene.on_step = on_step
kw_args = ["--bundle", dst] + l1args
import argparse
os.environ["DOAB_NO_WARM"] = "1"
orig_run = level1.run
level1.run = lambda **kw: orig_run(app=app, **kw)
try:
    level1.main(kw_args)
finally:
    (out_dir / "weld_probe.jsonl").write_text("\n".join(json.dumps(x) for x in log))
    summ_all = {}
    for desc in DESCS:
      on = [x for x in log if "torque_axial" in x and x["m"] == desc["name"]]
      if on:
          def mx(k, a=lambda x: True): return max((abs(x[k]) for x in on if a(x)), default=0)
          summ = {"steps": len(on), "max_axial": mx("torque_axial"), "max_bend": mx("torque_bend"),
                  "max_total": mx("torque_total"), "max_force": mx("force_total"),
                  "after_0.1s": {"max_axial": mx("torque_axial", lambda x: x["t"] > 0.1),
                                 "max_bend": mx("torque_bend", lambda x: x["t"] > 0.1)},
                  "final": on[-1]}
          summ_all[desc["name"]] = summ
          print("WELD_PROBE", desc["name"], json.dumps(summ), flush=True)
    (out_dir / "weld_probe_summary.json").write_text(json.dumps(summ_all, indent=1))
    app.close()
