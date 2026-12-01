# SPDX-License-Identifier: Apache-2.0
"""``rss.join`` and ``rss.snap``: the spec, its descriptor, the scene keeping it, the weld row the build adds.

What :mod:`robosimstudio.specs.mechanism`, :mod:`robosimstudio.scene.mechanisms`
and :mod:`robosimstudio.core.mechanisms` promise without a solver: a spec
refuses what cannot be built, writes the ``rss-mechanism/1`` descriptor the
Isaac exporter and the runtime controller read, ``Scene.add`` keeps it out of
the entities and in the request, the build adds one WELD row between the two
bodies with their as-built relative pose (refusing two static parts), and the
stepper breaks a stretched weld and re-forms a snap brought home, with the
hysteresis between.
"""

from __future__ import annotations

import math
import unittest

import numpy as np

TIER = "fast"


class TestTheSpec(unittest.TestCase):
    def test_join_and_snap_are_flat_names(self) -> None:
        import robosimstudio as rss
        from robosimstudio.specs import MechanismSpec

        j = rss.join("glue", "a", "b", break_force=5.0)
        s = rss.snap("lid", "case", "lid_part", break_force=2.0)
        self.assertIsInstance(j, MechanismSpec)
        self.assertIs(rss.MechanismSpec, MechanismSpec)
        self.assertEqual((j.type, j.initial_state, j.states), ("join", "joined", ("joined", "broken")))
        self.assertEqual((s.type, s.initial_state, s.states), ("snap", "snapped", ("snapped", "separate")))
        self.assertEqual((s.pos_tol, s.rot_tol, s.release_tol), (0.002, 0.05, 0.004))
        self.assertEqual(hash(j), hash(rss.join("glue", "a", "b", break_force=5.0)))

    def test_it_refuses_what_cannot_be_built(self) -> None:
        import robosimstudio as rss

        with self.assertRaises(ValueError):
            rss.join("x", "a", "a")
        with self.assertRaises(ValueError):
            rss.join("x", "a", "b", state="snapped")
        with self.assertRaises(ValueError):
            rss.join("x", "a", "b", break_force=-1.0)
        with self.assertRaises(ValueError):
            rss.snap("x", "a", "b", break_force=1.0, pos_tol=0.004, release_pos_tol=0.003)
        with self.assertRaises(TypeError):
            rss.snap("x", "a", "b")  # a snap says what pops it

    def test_the_descriptor_is_rss_mechanism_1(self) -> None:
        import robosimstudio as rss

        d = rss.snap("lid_snap", "case", "lid", break_force=25.0).descriptor(
            bodies=("/root/Objects/case", "/root/Objects/lid"),
            joints={"snapped": ["/root/Mechanisms/lid_snap/snapped_0"]},
            rel_pose=(0.0, 0.0, 0.034, 0.0, 0.0, 0.0, 1.0),
        )
        self.assertEqual(d["schema"], "rss-mechanism/1")
        self.assertEqual(d["bodies"], ["/root/Objects/case", "/root/Objects/lid"])
        self.assertEqual(d["initial_state"], "snapped")
        self.assertEqual(
            d["states"], {"snapped": {"joints": ["/root/Mechanisms/lid_snap/snapped_0"]}, "separate": {"joints": []}}
        )
        self.assertEqual(d["break"], {"force": 25.0, "torque": None, "from_state": "snapped", "to_state": "separate"})
        self.assertEqual(
            d["triggers"],
            {
                "snap": {
                    "from_state": "separate",
                    "to_state": "snapped",
                    "pos_tol_m": 0.002,
                    "rot_tol_rad": 0.05,
                    "release_pos_tol_m": 0.004,
                }
            },
        )
        self.assertEqual(d["params"], {"rel_pose": {"p": [0.0, 0.0, 0.034], "q": [0.0, 0.0, 0.0, 1.0]}})
        self.assertEqual(rss.join("g", "a", "b").descriptor()["triggers"], {})


class TestTheSceneKeepsIt(unittest.TestCase):
    def test_add_routes_a_mechanism_to_the_request(self) -> None:
        import robosimstudio as rss

        scene = rss.Scene(cell="void", physics=rss.MUJOCO_500HZ)
        scene.add(rss.box(name="a", at=(0, 0, 0.025)))
        ref = scene.add(rss.join("glue", "a", "b"))  # its parts may come after it
        scene.add(rss.box(name="b", at=(0, 0, 0.075)))
        request = scene.request
        self.assertEqual([m.name for m in request.mechanisms], ["glue"])
        self.assertEqual([e.name for e in request.entities], ["a", "b"])
        self.assertIs(ref.spec, request.mechanisms[0])
        with self.assertRaises(ValueError):
            scene.add(rss.join("a", "a", "b"))  # a name is the scene's
        scene.remove("glue")
        self.assertEqual(scene.request.mechanisms, ())


