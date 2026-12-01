# SPDX-License-Identifier: Apache-2.0
"""A lid snapped onto a case, two blocks glued and a bolt screwed into a block, built and stepped on MuJoCo's C library.

The claims of :mod:`robosimstudio.core.mechanisms` that need a solver: at rest
for two seconds nothing drifts and the welds stay on; the stretch reads the
load a weld carries (a part hung from the world under a known pull); a pull
whose weld load is 0.9x the break force holds and 1.1x breaks; a popped snap
lifted clear and let fall re-forms; a reset snaps it again; and a scene with
no robot steps its mechanisms all the same. A screw: seated it holds at rest
and under half its crack torque (reading it), a torque ramped past the crack
torque cracks it within 5 %, turned out it travels its pitch a turn (within 1 %)
and comes free past its thread length, lifted clear and dropped back onto the
axis it engages at the entry and holds under its weight, and turned in it seats.
"""

from __future__ import annotations

import math
import unittest

import numpy as np

TIER = "cpu"
"""Five small scenes, a few seconds of scene time each, on Warp's CPU device."""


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


class TestTheScrew(unittest.TestCase):
    """A 20 g bolt (a cylinder) standing on a 500 g block, screwed in: 2 mm pitch, 8 mm of thread, 0.02 N m to crack."""

    @classmethod
    def setUpClass(cls) -> None:
        import warp as wp

        import robosimstudio as rss

        scene = rss.Scene(cell="void", physics=rss.MUJOCO_500HZ)
        scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.3, 0.3, 0.02)))
        scene.add(rss.box(name="block", half=(0.03, 0.03, 0.02), at=(0.0, 0.0, 0.02), mass=0.5))
        scene.add(rss.cylinder(name="bolt", radius=0.005, half_height=0.01, at=(0.0, 0.0, 0.05), mass=0.02))
        cls.ref = scene.add(rss.screw("bolt_screw", "bolt", "block", pitch=0.002, thread_len=0.008, crack_torque=0.02))
        cls.sim = sim = scene.build(device="cpu")
        cls.hz = int(sim.pipeline.control_hz)
        cls.bolt = list(sim.model.body_label).index("bolt")
        inertia = float(np.asarray(sim.model.body_inertia.numpy()[cls.bolt])[2, 2])

        @wp.kernel
        def drive(
            b: int, p: wp.array[float], body_qd: wp.array[wp.spatial_vector], body_f: wp.array[wp.spatial_vector]
        ):
            # p: force z, torque z, then a nut runner [active, target w, gain, feedforward, max torque]
            tau = p[1]
            if p[2] != 0.0:
                w = wp.spatial_bottom(body_qd[b])[2]
                tau = tau + wp.clamp(p[5] + p[4] * (p[3] - w), -p[6], p[6])
            wp.atomic_add(body_f, b, wp.spatial_vector(wp.vec3(0.0, 0.0, p[0]), wp.vec3(0.0, 0.0, tau)))

        cls.params = wp.zeros(7, dtype=float, device="cpu")
        cls.gain = 0.9 * inertia / sim.pipeline.sim_dt

        def hook(state, dt):
            wp.launch(drive, 1, inputs=[cls.bolt, cls.params, state.body_qd], outputs=[state.body_f], device="cpu")

        sim.pipeline.hooks.rigid_force.append(hook)
        sim.pipeline.invalidate_graph()

    def push(self, force=0.0, torque=0.0, spin=None, max_torque=0.04) -> None:
        """A force and torque along/about +z, and a nut runner turning it at ``spin`` [rad/s] (None: off)."""
        ff = (
            0.0
            if spin is None or spin == 0.0
            else math.copysign(float(self.sim.mechanisms["bolt_screw"].spec.thread_friction), spin)
        )
        values = [force, torque, 0.0 if spin is None else 1.0, spin or 0.0, self.gain, ff, max_torque]
        self.params.assign(np.asarray(values, dtype=np.float32))

    def test_the_whole_cycle(self) -> None:
        sim, hz, m = self.sim, self.hz, self.sim.mechanisms["bolt_screw"]
        sim.reset()
        self.push()
        q0 = sim.pipeline.state_0.body_q.numpy().copy()
        sim.run(hz)
        drift = np.linalg.norm(sim.pipeline.state_0.body_q.numpy()[:, :3] - q0[:, :3], axis=1).max()
        self.assertLess(float(drift), 0.002)
        self.assertEqual(self.ref.state, "seated")
        self.push(torque=0.01)
        sim.run(hz // 2)
        self.assertEqual(m.state, "seated")
        self.assertAlmostEqual(m.torque, 0.01, delta=0.0005)  # the weld reads the torque it holds
        for k in range(40):  # 0.5x -> 1.5x the crack torque, 2.5 % a step
            applied = (0.5 + k / 40.0) * 0.02
            self.push(torque=applied)
            sim.run(1)
            if m.state != "seated":
                break
        self.assertEqual(m.state, "threaded")
        self.assertAlmostEqual(applied / 0.02, 1.0, delta=0.05)
        self.push(spin=4 * math.pi)  # out, 2 rev/s
        start = None
        for _ in range(8 * hz):
            sim.run(1)
            if m.state != "threaded":
                break
            if start is None and m.travel > 0.001:
                start = (m.travel, m.turn)
            last = (m.travel, m.turn)
        per_turn = (last[0] - start[0]) / ((last[1] - start[1]) / (2 * math.pi))
        self.assertAlmostEqual(per_turn / 0.002, 1.0, delta=0.01)
        self.assertEqual((m.state, m.unthreads), ("loose", 1))
        self.assertGreater(m.travel, 0.0075)
        self.push(force=1.5 * 0.02 * 9.81, spin=0.0)  # held (no spin) and lifted clear of the entry
        for _ in range(3 * hz):
            sim.run(1)
            if m.travel > 0.013:
                break
        self.assertTrue(m.armed)
        self.push(spin=0.0)  # let go: it drops back onto the axis and engages at the entry
        for _ in range(hz):
            sim.run(1)
            if m.state == "threaded":
                break
        self.assertEqual((m.state, m.engages), ("threaded", 1))
        self.assertAlmostEqual(m.thread_travel, 0.008 - m.spec.seat_pos_tol, delta=1e-6)
        sim.run(hz // 2)
        self.assertEqual(m.state, "threaded")
        self.assertAlmostEqual(m.travel, m.thread_travel, delta=0.0003)  # its weight does not back-drive it
        self.push(spin=-4 * math.pi)  # back in
        for _ in range(8 * hz):
            sim.run(1)
            if m.state == "seated":
                break
        self.assertEqual((m.state, m.seats), ("seated", 1))
        self.push()
        sim.run(hz // 2)
        self.assertEqual(m.state, "seated")
        self.assertEqual(
            [e[1:] for e in m.events],
            [("seated", "threaded"), ("threaded", "loose"), ("loose", "threaded"), ("threaded", "seated")],
        )
        sim.reset()
        self.assertEqual((m.state, m.events, m.cracks), ("seated", [], 0))


if __name__ == "__main__":
    unittest.main()
