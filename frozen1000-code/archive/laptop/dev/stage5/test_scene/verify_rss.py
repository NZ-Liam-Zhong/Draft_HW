"""RSS-side checks of the stage-5 test scene: a printer's keys and mains lever, a charger in a laptop, a flex cable.

    python verify_rss.py [out.json] [--device cpu|cuda:0]     (prints and writes JSON; exit 1 on a failed check)

"Hands" are forces on the parts (``rigid_force`` hooks): a push on a key, a torque on the lever, and a
critically damped spring holding a plug's origin at a moving target, its orientation level and its weight carried.

1. rest 2 s: every mechanism in its initial state; the keys within 0.2 mm of their stops, the lever within
   0.02 rad of its stop, the plugs in their ports (within 1 mm);
2. the power key (latching): a push ramped 1 N/s presses it, toggling it off -> on at its press force (within
   10 %); let go it springs back out and stays on; pressed again it goes off;
3. the sleep key (momentary): held under twice its press force it is pressed, let go it is released;
4. the mains lever: a torque about its hinge ramped 0.02 N m/s flips it at its flip torque (within 10 %); let go it
   stays on at its far stop; a torque the other way flips it back;
5. the charger: drawn out of the laptop along its axis by a hand (300 N/m, its target drawn back 20 mm/s): unplugged once its
   weld carries the break force (the weld's peak read within 25 % of it); brought back lined up and pushed home it
   plugs in again; the laptop moved under 5 mm;
6. the flex cable: lifted off its board (unplugged), set back down on it (plugged);
7. a reset puts every one back.
"""

