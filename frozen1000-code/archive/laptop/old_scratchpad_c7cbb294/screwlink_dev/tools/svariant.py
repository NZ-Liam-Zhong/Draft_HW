"""svariant.py <src_export> <dst_export> key=val ... : copy an export and edit its SCREW prims (diagnostics only).
damp=<x>      threaded_turn angular drive damping x the exported one (customData rss:drive_damping)
iters=<n>     solverPositionIterationCount on the screw body and its carrier
maxw=default  remove the raised physxRigidBody:maxAngularVelocity on the screw body
cmass=<x>     carrier mass/inertia x"""
import json, shutil, sys
from pathlib import Path
from pxr import Sdf, Usd, UsdPhysics
src, dst = Path(sys.argv[1]), Path(sys.argv[2]); kv = dict(a.split("=", 1) for a in sys.argv[3:])
if dst.exists(): shutil.rmtree(dst)
shutil.copytree(src, dst)
for f in ("isaac_check.json", "grain_check.json"): (dst / f).unlink(missing_ok=True)
st = Usd.Stage.Open(str(dst / "scene.usda")); done = []
for sc in st.GetPrimAtPath("/root/Mechanisms").GetChildren():
    d = sc.GetCustomDataByKey("rss:mechanism")
    if not d or json.loads(d).get("type") != "screw": continue
    desc = json.loads(d); screw = desc["bodies"][1] if isinstance(desc.get("bodies"), list) else None
    turn = st.GetPrimAtPath(f"{sc.GetPath()}/threaded_turn"); carrier = st.GetPrimAtPath(f"{sc.GetPath()}/carrier")
    if "damp" in kv and turn:
        base = float(turn.GetCustomDataByKey("rss:drive_damping")); drv = UsdPhysics.DriveAPI(turn, "angular")
        if drv.GetDampingAttr().Get(): drv.GetDampingAttr().Set(base * float(kv["damp"]))
        turn.SetCustomDataByKey("rss:drive_damping", base * float(kv["damp"])); done.append(("damp", str(sc.GetPath()), base * float(kv["damp"])))
    for p in [x for x in (st.GetPrimAtPath(screw) if screw else None, carrier) if x]:
        if "iters" in kv:
            p.CreateAttribute("physxRigidBody:solverPositionIterationCount", Sdf.ValueTypeNames.Int).Set(int(kv["iters"])); done.append(("iters", str(p.GetPath())))
    if kv.get("maxw") == "default" and screw:
        a = st.GetPrimAtPath(screw).GetAttribute("physxRigidBody:maxAngularVelocity")
        if a: a.Clear(); done.append(("maxw", screw))
    if "cmass" in kv and carrier:
        m = UsdPhysics.MassAPI(carrier); m.GetMassAttr().Set(m.GetMassAttr().Get() * float(kv["cmass"]))
        i = m.GetDiagonalInertiaAttr().Get(); m.GetDiagonalInertiaAttr().Set(i * float(kv["cmass"])); done.append(("cmass", str(carrier.GetPath())))
    if "cinertia" in kv and carrier:
        m = UsdPhysics.MassAPI(carrier); i = m.GetDiagonalInertiaAttr().Get(); m.GetDiagonalInertiaAttr().Set(i * float(kv["cinertia"])); done.append(("cinertia", str(carrier.GetPath())))
    if "sinertia" in kv and screw:
        m = UsdPhysics.MassAPI(st.GetPrimAtPath(screw)); i = m.GetDiagonalInertiaAttr().Get(); done.append(("sinertia_was", tuple(i)))
        if kv["sinertia"] == "carrier" and carrier:
            UsdPhysics.MassAPI(carrier).GetDiagonalInertiaAttr().Set(type(i)(max(i), max(i), max(i))); done.append(("carrier_inertia=max(screw)", max(i)))
st.GetRootLayer().Save(); print("edited", done)
