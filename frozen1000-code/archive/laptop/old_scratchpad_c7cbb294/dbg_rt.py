"""Debug the roundtrip on a rod stage: the real roundtrip, on a variant of the stage (session-layer edits)."""
import os
import json
import sys
from pathlib import Path

from pxr import Usd, UsdPhysics

from rss_isaac_export import roundtrip as rt

out = Path(sys.argv[1])
variant = sys.argv[2] if len(sys.argv) > 2 else ""
seconds = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
orig = rt._rod_chains_as_articulations


def patched(stage_file, hz):
    stage = orig(stage_file, hz)
    if isinstance(stage, str):
        stage = Usd.Stage.Open(stage)
    stage.SetEditTarget(stage.GetSessionLayer())
    for p in list(stage.Traverse()):
        path = str(p.GetPath())
        if "noarm" in variant and p.HasAttribute("newton:armature"):
            p.GetAttribute("newton:armature").Set(0.0)
        if "bigarm" in variant and p.HasAttribute("newton:armature"):
            p.GetAttribute("newton:armature").Set(p.GetAttribute("newton:armature").Get() * float(os.environ.get("ARMX", "100")))
        if "noloop" in variant and p.GetCustomDataByKey("rss:rod_loop"):
            p.SetActive(False)
        if "nodrive" in variant and p.IsA(UsdPhysics.Joint) and "/Rods/" in path:
            for tok in ("rotX", "rotY", "rotZ"):
                d = UsdPhysics.DriveAPI(p, tok)
                if d:
                    d.GetStiffnessAttr().Set(0.0)
                    d.GetDampingAttr().Set(0.0)
        if "nocoll" in variant and path.startswith("/root/Rods") and p.HasAPI(UsdPhysics.CollisionAPI):
            UsdPhysics.CollisionAPI(p).GetCollisionEnabledAttr().Set(False)
        if "inertarm" in variant and p.HasAttribute("newton:armature"):
            b1 = UsdPhysics.Joint(p).GetBody1Rel().GetTargets()[0]
            ii = UsdPhysics.MassAPI(stage.GetPrimAtPath(b1)).GetDiagonalInertiaAttr().Get()
            p.GetAttribute("newton:armature").Set(max(p.GetAttribute("newton:armature").Get(), float(max(ii))))
        if "nofilt" in variant and p.HasAPI(UsdPhysics.FilteredPairsAPI) and "/Rods/" in path:
            UsdPhysics.FilteredPairsAPI(p).GetFilteredPairsRel().SetTargets([])
        if "noroot" in variant and p.HasAPI(UsdPhysics.ArticulationRootAPI) and "/Rods/" in path:
            p.RemoveAPI(UsdPhysics.ArticulationRootAPI)
        if "norods" in variant and path.startswith("/root/Rods"):
            p.SetActive(False)
    if "rootanchor" in variant:
        for p in stage.Traverse():
            if p.GetCustomDataByKey("rss:rod_chain"):
                kids = {c.GetName(): c for c in p.GetChildren()}
                pick = kids.get("anchor_start") or kids.get("anchor_end")
                if pick is not None:
                    UsdPhysics.Joint(pick).GetExcludeFromArticulationAttr().Set(False)
    return stage


rt._rod_chains_as_articulations = patched
import numpy as np
import newton
_step = newton.solvers.SolverMuJoCo.step
_n = [0]


