"""Unit tests (unittest-style so both ``python3 -m pytest`` and ``python3 -m unittest`` run them)."""

from __future__ import annotations

import copy
import json
import math
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rss_mechanisms import Controller, DescriptorError, load_from_manifest, parse  # noqa: E402
from rss_mechanisms.adapters import Adapter, FakeAdapter  # noqa: E402
from rss_mechanisms.machine import make  # noqa: E402
from rss_mechanisms.poses import compose, pose  # noqa: E402

A, B = "/root/Objects/case/body", "/root/Objects/lid/body"
MATED = {"p": [0.0, 0.0, 0.05], "q": [0.0, 0.0, 0.0, 1.0]}

SNAP = {
    "schema": "rss-mechanism/1",
    "name": "lid_snap",
    "type": "snap",
    "bodies": [A, B],
    "initial_state": "snapped",
    "states": {
        "snapped": {"joints": ["/root/Mechanisms/lid_snap/snapped_0"]},
        "separate": {"joints": []},
    },
    "break": {"force": 25.0, "torque": None, "from_state": "snapped", "to_state": "separate"},
    "triggers": {"snap": {"from_state": "separate", "to_state": "snapped",
                          "pos_tol_m": 0.002, "rot_tol_rad": 0.05, "release_pos_tol_m": 0.004}},
    "params": {"rel_pose": MATED},
}

JOIN = {
    "schema": "rss-mechanism/1",
    "name": "glue",
    "type": "join",
    "bodies": ["/root/Objects/x/body", "/root/Objects/y/body"],
    "initial_state": "joined",
    "states": {"joined": {"joints": ["/root/Mechanisms/glue/joined_0", "/root/Mechanisms/glue/joined_1"]},
               "broken": {"joints": []}},
    "break": {"force": 100.0, "torque": 5.0, "from_state": "joined", "to_state": "broken"},
    "triggers": {},
    "params": {},
}

SNAP_J = "/root/Mechanisms/lid_snap/snapped_0"


def at(z, angle=0.0):
    """World pose of the lid at height z above the case, rotated ``angle`` about z."""
    return pose((0.0, 0.0, z), (0.0, 0.0, math.sin(angle / 2), math.cos(angle / 2)))


def snap_setup():
    ad = FakeAdapter(poses={A: pose((0, 0, 0)), B: at(0.05)}, enabled={SNAP_J: True})
    ctl = Controller([SNAP], ad)
    return ad, ctl


class TestDescriptor(unittest.TestCase):
    def test_parse_example(self):
        d = parse(json.dumps(SNAP))
        self.assertEqual(d.type, "snap")
        self.assertEqual(d.bodies, (A, B))
        self.assertEqual(d.joints("snapped"), (SNAP_J,))
        self.assertEqual(d.break_.force, 25.0)
        self.assertIsNone(d.break_.torque)
        self.assertEqual(d.triggers["snap"].release_pos_tol_m, 0.004)
        self.assertEqual(d.rel_pose, ((0.0, 0.0, 0.05), (0.0, 0.0, 0.0, 1.0)))

    def test_release_tol_defaults(self):
        s = copy.deepcopy(SNAP)
        del s["triggers"]["snap"]["release_pos_tol_m"]
        self.assertAlmostEqual(parse(s).triggers["snap"].release_pos_tol_m, 0.004)

    def bad(self, mutate, needle):
        s = copy.deepcopy(SNAP)
        mutate(s)
        with self.assertRaises(DescriptorError) as cm:
            parse(s)
        self.assertIn(needle, str(cm.exception))
        self.assertIn("lid_snap", str(cm.exception))

    def test_errors(self):
        self.bad(lambda s: s.update(schema="rss-mechanism/2"), "schema")
        self.bad(lambda s: s.update(type="hinge"), "type")
        self.bad(lambda s: s.update(bodies=[A]), "bodies")
        self.bad(lambda s: s.update(bodies=[A, A]), "differ")
        self.bad(lambda s: s.update(initial_state="nope"), "initial_state")
        self.bad(lambda s: s["break"].update(to_state="gone"), "break.to_state")
        self.bad(lambda s: s["break"].update(force=-1), "break.force")
        self.bad(lambda s: s["break"].update(force="25"), "break.force")
        self.bad(lambda s: s["params"].pop("rel_pose"), "rel_pose")
        self.bad(lambda s: s["params"].update(rel_pose={"p": [0, 0], "q": [0, 0, 0, 1]}), "rel_pose")
        self.bad(lambda s: s["params"].update(rel_pose={"p": [0, 0, 0], "q": [0, 0, 0, 0]}), "rel_pose")
        self.bad(lambda s: s.pop("triggers"), "triggers.snap")
        self.bad(lambda s: s["triggers"]["snap"].update(release_pos_tol_m=0.001), "release_pos_tol_m")
        self.bad(lambda s: s["states"]["separate"].update(joints=[SNAP_J]), "listed in states")
        with self.assertRaises(DescriptorError):
            parse("{not json")
        with self.assertRaises(DescriptorError):
            parse({"schema": "rss-mechanism/1"})

    def test_join_rules(self):
        d = parse(JOIN)
        self.assertEqual(d.type, "join")
        j = copy.deepcopy(JOIN)
        j["triggers"] = copy.deepcopy(SNAP["triggers"])
        j["triggers"]["snap"] = dict(j["triggers"]["snap"], from_state="broken", to_state="joined")
        with self.assertRaises(DescriptorError):
            parse(j)
        j = copy.deepcopy(JOIN)
        j["break"] = None  # unbreakable
        self.assertIsNone(parse(j).break_)

    def test_unknown_keys_tolerated(self):
        s = copy.deepcopy(SNAP)
        s["future_field"] = 1
        s["params"]["axis"] = [0, 0, 1]
        self.assertEqual(parse(s).params["axis"], [0, 0, 1])

    def test_manifest_and_duplicates(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "manifest.json")
            with open(p, "w") as f:
                json.dump({"stage": "scene.usda", "mechanisms": [SNAP, JOIN]}, f)
            ds = load_from_manifest(td)
            self.assertEqual([d.name for d in ds], ["lid_snap", "glue"])
            with open(p, "w") as f:
                json.dump({"stage": "scene.usda"}, f)
            self.assertEqual(load_from_manifest(p), [])
            with open(p, "w") as f:
                json.dump({"mechanisms": [SNAP, SNAP]}, f)
            with self.assertRaises(DescriptorError):
                load_from_manifest(p)

    def test_a_join_shaped_screw_or_seal_refused(self):
        s = copy.deepcopy(JOIN)
        s["type"] = "screw"
        s["params"] = {"axis": [0, 0, 1], "pitch_m": 0.001, "thread_len_m": 0.01}
        with self.assertRaises(DescriptorError):  # a screw has seated/threaded/loose and its triggers
            parse(s)
        s["type"] = "seal"
        with self.assertRaises(DescriptorError):  # a seal has closed/open, its points and triggers.close
            parse(s)


