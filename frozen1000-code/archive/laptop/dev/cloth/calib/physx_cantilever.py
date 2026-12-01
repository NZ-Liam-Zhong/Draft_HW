"""Clamped-strip cantilever (ASTM D1388) with an Isaac 6.2 / PhysX surface deformable: what plate bending
stiffness B [N m] does a given omniphysics:surfaceBendStiffness (or none) produce?

    <isaac python> physx_cantilever.py out.json [--gpu N]
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from elastica import droop_curve  # noqa: E402  (a copy of robosimstudio_materials.cloth's, no RSS import)


def grid(nx, ny, cell):
    xs, ys = np.meshgrid(np.arange(nx + 1) * cell, np.arange(ny + 1) * cell - 0.5 * ny * cell, indexing="ij")
    p = np.stack([xs.ravel(), ys.ravel(), np.ones(xs.size)], 1)
    idx = lambda i, j: i * (ny + 1) + j  # noqa: E731
    t = []
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            t += [(a, b, c), (a, c, d)]
    return p, np.array(t)


def build(stage_path, *, cell, bend, young, nu, h, areal, overhang=0.20, clamp=0.03, width=0.06, hz=960,
          purpose="physics", rest_bend=None, extra_mat=None, extra_body=None, rigid_api=True, file=None):
    from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade, Vt

    st = Usd.Stage.CreateInMemory()
    UsdGeom.SetStageUpAxis(st, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(st, 1.0)
    UsdGeom.Xform.Define(st, "/World")
    sc = UsdPhysics.Scene.Define(st, "/World/PhysicsScene")
    sc.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1))
    sc.CreateGravityMagnitudeAttr(9.81)
    sp = sc.GetPrim()
    sp.AddAppliedSchema("PhysxSceneAPI")
    sp.CreateAttribute("physxScene:enableGPUDynamics", Sdf.ValueTypeNames.Bool).Set(True)
    sp.CreateAttribute("physxScene:broadphaseType", Sdf.ValueTypeNames.Token).Set("GPU")
    sp.CreateAttribute("physxScene:timeStepsPerSecond", Sdf.ValueTypeNames.UInt).Set(hz)
    nx, ny = int(round((overhang + clamp) / cell)), max(2, int(round(width / cell)))
    p, t = grid(nx, ny, cell)
    m = UsdGeom.Mesh.Define(st, "/World/strip")
    m.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(p.astype(np.float32)))
    m.CreateFaceVertexCountsAttr([3] * len(t))
    m.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(t.ravel().astype(np.int32)))
    prim = m.GetPrim()
    prim.AddAppliedSchema("OmniPhysicsDeformableBodyAPI")
    prim.AddAppliedSchema("OmniPhysicsSurfaceDeformableSimAPI")
    prim.CreateAttribute("omniphysics:restShapePoints", Sdf.ValueTypeNames.Point3fArray).Set(
        Vt.Vec3fArray.FromNumpy(p.astype(np.float32)))
    prim.CreateAttribute("omniphysics:restTriVtxIndices", Sdf.ValueTypeNames.Int3Array).Set(
        [Gf.Vec3i(*map(int, x)) for x in t])
    UsdPhysics.CollisionAPI.Apply(prim)
    mat = UsdShade.Material.Define(st, "/World/mat")
    mp = mat.GetPrim()
    if rigid_api:
        UsdPhysics.MaterialAPI.Apply(mp)
    mp.AddAppliedSchema("OmniPhysicsDeformableMaterialAPI")
    mp.AddAppliedSchema("OmniPhysicsSurfaceDeformableMaterialAPI")
    f = Sdf.ValueTypeNames.Float
    mp.CreateAttribute("omniphysics:density", f).Set(areal / h)
    mp.CreateAttribute("omniphysics:youngsModulus", f).Set(young)
    mp.CreateAttribute("omniphysics:poissonsRatio", f).Set(nu)
    mp.CreateAttribute("omniphysics:surfaceThickness", f).Set(h)
    if bend is not None:
        mp.CreateAttribute("omniphysics:surfaceBendStiffness", f).Set(bend)
    for k, v in (extra_mat or {}).items():
        mp.CreateAttribute(k, f).Set(v)
    if extra_body:
        prim.AddAppliedSchema("PhysxSurfaceDeformableBodyAPI")
        prim.AddAppliedSchema("PhysxBaseDeformableBodyAPI")
        for k, (typ, v) in extra_body.items():
            prim.CreateAttribute(k, getattr(Sdf.ValueTypeNames, typ)).Set(v)
    if rest_bend:
        prim.CreateAttribute("omniphysics:restBendAnglesDefault", Sdf.ValueTypeNames.Token).Set(rest_bend)
    if purpose == "physics":
        UsdShade.MaterialBindingAPI.Apply(prim).Bind(mat, UsdShade.Tokens.weakerThanDescendants, "physics")
    else:
        UsdShade.MaterialBindingAPI.Apply(prim).Bind(mat)
    UsdGeom.Xform.Define(st, "/World/anchor")
    clamp_idx = [int(i) for i in np.flatnonzero(p[:, 0] <= clamp + 1e-9)]
    att = st.DefinePrim("/World/clamp", "OmniPhysicsVtxXformAttachment")
    att.CreateRelationship("omniphysics:src0").SetTargets([Sdf.Path("/World/strip")])
    att.CreateRelationship("omniphysics:src1").SetTargets([Sdf.Path("/World/anchor")])
    att.CreateAttribute("omniphysics:vtxIndicesSrc0", Sdf.ValueTypeNames.IntArray).Set(clamp_idx)
    att.CreateAttribute("omniphysics:localPositionsSrc1", Sdf.ValueTypeNames.Point3fArray).Set(
        [Gf.Vec3f(*map(float, p[i])) for i in clamp_idx])
    att.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool).Set(True)
    if file:
        st.Export(file)
        st = Usd.Stage.Open(file)
    return st, p, clamp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--gpu", type=int, default=0)
    ap.add_argument("--seconds", type=float, default=4.0)
    ap.add_argument("--cases", default=None, help="json list of build kwargs (material name in 'material')")
    a = ap.parse_args()
    os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
    os.environ["CUDA_VISIBLE_DEVICES"] = str(a.gpu)
    from isaacsim import SimulationApp

    app = SimulationApp({"headless": True, "active_cuda_gpus": [0], "physics_gpu": 0, "multi_gpu": False})
    from omni.physx import get_physx_simulation_interface
    from pxr import UsdUtils

    sim = get_physx_simulation_interface()
    beta_t, droop_t = droop_curve()
    mats = {  # the scene's two materials as exported (E = 2 ke (1+nu)/h)
        "mat": dict(young=1.3333333e7, nu=1 / 3, h=0.004, areal=0.75),
        "rag": dict(young=1.0666667e7, nu=1 / 3, h=0.002, areal=0.24),
    }
    cases = []
    for name in ("mat", "rag"):
        for cell in (0.0146, 0.0049) if name == "mat" else (0.0088, 0.0044):
            for bend in (None, 1e-3, 1e-2, 1e-1, 1.0, 10.0, 1e3, 1e5, mats[name]["young"]):
                cases.append((name, cell, bend))
    if a.cases:
        cases = [(c.pop("material"), c.pop("cell"), c.pop("bend", None), c) for c in json.loads(open(a.cases).read())]
    else:
        cases = [(n, c, b, {}) for n, c, b in cases]
    results = []
    for name, cell, bend, extra in cases:
        kw = {**mats[name], **{k: v for k, v in extra.items() if k in ("young", "nu", "h", "areal")}}
        rest_kw = {k: v for k, v in extra.items() if k not in ("young", "nu", "h", "areal")}
        st, p, clamp = build(None, cell=cell, bend=bend, **kw, **rest_kw)
        sid = UsdUtils.StageCache.Get().Insert(st).ToLongInt()
        sim.attach_stage(sid)
        hz = int(extra.get("hz", 960))
        dt = 1.0 / hz
        n = int(a.seconds * hz)
        t0 = time.time()
        tt = 0.0
        for _ in range(n):
            sim.simulate(dt, tt)
            sim.fetch_results()
            tt += dt
        wall = time.time() - t0
        x = np.array(st.GetPrimAtPath("/World/strip").GetAttribute("points").Get(), float)
        sim.detach_stage()
        UsdUtils.StageCache.Get().Erase(st)
        L = p[:, 0].max() - clamp
        tip = np.flatnonzero(p[:, 0] >= p[:, 0].max() - 1e-9)
        tipmid = tip[np.argsort(x[tip][:, 1])[len(tip) // 2]]
        droop = float(1.0 - x[tipmid][2])
        ratio = droop / L
        beta = float(np.interp(ratio, droop_t, beta_t))
        areal = kw["areal"]
        B = areal * 9.81 * L ** 3 / beta if beta > 0 else float("inf")
        m = kw
        d_default = m["young"] * m["h"] ** 3 / (12 * (1 - m["nu"] ** 2))
        r = {"extra": extra, "young": kw["young"], "h": kw["h"], "material": name, "cell_m": cell, "surfaceBendStiffness": bend, "points": len(p),
             "finite": bool(np.isfinite(x).all()), "droop_m": round(droop, 5), "droop_ratio": round(ratio, 4),
             "B_Nm": B, "D_from_E_h3_Nm": d_default, "ms_per_step": round(1e3 * wall / n, 3)}
        print(json.dumps(r), flush=True)
        results.append(r)
    json.dump(results, open(a.out, "w"), indent=1)
    app.close()


if __name__ == "__main__":
    main()
