"""Stage 5: plugs, buttons and switches in the controller (unittest-style)."""

from __future__ import annotations

import copy
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rss_mechanisms import Controller, DescriptorError, parse  # noqa: E402
from rss_mechanisms.adapters import FakeAdapter  # noqa: E402
from rss_mechanisms.poses import pose  # noqa: E402

PORT, PLUG_B = "/root/Objects/laptop", "/root/Objects/charger"
PLUG_J = "/root/Mechanisms/usb/plugged_0"
PLUG = {
    "schema": "rss-mechanism/1", "name": "usb", "type": "plug", "bodies": [PORT, PLUG_B],
    "initial_state": "plugged",
    "states": {"plugged": {"joints": [PLUG_J]}, "unplugged": {"joints": []}},
    "break": {"force": 3.0, "torque": None, "from_state": "plugged", "to_state": "unplugged"},
    "triggers": {"plug": {"from_state": "unplugged", "to_state": "plugged", "pos_tol_m": 0.002, "rot_tol_rad": 0.05,
                          "release_pos_tol_m": 0.004}},
    "params": {"rel_pose": {"p": [0.156, 0.0, 0.0], "q": [0, 0, 0, 1]}, "insert_axis": [1.0, 0.0, 0.0]},
}

DEVICE, KEY, KEY_J = "/root/Static/printer", "/root/Objects/key", "/root/Mechanisms/power/joint"
BUTTON = {
    "schema": "rss-mechanism/1", "name": "power", "type": "button", "bodies": [DEVICE, KEY],
    "initial_state": "released", "states": {"released": {"joints": []}, "pressed": {"joints": []}}, "break": None,
    "triggers": {"press": {"from_state": "released", "to_state": "pressed", "depth_m": 0.0024},
                 "release": {"from_state": "pressed", "to_state": "released", "depth_m": 0.0012}},
    "params": {"rel_pose": {"p": [0.05, 0.0, 0.0535], "q": [0, 0, 0, 1]}, "axis": [0.0, 0.0, -1.0],
               "joint": [KEY_J], "latch": False, "travel_m": 0.004},
}

LEVER, LEVER_J = "/root/Objects/lever", "/root/Mechanisms/mains/joint"
SWITCH = {
    "schema": "rss-mechanism/1", "name": "mains", "type": "switch", "bodies": [DEVICE, LEVER],
    "initial_state": "off", "states": {"off": {"joints": []}, "on": {"joints": []}}, "break": None,
    "triggers": {"flip": {"from_state": "off", "to_state": "on", "centre_rad": 0.3, "hysteresis_rad": 0.06}},
    "params": {"rel_pose": {"p": [-0.05, 0.0, 0.061], "q": [0, 0, 0, 1]}, "axis": [0.0, 1.0, 0.0],
               "pivot": [-0.05, 0.0, 0.051], "off_rad": 0.0, "on_rad": 0.6, "joint": [LEVER_J],
               "isaac": {"target_off_rad": -0.15, "target_on_rad": 0.75}},
}

DEVICE_POSE = pose((0.0, 0.0, 0.05))


def key_at(depth):
    return pose((0.05, 0.0, 0.1035 - depth))


def lever_at(angle):
    return pose((-0.05, 0.0, 0.111), (0.0, math.sin(angle / 2), 0.0, math.cos(angle / 2)))


class TestParse(unittest.TestCase):
    def test_the_three_parse(self):
        self.assertEqual(parse(PLUG).triggers["plug"].release_pos_tol_m, 0.004)
        b = parse(BUTTON)
        self.assertEqual((b.device.rest, b.device.pushed, b.device.latch, b.device.joint), ("released", "pressed", False, (KEY_J,)))
        s = parse(SWITCH)
        self.assertEqual((s.device.off_rad, s.device.on_rad, s.device.targets), (0.0, 0.6, (-0.15, 0.75)))

    def test_it_refuses_bad_ones(self):
        bad = []
        x = copy.deepcopy(BUTTON); x["states"]["pressed"]["joints"] = [KEY_J]; bad.append(x)  # noqa: E702
        x = copy.deepcopy(BUTTON); x["break"] = {"force": 1.0, "from_state": "released", "to_state": "pressed"}; bad.append(x)  # noqa: E702
        x = copy.deepcopy(BUTTON); x["triggers"]["release"]["depth_m"] = 0.003; bad.append(x)  # noqa: E702
        x = copy.deepcopy(SWITCH); x["params"]["on_rad"] = -0.1; bad.append(x)  # noqa: E702
        x = copy.deepcopy(SWITCH); del x["triggers"]["flip"]; bad.append(x)  # noqa: E702
        x = copy.deepcopy(PLUG); x["triggers"] = {"snap": x["triggers"]["plug"]}; bad.append(x)  # noqa: E702
        x = copy.deepcopy(PLUG); x["params"]["insert_axis"] = [0, 0, 0]; bad.append(x)  # noqa: E702
        for d in bad:
            with self.assertRaises(DescriptorError):
                parse(d)


