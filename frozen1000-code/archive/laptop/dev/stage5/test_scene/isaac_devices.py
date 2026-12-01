"""Isaac-side check of the exported keys, lever and plugs: PhysX's joints and drives, and the rss_mechanisms
controller, end to end.

    OMNI_KIT_ACCEPT_EULA=YES PYTHONPATH=<dir with rss_mechanisms> <isaac python> isaac_devices.py <out_dir> [--gpu 0]

The exported stage (scene.usda) is attached to PhysX and stepped at the manifest's rate; ``rss_mechanisms.Controller``
with the ``IsaacAdapter`` ticks every 8 steps, as an evaluation loop would. Forces stand in for a hand:

1. rest 1 s: every mechanism in its initial state, the keys within 0.3 mm of their stops, the lever within 0.03 rad
   of its stop, the plugs' joints on and their parts within 1 mm of home;
2. the power key (latching): a push ramped 1 N/s toggles it off -> on (at its press force, within 25 %); let go it
   springs back out (within 0.3 mm) and stays on; pressed again it goes off;
3. the sleep key (momentary): held under twice its press force it is pressed, let go it is released;
4. the mains lever: a torque about its hinge (a force couple) ramped 0.02 N m/s flips it off -> on (within 25 % of
   its flip torque) and the controller retargets its drive; let go it stays on at its far stop (within 0.05 rad);
   a torque the other way flips it back off;
5. the charger: pinched (a capped PD at three points) and drawn out along +x 20 mm/s: PhysX breaks its joint
   (breakForce) and the controller goes plugged -> unplugged; drawn back lined up and pushed home it is plugged
   again (the joint re-anchored at home) and holds 1 s hands off;
6. the flex cable: lifted off its board (unplugged), set back (plugged).

Writes isaac_devices.json; exit 1 on a failed check.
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
    report: dict = {}
    checks: dict = {}
    try:
        from omni.physx import get_physx_simulation_interface
        from pxr import PhysicsSchemaTools, Usd, UsdPhysics, UsdUtils
        from rss_mechanisms import Controller
        from rss_mechanisms.adapters.isaac import IsaacAdapter
        from rss_mechanisms.poses import compose, q_rotate

        sim = get_physx_simulation_interface()
        desc = {d["name"]: d for d in manifest["mechanisms"]}
        report["mechanisms"] = {n: d["type"] for n, d in desc.items()}
        stage = Usd.Stage.Open(str(out / manifest["stage"]))
        sid = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
        sim.attach_stage(sid)
        hz = float(manifest.get("physics_hz") or 500)
        dt = 1.0 / hz
        clock = {"t": 0.0}
        adapter = IsaacAdapter(stage, time_fn=lambda: clock["t"])
        log: list = []
        ctl = Controller.from_stage(stage, adapter, on_event=lambda e: log.append(e.to_dict()))
        part = {n: d["bodies"][1] for n, d in desc.items()}
        ints = {p: PhysicsSchemaTools.sdfPathToInt(p) for p in part.values()}
        mass = {p: float(UsdPhysics.MassAPI(stage.GetPrimAtPath(p)).GetMassAttr().Get() or 0.0) for p in part.values()}
        hands: dict = {}
        prev: dict = {}
        GRIP = ((0.004, 0.003, 0.0), (0.004, -0.003, 0.0), (-0.004, 0.0, 0.0))

        def apply_load():
            for path, h in hands.items():
                now = adapter.body_pose(path)
                if "target" in h:
                    for i, local in enumerate(GRIP):
                        x = compose(now, (local, (0.0, 0.0, 0.0, 1.0)))[0]
                        want = compose(h["target"], (local, (0.0, 0.0, 0.0, 1.0)))[0]
                        key = (path, i)
                        v = [(x[j] - prev.get(key, x)[j]) / dt for j in range(3)]
                        prev[key] = x
                        kp = h["kp"] / len(GRIP)
                        kd = 2.0 * math.sqrt(kp * mass[path] / len(GRIP))
                        f = [kp * (want[j] - x[j]) - kd * v[j] for j in range(3)]
                        f[2] += mass[path] * 9.81 / len(GRIP)  # its weight carried
                        n = math.sqrt(sum(c * c for c in f))
                        if n > h["cap"]:
                            f = [c * h["cap"] / n for c in f]
                        sim.apply_force_at_pos(sid, ints[path], tuple(f), tuple(x))
                    continue
                c = now[0]
                if any(h.get("force", (0, 0, 0))):
                    sim.apply_force_at_pos(sid, ints[path], tuple(h["force"]), tuple(c))
                tau = h.get("torque")
                if tau is not None:
                    # a couple: +-F along v at +-r along u, u and v orthonormal to the torque's axis
                    mag = math.sqrt(sum(t * t for t in tau))
                    if mag > 0.0:
                        n_ = [t / mag for t in tau]
                        u = [1.0, 0.0, 0.0] if abs(n_[0]) < 0.9 else [0.0, 1.0, 0.0]
                        d = sum(u[i] * n_[i] for i in range(3))
                        u = [u[i] - d * n_[i] for i in range(3)]
                        un = math.sqrt(sum(x_ * x_ for x_ in u))
                        u = [x_ / un for x_ in u]
                        v = [n_[1] * u[2] - n_[2] * u[1], n_[2] * u[0] - n_[0] * u[2], n_[0] * u[1] - n_[1] * u[0]]
                        r = 0.005
                        f = mag / (2.0 * r)
                        for s in (1.0, -1.0):
                            p = tuple(c[i] + s * r * u[i] for i in range(3))
                            sim.apply_force_at_pos(sid, ints[path], tuple(s * f * v[i] for i in range(3)), p)

        state = {"step": 0}

        def step(n=1):
            for _ in range(int(n)):
                apply_load()
                sim.simulate(dt, clock["t"])
                sim.fetch_results()
                clock["t"] += dt
                state["step"] += 1
                if state["step"] % 8 == 0:
                    ctl.step()

        m = ctl.machines

        def q(name):
            return float(m[name].q)

        def gap(name):
            e = m[name].last_error
            return None if e is None else float(e[0])

        # 1. rest
        step(8)
        step(int(hz))
        report["rest"] = {"states": ctl.states(), "power_depth_m": q("power"), "sleep_depth_m": q("sleep"),
                          "lever_rad": q("mains"), "usb_gap_m": gap("usb"), "flex_gap_m": gap("flex"),
                          "usb_joints_on": ctl.enabled_joints("usb"), "flex_joints_on": ctl.enabled_joints("flex")}
        checks["rest_initial_states"] = ctl.states() == {"power": "off", "sleep": "released", "mains": "off",
                                                        "usb": "plugged", "flex": "plugged"}
        checks["rest_keys_at_their_stops"] = abs(q("power")) < 3e-4 and abs(q("sleep")) < 3e-4
        checks["rest_lever_at_its_stop"] = abs(q("mains")) < 0.03
        checks["rest_plugs_held"] = (len(ctl.enabled_joints("usb")) == 1 and len(ctl.enabled_joints("flex")) == 1
                                     and (gap("usb") or 0.0) < 1e-3 and (gap("flex") or 0.0) < 1e-3)

        # 2. power key
        pf = float(desc["power"]["params"]["press_force_n"])
        key = part["power"]
        toggled = None
        for k in range(int(8 * hz / 8)):
            f = 1.0 + k * 8 / hz
            hands.clear()
            hands[key] = {"force": (0.0, 0.0, -f)}
            step(8)
            if ctl.state("power") == "on":
                toggled = f
                break
        hands.clear()
        step(int(hz))
        back_out = q("power")
        stays_on = ctl.state("power")
        hands[key] = {"force": (0.0, 0.0, -2.0 * pf)}
        step(int(hz / 2))
        hands.clear()
        step(int(hz))
        report["power"] = {"toggled_on_at_n": toggled, "press_force_n": pf, "depth_after_let_go_m": back_out,
                           "state_after_let_go": stays_on, "state_after_second_press": ctl.state("power"),
                           "presses": m["power"].presses}
        checks["power_toggles_near_its_press_force"] = toggled is not None and abs(toggled / pf - 1.0) < 0.25
        checks["power_springs_back_and_stays_on"] = abs(back_out) < 3e-4 and stays_on == "on"
        checks["power_second_press_turns_it_off"] = ctl.state("power") == "off"

        # 3. sleep key
        sp = float(desc["sleep"]["params"]["press_force_n"])
        hands[part["sleep"]] = {"force": (0.0, 0.0, -2.0 * sp)}
        step(int(hz / 2))
        held = ctl.state("sleep")
        hands.clear()
        step(int(hz / 2))
        report["sleep"] = {"held": held, "let_go": ctl.state("sleep"), "depth_let_go_m": q("sleep")}
        checks["sleep_pressed_while_held_released_after"] = held == "pressed" and ctl.state("sleep") == "released"

        # 4. mains lever: torque about its hinge (the axis in the device's frame; the device is static and level)
        ft = float(desc["mains"]["params"]["flip_torque_nm"])
        axis = desc["mains"]["params"]["axis"]
        dev = adapter.body_pose(desc["mains"]["bodies"][0]) or ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0))
        axis_w = q_rotate(dev[1], axis)
        lever = part["mains"]
        joint = desc["mains"]["params"]["joint"][0]
        drive = UsdPhysics.DriveAPI.Get(stage.GetPrimAtPath(joint), "angular")
        target_off = drive.GetTargetPositionAttr().Get()
        flipped = None
        for k in range(int(6 * hz / 8)):
            t = 0.5 * ft + 0.02 * k * 8 / hz
            hands.clear()
            hands[lever] = {"torque": tuple(t * c for c in axis_w)}
            step(8)
            if ctl.state("mains") == "on":
                flipped = t
                break
        target_on = drive.GetTargetPositionAttr().Get()
        hands.clear()
        step(int(hz))
        on_angle, on_state = q("mains"), ctl.state("mains")
        throw = float(desc["mains"]["params"]["throw_rad"])
        for _ in range(int(hz / 8)):
            hands[lever] = {"torque": tuple(-1.5 * ft * c for c in axis_w)}
            step(8)
            if ctl.state("mains") == "off":
                break
        hands.clear()
        step(int(hz))
        report["mains"] = {"flipped_on_at_nm": flipped, "flip_torque_nm": ft, "drive_target_deg_off_then_on":
                           [target_off, target_on], "angle_after_let_go_rad": on_angle, "state_after_let_go": on_state,
                           "state_after_back": ctl.state("mains"), "angle_after_back_rad": q("mains"),
                           "flips": m["mains"].flips}
        checks["mains_flips_near_its_torque"] = flipped is not None and abs(flipped / ft - 1.0) < 0.25
        checks["mains_drive_retargeted"] = target_off is not None and target_on is not None and target_on > target_off
        checks["mains_stays_on_at_its_far_stop"] = on_state == "on" and abs(on_angle - throw) < 0.05
        checks["mains_flips_back"] = ctl.state("mains") == "off" and abs(q("mains")) < 0.05

        # 5. charger
        plug = part["usb"]
        home = adapter.body_pose(plug)
        broke_at = None
        prev.clear()
        for k in range(int(2 * hz / 8)):
            x = min(0.03, 0.02 * k * 8 / hz)
            hands.clear()
            hands[plug] = {"target": ((home[0][0] + x, home[0][1], home[0][2]), home[1]), "kp": 300.0, "cap": 12.0}
            step(8)
            if broke_at is None and ctl.state("usb") == "unplugged":
                broke_at = x
        pulled, gap_out, armed = ctl.state("usb"), gap("usb"), m["usb"].armed
        path = [0.03, 0.006, -0.001]
        for x0, x1 in zip(path, path[1:]):
            n = max(1, int(abs(x1 - x0) / 0.02 * hz / 8))
            for k in range(1, n + 1):
                x = x0 + (x1 - x0) * k / n
                hands[plug] = {"target": ((home[0][0] + x, home[0][1], home[0][2]), home[1]), "kp": 300.0, "cap": 12.0}
                step(8)
        hands.clear()
        step(int(hz))
        report["usb"] = {"state_pulled": pulled, "hand_out_at_break_m": broke_at, "gap_out_m": gap_out,
                         "armed": armed, "state_after_push_home": ctl.state("usb"), "gap_after_m": gap("usb"),
                         "joints_on": ctl.enabled_joints("usb"), "break_sources": dict(adapter.break_source)}
        checks["usb_pulled_out_unplugs"] = pulled == "unplugged" and (gap_out or 0.0) > 0.02 and armed
        checks["usb_pushed_home_plugs_in_and_holds"] = (ctl.state("usb") == "plugged"
                                                        and len(ctl.enabled_joints("usb")) == 1
                                                        and (gap("usb") or 1.0) < 1e-3)

        # 6. flex
        flex = part["flex"]
        home = adapter.body_pose(flex)
        prev.clear()
        for k in range(int(hz / 8)):
            z = min(0.015, 0.02 * k * 8 / hz)
            hands.clear()
            hands[flex] = {"target": ((home[0][0], home[0][1], home[0][2] + z), home[1]), "kp": 150.0, "cap": 5.0}
            step(8)
        lifted = ctl.state("flex")
        for k in range(1, int(hz / 8) + 1):
            z = max(-0.001, 0.015 - 0.02 * k * 8 / hz)
            hands[flex] = {"target": ((home[0][0], home[0][1], home[0][2] + z), home[1]), "kp": 150.0, "cap": 5.0}
            step(8)
            if ctl.state("flex") == "plugged":
                break
        hands.clear()
        step(int(hz))
        report["flex"] = {"state_lifted": lifted, "state_set_back": ctl.state("flex"), "gap_m": gap("flex")}
        checks["flex_lifted_off_and_set_back"] = lifted == "unplugged" and ctl.state("flex") == "plugged"

        report["events"] = log
        sim.detach_stage()
    except Exception as exc:  # noqa: BLE001 - the report is the product
        import traceback

        report["error"] = f"{type(exc).__name__}: {exc}"
        report["traceback"] = traceback.format_exc()
    report["checks"] = checks
    report["ok"] = bool(checks) and all(checks.values()) and "error" not in report
    (out / "isaac_devices.json").write_text(json.dumps(report, indent=2, default=float))
    print(json.dumps(report, indent=2, default=float), flush=True)
    app.close()
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