def step(self, s0, s1, control, contacts, dt):
    _step(self, s0, s1, control, contacts, dt)
    _n[0] += 1
    k = _n[0]
    q = s1.body_q.numpy()
    bad = not np.isfinite(q).all()
    if bad or k <= 1 or ("steps" in variant and k >= 5) or "verbose" in variant and k % 50 == 0:
        m = self.model
        bl = list(m.body_label)
        sl = list(m.shape_label)
        sb = m.shape_body.numpy()
        qd = s1.body_qd.numpy()
        sp = np.linalg.norm(qd, axis=1)
        sp = np.where(np.isfinite(sp), sp, -1.0)
        print("  nonfinite bodies", [bl[i] for i in np.flatnonzero(~np.isfinite(q).all(axis=1))][:6], int((~np.isfinite(q).all(axis=1)).sum()))
        try:
            d = self.mjw_data
            if d is None: raise RuntimeError("cpu")
            qacc = d.qacc.numpy()[0]; qv = d.qvel.numpy()[0]
            print("  qacc max", np.nanmax(np.abs(qacc)), "argmax", int(np.nanargmax(np.abs(qacc))), "nonfinite qacc", int((~np.isfinite(qacc)).sum()), "qvel max", np.nanmax(np.abs(qv)))
        except Exception as e:
            print("  qacc", e)
        w = np.argsort(-sp)[:4]
        d = self.mjw_data
        try:
            print("  mj nacon", d.nacon.numpy(), "nefc", d.nefc.numpy())
        except Exception as e:
            print("  mj", e)
        if k == 1:
            import mujoco
            mm = self.mj_model
            cg = m.shape_collision_group.numpy()
            fl = m.shape_flags.numpy()
            for si, lab in enumerate(sl):
                if ("Rods" in lab and lab.endswith("seg_003/collider")) or "ground" in lab or "robot_pedestal" in lab:
                    print("  shape", lab, "group", cg[si], "flags", fl[si])
            for gi in range(mm.ngeom):
                nm = mujoco.mj_id2name(mm, mujoco.mjtObj.mjOBJ_GEOM, gi) or ""
                bnm = mujoco.mj_id2name(mm, mujoco.mjtObj.mjOBJ_BODY, mm.geom_bodyid[gi]) or ""
                if "seg_003" in nm + bnm or "ground" in nm + bnm or "pedestal" in nm + bnm or gi < 3:
                    print("  geom", gi, nm, bnm, "type", mm.geom_type[gi], "contype", mm.geom_contype[gi], "conaff", mm.geom_conaffinity[gi], "size", mm.geom_size[gi], "margin", mm.geom_margin[gi], "gap", mm.geom_gap[gi])
            print("  nexclude", mm.nexclude, "npair", mm.npair)
            np.set_printoptions(precision=4, suppress=False, linewidth=250)
            for bi in range(mm.nbody):
                bnm = mujoco.mj_id2name(mm, mujoco.mjtObj.mjOBJ_BODY, bi) or ""
                if "seg_00" in bnm and bnm[-1] in "0123":
                    print("  body", bi, bnm, "parent", mm.body_parentid[bi], "mass", mm.body_mass[bi], "inertia", mm.body_inertia[bi], "ipos", mm.body_ipos[bi], "pos", mm.body_pos[bi], "jnt", mm.body_jntnum[bi], mm.body_jntadr[bi])
                    for j in range(mm.body_jntadr[bi], mm.body_jntadr[bi] + mm.body_jntnum[bi]):
                        print("     jnt", j, mujoco.mj_id2name(mm, mujoco.mjtObj.mjOBJ_JOINT, j), "type", mm.jnt_type[j], "axis", mm.jnt_axis[j], "pos", mm.jnt_pos[j], "arm", mm.dof_armature[mm.jnt_dofadr[j]], "stiff", mm.jnt_stiffness[j], "damp", mm.dof_damping[mm.jnt_dofadr[j]])
            ib = m.body_inertia.numpy(); bm = m.body_mass.numpy()
            for i, lab in enumerate(bl):
                if lab.endswith("seg_001"):
                    print("  newton", lab, bm[i], ib[i])
        try:
            import mujoco
            mm = self.mj_model
            dd = self.mjw_data
            na = int(dd.nacon.numpy()[0])
            geom = dd.contact.geom.numpy()[:na]
            dist = dd.contact.dist.numpy()[:na]
            efc = dd.contact.efc_address.numpy()[:na]
            names = [mujoco.mj_id2name(mm, mujoco.mjtObj.mjOBJ_GEOM, int(g)) or "" for g in range(mm.ngeom)]
            rows = [(names[a], names[b], float(dd_), int(np.atleast_1d(e)[0])) for (a, b), dd_, e in zip(geom, dist, efc) if "Rods" in names[a] + names[b]]
            print("  mj rod contacts", len(rows), "with efc", sum(r[3] >= 0 for r in rows), [r for r in rows if r[3] >= 0][:8])
            gr = [r for r in rows if "ground" in r[0] + r[1]]
            print("  ground rows", len(gr), gr[:4])
            print("  mj min dist any", float(dist.min()) if na else None, "worldid?")
        except Exception as e:
            print("  mjc", repr(e))
        print("step", k, "finite", not bad, "fastest", [(bl[i], float(sp[i])) for i in w])
        if contacts is not None:
            n = int(contacts.rigid_contact_count.numpy()[0])
            a = contacts.rigid_contact_shape0.numpy()[:n]
            b = contacts.rigid_contact_shape1.numpy()[:n]
            rodc = [(sl[x], sl[y]) for x, y in zip(a, b) if "Rods" in sl[x] or "Rods" in sl[y]]
            from collections import Counter
            c = Counter(tuple(sorted((u.split("/")[-2] if "Rods" in u else u, v.split("/")[-2] if "Rods" in v else v))) for u, v in rodc)
            print("  contacts", n, "rod contacts", len(rodc), c.most_common(6))
        if bad:
            raise SystemExit(1)


newton.solvers.SolverMuJoCo.step = step
import os
if os.environ.get("MJKW"):
    _init0 = newton.solvers.SolverMuJoCo.__init__

    def init0(self, *a, **kw):
        kw.update(json.loads(os.environ["MJKW"]))
        print("solver kwargs", {k: v for k, v in kw.items()})
        _init0(self, *a, **kw)

    newton.solvers.SolverMuJoCo.__init__ = init0
if "cpu" in variant:
    _init = newton.solvers.SolverMuJoCo.__init__

    def init(self, *a, **kw):
        kw["use_mujoco_cpu"] = True
        _init(self, *a, **kw)

    newton.solvers.SolverMuJoCo.__init__ = init
r = rt.roundtrip(out, seconds)
print("RESULT", variant, json.dumps({k: r[k] for k in ("ok", "finite", "bodies", "joints", "max_pose_error_m",
                                                       "max_rest_drift_m", "worst_drift")}))
