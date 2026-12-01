"""Isaac-side positive control: the exported snap holds the lid in PhysX below its break force and breaks above it.

    <isaac python> isaac_pull.py <out_dir> [--gpu 0]

Pulls /root/Objects/lid upward with a constant force (PhysxForceAPI on the in-memory stage) for 0.5 s, from a
fresh attach each time: weld load 0.5x break_force + weight (must hold: lid within 2 mm of the case's mated pose)
and 1.5x break_force + weight (must break: lid more than 10 mm off). Writes isaac_pull.json.
"""

import argparse
import json
import math
import os
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--gpu", type=int, default=None)
    a = ap.parse_args()
    out = Path(a.out_dir).resolve()
    manifest = json.loads((out / "manifest.json").read_text())
    config = {"headless": True}
    if a.gpu is not None:
        os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
        os.environ["CUDA_VISIBLE_DEVICES"] = str(a.gpu)
        config.update(active_cuda_gpus=[0], physics_gpu=0, multi_gpu=False)
    from isaacsim import SimulationApp

    app = SimulationApp(config)
    report = {}
    try:
        from omni.physx import get_physx_interface, get_physx_simulation_interface
        from pxr import Usd, UsdUtils

        physx, sim = get_physx_interface(), get_physx_simulation_interface()
        snap = next(d for d in manifest["mechanisms"] if d["name"] == "lid_snap")
        case, lid = snap["bodies"]
        brk = float(snap["break"]["force"])
        hz = float(manifest.get("physics_hz") or 500)
        dt = 1.0 / hz
        for label, k in (("below", 0.5), ("above", 1.5)):
            stage = Usd.Stage.Open(str(out / manifest["stage"]))
            from pxr import UsdPhysics

            mass = UsdPhysics.MassAPI(stage.GetPrimAtPath(lid)).GetMassAttr().Get()
            force = k * brk + mass * 9.81
            # a constant world-frame force on the lid (PhysxForceAPI, on the in-memory stage only)
            from pxr import Gf, Sdf

            lp = stage.GetPrimAtPath(lid)
            lp.AddAppliedSchema("PhysxForceAPI")
            lp.CreateAttribute("physxForce:force", Sdf.ValueTypeNames.Vector3f).Set(Gf.Vec3f(0.0, 0.0, force))
            lp.CreateAttribute("physxForce:worldFrameEnabled", Sdf.ValueTypeNames.Bool).Set(True)
            lp.CreateAttribute("physxForce:forceEnabled", Sdf.ValueTypeNames.Bool).Set(True)
            lp.CreateAttribute("physxForce:mode", Sdf.ValueTypeNames.Token).Set("force")
            sid = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
            sim.attach_stage(sid)
            t = 0.0

            def rel():
                pa = physx.get_rigidbody_transformation(case)["position"]
                pb = physx.get_rigidbody_transformation(lid)["position"]
                return [pb[i] - pa[i] for i in range(3)]

            sim.simulate(dt, t)
            sim.fetch_results()
            t += dt
            r0 = rel()
            peak = 0.0
            for _ in range(int(0.5 * hz)):
                sim.simulate(dt, t)
                sim.fetch_results()
                t += dt
                peak = max(peak, math.dist(rel(), r0))
            moved = math.dist(rel(), r0)
            joint = stage.GetPrimAtPath(Sdf.Path(snap["states"]["snapped"]["joints"][0]))
            brk_attr = float(joint.GetAttribute("physics:breakForce").Get())
            sim.detach_stage()
            UsdUtils.StageCache.Get().Erase(stage)
            report[label] = {"joint_break_force_attr": brk_attr, "force_n": force, "weld_load_n": k * brk, "lid_moved_m": moved, "peak_m": peak}
        report["below_holds"] = report["below"]["lid_moved_m"] < 0.002
        report["above_breaks"] = report["above"]["lid_moved_m"] > 0.01
        report["ok"] = report["below_holds"] and report["above_breaks"]
    except Exception as exc:  # noqa: BLE001
        report.update(ok=False, error=f"{type(exc).__name__}: {exc}")
    (out / "isaac_pull.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)
    app.close()
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
