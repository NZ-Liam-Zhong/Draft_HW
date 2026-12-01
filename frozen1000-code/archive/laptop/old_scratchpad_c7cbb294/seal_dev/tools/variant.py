"""variant.py <src_export_dir> <dst_export_dir> key=val...: copy an export and edit its seal prims (diagnostics).
keys: brk=<N|inf> (seal joints breakForce), mass=<kg> (strip mass), iters=<n> (strip solverPositionIterationCount),
      att=0 (disable strip attachments), artic=1 (no-op placeholder)"""
import sys, shutil, math, json
from pathlib import Path
from pxr import Usd, UsdPhysics, Sdf, UsdGeom
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
kv = dict(a.split("=", 1) for a in sys.argv[3:])
if dst.exists(): shutil.rmtree(dst)
shutil.copytree(src, dst)
for f in ("isaac_check.json", "grain_check.json"):
    (dst / f).unlink(missing_ok=True)
st = Usd.Stage.Open(str(dst / "scene.usda"))
man = json.loads((dst / "manifest.json").read_text())
scopes = ["/root/Mechanisms/" + d["name"] for d in man.get("mechanisms", []) if d.get("type") == "seal"]
n = {"joints": 0, "strips": 0, "att": 0}
for sc in scopes:
    for p in Usd.PrimRange(st.GetPrimAtPath(sc)):
        if p.IsA(UsdPhysics.Joint) and "brk" in kv:
            v = float("inf") if kv["brk"] == "inf" else float(kv["brk"])
            UsdPhysics.Joint(p).GetBreakForceAttr().Set(3.0e38 if math.isinf(v) else v); n["joints"] += 1
        if p.HasAPI(UsdPhysics.RigidBodyAPI):
            if "mass" in kv: UsdPhysics.MassAPI(p).GetMassAttr().Set(float(kv["mass"]))
            if "iters" in kv:
                p.CreateAttribute("physxRigidBody:solverPositionIterationCount", Sdf.ValueTypeNames.Int).Set(int(kv["iters"]))
            n["strips"] += 1
            if kv.get("inertia") == "1":
                from pxr import Gf
                col = p.GetChild("collider"); sc = UsdGeom.Xformable(col).GetLocalTransformation()
                a, b, c = (Gf.Vec3d(sc.GetRow(i)[:3]).GetLength() for i in range(3))
                m = float(UsdPhysics.MassAPI(p).GetMassAttr().Get())
                ma = UsdPhysics.MassAPI(p)
                ma.CreateDiagonalInertiaAttr(Gf.Vec3f(m / 3 * (b*b + c*c), m / 3 * (a*a + c*c), m / 3 * (a*a + b*b)))
                ma.CreateCenterOfMassAttr(Gf.Vec3f(0, 0, 0)); ma.CreatePrincipalAxesAttr(Gf.Quatf(1, 0, 0, 0))
        if p.HasAPI(UsdPhysics.CollisionAPI) and kv.get("coll") == "0":
            UsdPhysics.CollisionAPI(p).GetCollisionEnabledAttr().Set(False); n.setdefault("coll_off", 0); n["coll_off"] += 1
    for p in st.GetPrimAtPath("/root/Mechanisms").GetChildren() if False else []:
        pass
if kv.get("att") == "0":
    for p in st.Traverse():
        if p.GetTypeName() == "OmniPhysicsVtxXformAttachment" and any(str(p.GetPath()).startswith(s + "/") for s in scopes):
            p.GetAttribute("omniphysics:attachmentEnabled").Set(False); n["att"] += 1
import numpy as _np
def _obb(prim):
    M = _np.array(UsdGeom.XformCache(0).GetLocalToWorldTransform(prim)).T
    A = M[:3, :3]; h = _np.linalg.norm(A, axis=0); sz = UsdGeom.Cube(prim).GetSizeAttr().Get() or 2.0
    return M[:3, 3], A / h, h * sz / 2.0
def _sep(a, b):
    (ca, Ra, ha), (cb, Rb, hb) = a, b; d = cb - ca; best = -1e9
    axes = [Ra[:, i] for i in range(3)] + [Rb[:, i] for i in range(3)] + [_np.cross(Ra[:, i], Rb[:, j]) for i in range(3) for j in range(3)]
    for L in axes:
        nn = _np.linalg.norm(L)
        if nn < 1e-9: continue
        L = L / nn; best = max(best, abs(d @ L) - _np.sum(ha * _np.abs(Ra.T @ L)) - _np.sum(hb * _np.abs(Rb.T @ L)))
    return best
