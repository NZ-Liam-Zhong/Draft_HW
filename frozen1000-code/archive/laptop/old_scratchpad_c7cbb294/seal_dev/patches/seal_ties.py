"""A seal held the RoboSimStudio way in PhysX: one breakable tie per lip node pair (dev/seal 2026-11-07).

RoboSimStudio ties a closed seal's lips node to node (``SealPoint``: top node i <-> bottom node i, ``hold`` N/m each) and
a point peels when its pairs' pull, summed, passes ``break_force``. The earlier export held each point with two rigid
strips over the point's 2x3 lip nodes and one 6-DOF FixedJoint: the strips made each lip patch rigid, and the bent
lips of a pouch under a stack loaded that joint with 3-6 N at rest (egoinfinity__043d8f03). Here every pair gets its
own two tie bodies, each attached to ONE lip node at the body's origin (a single-point attachment carries no moment),
joined by a FixedJoint breaking at ``break_force / pairs`` -- a pull spread over the point's pairs opens it at
``break_force``; a pull on one node opens that pair first (a zip peeling from its end). The tie bodies carry no
collider (the bag's cloth carries the contact) and their centre of mass is on their node, so gravity puts no torque
on a pair. Pair 0 of point k keeps the strip names ``bottom_k`` / ``top_k`` / ``closed_k`` (descriptors, checks).
"""

from __future__ import annotations

import numpy as np

TIE_MASS_KG = 3.0e-4
"""Each tie body [kg]: a 2 g strip's share per node (6 nodes a lip a point)."""
TIE_INERTIA_RADIUS_M = 3.0e-3
"""Inertia of a solid sphere of this radius (no shape; only the mass properties)."""


def _mat_to_quat_xyzw(r):
    r = np.asarray(r, float)
    t = np.trace(r)
    if t > 0:
        s = 2.0 * np.sqrt(t + 1.0)
        return np.array([(r[2, 1] - r[1, 2]) / s, (r[0, 2] - r[2, 0]) / s, (r[1, 0] - r[0, 1]) / s, 0.25 * s])
    i = int(np.argmax(np.diag(r)))
    j, k = (i + 1) % 3, (i + 2) % 3
    s = 2.0 * np.sqrt(max(1e-12, 1.0 + r[i, i] - r[j, j] - r[k, k]))
    q = np.zeros(4)
    q[i] = 0.25 * s
    q[j] = (r[j, i] + r[i, j]) / s
    q[k] = (r[k, i] + r[i, k]) / s
    q[3] = (r[k, j] - r[j, k]) / s
    return q / np.linalg.norm(q)