class TestJoin(unittest.TestCase):
    def test_break_no_rejoin(self):
        x, y = JOIN["bodies"]
        j0, j1 = JOIN["states"]["joined"]["joints"]
        ad = FakeAdapter(poses={x: pose((0, 0, 0)), y: pose((0.1, 0, 0))}, enabled={j0: True, j1: True})
        ctl = Controller([JOIN], ad)
        ctl.step()
        self.assertEqual(ctl.state("glue"), "joined")
        self.assertEqual(ad.enabled_joints(), {j0, j1})
        self.assertFalse([c for c in ad.calls if c[0] == "frames"])  # initial: authored frames kept
        ad.advance(1.0)
        ad.break_joint(j1)
        ev = ctl.step()
        self.assertEqual(ctl.state("glue"), "broken")
        self.assertEqual(len(ev), 1)
        self.assertIn(j1, ev[0].why)
        self.assertEqual(ad.enabled, {j0: False, j1: False})  # the unbroken partner is released too
        # bring the parts back exactly: a join never re-forms
        for _ in range(5):
            ctl.step()
        self.assertEqual(ctl.state("glue"), "broken")
        self.assertEqual(len(ctl.events), 1)

    def test_unbreakable(self):
        j = copy.deepcopy(JOIN)
        j["break"] = None
        x, y = j["bodies"]
        ad = FakeAdapter(poses={x: pose((0, 0, 0)), y: pose((0.1, 0, 0))})
        ctl = Controller([j], ad)
        ctl.step()
        ad.broken.add(j["states"]["joined"]["joints"][0])
        ctl.step()
        self.assertEqual(ctl.state("glue"), "joined")


