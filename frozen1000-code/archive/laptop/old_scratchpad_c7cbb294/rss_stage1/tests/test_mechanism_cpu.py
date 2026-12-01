# SPDX-License-Identifier: Apache-2.0
"""A lid snapped onto a case and two blocks glued, built and stepped on MuJoCo's C library.

The claims of :mod:`robosimstudio.core.mechanisms` that need a solver: at rest
for two seconds nothing drifts and the welds stay on; the stretch reads the
load a weld carries (a part hung from the world under a known pull); a pull
whose weld load is 0.9x the break force holds and 1.1x breaks; a popped snap
lifted clear and let fall re-forms; a reset snaps it again; and a scene with
no robot steps its mechanisms all the same.
"""

from __future__ import annotations

import unittest

import numpy as np

TIER = "cpu"
"""Four small scenes, a few seconds of scene time each, on Warp's CPU device."""


def _scene():
    import robosimstudio as rss

    scene = rss.Scene(cell="void", physics=rss.MUJOCO_500HZ)
    scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.35, 0.3, 0.02)))
    scene.add(rss.box(name="case", half=(0.05, 0.04, 0.03), at=(0.0, 0.0, 0.03), mass=0.4))
    scene.add(rss.box(name="lid", half=(0.05, 0.04, 0.004), at=(0.0, 0.0, 0.064), mass=0.05))
    lid = scene.add(rss.snap("lid_snap", "case", "lid", break_force=2.0))
    scene.add(rss.box(name="base_block", half=(0.03, 0.03, 0.02), at=(0.18, 0.0, 0.02), mass=0.3))
    scene.add(rss.box(name="top_block", half=(0.02, 0.02, 0.015), at=(0.18, 0.0, 0.055), mass=0.1))
    scene.add(rss.join("glue", "base_block", "top_block", break_force=10.0))
    return scene, lid


def _pull(sim, body: int, force_z: float, steps: int, until=None) -> None:
    """Hold an upward force on ``body`` (a ``rigid_force`` hook) for ``steps`` control steps or until ``until()``."""
    import warp as wp

    @wp.kernel
    def push(b: int, wrench: wp.array[wp.spatial_vector], body_f: wp.array[wp.spatial_vector]):
        wp.atomic_add(body_f, b, wrench[0])

    wrench = wp.array([[0.0, 0.0, force_z, 0.0, 0.0, 0.0]], dtype=wp.spatial_vector, device=sim.model.device)

    def hook(state, dt):
        wp.launch(push, 1, inputs=[body, wrench], outputs=[state.body_f], device=sim.model.device)

    sim.pipeline.hooks.rigid_force.append(hook)
    sim.pipeline.invalidate_graph()
    try:
        for _ in range(steps):
            sim.run(1)
            if until is not None and until():
                break
    finally:
        sim.pipeline.hooks.rigid_force.remove(hook)
        sim.pipeline.invalidate_graph()


class TestMechanismsStep(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        scene, cls.ref = _scene()
        cls.sim = scene.build(device="cpu")
        cls.lid = list(cls.sim.model.body_label).index("lid")
        cls.hz = int(cls.sim.pipeline.control_hz)

    def test_at_rest_nothing_drifts_and_the_welds_stay_on(self) -> None:
        sim = self.sim
        sim.reset()
        q0 = sim.pipeline.state_0.body_q.numpy().copy()
        sim.run(2 * self.hz)
        q1 = sim.pipeline.state_0.body_q.numpy()
        self.assertLess(float(np.linalg.norm(q1[:, :3] - q0[:, :3], axis=1).max()), 0.002)
        self.assertEqual(sim.mechanisms.states(), {"lid_snap": "snapped", "glue": "joined"})
        self.assertTrue(sim.model.mujoco.equality_constraint_enabled.numpy().all())
        self.assertEqual(self.ref.state, "snapped")

    def test_a_pull_past_the_break_force_pops_it_and_below_does_not(self) -> None:
        sim, lid = self.sim, self.lid
        weight = 0.05 * 9.81
        sim.reset()
        _pull(sim, lid, 0.9 * 2.0 + weight, self.hz)
        self.assertEqual(sim.mechanisms["lid_snap"].breaks, 0)
        self.assertGreater(sim.mechanisms["lid_snap"].peak_force, 1.6)
        sim.reset()
        _pull(sim, lid, 1.1 * 2.0 + weight, self.hz)
        self.assertGreaterEqual(sim.mechanisms["lid_snap"].breaks, 1)
        self.assertEqual(self.ref.state, "separate")
        self.assertFalse(bool(sim.model.mujoco.equality_constraint_enabled.numpy()[0]))
        sim.reset()
        self.assertEqual(self.ref.state, "snapped")
        self.assertTrue(bool(sim.model.mujoco.equality_constraint_enabled.numpy()[0]))

    def test_a_popped_snap_lifted_clear_and_dropped_reforms(self) -> None:
        sim, lid = self.sim, self.lid
        m = sim.mechanisms["lid_snap"]
        sim.reset()
        _pull(sim, lid, 4.0, self.hz, until=lambda: m.breaks > 0)
        _pull(sim, lid, 0.75, self.hz, until=lambda: m.gap > 0.01)
        self.assertEqual(m.state, "separate")
        sim.run(self.hz)
        self.assertEqual((m.state, m.snaps), ("snapped", 1))
        self.assertEqual(sim.mechanisms["glue"].state, "joined")


class TestTheStretchReadsTheLoad(unittest.TestCase):
    def test_a_part_hung_from_the_world(self) -> None:
        import robosimstudio as rss

        scene = rss.Scene(cell="void", physics=rss.MUJOCO_500HZ)
        scene.add(rss.slab(name="beam", at=(0, 0, 0.5), half=(0.1, 0.1, 0.01)))
        scene.add(rss.box(name="part", half=(0.05, 0.05, 0.005), at=(0, 0, 0.3), mass=0.05))
        scene.add(rss.join("hook", "beam", "part"))
        sim = scene.build(device="cpu")
        m = sim.mechanisms["hook"]
        sim.run(100)
        self.assertAlmostEqual(m.force, 0.05 * 9.81, delta=0.01)
        _pull(sim, 0, 20.0, 100)
        self.assertAlmostEqual(m.force, 20.0 - 0.05 * 9.81, delta=0.2)
        self.assertEqual(m.state, "joined")


if __name__ == "__main__":
    unittest.main()