def _builder():
    """A builder with MuJoCo's equality table, two free boxes, a static (world-welded) one."""
    import newton
    import warp as wp
    from newton.solvers import SolverMuJoCo

    builder = newton.ModelBuilder()
    SolverMuJoCo.register_custom_attributes(builder)
    a = builder.add_body(xform=wp.transform((0.1, 0.0, 0.03), wp.quat_identity()), label="case")
    builder.add_shape_box(a, hx=0.05, hy=0.04, hz=0.03)
    q = wp.quat_from_axis_angle(wp.vec3(0.0, 0.0, 1.0), 0.3)
    b = builder.add_body(xform=wp.transform((0.1, 0.01, 0.065), q), label="lid")
    builder.add_shape_box(b, hx=0.05, hy=0.04, hz=0.004)
    c = builder.add_link(xform=wp.transform((0.4, 0.0, 0.03), wp.quat_identity()), label="post")
    builder.add_shape_box(c, hx=0.02, hy=0.02, hz=0.03)
    builder.add_joint_fixed(-1, c, parent_xform=wp.transform((0.4, 0.0, 0.03), wp.quat_identity()))
    return builder, a, b, c


class _Part:
    def __init__(self, name: str, bodies) -> None:
        self.name = name
        self._bodies = np.asarray(bodies, dtype=np.int32)

    def owned_bodies(self) -> np.ndarray:
        return self._bodies


class TestTheWeldRow(unittest.TestCase):
    def test_one_weld_row_at_the_as_built_relative_pose(self) -> None:
        from newton.solvers import SolverMuJoCo

        import robosimstudio as rss
        from robosimstudio.core.mechanisms import relative_pose
        from robosimstudio.scene.mechanisms import add_mechanism_rows

        builder, a, b, c = _builder()
        parts = [_Part("case", [a]), _Part("lid", [b]), _Part("post", [c]), _Part("table", [])]
        built = add_mechanism_rows(
            builder,
            parts,
            [
                rss.snap("lid_snap", "case", "lid", break_force=2.0),
                rss.join("glue", "table", "lid", state="broken"),
                rss.join("pin", "post", "case/case"),
            ],
        )
        self.assertEqual([m.row for m in built], [0, 1, 2])
        self.assertEqual([(m.body_a, m.body_b) for m in built], [(a, b), (-1, b), (c, a)])
        model = builder.finalize(device="cpu")
        eq = model.mujoco
        self.assertEqual(eq.equality_constraint_type.numpy().tolist(), [int(SolverMuJoCo.EqType.WELD)] * 3)
        self.assertEqual(eq.equality_constraint_body1.numpy().tolist(), [a, -1, c])
        self.assertEqual(eq.equality_constraint_body2.numpy().tolist(), [b, b, a])
        self.assertEqual(eq.equality_constraint_enabled.numpy().tolist(), [True, False, True])
        body_q = model.body_q.numpy()
        want = relative_pose(body_q[a], body_q[b])
        np.testing.assert_allclose(eq.equality_constraint_relpose.numpy()[0], want, atol=1e-6)
        np.testing.assert_allclose(built[0].rel_pose, want, atol=1e-6)
        np.testing.assert_allclose(eq.equality_constraint_relpose.numpy()[1], body_q[b], atol=1e-6)

    def test_it_refuses_two_static_parts_and_unknown_names(self) -> None:
        import robosimstudio as rss
        from robosimstudio.scene.mechanisms import add_mechanism_rows

        builder, a, _b, c = _builder()
        parts = [_Part("case", [a]), _Part("post", [c]), _Part("table", [])]
        with self.assertRaisesRegex(ValueError, "static"):
            add_mechanism_rows(builder, parts, [rss.join("x", "post", "table")])
        with self.assertRaisesRegex(KeyError, "no part called"):
            add_mechanism_rows(builder, parts, [rss.join("x", "case", "nothing")])
        with self.assertRaisesRegex(KeyError, "bodies called"):
            add_mechanism_rows(builder, parts, [rss.join("x", "case/lid", "post")])


class TestTheStretchReadsTheLoad(unittest.TestCase):
    def test_weld_force_against_the_measured_rows(self) -> None:
        """The numbers ``tests/test_mechanism_cpu.py`` measures on MuJoCo's C library: a 50 g part hung
        from the world by a weld (solref 0.02/1, solimp 0.9/0.95/1 mm/0.5/2, 500 Hz) settles 7.804 mm
        down under a 19.51 N pull and 0.367 mm under its own weight."""
        from robosimstudio.core.mechanisms import weld_force

        solref, solimp = (0.02, 1.0), (0.9, 0.95, 0.001, 0.5, 2.0)
        self.assertAlmostEqual(weld_force(7.804e-3, 0.05, solref, solimp, 0.002), 19.509, delta=0.05)
        self.assertAlmostEqual(weld_force(0.367e-3, 0.05, solref, solimp, 0.002), 0.4905, delta=0.005)
        self.assertEqual(weld_force(0.0, 0.05, solref, solimp), 0.0)


