"""Does PhysX break the exported seated FixedJoint on torque? Apply a torque couple to the bolt, read yaw + events."""
import json, math, os, sys
from pathlib import Path


def main():
    out = Path(sys.argv[1]); gpu = 0
    os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
    from isaacsim import SimulationApp
    app = SimulationApp({"headless": True, "active_cuda_gpus": [0], "physics_gpu": 0, "multi_gpu": False})
    res = {}
    try:
        from omni.physx import get_physx_interface, get_physx_simulation_interface
        from omni.physx.bindings._physx import SimulationEvent
        from pxr import PhysicsSchemaTools, Usd, UsdUtils
        physx, sim = get_physx_interface(), get_physx_simulation_interface()
        manifest = json.loads((out / "manifest.json").read_text())
        bolt = "/root/Objects/bolt"
        cases = [(f"kin_bt0.05_maxw", t) for t in (0.03, 0.045, 0.055, 0.07, 0.1)]
        cases += [(f"free_bt0.05_maxw", t) for t in (0.045, 0.055, 0.07)]
        for mode, torque in cases:
            stage = Usd.Stage.Open(str(out / manifest["stage"]))
            j = stage.GetPrimAtPath("/root/Mechanisms/bolt_screw/seated_0")
            from pxr import Gf, Sdf
            bp = stage.GetPrimAtPath(bolt)
            if "maxw" in mode:
                bp.CreateAttribute("physxRigidBody:maxAngularVelocity", Sdf.ValueTypeNames.Float).Set(1.0e7)
            if mode.startswith("kin") or mode.startswith("free"):
                if mode.startswith("kin"):
                    stage.GetPrimAtPath("/root/Objects/block").GetAttribute("physics:kinematicEnabled").Set(True)
                if "_bt" in mode:
                    j.GetAttribute("physics:breakTorque").Set(float(mode.split("_bt")[1].split("_")[0]))
                else:
                    j.GetAttribute("physics:breakTorque").Set(float("inf"))
                if "_bf" in mode:
                    j.CreateAttribute("physics:breakForce", Sdf.ValueTypeNames.Float).Set(1.0)
            if mode == "on_forceapi":
                bp.AddAppliedSchema("PhysxForceAPI")
                bp.CreateAttribute("physxForce:torque", Sdf.ValueTypeNames.Vector3f).Set(Gf.Vec3f(0, 0, torque))
                bp.CreateAttribute("physxForce:worldFrameEnabled", Sdf.ValueTypeNames.Bool).Set(True)
                bp.CreateAttribute("physxForce:forceEnabled", Sdf.ValueTypeNames.Bool).Set(True)
                bp.CreateAttribute("physxForce:mode", Sdf.ValueTypeNames.Token).Set("force")
            if mode == "on_nosleep":
                for path in (bolt, "/root/Objects/block"):
                    pr = stage.GetPrimAtPath(path)
                    pr.CreateAttribute("physxRigidBody:sleepThreshold", Sdf.ValueTypeNames.Float).Set(0.0)
            if mode == "on_block_kinematic":
                stage.GetPrimAtPath("/root/Objects/block").GetAttribute("physics:kinematicEnabled").Set(True)
            if mode == "on_no_slide":
                stage.GetPrimAtPath("/root/Mechanisms/bolt_screw/threaded_slide").GetAttribute("physics:jointEnabled").Set(False)
            if mode == "on_no_carrier":
                stage.RemovePrim("/root/Mechanisms/bolt_screw/threaded_gear")
                stage.RemovePrim("/root/Mechanisms/bolt_screw/threaded_turn")
                stage.RemovePrim("/root/Mechanisms/bolt_screw/threaded_slide")
                stage.RemovePrim("/root/Mechanisms/bolt_screw/carrier")
            sid = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
            events = []
            sub = physx.get_simulation_event_stream_v2().create_subscription_to_pop(
                lambda e: events.append(int(e.type)) if int(e.type) == int(SimulationEvent.JOINT_BREAK) else None)
            sim.attach_stage(sid)
            body = PhysicsSchemaTools.sdfPathToInt(bolt)
            t, dt, R = 0.0, 0.002, 0.01
            def yaw():
                q = physx.get_rigidbody_transformation(bolt)["rotation"]
                x, y, z, w = q
                return math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
            y0 = yaw(); turn = 0.0; prev = y0
            for k in range(250):
                p = physx.get_rigidbody_transformation(bolt)["position"]
                f = torque / (2 * R)
                if "lift" in mode:
                    lift = float(mode.split("lift")[1][:-1])
                    sim.apply_force_at_pos(sid, body, (0.0, 0.0, lift), tuple(p))
                elif mode != "on_forceapi":
                    sim.apply_force_at_pos(sid, body, (0.0, f, 0.0), (p[0] + R, p[1], p[2]))
                    sim.apply_force_at_pos(sid, body, (0.0, -f, 0.0), (p[0] - R, p[1], p[2]))
                sim.simulate(dt, t); sim.fetch_results(); t += dt
                y = yaw(); turn += (y - prev + math.pi) % (2 * math.pi) - math.pi; prev = y
                if k % 10 == 0:
                    physx.get_simulation_event_stream_v2().pump()
            physx.get_simulation_event_stream_v2().pump()
            pz = physx.get_rigidbody_transformation(bolt)["position"][2]
            res[f"{mode}_{torque}"] = {"break_events": len(events), "turn_rad": round(turn, 4), "bolt_z": round(pz, 4)}
            print("CASE", mode, torque, res[f"{mode}_{torque}"], flush=True)
            sub = None
            sim.detach_stage(); UsdUtils.StageCache.Get().Erase(stage)
    except Exception:
        import traceback; res["error"] = traceback.format_exc()
    print(json.dumps(res, indent=1), flush=True)
    app.close()


main()
