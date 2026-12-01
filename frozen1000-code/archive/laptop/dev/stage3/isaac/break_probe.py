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
        cases = [("on", 0.02), ("on", 0.06), ("on", 0.2), ("on", 1.0), ("on", 5.0), ("off", 0.002), ("break_torque_1e-4", 0.02)]
        for mode, torque in cases:
            stage = Usd.Stage.Open(str(out / manifest["stage"]))
            j = stage.GetPrimAtPath("/root/Mechanisms/bolt_screw/seated_0")
            if mode == "off":
                j.GetAttribute("physics:jointEnabled").Set(False)
            if mode.startswith("break_torque"):
                j.GetAttribute("physics:breakTorque").Set(1e-4)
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
                sim.apply_force_at_pos(sid, body, (0.0, f, 0.0), (p[0] + R, p[1], p[2]))
                sim.apply_force_at_pos(sid, body, (0.0, -f, 0.0), (p[0] - R, p[1], p[2]))
                sim.simulate(dt, t); sim.fetch_results(); t += dt
                y = yaw(); turn += (y - prev + math.pi) % (2 * math.pi) - math.pi; prev = y
                if k % 10 == 0:
                    physx.get_simulation_event_stream_v2().pump()
            physx.get_simulation_event_stream_v2().pump()
            res[f"{mode}_{torque}"] = {"turn_rad": turn, "break_events": len(events)}
            print(mode, torque, res[f"{mode}_{torque}"], flush=True)
            sub = None
            sim.detach_stage(); UsdUtils.StageCache.Get().Erase(stage)
    except Exception:
        import traceback; res["error"] = traceback.format_exc()
    print(json.dumps(res, indent=1), flush=True)
    app.close()


main()