import argparse
import importlib.util
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def load_scene():
    spec = importlib.util.spec_from_file_location("stage5_scene", HERE / "scene.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.scene


class Hands:
    """Forces on bodies, held across control steps: a constant wrench, or a spring to a target (a hold)."""

    def __init__(self, sim):
        import warp as wp

        self.sim, self.wp = sim, wp
        n = int(sim.model.body_count)
        # per body: [mode, fx, fy, fz, tx, ty, tz, target x, y, z, k, c, weight, turn k, turn c]
        self.host = np.zeros((n, 15), dtype=np.float32)
        self.params = wp.zeros((n, 15), dtype=float, device=sim.model.device)

        @wp.kernel
        def apply(
            p: wp.array2d[float],
            body_q: wp.array[wp.transform],
            body_qd: wp.array[wp.spatial_vector],
            body_f: wp.array[wp.spatial_vector],
        ):
            b = wp.tid()
            mode = p[b, 0]
            if mode == 0.0:
                return
            f = wp.vec3(p[b, 1], p[b, 2], p[b, 3])
            t = wp.vec3(p[b, 4], p[b, 5], p[b, 6])
            if mode == 2.0:
                x = wp.transform_get_translation(body_q[b])
                v = wp.spatial_top(body_qd[b])
                f = f + p[b, 10] * (wp.vec3(p[b, 7], p[b, 8], p[b, 9]) - x) - p[b, 11] * v + wp.vec3(0.0, 0.0, p[b, 12])
                q = wp.transform_get_rotation(body_q[b])
                e = wp.vec3(-q[0], -q[1], -q[2]) * wp.sign(q[3])
                t = t + 2.0 * p[b, 13] * e - p[b, 14] * wp.spatial_bottom(body_qd[b])
            wp.atomic_add(body_f, b, wp.spatial_vector(f, t))

        def hook(state, dt):
            wp.launch(apply, n, inputs=[self.params, state.body_q, state.body_qd], outputs=[state.body_f],
                      device=sim.model.device)

        sim.pipeline.hooks.rigid_force.append(hook)
        sim.pipeline.invalidate_graph()

    def _upload(self):
        self.params.assign(self.host)

    def push(self, body, force=(0.0, 0.0, 0.0), torque=(0.0, 0.0, 0.0)):
        self.host[body, :7] = [1.0, *force, *torque]
        self._upload()

    def hold(self, body, target, stiffness=300.0):
        m = float(self.sim.model.body_mass.numpy()[body])
        inertia = float(np.linalg.eigvalsh(np.asarray(self.sim.model.body_inertia.numpy()[body], np.float64)).min())
        turn = 0.002
        self.host[body] = [2.0, 0, 0, 0, 0, 0, 0, *target, stiffness, 2.0 * math.sqrt(stiffness * m), m * 9.81,
                           turn, 2.0 * math.sqrt(turn * inertia)]
        self._upload()

    def off(self, body=None):
        if body is None:
            self.host[:] = 0.0
        else:
            self.host[body] = 0.0
        self._upload()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=str(HERE / "verify_rss.json"))
    ap.add_argument("--device", default=None)
    a = ap.parse_args()
    import robosimstudio as rss

    print("robosimstudio from", rss.__file__, flush=True)
    t0 = time.time()
    sim = load_scene().build(**({"device": a.device} if a.device else {}))
    out: dict = {"device": str(sim.model.device), "build_s": round(time.time() - t0, 1)}
    hz = int(sim.pipeline.control_hz)
    labels = list(sim.model.body_label)
    body = {n: labels.index(n) for n in ("power_key", "sleep_key", "mains_lever", "charger", "laptop", "flex_head")}
    mech = sim.mechanisms
    power, sleep, mains, usb, flex = (mech[n] for n in ("power", "sleep", "mains", "usb", "flex"))
    checks: dict = {}
    hands = Hands(sim)

    def q(name):
        return sim.pipeline.state_0.body_q.numpy()[body[name]].astype(np.float64)

    def run(steps, until=None):
        for _ in range(int(steps)):
            sim.run(1)
            if until is not None and until():
                return True
        return False

    # 1. rest
    sim.reset()
    laptop0 = q("laptop")[:3].copy()
    run(2 * hz)
    out["rest"] = {"states": mech.states(), "power_depth_m": power.q, "sleep_depth_m": sleep.q, "lever_rad": mains.q,
                   "usb_gap_m": usb.gap, "flex_gap_m": flex.gap}
    checks["rest_initial_states"] = mech.states() == {"power": "off", "sleep": "released", "mains": "off",
                                                     "usb": "plugged", "flex": "plugged"}
    checks["rest_keys_at_their_stops"] = abs(power.q) < 2e-4 and abs(sleep.q) < 2e-4
    checks["rest_lever_at_its_stop"] = abs(mains.q) < 0.02
    checks["rest_plugs_seated"] = usb.gap < 1e-3 and flex.gap < 1e-3

    # 2. the power key, latching
    pf = float(power.spec.actuation)
    weight = float(sim.model.body_mass.numpy()[body["power_key"]]) * 9.81
    toggled_at = None
    for k in range(int(8 * hz)):
        force = 1.0 + k / hz  # 1 N/s
        hands.push(body["power_key"], force=(0.0, 0.0, -force))
        sim.run(1)
        if power.state == "on":
            toggled_at = force
            break
    hands.off()
    run(hz)
    back_out = power.q
    hands.push(body["power_key"], force=(0.0, 0.0, -2.0 * pf))
    run(hz // 2)
    hands.off()
    run(hz)
    out["power"] = {"toggled_on_at_n": toggled_at, "press_force_n": pf, "out_after_let_go_m": back_out,
                    "state_after_second_press": power.state, "presses": power.presses,
                    "events": [list(e) for e in power.events]}
    checks["power_toggles_at_its_press_force"] = toggled_at is not None and abs((toggled_at + weight) / pf - 1.0) < 0.1
    checks["power_springs_back_and_stays_on"] = abs(back_out) < 3e-4
    checks["power_second_press_turns_it_off"] = power.state == "off" and power.presses == 2

    # 3. the sleep key, momentary
    hands.push(body["sleep_key"], force=(0.0, 0.0, -2.0 * float(sleep.spec.actuation)))
    run(hz // 2)
    held = (sleep.state, sleep.q)
    hands.off()
    run(hz // 2)
    out["sleep"] = {"held": held, "let_go": (sleep.state, sleep.q), "events": [list(e) for e in sleep.events]}
    checks["sleep_pressed_while_held_released_after"] = held[0] == "pressed" and sleep.state == "released"

    # 4. the mains lever
    ft = float(mains.spec.actuation)
    flipped_at = None
    for k in range(int(6 * hz)):
        torque = 0.5 * ft + 0.02 * k / hz
        hands.push(body["mains_lever"], torque=(0.0, torque, 0.0))
        sim.run(1)
        if mains.state == "on":
            flipped_at = torque
            break
    hands.off()
    run(hz)
    on_angle = mains.q
    stays_on = mains.state == "on"
    hands.push(body["mains_lever"], torque=(0.0, -1.5 * ft, 0.0))
    run(hz // 2, until=lambda: mains.state == "off")
    hands.off()
    run(hz)
    out["mains"] = {"flipped_on_at_nm": flipped_at, "flip_torque_nm": ft, "angle_after_let_go_rad": on_angle,
                    "state_after_back": mains.state, "angle_after_back_rad": mains.q,
                    "events": [list(e) for e in mains.events]}
    checks["mains_flips_at_its_torque"] = flipped_at is not None and abs(flipped_at / ft - 1.0) < 0.1
    checks["mains_stays_on_at_its_far_stop"] = stays_on and abs(on_angle - float(mains.spec.throw)) < 0.03
    checks["mains_flips_back"] = mains.state == "off" and abs(mains.q) < 0.03

    # 5. the charger
    home = q("charger")[:3].copy()
    for k in range(int(2 * hz)):  # the hand draws back 20 mm/s, to 30 mm out
        hands.hold(body["charger"], home + (min(0.03, 0.02 * k / hz), 0.0, 0.0))
        sim.run(1)
    unplugged, peak, gap_out = usb.state, usb.peak_force, usb.gap
    for target in ((0.006, 0.0, 0.0), (-0.001, 0.0, 0.0)):
        hands.hold(body["charger"], home + np.asarray(target))
        run(hz, until=lambda: usb.state == "plugged")
    hands.off()
    run(hz)
    laptop_moved = float(np.linalg.norm(q("laptop")[:3] - laptop0))
    out["usb"] = {"state_pulled": unplugged, "peak_force_n": peak, "break_force_n": usb.spec.break_force,
                  "gap_out_m": gap_out, "state_after_push_home": usb.state, "gap_after_m": usb.gap,
                  "laptop_moved_m": laptop_moved, "events": [list(e) for e in usb.events]}
    checks["usb_pulled_out_along_its_axis"] = unplugged == "unplugged" and gap_out > 0.02
    checks["usb_breaks_at_its_break_force"] = abs(peak / float(usb.spec.break_force) - 1.0) < 0.25
    checks["usb_pushed_home_plugs_in"] = usb.state == "plugged" and usb.snaps == 1
    checks["usb_laptop_held_by_its_weight"] = laptop_moved < 0.005

    # 6. the flex cable
    home = q("flex_head")[:3].copy()
    for k in range(int(hz)):  # lifted 20 mm/s, to 15 mm up
        hands.hold(body["flex_head"], home + (0.0, 0.0, min(0.015, 0.02 * k / hz)), stiffness=150.0)
        sim.run(1)
    lifted = flex.state
    hands.hold(body["flex_head"], home + (0.0, 0.0, -0.001), stiffness=150.0)
    run(hz, until=lambda: flex.state == "plugged")
    hands.off()
    run(hz)
    out["flex"] = {"state_lifted": lifted, "state_set_back": flex.state, "gap_m": flex.gap,
                   "events": [list(e) for e in flex.events]}
    checks["flex_lifted_off_and_set_back"] = lifted == "unplugged" and flex.state == "plugged"

    # 7. reset
    sim.reset()
    sim.run(2)
    out["after_reset"] = mech.states()
    checks["reset_puts_every_one_back"] = mech.states() == {"power": "off", "sleep": "released", "mains": "off",
                                                           "usb": "plugged", "flex": "plugged"}
    out["report"] = mech.report()
    out["checks"] = checks
    out["ok"] = all(checks.values())
    out["wall_s"] = round(time.time() - t0, 1)
    Path(a.out).write_text(json.dumps(out, indent=2, default=float))
    print(json.dumps({k: v for k, v in out.items() if k != "report"}, indent=2, default=float), flush=True)
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