class TestSnap(unittest.TestCase):
    def test_break_then_resnap_with_hysteresis(self):
        ad, ctl = snap_setup()
        ctl.step()
        self.assertEqual(ctl.state("lid_snap"), "snapped")
        ad.advance(1.0)
        ad.break_joint(SNAP_J)
        ev = ctl.step()
        self.assertEqual((ev[0].from_state, ev[0].to_state), ("snapped", "separate"))
        self.assertFalse(ad.enabled[SNAP_J])
        # Still at the mated pose right after the break: must NOT snap back (not armed).
        for _ in range(3):
            ctl.step()
        self.assertEqual(ctl.state("lid_snap"), "separate")
        # Moves away, but only to 3 mm (< release 4 mm): still not armed; back within tol: no snap.
        ad.poses[B] = at(0.053)
        ctl.step()
        ad.poses[B] = at(0.0505)
        ctl.step()
        self.assertEqual(ctl.state("lid_snap"), "separate")
        # Leaves past release_pos_tol: armed.
        ad.poses[B] = at(0.06)
        ctl.step()
        self.assertEqual(ctl.state("lid_snap"), "separate")
        # Back near (2.5 mm): outside pos_tol, no snap.
        ad.poses[B] = at(0.0525)
        ctl.step()
        self.assertEqual(ctl.state("lid_snap"), "separate")
        # Within pos tol but rotated too much: no snap.
        ad.poses[B] = at(0.0505, angle=0.1)
        ctl.step()
        self.assertEqual(ctl.state("lid_snap"), "separate")
        # Within both tolerances: snaps, anchored at the mated pose (not the current one).
        ad.advance(1.0)
        ad.poses[B] = at(0.0515, angle=0.02)
        ev = ctl.step()
        self.assertEqual(ctl.state("lid_snap"), "snapped")
        self.assertEqual((ev[0].from_state, ev[0].to_state), ("separate", "snapped"))
        self.assertIn("within tolerance", ev[0].why)
        self.assertTrue(ad.enabled[SNAP_J])
        rel, bodies = ad.frames[SNAP_J]
        self.assertEqual(bodies, (A, B))
        self.assertEqual(rel, ((0.0, 0.0, 0.05), (0.0, 0.0, 0.0, 1.0)))
        # frames written before the enable
        idx_f = max(i for i, c in enumerate(ad.calls) if c[0] == "frames")
        idx_e = max(i for i, c in enumerate(ad.calls) if c == ("enable", SNAP_J, True))
        self.assertLess(idx_f, idx_e)
        # And it can break again.
        ad.break_joint(SNAP_J)
        ctl.step()
        self.assertEqual(ctl.state("lid_snap"), "separate")
        self.assertEqual([(e.from_state, e.to_state) for e in ctl.events],
                         [("snapped", "separate"), ("separate", "snapped"), ("snapped", "separate")])

    def test_mated_pose_in_a_frame(self):
        # Body a rotated 90 deg about z and moved: the mated pose is relative, so it still snaps.
        rot = pose((1.0, 2.0, 0.3), (0.0, 0.0, math.sin(math.pi / 4), math.cos(math.pi / 4)))
        s = copy.deepcopy(SNAP)
        s["initial_state"] = "separate"
        ad = FakeAdapter(poses={A: rot, B: compose(rot, pose((0.0, 0.0, 0.2)))}, enabled={SNAP_J: True})
        ctl = Controller([s], ad)
        ctl.step()
        self.assertFalse(ad.enabled[SNAP_J])  # initial state has no joints: the snapped joint goes off
        ctl.step()
        ad.poses[B] = compose(rot, pose((0.0, 0.0, 0.0505)))
        ctl.step()
        self.assertEqual(ctl.state("lid_snap"), "snapped")


class TestInvariants(unittest.TestCase):
    def check(self, ctl, ad):
        for m in ctl.machines.values():
            on = {j for j in m.desc.joints() if ad.enabled.get(j)}
            states_on = {s for s, spec in m.desc.states.items() if set(spec.joints) & on}
            self.assertLessEqual(len(states_on), 1)
            self.assertLessEqual(on, set(m.desc.joints(m.state)))
            self.assertEqual(set(m.enabled), on)

    def test_one_state_enabled(self):
        # Exporter mistake: both states' joints authored enabled; controller must fix it on the first tick.
        s = copy.deepcopy(SNAP)
        s["states"]["separate"]["joints"] = ["/root/Mechanisms/lid_snap/separate_0"]
        ad = FakeAdapter(poses={A: pose((0, 0, 0)), B: at(0.05)},
                         enabled={SNAP_J: True, "/root/Mechanisms/lid_snap/separate_0": True})
        ctl = Controller([s], ad)
        script = [None, "break", (0.07,), (0.0502,), "break", (0.09,), (0.05,), None]
        for step in script:
            if step == "break":
                for j in list(ctl.machines["lid_snap"].enabled):
                    ad.break_joint(j)
            elif isinstance(step, tuple):
                ad.poses[B] = at(step[0])
            ctl.step()
            self.check(ctl, ad)
        self.assertEqual(ctl.state("lid_snap"), "snapped")

    def test_missing_body(self):
        ad = FakeAdapter(poses={A: pose((0, 0, 0))}, enabled={SNAP_J: True})  # lid missing at start
        ctl = Controller([SNAP], ad)
        ctl.step()
        self.assertFalse(ad.enabled[SNAP_J])
        self.assertEqual(ctl.state("lid_snap"), "snapped")
        ad.poses[B] = at(0.05)  # lid appears: initial joints come on at their authored frames
        ctl.step()
        self.assertTrue(ad.enabled[SNAP_J])
        self.assertNotIn(SNAP_J, ad.frames)
        del ad.poses[B]  # lid vanishes: joint goes off, no transition
        ctl.step()
        self.assertFalse(ad.enabled[SNAP_J])
        self.assertEqual(ctl.events, [])
        ad.poses[B] = at(0.05)
        ctl.step()
        self.assertTrue(ad.enabled[SNAP_J])
        # NaN pose counts as missing
        ad.poses[B] = ((float("nan"), 0.0, 0.0), (0.0, 0.0, 0.0, 1.0))
        ctl.step()
        self.assertFalse(ad.enabled[SNAP_J])

    def test_missing_body_blocks_snap(self):
        ad, ctl = snap_setup()
        ctl.step()
        ad.break_joint(SNAP_J)
        ctl.step()
        ad.poses[B] = at(0.1)
        ctl.step()  # armed
        del ad.poses[A]
        for _ in range(3):
            ctl.step()
        self.assertEqual(ctl.state("lid_snap"), "separate")
        self.assertFalse(ad.enabled[SNAP_J])