def build_pair_ties(stage, scope: str, bag: str, tops, bots, vtx_tops, vtx_bots, rot, closed: bool,
                    break_force, mass: float = TIE_MASS_KG, radius: float = TIE_INERTIA_RADIUS_M):
    """Author the ties of one seal. ``tops[k]`` / ``bots[k]``: point k's top / bottom lip node positions (pairs by
    index), ``vtx_tops[k]`` / ``vtx_bots[k]``: their vertex indices in the bag's mesh, ``rot``: the seal frame (columns
    along, across, normal bottom -> top). Returns (joints, point_params, attachments, (bottom_0, top_0), n_bodies)."""
    from pxr import Gf, Sdf, UsdGeom, UsdPhysics

    rot = np.asarray(rot, float)
    q = _mat_to_quat_xyzw(rot)
    gq = Gf.Quatf(float(q[3]), Gf.Vec3f(float(q[0]), float(q[1]), float(q[2])))
    inertia = 0.4 * mass * radius * radius
    joints, point_params, attachments = [], [], []
    n_bodies = 0
    for k, (top, bot, vt, vb) in enumerate(zip(tops, bots, vtx_tops, vtx_bots)):
        top, bot = np.asarray(top, float), np.asarray(bot, float)
        n = int(min(len(top), len(bot)))
        brk = None if break_force is None else float(break_force) / n
        pj, pairs = [], []
        for i in range(n):
            sfx = "" if i == 0 else f"_{i}"
            paths = {}
            for side, x, v in (("bottom", bot[i], vb[i]), ("top", top[i], vt[i])):
                body = f"{scope}/{side}_{k}{sfx}"
                xf = UsdGeom.Xform.Define(stage, body)
                xf.AddTranslateOp().Set(Gf.Vec3d(*map(float, x)))
                xf.AddOrientOp().Set(gq)
                prim = xf.GetPrim()
                UsdPhysics.RigidBodyAPI.Apply(prim)
                ma = UsdPhysics.MassAPI.Apply(prim)
                ma.CreateMassAttr(float(mass))
                ma.CreateDiagonalInertiaAttr(Gf.Vec3f(inertia, inertia, inertia))
                ma.CreateCenterOfMassAttr(Gf.Vec3f(0.0, 0.0, 0.0))
                ma.CreatePrincipalAxesAttr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
                prim.AddAppliedSchema("PhysxRigidBodyAPI")
                prim.CreateAttribute("physxRigidBody:enableCCD", Sdf.ValueTypeNames.Bool).Set(False)
                att = stage.DefinePrim(f"{body}_attachment", "OmniPhysicsVtxXformAttachment")
                att.CreateRelationship("omniphysics:src0").SetTargets([Sdf.Path(bag)])
                att.CreateRelationship("omniphysics:src1").SetTargets([Sdf.Path(body)])
                att.CreateAttribute("omniphysics:vtxIndicesSrc0", Sdf.ValueTypeNames.IntArray).Set([int(v)])
                att.CreateAttribute("omniphysics:localPositionsSrc1", Sdf.ValueTypeNames.Point3fArray).Set(
                    [Gf.Vec3f(0.0, 0.0, 0.0)])
                att.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool).Set(True)
                attachments.append(str(att.GetPath()))
                paths[side] = body
                n_bodies += 1
            rel = rot.T @ (top[i] - bot[i])  # top in the bottom body's frame (both bodies share the seal frame)
            joint = UsdPhysics.FixedJoint.Define(stage, f"{scope}/closed_{k}{sfx}")
            joint.CreateExcludeFromArticulationAttr(True)
            joint.CreateJointEnabledAttr(bool(closed))
            joint.CreateBody0Rel().SetTargets([Sdf.Path(paths["bottom"])])
            joint.CreateBody1Rel().SetTargets([Sdf.Path(paths["top"])])
            joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, rel)))
            joint.CreateLocalRot0Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
            joint.CreateLocalPos1Attr(Gf.Vec3f(0.0, 0.0, 0.0))
            joint.CreateLocalRot1Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
            if brk is not None:
                joint.CreateBreakForceAttr(brk)
            pj.append(str(joint.GetPath()))
            pairs.append([paths["bottom"], paths["top"]])
            if i == 0:
                rel0 = rel
        joints.extend(pj)
        point_params.append({
            "bodies": pairs[0],
            "joint": pj[0],
            "joints": pj,
            "pair_bodies": pairs,
            "pair_break_force_n": brk,
            "rel_pose": {"p": [float(v) for v in rel0], "q": [0.0, 0.0, 0.0, 1.0]},
            "nodes": n,
        })
    return joints, point_params, attachments, tuple(point_params[0]["bodies"]), n_bodies


HUB_MASS_KG = 5.0e-4
"""Each hub body [kg] (one a lip a point)."""
HUB_INERTIA_RADIUS_M = 5.0e-3