if kv.get("filt") in ("1", "2", "3", "4"):
    strips = [str(p.GetPath()) for sc in scopes for p in st.GetPrimAtPath(sc).GetChildren() if p.HasAPI(UsdPhysics.RigidBodyAPI)]
    bags = sorted({d["params"]["bag"] for d in man["mechanisms"] if d.get("type") == "seal"})
    for sp in strips:
        rel = UsdPhysics.FilteredPairsAPI.Apply(st.GetPrimAtPath(sp)).CreateFilteredPairsRel()
        for o in strips:
            if o != sp: rel.AddTarget(Sdf.Path(o))
        if kv["filt"] == "1":
            for b in bags: rel.AddTarget(Sdf.Path(b))
    if kv["filt"] in ("3", "4"):
        statics = [p for p in st.GetPrimAtPath("/root/Static").GetChildren() if p.IsA(UsdGeom.Cube) and p.HasAPI(UsdPhysics.CollisionAPI)]
        n["static_filtered"] = []
        for sp in strips:
            sb = _obb(st.GetPrimAtPath(sp + "/collider")); rel = UsdPhysics.FilteredPairsAPI(st.GetPrimAtPath(sp)).GetFilteredPairsRel()
            for q in statics:
                if kv["filt"] == "4" or _sep(sb, _obb(q)) < 0.0:
                    rel.AddTarget(q.GetPath())
                    if kv["filt"] == "3": n["static_filtered"].append(sp.rsplit("/", 2)[1] + "/" + sp.rsplit("/", 1)[1] + "~" + q.GetName())
    n["filt"] = (kv["filt"], len(strips), len(bags))
if "young" in kv:
    bags = sorted({d["params"]["bag"] for d in man["mechanisms"] if d.get("type") == "seal"})
    for b in bags:
        mp = st.GetPrimAtPath(b + "_physics_material")
        mp.GetAttribute("omniphysics:youngsModulus").Set(float(kv["young"]))
        if "poisson" in kv: mp.GetAttribute("omniphysics:poissonsRatio").Set(float(kv["poisson"]))
    n["young_set"] = len(bags)
if "d6" in kv:
    k_lin, c_lin = float(kv["d6"]), float(kv.get("d6c", 5.0))
    fixed = [p for sc in scopes for p in st.GetPrimAtPath(sc).GetChildren() if p.IsA(UsdPhysics.FixedJoint)]
    for p in fixed:
        path = p.GetPath(); fj = UsdPhysics.FixedJoint(p)
        keep = {k: getattr(fj, f"Get{k}Attr")().Get() for k in ("LocalPos0", "LocalRot0", "LocalPos1", "LocalRot1", "BreakForce", "JointEnabled", "ExcludeFromArticulation")}
        b0, b1 = fj.GetBody0Rel().GetTargets(), fj.GetBody1Rel().GetTargets()
        st.RemovePrim(path)
        j = UsdPhysics.Joint.Define(st, path)
        for k, v in keep.items():
            if v is not None: getattr(j, f"Create{k}Attr")(v)
        j.CreateBody0Rel().SetTargets(b0); j.CreateBody1Rel().SetTargets(b1); pr = j.GetPrim()
        for ax in ("rotX", "rotY", "rotZ"):
            lim = UsdPhysics.LimitAPI.Apply(pr, ax); lim.CreateLowAttr(1.0); lim.CreateHighAttr(-1.0)
        for ax in ("transX", "transY", "transZ"):
            lim = UsdPhysics.LimitAPI.Apply(pr, ax); lim.CreateLowAttr(0.0); lim.CreateHighAttr(0.0)
            pr.AddAppliedSchema(f"PhysxLimitAPI:{ax}")
            pr.CreateAttribute(f"physxLimit:{ax}:stiffness", Sdf.ValueTypeNames.Float).Set(k_lin)
            pr.CreateAttribute(f"physxLimit:{ax}:damping", Sdf.ValueTypeNames.Float).Set(c_lin)
    n["d6"] = len(fixed)
if kv.get("ball") == "1":
    conv = 0
    for sc in scopes:
        for p in list(st.GetPrimAtPath(sc).GetChildren()):
            if not p.IsA(UsdPhysics.FixedJoint): continue
            path = p.GetPath(); fj = UsdPhysics.FixedJoint(p)
            keep = {k: getattr(fj, f"Get{k}Attr")().Get() for k in ("LocalPos0", "LocalRot0", "LocalPos1", "LocalRot1", "BreakForce", "JointEnabled", "ExcludeFromArticulation")}
            b0, b1 = fj.GetBody0Rel().GetTargets(), fj.GetBody1Rel().GetTargets()
            st.RemovePrim(path)
            j = UsdPhysics.SphericalJoint.Define(st, path)
            for k, v in keep.items():
                if v is not None: getattr(j, f"Create{k}Attr")(v)
            j.CreateBody0Rel().SetTargets(b0); j.CreateBody1Rel().SetTargets(b1); conv += 1
    n["ball"] = conv