class TestController(unittest.TestCase):
    def test_event_log_and_callback(self):
        seen = []
        ad = FakeAdapter(poses={A: pose((0, 0, 0)), B: at(0.05)}, enabled={SNAP_J: True})
        ctl = Controller([SNAP], ad, on_event=seen.append)
        ctl.step()
        ad.time = 1.25
        ad.break_joint(SNAP_J)
        ctl.step()
        log = ctl.event_log()
        self.assertEqual(len(log), 1)
        self.assertEqual(log[0]["time"], 1.25)
        self.assertEqual(log[0]["mechanism"], "lid_snap")
        self.assertEqual((log[0]["from_state"], log[0]["to_state"]), ("snapped", "separate"))
        self.assertIn(SNAP_J, log[0]["why"])
        self.assertEqual(seen, ctl.events)
        self.assertEqual(ctl.states(), {"lid_snap": "separate"})
        json.dumps(log)

    def test_two_mechanisms_independent(self):
        x, y = JOIN["bodies"]
        ad = FakeAdapter(poses={A: pose((0, 0, 0)), B: at(0.05), x: pose((1, 0, 0)), y: pose((1.1, 0, 0))})
        ctl = Controller([SNAP, JOIN], ad)
        ctl.step()
        ad.break_joint(JOIN["states"]["joined"]["joints"][0])
        ctl.step()
        self.assertEqual(ctl.states(), {"lid_snap": "snapped", "glue": "broken"})

    def test_duplicate_joint_across_mechanisms(self):
        j = copy.deepcopy(JOIN)
        j["states"]["joined"]["joints"] = [SNAP_J]
        with self.assertRaises(DescriptorError):
            Controller([SNAP, j], FakeAdapter())

    def test_fake_satisfies_protocol(self):
        self.assertIsInstance(FakeAdapter(), Adapter)


class TestStage(unittest.TestCase):
    def test_load_from_stage(self):
        try:
            from pxr import Usd, UsdGeom, UsdPhysics
        except ImportError:
            self.skipTest("pxr not available")
        from rss_mechanisms import load_from_stage
        stage = Usd.Stage.CreateInMemory()
        UsdGeom.Xform.Define(stage, "/root")
        scope = UsdGeom.Scope.Define(stage, "/root/Mechanisms/lid_snap").GetPrim()
        scope.SetCustomDataByKey("rss:mechanism", json.dumps(SNAP))
        UsdPhysics.FixedJoint.Define(stage, SNAP_J)
        ds = load_from_stage(stage)
        self.assertEqual([d.name for d in ds], ["lid_snap"])
        scope.SetCustomDataByKey("rss:mechanism", json.dumps(dict(SNAP, type="hinge")))
        with self.assertRaises(DescriptorError) as cm:
            load_from_stage(stage)
        self.assertIn("/root/Mechanisms/lid_snap", str(cm.exception))




# ----------------------------------------------------------------------------------------------------- screws
BLOCK, BOLT = "/root/Objects/block", "/root/Objects/bolt"
SCOPE = "/root/Mechanisms/bolt_screw"
SEATED_J, TURN_J, GEAR_J, SLIDE_J = (f"{SCOPE}/seated_0", f"{SCOPE}/threaded_turn", f"{SCOPE}/threaded_gear",
                                     f"{SCOPE}/threaded_slide")
PITCH, THREAD, SEAT_TOL = 0.00125, 0.008, 0.0003125
SEAT_P = (0.0, 0.0, 0.015)

SCREW = {
    "schema": "rss-mechanism/1",
    "name": "bolt_screw",
    "type": "screw",
    "bodies": [BLOCK, BOLT],
    "initial_state": "seated",
    "states": {"seated": {"joints": [SEATED_J]}, "threaded": {"joints": [TURN_J, GEAR_J]}, "loose": {"joints": []}},
    "break": {"force": None, "torque": 0.05, "from_state": "seated", "to_state": "threaded"},
    "triggers": {
        "crack": {"from_state": "seated", "to_state": "threaded", "torque_nm": 0.05},
        "unthread": {"from_state": "threaded", "to_state": "loose", "travel_m": THREAD},
        "seat": {"from_state": "threaded", "to_state": "seated", "travel_m": SEAT_TOL},
        "thread": {"from_state": "loose", "to_state": "threaded", "pos_tol_m": 0.002, "rot_tol_rad": 0.08,
                   "entry_tol_m": 0.002, "release_pos_tol_m": 0.004},
    },
    "params": {
        "rel_pose": {"p": list(SEAT_P), "q": [0.0, 0.0, 0.0, 1.0]},
        "axis": [0.0, 0.0, 1.0],
        "pitch_m": PITCH,
        "thread_len_m": THREAD,
        "seated_depth_m": THREAD,
        "carrier": {"body": f"{SCOPE}/carrier", "joints": [SLIDE_J]},
    },
}


