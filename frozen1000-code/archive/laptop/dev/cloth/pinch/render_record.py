"""Render recorded pinch states (pinch_test.py's record.pkl) with RTX, no physics: one Isaac process, many runs.

    <isaac python> render_record.py <list file: "name isaac_dir record.pkl" per line> --out <dir> [--gpu N]
"""
import argparse
import os
import pickle
from pathlib import Path

import numpy as np


def main():
    ap = argparse.ArgumentParser()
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
    from pxr import Gf, UsdGeom, Vt

    for line in open(a.listfile):
        if not line.strip() or line.startswith("#"):
            continue
        name, isaac_dir, rec_path = line.split()
        rec = pickle.load(open(rec_path, "rb"))
        out = Path(a.out) / name
        out.mkdir(parents=True, exist_ok=True)
        print(f"[render] {name}", flush=True)
        import json

        man = json.loads((Path(isaac_dir) / "manifest.json").read_text())
        ctx = omni.usd.get_context()
        ctx.open_stage(str(Path(isaac_dir) / man["stage"]))
        for _ in range(3):
            app.update()
        stage = ctx.get_stage()
        # no physics: the scene's physics scene is switched off, so nothing moves what the record sets
        for p_ in list(stage.Traverse()):
            if p_.GetTypeName() == "PhysicsScene":
                p_.SetActive(False)
        # strip physics from the stage in the session layer is not needed: nothing is simulated
        import omni.replicator.core as rep  # after the stage is open: replicator binds to the open stage

        ops = {}
        for path, half in rec["fingers"].items():
            xf = UsdGeom.Xform.Define(stage, path)
            ops[path] = xf.AddTranslateOp()
            cube = UsdGeom.Cube.Define(stage, path + "/box")
            cube.CreateSizeAttr(2.0)
            UsdGeom.Xformable(cube).AddScaleOp().Set(Gf.Vec3f(*half))
            cube.CreateDisplayColorAttr([Gf.Vec3f(0.85, 0.35, 0.1)])
        annots = {}
        for cname, (eye, tgt) in rec["cameras"].items():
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
            annots[cname] = (an, rp)
        for tag, shot in rec["shots"].items():
            for path, pts in shot["points"].items():
                prim = stage.GetPrimAtPath(path)
                if prim:
                    prim.GetAttribute("points").Set(Vt.Vec3fArray.FromNumpy(np.asarray(pts, np.float32)))
            for path, p in shot["fingers"].items():
                if path in ops:
                    ops[path].Set(Gf.Vec3d(*map(float, p)))
            for _ in range(4):
                app.update()
            saved = set()
            for attempt in range(400):  # the first frame waits for RTX's shaders (minutes on a busy host)
                rep.orchestrator.step(rt_subframes=a.subframes, delta_time=0.0, pause_timeline=True)
                for cname, (an, _rp) in annots.items():
                    d = an.get_data()
                    if attempt % 20 == 0:
                        print(f"[render]   {cname} attempt {attempt}: {type(d).__name__} {getattr(d, 'shape', None)}", flush=True)
                    if d is not None and getattr(d, "size", 0) and np.asarray(d)[..., :3].max() > 0:
                        Image.fromarray(np.asarray(d)[..., :3]).save(out / f"{tag}_{cname}.png")
                        saved.add(cname)
                if len(saved) == len(annots):
                    break
                for _ in range(5):
                    app.update()
            print(f"[render] {name} {tag}", flush=True)
        for an, rp in annots.values():
            try:
                an.detach()
                rp.destroy()
            except Exception:  # noqa: BLE001
                pass
    app.close()


if __name__ == "__main__":
    main()