if kv.get("comp") == "1":
    made = 0
    for sc in scopes:
        for p in list(st.GetPrimAtPath(sc).GetChildren()):
            if not (p.IsA(UsdPhysics.Joint) and p.GetName().startswith("closed_")): continue
            src = UsdPhysics.Joint(p); path = p.GetPath().GetParentPath().AppendChild("press_" + p.GetName().split("_", 1)[1])
            j = UsdPhysics.Joint.Define(st, path)
            for k in ("LocalPos0", "LocalRot0", "LocalPos1", "LocalRot1", "JointEnabled", "ExcludeFromArticulation"):
                v = getattr(src, f"Get{k}Attr")().Get()
                if v is not None: getattr(j, f"Create{k}Attr")(v)
            j.CreateBody0Rel().SetTargets(src.GetBody0Rel().GetTargets()); j.CreateBody1Rel().SetTargets(src.GetBody1Rel().GetTargets())
            lim = UsdPhysics.LimitAPI.Apply(j.GetPrim(), "transZ"); lim.CreateLowAttr(0.0); lim.CreateHighAttr(1.0e6)
            made += 1
    n["press_joints"] = made
if kv.get("ties") in ("1", "hub"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dev" / "rss_isaac_export"))
    import seal_ties
    from pxr import Gf
    tie_info = []
    for d in man["mechanisms"]:
        if d.get("type") != "seal": continue
        sc = "/root/Mechanisms/" + d["name"]; bag = d["params"]["bag"]
        P = _np.array(st.GetPrimAtPath(bag).GetAttribute("points").Get(), float)
        tops, bots, vt, vb = [], [], [], []
        npts = len(d["params"]["points"])
        o = UsdGeom.Xformable(st.GetPrimAtPath(f"{sc}/bottom_0")).ComputeLocalToWorldTransform(0)
        rot = _np.array(o.ExtractRotationMatrix()).T  # columns = the strip frame axes in world
        rot = rot / _np.linalg.norm(rot, axis=0)
        for k in range(npts):
            for side, X, V in (("top", tops, vt), ("bottom", bots, vb)):
                v = list(st.GetPrimAtPath(f"{sc}/{side}_{k}_attachment").GetAttribute("omniphysics:vtxIndicesSrc0").Get())
                V.append(v); X.append(P[v])
        joined = bool(d["states"][d["break"]["from_state"]]["joints"]) and d["initial_state"] == d["break"]["from_state"]
        for k in range(npts):
            for name in (f"bottom_{k}", f"top_{k}", f"bottom_{k}_attachment", f"top_{k}_attachment", f"closed_{k}"):
                st.RemovePrim(f"{sc}/{name}")
        build = seal_ties.build_hub_ties if kv["ties"] == "hub" else seal_ties.build_pair_ties
        extra_kw = {"hold_n_per_m": float(kv.get("hubk", 500.0))} if kv["ties"] == "hub" else {}
        joints, pp, atts, first, nb = build(st, sc, bag, tops, bots, vt, vb, rot, joined, d["break"]["force"], **extra_kw)
        # the frame check: the new pair-0 body's orientation vs the strip's
        q_new = UsdGeom.Xformable(st.GetPrimAtPath(first[0])).ComputeLocalToWorldTransform(0).ExtractRotationQuat()
        q_old = o.ExtractRotationQuat()
        d["bodies"] = list(first); d["states"][d["break"]["from_state"]]["joints"] = joints
        d["params"].update(points=pp, attachments=atts, coupling="hub" if kv["ties"] == "hub" else "pairs", rel_pose=pp[0]["rel_pose"])
        d["params"].pop("strip", None)
        st.GetPrimAtPath(sc).SetCustomDataByKey("rss:mechanism", json.dumps(d))
        tie_info.append((d["name"], nb, len(joints), round(abs(Gf.Dot(q_new, q_old)), 6)))
    (dst / "manifest.json").write_text(json.dumps(man, indent=1))
    n["ties"] = tie_info
st.GetRootLayer().Save()
print("variant", kv, n)