def bolt_at(travel=0.0, turn=0.0, x=0.0, tilt=0.0):
    """The bolt's world pose: the block sits at the origin, the bolt ``travel`` out of its seat, turned ``turn``
    about +z (the axis), ``x`` off it, tilted ``tilt`` about x."""
    from rss_mechanisms.poses import q_mul

    q = q_mul((0.0, 0.0, math.sin(turn / 2), math.cos(turn / 2)), (math.sin(tilt / 2), 0.0, 0.0, math.cos(tilt / 2)))
    return pose((x, 0.0, SEAT_P[2] + travel), q)


def screw_setup(desc=None):
    ad = FakeAdapter(poses={BLOCK: pose((0.0, 0.0, 0.0)), BOLT: bolt_at()})
    ctl = Controller([desc or SCREW], ad)
    return ctl, ad


def turn_to(ctl, ad, travel, turn, steps=8):
    """Move the bolt along its helix from where it is to (travel, turn), a few ticks."""
    from rss_mechanisms.poses import relative

    rel = relative(ad.poses[BLOCK], ad.poses[BOLT])
    m = ctl.machines["bolt_screw"]
    s0, t0 = rel[0][2] - SEAT_P[2], m.turn
    for k in range(1, steps + 1):
        ad.poses[BOLT] = bolt_at(s0 + (travel - s0) * k / steps, t0 + (turn - t0) * k / steps)
        ad.advance(0.02)
        ctl.step()


class TestScrewDescriptor(unittest.TestCase):
    def test_parse(self):
        d = parse(SCREW)
        self.assertEqual(d.type, "screw")
        self.assertEqual(d.screw.axis, (0.0, 0.0, 1.0))
        self.assertEqual((d.screw.pitch_m, d.screw.thread_len_m, d.screw.seat_travel_m), (PITCH, THREAD, SEAT_TOL))
        self.assertEqual(d.screw.carrier_joints, (SLIDE_J,))
        self.assertEqual(make(d).type_name, "screw")

    def test_errors(self):
        for mutate in (
            lambda s: s["params"].pop("axis"),
            lambda s: s["params"].__setitem__("axis", [0, 0, 0]),
            lambda s: s["params"].pop("pitch_m"),
            lambda s: s["params"].pop("rel_pose"),
            lambda s: s["triggers"].pop("thread"),
            lambda s: s["triggers"]["seat"].__setitem__("to_state", "loose"),
            lambda s: s["states"].pop("loose"),
            lambda s: s["states"]["threaded"].__setitem__("joints", []),
            lambda s: s["break"].__setitem__("to_state", "loose"),
        ):
            bad = copy.deepcopy(SCREW)
            mutate(bad)
            with self.assertRaises(DescriptorError):
                parse(bad)