class _Rows:
    def __init__(self, enabled, relpose) -> None:
        import warp as wp

        self.equality_constraint_enabled = wp.array(np.asarray(enabled, dtype=bool), dtype=wp.bool, device="cpu")
        self.equality_constraint_relpose = wp.array(np.asarray(relpose, np.float32), dtype=wp.transform, device="cpu")


class _Model:
    def __init__(self, n_rows: int) -> None:
        import warp as wp

        self.body_mass = wp.array([0.4, 0.05], dtype=float, device="cpu")
        inertia = np.stack([np.eye(3) * 1e-4, np.eye(3) * 1e-5]).astype(np.float32)
        self.body_inertia = wp.array(inertia, dtype=wp.mat33, device="cpu")
        self.mujoco = _Rows([True] * n_rows, [[0, 0, 0, 0, 0, 0, 1]] * n_rows)


class _State:
    def __init__(self, body_q) -> None:
        import warp as wp

        self.body_q = wp.array(np.asarray(body_q, np.float32), dtype=wp.transform, device="cpu")


class TestTheStepper(unittest.TestCase):
    def test_a_snap_breaks_waits_to_come_apart_then_reforms(self) -> None:
        import robosimstudio as rss
        from robosimstudio.core.mechanisms import Mechanism, Mechanisms

        spec = rss.snap("lid_snap", "case", "lid", break_force=2.0)
        mated = np.array([0, 0, 0.034, 0, 0, 0, 1.0])
        model = _Model(1)
        mechanisms = Mechanisms(model, [Mechanism(spec=spec, body_a=0, body_b=1, row=0, rel_pose=mated)])
        mechanisms.dt = 0.002
        m = mechanisms["lid_snap"]

        def at(dz: float, angle: float = 0.0) -> _State:
            q = [0.0, 0.0, math.sin(angle / 2), math.cos(angle / 2)]
            return _State([[0, 0, 0.03, 0, 0, 0, 1], [0, 0, 0.064 + dz, *q]])

        mechanisms.after(at(0.0002), 0.02)  # its weight: ~0.5 N
        self.assertEqual((m.state, m.breaks), ("snapped", 0))
        self.assertLess(m.force, 2.0)
        mechanisms.after(at(0.0012), 0.02)  # ~3 N of stretch
        self.assertEqual((m.state, m.breaks), ("separate", 1))
        self.assertFalse(bool(model.mujoco.equality_constraint_enabled.numpy()[0]))
        mechanisms.after(at(0.001), 0.02)  # still inside pos_tol, but it has not come apart yet
        self.assertEqual(m.state, "separate")
        mechanisms.after(at(0.01), 0.02)  # 10 mm off: armed
        mechanisms.after(at(0.0015, angle=0.1), 0.02)  # home, but twisted past rot_tol
        self.assertEqual(m.state, "separate")
        mechanisms.after(at(0.0015), 0.02)
        self.assertEqual((m.state, m.snaps), ("snapped", 1))
        self.assertTrue(bool(model.mujoco.equality_constraint_enabled.numpy()[0]))
        np.testing.assert_allclose(model.mujoco.equality_constraint_relpose.numpy()[0], mated, atol=1e-6)
        mechanisms.reset()
        self.assertEqual((m.state, m.breaks, m.snaps, m.events), ("snapped", 0, 0, []))

    def test_a_join_stays_broken_and_set_state_switches(self) -> None:
        import robosimstudio as rss
        from robosimstudio.core.mechanisms import Mechanism, Mechanisms

        spec = rss.join("glue", "case", "lid", break_torque=1e-3)
        mated = np.array([0, 0, 0.034, 0, 0, 0, 1.0])
        model = _Model(1)
        mechanisms = Mechanisms(model, [Mechanism(spec=spec, body_a=0, body_b=1, row=0, rel_pose=mated)])
        twisted = _State([[0, 0, 0.03, 0, 0, 0, 1], [0, 0, 0.064, 0, 0, math.sin(0.1), math.cos(0.1)]])
        mechanisms.after(twisted, 0.02)
        self.assertEqual(mechanisms.states(), {"glue": "broken"})
        home = _State([[0, 0, 0.03, 0, 0, 0, 1], [0, 0, 0.064, 0, 0, 0, 1]])
        mechanisms.after(home, 0.02)
        self.assertEqual(mechanisms.states(), {"glue": "broken"})
        mechanisms.set_state("glue", "joined")
        self.assertEqual(mechanisms.states(), {"glue": "joined"})
        with self.assertRaises(ValueError):
            mechanisms.set_state("glue", "snapped")


if __name__ == "__main__":
    unittest.main()