class TestPlug(unittest.TestCase):
    def test_pulled_out_and_reseated_only_lined_up(self):
        home = pose((0.156, 0.0, 0.0))
        ad = FakeAdapter(poses={PORT: pose((0, 0, 0)), PLUG_B: home}, enabled={PLUG_J: True})
        ctl = Controller([PLUG], ad)
        ctl.step()
        ad.break_joint(PLUG_J)
        ctl.step()
        self.assertEqual(ctl.state("usb"), "unplugged")
        self.assertFalse(ad.enabled[PLUG_J])
        ad.poses[PLUG_B] = pose((0.18, 0.0, 0.0))  # 24 mm out: armed
        ctl.step()
        ad.poses[PLUG_B] = pose((0.156, 0.0025, 0.0))  # home along the axis, 2.5 mm off it
        ctl.step()
        self.assertEqual(ctl.state("usb"), "unplugged")
        ad.poses[PLUG_B] = pose((0.1575, 0.001, 0.0))  # 1.5 mm short, lined up
        ctl.step()
        self.assertEqual(ctl.state("usb"), "plugged")
        self.assertTrue(ad.enabled[PLUG_J])
        self.assertEqual(ad.frames[PLUG_J][0], ((0.156, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0)))  # anchored home

    def test_without_an_axis_it_is_a_snap(self):
        d = copy.deepcopy(PLUG)
        del d["params"]["insert_axis"]
        ad = FakeAdapter(poses={PORT: pose((0, 0, 0)), PLUG_B: pose((0.156, 0.0, 0.0))}, enabled={PLUG_J: True})
        ctl = Controller([d], ad)
        ctl.step()
        ad.break_joint(PLUG_J)
        ctl.step()
        ad.poses[PLUG_B] = pose((0.18, 0.0, 0.0))
        ctl.step()
        ad.poses[PLUG_B] = pose((0.1585, 0.0, 0.0))  # 2.5 mm short: outside pos_tol
        ctl.step()
        self.assertEqual(ctl.state("usb"), "unplugged")
        ad.poses[PLUG_B] = pose((0.1575, 0.0, 0.0))
        ctl.step()
        self.assertEqual(ctl.state("usb"), "plugged")


class TestButton(unittest.TestCase):
    def run_depths(self, desc, depths):
        ad = FakeAdapter(poses={DEVICE: DEVICE_POSE, KEY: key_at(0.0)})
        ctl = Controller([desc], ad)
        seen = []
        for depth in depths:
            ad.poses[KEY] = key_at(depth)
            ctl.step()
            seen.append(ctl.state("power"))
        return ctl, ad, seen

    def test_momentary(self):
        ctl, ad, seen = self.run_depths(BUTTON, [0.0, 0.002, 0.0025, 0.004, 0.0015, 0.001, 0.0, 0.003])
        self.assertEqual(seen, ["released", "released", "pressed", "pressed", "pressed", "released", "released", "pressed"])
        self.assertEqual([(e["from_state"], e["to_state"]) for e in ctl.event_log()],
                         [("released", "pressed"), ("pressed", "released"), ("released", "pressed")])
        self.assertEqual(ad.targets, {})  # a button's joint is never touched
        self.assertEqual(ctl.machines["power"].presses, 2)

    def test_latching(self):
        d = copy.deepcopy(BUTTON)
        d["initial_state"] = "off"
        d["states"] = {"off": {"joints": []}, "on": {"joints": []}}
        d["triggers"] = {"toggle": {"from_state": "off", "to_state": "on", "depth_m": 0.0024, "rearm_depth_m": 0.0012}}
        d["params"]["latch"] = True
        _, _, seen = self.run_depths(d, [0.003, 0.0035, 0.0015, 0.003, 0.001, 0.003, 0.0])
        self.assertEqual(seen, ["on", "on", "on", "on", "on", "off", "off"])

    def test_set_state(self):
        ad = FakeAdapter(poses={DEVICE: DEVICE_POSE, KEY: key_at(0.0)})
        ctl = Controller([BUTTON], ad)
        ctl.step()
        ev = ctl.set_state("power", "pressed")
        self.assertEqual((ev.to_state, ctl.state("power")), ("pressed", "pressed"))
        ctl.step()  # it is not held down: it lets go
        self.assertEqual(ctl.state("power"), "released")


class TestSwitch(unittest.TestCase):
    def test_flips_with_hysteresis_and_sets_its_drive(self):
        ad = FakeAdapter(poses={DEVICE: DEVICE_POSE, LEVER: lever_at(0.0)})
        ctl = Controller([SWITCH], ad)
        ctl.step()
        self.assertEqual(ad.targets, {LEVER_J: -0.15})  # held at its off stop from the first tick
        seen = []
        for angle in (0.31, 0.37, 0.6, 0.27, 0.23, 0.0):
            ad.poses[LEVER] = lever_at(angle)
            ctl.step()
            seen.append((ctl.state("mains"), ad.targets[LEVER_J]))
        self.assertEqual(seen, [("off", -0.15), ("on", 0.75), ("on", 0.75), ("on", 0.75), ("off", -0.15), ("off", -0.15)])
        self.assertAlmostEqual(ctl.machines["mains"].q, 0.0)
        ctl.set_state("mains", "on")
        self.assertEqual((ctl.state("mains"), ad.targets[LEVER_J]), ("on", 0.75))

    def test_a_missing_lever_reads_nothing(self):
        ad = FakeAdapter(poses={DEVICE: DEVICE_POSE})
        ctl = Controller([SWITCH], ad)
        ctl.step()
        ctl.step()
        self.assertEqual(ctl.state("mains"), "off")


if __name__ == "__main__":
    unittest.main()