class TestScrew(unittest.TestCase):
    def test_first_tick_seated_only(self):
        ctl, ad = screw_setup()
        ctl.step()
        self.assertEqual(ad.enabled_joints(), {SEATED_J})
        self.assertFalse(ad.enabled[TURN_J] or ad.enabled[GEAR_J])
        self.assertNotIn(SLIDE_J, ad.enabled)  # the carrier's slide is not a state's: never switched
        self.assertEqual(ad.frames, {})  # the initial state keeps its exported frames

    def test_the_whole_cycle(self):
        ctl, ad = screw_setup()
        ctl.step()
        ad.poses[BOLT] = bolt_at(0.0, 0.01)  # cracked: PhysX broke the seated joint, the bolt turned a little
        ad.break_joint(SEATED_J)
        ad.advance(0.02)
        ev = ctl.step()
        self.assertEqual([(e.from_state, e.to_state) for e in ev], [("seated", "threaded")])
        self.assertEqual(ad.enabled_joints(), {TURN_J, GEAR_J})
        self.assertEqual(set(ad.frames), {TURN_J, GEAR_J, SLIDE_J})  # the slide re-anchored where the carrier is
        anchored, _bodies = ad.frames[TURN_J]
        self.assertAlmostEqual(anchored[0][2], SEAT_P[2], places=9)  # on the axis, at the seat
        self.assertAlmostEqual(2 * math.atan2(anchored[1][2], anchored[1][3]), 0.01, places=9)  # as turned
        # out along the helix: 6 turns = 7.5 mm, still threaded; then past the thread: loose
        turn_to(ctl, ad, 6 * PITCH, 0.01 + 6 * 2 * math.pi, steps=60)
        self.assertEqual(ctl.state("bolt_screw"), "threaded")
        m = ctl.machines["bolt_screw"]
        self.assertAlmostEqual(m.turn, 0.01 + 6 * 2 * math.pi, places=6)  # unwrapped
        turn_to(ctl, ad, 8.2e-3, 0.01 + 6.56 * 2 * math.pi, steps=10)
        self.assertEqual(ctl.state("bolt_screw"), "loose")
        self.assertEqual(ad.enabled_joints(), set())
        # at the entry, not yet clear of it: stays loose
        ad.poses[BOLT] = bolt_at(8.5e-3)
        ctl.step()
        self.assertEqual(ctl.state("bolt_screw"), "loose")
        ad.poses[BOLT] = bolt_at(0.02)  # lifted clear: armed
        ctl.step()
        ad.poses[BOLT] = bolt_at(8.5e-3, tilt=0.2)  # back, but tilted
        ctl.step()
        self.assertEqual(ctl.state("bolt_screw"), "loose")
        ad.frames.clear()
        ad.poses[BOLT] = bolt_at(9.5e-3, turn=0.4, x=0.001)  # on the axis within 2 mm, 1.5 mm past the entry
        ev = ctl.step()
        self.assertEqual([(e.from_state, e.to_state) for e in ev], [("loose", "threaded")])
        anchored, _ = ad.frames[TURN_J]
        self.assertAlmostEqual(anchored[0][2], SEAT_P[2] + THREAD - SEAT_TOL, places=9)  # just inside the entry
        self.assertAlmostEqual(anchored[0][0], 0.0, places=9)  # pulled onto the axis
        self.assertEqual(ad.enabled_joints(), {TURN_J, GEAR_J})
        # turned in until it seats
        ad.poses[BOLT] = bolt_at(THREAD - SEAT_TOL, turn=0.4)
        ctl.step()
        turn_to(ctl, ad, 0.0002, 0.4 - 6.15 * 2 * math.pi, steps=80)
        self.assertEqual(ctl.state("bolt_screw"), "seated")
        self.assertEqual(ad.enabled_joints(), {SEATED_J})
        anchored, _ = ad.frames[SEATED_J]
        self.assertEqual(anchored[0], SEAT_P)  # at the seat, aligned, turned as it was when it seated
        self.assertAlmostEqual(anchored[1][0], 0.0, places=9)
        self.assertAlmostEqual(anchored[1][1], 0.0, places=9)
        self.assertEqual([(e["from_state"], e["to_state"]) for e in ctl.event_log()],
                         [("seated", "threaded"), ("threaded", "loose"), ("loose", "threaded"), ("threaded", "seated")])

    def test_a_threaded_joint_breaking_strips_it(self):
        ctl, ad = screw_setup()
        ctl.step()
        ad.break_joint(SEATED_J)
        ctl.step()
        turn_to(ctl, ad, 0.003, 0.003 / PITCH * 2 * math.pi, steps=30)
        ad.break_joint(TURN_J)
        ev = ctl.step()
        self.assertEqual([(e.from_state, e.to_state) for e in ev], [("threaded", "loose")])
        self.assertIn("stripped", ev[0].why)
        self.assertEqual(ad.enabled_joints(), set())

    def test_built_threaded_and_a_missing_body(self):
        desc = copy.deepcopy(SCREW)
        desc["initial_state"] = "threaded"
        ctl, ad = screw_setup(desc)
        ad.poses[BOLT] = bolt_at(0.004, 0.004 / PITCH * 2 * math.pi)
        ctl.step()
        self.assertEqual(ad.enabled_joints(), {TURN_J, GEAR_J})
        self.assertTrue(ctl.machines["bolt_screw"].armed)  # far enough out that turning in seats it
        del ad.poses[BOLT]
        ctl.step()
        self.assertEqual(ad.enabled_joints(), set())
        self.assertEqual(ctl.state("bolt_screw"), "threaded")


if __name__ == "__main__":
    unittest.main()


# --------------------------------------------------------------------------------------------- seal & stick
SEAL_SCOPE = "/root/Mechanisms/zip"


def seal_desc(points=3, initial="closed", zip_in=0.0):
    pts = [{"bodies": [f"{SEAL_SCOPE}/bottom_{k}", f"{SEAL_SCOPE}/top_{k}"], "joint": f"{SEAL_SCOPE}/closed_{k}",
            "rel_pose": {"p": [0.0, 0.0, 0.008], "q": [0.0, 0.0, 0.0, 1.0]}} for k in range(points)]
    return {
        "schema": "rss-mechanism/1", "name": "zip", "type": "seal",
        "bodies": pts[0]["bodies"], "initial_state": initial,
        "states": {"closed": {"joints": [p["joint"] for p in pts]}, "open": {"joints": []}},
        "break": {"force": 2.0, "torque": None, "from_state": "closed", "to_state": "open"},
        "triggers": {"close": {"from_state": "open", "to_state": "closed", "pos_tol_m": 0.003, "rot_tol_rad": 0.35,
                               "release_pos_tol_m": 0.006}},
        "params": {"points": pts, "bag": "/root/Deformables/bag", "zip_in_s": zip_in, "points_count": points},
    }


