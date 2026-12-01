"""Soft joins: the spec's rules and the build's refusals (CPU, no stepping). Usage: python test_softjoin_rules.py"""
import unittest
import robosimstudio as rss
from robosimstudio.specs.mechanism import MechanismSpec


def scene(physics=None):
    s = rss.Scene(cell="void", physics=physics or rss.SEAL_500HZ)
    s.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.3, 0.3, 0.02)))
    s.add(rss.box(name="cap", half=(0.02, 0.02, 0.01), at=(0.0, 0.0, 0.01), mass=0.3))
    s.add(rss.box(name="lid", half=(0.02, 0.02, 0.005), at=(0.1, 0.0, 0.005), mass=0.05))
    s.add(rss.sponge(name="pad", size=(0.03, 0.03, 0.006), cells=(3, 3, 1), at=(0.0, 0.0, 0.0205)))
    s.add(rss.sponge(name="pad2", size=(0.03, 0.03, 0.006), cells=(3, 3, 1), at=(0.1, 0.1, 0.0)))
    return s


class Spec(unittest.TestCase):
    def test_soft_fields_on_join_snap_plug(self):
        s = rss.snap("s", "cap", "pad", break_force=1.0, nodes=(0, -1), reach=0.002, hold=500.0)
        self.assertEqual(s.nodes, (0, -1))
        self.assertTrue(s.soft_fields)
        self.assertTrue(rss.join("j", "cap", "pad", hold=100.0).soft_fields)
        self.assertTrue(rss.plug("p", "cord", "port", break_force=2.0, nodes=(-1,)).soft_fields)
        self.assertFalse(rss.snap("r", "cap", "lid", break_force=1.0).soft_fields)

    def test_nodes_rules(self):
        with self.assertRaises(ValueError):
            rss.snap("s", "cap", "pad", break_force=1.0, nodes=(1, 1))
        with self.assertRaises(ValueError):
            rss.snap("s", "cap", "pad", break_force=1.0, nodes=(0.5,))
        with self.assertRaises(ValueError):
            rss.snap("s", "cap", "pad", break_force=1.0, nodes=())
        with self.assertRaises(ValueError):
            MechanismSpec(name="x", type="screw", a="h", b="s", initial_state="seated", nodes=(0,), pitch=0.001,
                          thread_len=0.004, pos_tol=0.001, rot_tol=0.1, seat_pos_tol=0.0002)
        with self.assertRaises(ValueError):
            rss.snap("s", "cap", "pad", break_force=1.0, reach=-0.001)

    def test_stick_and_seal_unchanged(self):
        st = rss.stick("g", "label", "cap", break_force=0.05)
        self.assertEqual((st.reach, st.hold, st.nodes), (0.004, 2000.0, None))
        self.assertFalse(st.soft_fields)


class Build(unittest.TestCase):
    def build(self, *specs, physics=None):
        s = scene(physics)
        for spec in specs:
            s.add(spec)
        return s.build(device="cpu")

    def test_soft_to_soft_refused(self):
        with self.assertRaisesRegex(ValueError, "both soft parts"):
            self.build(rss.snap("s", "pad", "pad2", break_force=1.0))

    def test_soft_fields_need_a_soft_part(self):
        with self.assertRaisesRegex(ValueError, "soft part's"):
            self.build(rss.snap("s", "cap", "lid", break_force=1.0, nodes=(0,)))

    def test_slab_is_no_body(self):
        with self.assertRaisesRegex(ValueError, "owns no body"):
            self.build(rss.join("s", "table", "pad", break_force=1.0))

    def test_soft_socket_refused(self):
        with self.assertRaisesRegex(ValueError, "soft plug goes in a rigid socket"):
            self.build(rss.plug("p", "lid", "pad", break_force=2.0))

    def test_soft_part_must_be_on_superdex(self):
        # paper is VBD's (SuperDex cannot carry its yielding hinges): a card a clip holds is not covered yet
        s = rss.Scene(cell="void", physics=rss.SEAL_500HZ.with_backend("paper", rss.backend("vbd")))
        s.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.3, 0.3, 0.02)))
        s.add(rss.box(name="cap", half=(0.02, 0.02, 0.01), at=(0.0, 0.0, 0.01), mass=0.3))
        s.add(rss.paper(name="card", size=(0.04, 0.02), cells=(4, 2), at=(0.0, 0.0, 0.0215)))
        s.add(rss.join("j", "cap", "card", break_force=0.5))
        with self.assertRaisesRegex(RuntimeError, "not on SuperDex"):
            s.build(device="cuda")  # paper on VBD needs a GPU

    def test_builds_and_reports(self):
        sim = self.build(rss.snap("s", "cap", "pad", break_force=1.0))
        m = sim.mechanisms["s"]
        r = m.report()
        self.assertEqual((m.state, r["soft"], r["soft_side"], r["held"]), ("snapped", "pad", "b", True))
        self.assertGreater(r["patch_nodes"], 0)
        self.assertAlmostEqual(r["hold_n_per_m"], 1000.0)


if __name__ == "__main__":
    unittest.main()
