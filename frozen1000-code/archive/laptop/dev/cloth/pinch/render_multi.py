"""Render many recorded pinch runs in ONE Isaac process (RTX compiles its shaders once; this Isaac install cannot
keep a shader cache): the base scene is loaded once, and each variant's cloth meshes are added as plain meshes
(topology from that variant's scene.usda, positions from its record), shown one variant at a time. No physics.

    <isaac python> render_multi.py <base isaac dir> <list: "name isaac_dir record.pkl" per line> --out <dir> [--gpu N]
"""
import argparse
import json
import os
import pickle
from pathlib import Path

import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("listfile")
    ap.add_argument("--out", required=True)
    ap.add_argument("--gpu", type=int, default=0)
    ap.add_argument("--res", default="1280x720")
    ap.add_argument("--subframes", type=int, default=24)
    a = ap.parse_args()
    os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
    os.environ["CUDA_VISIBLE_DEVICES"] = str(a.gpu)
    from isaacsim import SimulationApp

    w, h = map(int, a.res.split("x"))
    app = SimulationApp({"headless": True, "active_cuda_gpus": [0], "physics_gpu": 0, "multi_gpu": False,
                         "width": w, "height": h, "renderer": "RaytracedLighting", "anti_aliasing": 3})
    import omni.usd
    from PIL import Image
    from pxr import Gf, Sdf, Usd, UsdGeom, Vt

    man = json.loads((Path(a.base) / "manifest.json").read_text())
    ctx = omni.usd.get_context()
    ctx.open_stage(str(Path(a.base) / man["stage"]))
    for _ in range(3):
        app.update()
    stage = ctx.get_stage()
    for p_ in list(stage.Traverse()):
        if p_.GetTypeName() == "PhysicsScene":
            p_.SetActive(False)
    UsdGeom.Imageable(stage.GetPrimAtPath("/root/Deformables")).MakeInvisible()
    import omni.replicator.core as rep

    runs = [l.split() for l in open(a.listfile) if l.strip() and not l.startswith("#")]
    variants = {}
    for name, vdir, rec_path in runs:
        rec = pickle.load(open(rec_path, "rb"))
        vman = json.loads((Path(vdir) / "manifest.json").read_text())
        vst = Usd.Stage.Open(str(Path(vdir) / vman["stage"]))
        root = f"/V/{name}"
        UsdGeom.Xform.Define(stage, root)
        meshes = {}
        any_shot = next(iter(rec["shots"].values()))
        for path in any_shot["points"]:
            src = vst.GetPrimAtPath(path)
            if not src:
                continue
            sm = UsdGeom.Mesh(src)
            if UsdGeom.Imageable(src).ComputePurpose() == UsdGeom.Tokens.guide:
                continue  # a skinned variant's simulation mesh is not drawn
            dst_path = root + "/" + path.replace("/root/Deformables/", "").replace("/", "__")
            dm = UsdGeom.Mesh.Define(stage, dst_path)
            dm.CreateFaceVertexCountsAttr(sm.GetFaceVertexCountsAttr().Get())
            dm.CreateFaceVertexIndicesAttr(sm.GetFaceVertexIndicesAttr().Get())
            dm.CreateSubdivisionSchemeAttr(sm.GetSubdivisionSchemeAttr().Get() or UsdGeom.Tokens.none)
            ib = sm.GetInterpolateBoundaryAttr()
            if ib and ib.HasAuthoredValue():
                dm.CreateInterpolateBoundaryAttr(ib.Get())
            for an in ("refinementEnableOverride", "refinementLevel"):
                at = src.GetAttribute(an)
                if at and at.HasAuthoredValue():
                    dm.GetPrim().CreateAttribute(an, at.GetTypeName()).Set(at.Get())
            dm.CreateDoubleSidedAttr(True)
            col = sm.GetDisplayColorAttr().Get()
            if not col:  # a hierarchy's colour is on its sim mesh or root
                parent = src.GetParent()
                for c in [parent] + list(parent.GetChildren()):
                    g = UsdGeom.Gprim(c) if c.IsA(UsdGeom.Gprim) else None
                    if g and g.GetDisplayColorAttr().Get():
                        col = g.GetDisplayColorAttr().Get()
                        break
            if col:
                dm.CreateDisplayColorAttr(col)
            meshes[path] = dm
        UsdGeom.Imageable(stage.GetPrimAtPath(root)).MakeInvisible()
        fingers = {}
        for fpath, half in rec["fingers"].items():
            xf = UsdGeom.Xform.Define(stage, root + "/" + fpath.strip("/").replace("/", "__"))
            op = xf.AddTranslateOp()
            cube = UsdGeom.Cube.Define(stage, str(xf.GetPath()) + "/box")
            cube.CreateSizeAttr(2.0)
            UsdGeom.Xformable(cube).AddScaleOp().Set(Gf.Vec3f(*half))
            cube.CreateDisplayColorAttr([Gf.Vec3f(0.85, 0.35, 0.1)])
            fingers[fpath] = op
        variants[name] = (root, rec, meshes, fingers)
        print(f"[multi] prepared {name}: {len(meshes)} meshes", flush=True)
    # cameras: every record has the same two (same sheet, same edge)
    rec0 = next(iter(variants.values()))[1]
    annots = {}
    for cname, (eye, tgt) in rec0["cameras"].items():
        cp = f"/PinchTest/cam_{cname}"
        cam = UsdGeom.Camera.Define(stage, cp)
        cam.CreateFocalLengthAttr(18.0)
        cam.CreateHorizontalApertureAttr(20.955)
        cam.CreateClippingRangeAttr(Gf.Vec2f(0.01, 50))
        m = Gf.Matrix4d().SetLookAt(Gf.Vec3d(*eye), Gf.Vec3d(*tgt), Gf.Vec3d(0, 0, 1)).GetInverse()
        UsdGeom.Xformable(cam).AddTransformOp().Set(m)
        rp = rep.create.render_product(cp, (w, h))
        an = rep.AnnotatorRegistry.get_annotator("rgb")
        an.attach([rp])
        annots[cname] = an
    for name, (root, rec, meshes, fingers) in variants.items():
        for other, (r2, *_rest) in variants.items():
            img = UsdGeom.Imageable(stage.GetPrimAtPath(r2))
            img.MakeVisible() if other == name else img.MakeInvisible()
        out = Path(a.out) / name
        out.mkdir(parents=True, exist_ok=True)
        for tag, shot in rec["shots"].items():
            for path, dm in meshes.items():
                dm.GetPointsAttr().Set(Vt.Vec3fArray.FromNumpy(np.asarray(shot["points"][path], np.float32)))
            for fpath, op in fingers.items():
                op.Set(Gf.Vec3d(*map(float, shot["fingers"][fpath])))
            for _ in range(4):
                app.update()
            saved = set()
            for attempt in range(400):
                rep.orchestrator.step(rt_subframes=a.subframes, delta_time=0.0, pause_timeline=True)
                for cname, an in annots.items():
                    d = an.get_data()
                    if d is not None and getattr(d, "size", 0) and np.asarray(d)[..., :3].max() > 0:
                        Image.fromarray(np.asarray(d)[..., :3]).save(out / f"{tag}_{cname}.png")
                        saved.add(cname)
                if len(saved) == len(annots):
                    break
                for _ in range(5):
                    app.update()
            print(f"[multi] {name} {tag} saved {sorted(saved)}", flush=True)
    app.close()


if __name__ == "__main__":
    main()