def seal_world(points=3, gap=0.008):
    """Strips side by side across y, each top strip ``gap`` over its bottom one."""
    poses = {}
    for k in range(points):
        poses[f"{SEAL_SCOPE}/bottom_{k}"] = pose((0.0, 0.04 * k, 0.001))
        poses[f"{SEAL_SCOPE}/top_{k}"] = pose((0.0, 0.04 * k, 0.001 + gap))
    return poses


def top(k):
    return f"{SEAL_SCOPE}/top_{k}"


def joint(k):
    return f"{SEAL_SCOPE}/closed_{k}"


class TestSeal(unittest.TestCase):
    def test_parse_refuses_a_bad_seal(self):
        parse(seal_desc())
        for mutate in (
            lambda d: d["states"]["open"].update(joints=[f"{SEAL_SCOPE}/x"]),
            lambda d: d["params"].update(points=[]),
            lambda d: d["params"]["points"][0].update(joint="/elsewhere"),
            lambda d: d["triggers"].pop("close"),
            lambda d: d["triggers"]["close"].update(release_pos_tol_m=0.001),
            lambda d: d["params"]["points"][1].update(bodies=[top(1), top(1)]),
        ):
            d = seal_desc()
            mutate(d)
            with self.assertRaises(DescriptorError):
                parse(d)

    def test_closed_at_start_every_point_on(self):
        ad = FakeAdapter(poses=seal_world())
        ctl = Controller([seal_desc()], ad)
        ctl.step()
        self.assertEqual(ctl.state("zip"), "closed")
        self.assertEqual(ad.enabled_joints(), {joint(k) for k in range(3)})
        self.assertFalse([c for c in ad.calls if c[0] == "frames"])  # the exported frames kept

    def test_peels_point_by_point_then_presses_shut(self):
        ad = FakeAdapter(poses=seal_world())
        ctl = Controller([seal_desc()], ad)
        ctl.step()
        # a pull on one end: PhysX breaks point 0's joint: the seal is open, points 1 and 2 still on
        ad.advance(0.02)
        ad.break_joint(joint(0))
        ad.poses[top(0)] = pose((0.0, 0.0, 0.020))
        ev = ctl.step()
        self.assertEqual([(e.from_state, e.to_state) for e in ev], [("closed", "open")])
        self.assertIn("point 0", ev[0].why)
        self.assertEqual(ad.enabled_joints(), {joint(1), joint(2)})
        self.assertEqual(ctl.enabled_joints("zip"), [joint(1), joint(2)])
        # the peel runs on: points 1 and 2 break too; no new transition (it already is open)
        for k in (1, 2):
            ad.advance(0.02)
            ad.break_joint(joint(k))
            ad.poses[top(k)] = pose((0.0, 0.04 * k, 0.020))
            self.assertEqual(ctl.step(), [])
        self.assertEqual(ad.enabled_joints(), set())
        # pressed back: within pos_tol of closed (after having been 12 mm apart, past release): each point closes
        # where it is pressed (anchored there, nothing jumps); the seal is closed once all are
        for k in range(3):
            ad.advance(0.02)
            ad.poses[top(k)] = pose((0.0, 0.04 * k, 0.001 + 0.008 + 0.002))
            ev = ctl.step()
            self.assertEqual(ad.enabled[joint(k)], True)
            rel, bodies = ad.frames[joint(k)]
            self.assertEqual(bodies, (f"{SEAL_SCOPE}/bottom_{k}", top(k)))
            self.assertAlmostEqual(rel[0][2], 0.010, places=9)
            self.assertEqual([(e.from_state, e.to_state) for e in ev], [("open", "closed")] if k == 2 else [])
        self.assertEqual(ad.enabled_joints(), {joint(k) for k in range(3)})

    def test_a_point_that_just_broke_does_not_close_on_the_spot(self):
        ad = FakeAdapter(poses=seal_world(points=1))
        ctl = Controller([seal_desc(points=1)], ad)
        ctl.step()
        ad.break_joint(joint(0))
        ad.poses[top(0)] = pose((0.0, 0.0, 0.001 + 0.010))  # 2 mm off: inside pos_tol, but never got clear
        ctl.step()
        for _ in range(5):
            ad.advance(0.02)
            ctl.step()
        self.assertEqual(ctl.state("zip"), "open")
        ad.poses[top(0)] = pose((0.0, 0.0, 0.001 + 0.016))  # 8 mm off: past release (6 mm), armed
        ctl.step()
        ad.poses[top(0)] = pose((0.0, 0.0, 0.001 + 0.0085))
        ctl.step()
        self.assertEqual(ctl.state("zip"), "closed")

    def test_zip_in_draws_the_anchor_to_closed(self):
        ad = FakeAdapter(poses=seal_world(points=1))
        ctl = Controller([seal_desc(points=1, initial="open", zip_in=0.2)], ad)
        ctl.step()
        self.assertEqual(ad.enabled_joints(), set())
        ad.poses[top(0)] = pose((0.0, 0.0, 0.020))  # apart: armed
        ad.advance(0.02)
        ctl.step()
        ad.poses[top(0)] = pose((0.0, 0.0, 0.001 + 0.0105))  # pressed to 2.5 mm over closed
        ad.advance(0.02)
        ctl.step()
        self.assertEqual(ctl.state("zip"), "closed")
        z = [ad.frames[joint(0)][0][0][2]]
        for _ in range(12):
            ad.advance(0.02)
            ctl.step()
            z.append(ad.frames[joint(0)][0][0][2])
        self.assertAlmostEqual(z[0], 0.0105, places=9)  # anchored where pressed
        self.assertTrue(all(b <= a + 1e-12 for a, b in zip(z, z[1:])))  # then drawn in, monotonically
        self.assertAlmostEqual(z[-1], 0.008, places=9)  # to closed, after zip_in_s

    def test_a_break_while_zipping_in_remakes_the_joint(self):
        ad = FakeAdapter(poses=seal_world(points=1))
        ctl = Controller([seal_desc(points=1, initial="open", zip_in=0.2)], ad)
        ctl.step()
        ad.poses[top(0)] = pose((0.0, 0.0, 0.020))
        ad.advance(0.02)
        ctl.step()
        ad.poses[top(0)] = pose((0.0, 0.0, 0.001 + 0.0105))
        ad.advance(0.02)
        ctl.step()
        ad.break_joint(joint(0))  # a jolt right after it closed
        ad.advance(0.02)
        ctl.step()
        self.assertEqual((ctl.state("zip"), ad.enabled_joints(), ctl.machines["zip"].remade), ("closed", {joint(0)}, 1))
        for _ in range(15):  # past the window a break opens it
            ad.advance(0.02)
            ctl.step()
        ad.break_joint(joint(0))
        ad.advance(0.02)
        ctl.step()
        self.assertEqual(ctl.state("zip"), "open")

    def test_a_missing_strip_holds_its_joint_off_and_set_state(self):
        ad = FakeAdapter(poses=seal_world())
        ctl = Controller([seal_desc()], ad)
        ctl.step()
        del ad.poses[top(1)]
        ctl.step()
        self.assertEqual(ad.enabled_joints(), {joint(0), joint(2)})
        ad.poses.update(seal_world())
        ctl.step()
        self.assertEqual(ad.enabled_joints(), {joint(k) for k in range(3)})
        ev = ctl.set_state("zip", "open")
        self.assertEqual((ev.from_state, ev.to_state), ("closed", "open"))
        self.assertEqual(ad.enabled_joints(), set())
        ctl.set_state("zip", "closed")
        self.assertEqual(ad.enabled_joints(), {joint(k) for k in range(3)})
        self.assertEqual(ctl.state("zip"), "closed")