def build_hub_ties(stage, scope: str, bag: str, tops, bots, vtx_tops, vtx_bots, rot, closed: bool,
                   break_force, hold_n_per_m: float = 500.0, damping: float = 1.0,
                   mass: float = TIE_MASS_KG, radius: float = TIE_INERTIA_RADIUS_M):
    """RoboSimStudio's rule exactly: a point opens when its pairs' pull, summed, passes break_force.

    Per point and lip, a hub body (``bottom_k`` / ``top_k``, at the lip nodes' centroid) and one tie body per node
    (``tie_bottom_k_i`` / ``tie_top_k_i``, attached to that node at its origin). Each tie is drawn to its place on the
    hub by an unbreakable linear spring (a D6 with translation drives of 2 x hold N/m, rotations free: no moments), so
    a node pair in series is RoboSimStudio's ``hold`` N/m. The two hubs are joined by one FixedJoint ``closed_k``
    breaking at break_force: it carries the sum of the point's pair forces. Returns as build_pair_ties."""
    from pxr import Gf, Sdf, UsdGeom, UsdPhysics

    rot = np.asarray(rot, float)
    q = _mat_to_quat_xyzw(rot)
    gq = Gf.Quatf(float(q[3]), Gf.Vec3f(float(q[0]), float(q[1]), float(q[2])))
    k_link = 2.0 * float(hold_n_per_m)

    def body_at(path, x, m, r):
        xf = UsdGeom.Xform.Define(stage, path)
        xf.AddTranslateOp().Set(Gf.Vec3d(*map(float, x)))
        xf.AddOrientOp().Set(gq)
        prim = xf.GetPrim()
        UsdPhysics.RigidBodyAPI.Apply(prim)
        ma = UsdPhysics.MassAPI.Apply(prim)
        ma.CreateMassAttr(float(m))
        i = 0.4 * m * r * r
        ma.CreateDiagonalInertiaAttr(Gf.Vec3f(i, i, i))
        ma.CreateCenterOfMassAttr(Gf.Vec3f(0.0, 0.0, 0.0))
        ma.CreatePrincipalAxesAttr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
        prim.AddAppliedSchema("PhysxRigidBodyAPI")
        prim.CreateAttribute("physxRigidBody:enableCCD", Sdf.ValueTypeNames.Bool).Set(False)
        return path

    def attach(body, v):
        att = stage.DefinePrim(f"{body}_attachment", "OmniPhysicsVtxXformAttachment")
        att.CreateRelationship("omniphysics:src0").SetTargets([Sdf.Path(bag)])
        att.CreateRelationship("omniphysics:src1").SetTargets([Sdf.Path(body)])
        att.CreateAttribute("omniphysics:vtxIndicesSrc0", Sdf.ValueTypeNames.IntArray).Set([int(v)])
        att.CreateAttribute("omniphysics:localPositionsSrc1", Sdf.ValueTypeNames.Point3fArray).Set([Gf.Vec3f(0, 0, 0)])
        att.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool).Set(True)
        return str(att.GetPath())

    joints, point_params, attachments, n_bodies = [], [], [], 0
    for k, (top, bot, vt, vb) in enumerate(zip(tops, bots, vtx_tops, vtx_bots)):
        top, bot = np.asarray(top, float), np.asarray(bot, float)
        n = int(min(len(top), len(bot)))
        hubs, links, pair_bodies = {}, [], [[None, None] for _ in range(n)]
        for side, X, V, col in (("bottom", bot, vb, 0), ("top", top, vt, 1)):
            c = X[:n].mean(axis=0)
            hub = body_at(f"{scope}/{side}_{k}", c, HUB_MASS_KG, HUB_INERTIA_RADIUS_M)
            hubs[side] = (hub, c)
            n_bodies += 1
            for i in range(n):
                tie = body_at(f"{scope}/tie_{side}_{k}_{i}", X[i], mass, radius)
                attachments.append(attach(tie, V[i]))
                pair_bodies[i][col] = tie
                n_bodies += 1
                lj = UsdPhysics.Joint.Define(stage, f"{scope}/link_{side}_{k}_{i}")
                lj.CreateExcludeFromArticulationAttr(True)
                lj.CreateBody0Rel().SetTargets([Sdf.Path(hub)])
                lj.CreateBody1Rel().SetTargets([Sdf.Path(tie)])
                lj.CreateLocalPos0Attr(Gf.Vec3f(*map(float, rot.T @ (X[i] - c))))
                lj.CreateLocalRot0Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
                lj.CreateLocalPos1Attr(Gf.Vec3f(0.0, 0.0, 0.0))
                lj.CreateLocalRot1Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
                for ax in ("transX", "transY", "transZ"):
                    dr = UsdPhysics.DriveAPI.Apply(lj.GetPrim(), ax)
                    dr.CreateTypeAttr("force")
                    dr.CreateStiffnessAttr(k_link)
                    dr.CreateDampingAttr(float(damping))
                    dr.CreateTargetPositionAttr(0.0)
                links.append(str(lj.GetPath()))
        (hb, cb), (ht, ct) = hubs["bottom"], hubs["top"]
        rel = rot.T @ (ct - cb)
        joint = UsdPhysics.FixedJoint.Define(stage, f"{scope}/closed_{k}")
        joint.CreateExcludeFromArticulationAttr(True)
        joint.CreateJointEnabledAttr(bool(closed))
        joint.CreateBody0Rel().SetTargets([Sdf.Path(hb)])
        joint.CreateBody1Rel().SetTargets([Sdf.Path(ht)])
        joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, rel)))
        joint.CreateLocalRot0Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
        joint.CreateLocalPos1Attr(Gf.Vec3f(0.0, 0.0, 0.0))
        joint.CreateLocalRot1Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
        if break_force is not None:
            joint.CreateBreakForceAttr(float(break_force))
        joints.append(str(joint.GetPath()))
        point_params.append({
            "bodies": [hb, ht],
            "joint": str(joint.GetPath()),
            "links": links,
            "pair_bodies": pair_bodies,
            "link_stiffness_n_per_m": k_link,
            "rel_pose": {"p": [float(v) for v in rel], "q": [0.0, 0.0, 0.0, 1.0]},
            "nodes": n,
        })
    return joints, point_params, attachments, tuple(point_params[0]["bodies"]), n_bodies