STICK = {
    "schema": "rss-mechanism/1", "name": "label_glue", "type": "stick",
    "bodies": ["/root/Deformables/label", "/root/Objects/phone"], "initial_state": "stuck",
    "states": {"stuck": {"joints": []}, "peeled": {"joints": []}},
    "break": {"force": 0.05, "torque": None, "from_state": "stuck", "to_state": "peeled"},
    "triggers": {},
    "params": {"attachments": ["/root/Mechanisms/label_glue/bonds"], "bonds": 63},
}


class TestStick(unittest.TestCase):
    def test_passive_until_set_state_switches_its_attachments(self):
        ad = FakeAdapter(poses={"/root/Objects/phone": pose((0.1, 0, 0))})
        ctl = Controller([STICK], ad)
        for _ in range(3):
            self.assertEqual(ctl.step(), [])
        self.assertEqual(ctl.state("label_glue"), "stuck")
        ctl.set_state("label_glue", "peeled")
        self.assertEqual(ad.attachments, {"/root/Mechanisms/label_glue/bonds": False})
        ctl.set_state("label_glue", "stuck")
        self.assertEqual(ad.attachments, {"/root/Mechanisms/label_glue/bonds": True})
        self.assertEqual([(e["from_state"], e["to_state"]) for e in ctl.event_log()],
                         [("stuck", "peeled"), ("peeled", "stuck")])

    def test_parse(self):
        d = copy.deepcopy(STICK)
        d["params"]["attachments"] = [""]
        with self.assertRaises(DescriptorError):
            parse(d)
        d = copy.deepcopy(STICK)
        d["states"] = {"joined": {"joints": []}, "broken": {"joints": []}}
        d["initial_state"] = "joined"
        d["break"] = None
        with self.assertRaises(DescriptorError):
            parse(d)


class TestSetStateOnASnap(unittest.TestCase):
    def test_set_state_separates_and_resnaps(self):
        ad = FakeAdapter(poses={A: pose((0, 0, 0)), B: at(0.05)})
        ctl = Controller([SNAP], ad)
        ctl.step()
        ctl.set_state("lid_snap", "separate")
        self.assertEqual(ad.enabled_joints(), set())
        ctl.set_state("lid_snap", "snapped")
        self.assertEqual(ad.enabled_joints(), {SNAP_J})
        self.assertEqual(ctl.state("lid_snap"), "snapped")
