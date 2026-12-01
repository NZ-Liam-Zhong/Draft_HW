# SPDX-License-Identifier: Apache-2.0
"""``rss.seal`` and ``rss.stick``: the spec, the descriptor, the bag's rows, the ties' frame and the stepper.

What :mod:`robosimstudio.specs.mechanism`, :mod:`robosimstudio_materials.bag`,
:mod:`robosimstudio.scene.mechanisms`, :mod:`robosimstudio.core.mechanisms` and
the SuperDex bridge's ties promise without an engine: a seal and a stick refuse
what cannot be built and write their ``rss-mechanism/1`` descriptors; a bag
names the node pairs a seal holds (top over bottom, two rows a column, the
columns split into points); a seal adds no weld row and a stick none either; a
tie reads no stretch from a patch that moves, turns or curls, and reads a pull
that separates its pairs; the nearest point of a body's colliders is found
whatever the collider; and the stepper peels a point past its break force (not
on a squeeze), closes it again only once it has come apart and is pressed home,
draws it in over ``ZIP_IN``, and lets a stick's bonds go one by one.
"""

from __future__ import annotations

import unittest

import numpy as np

TIER = "fast"


class TestTheSpecs(unittest.TestCase):
    def test_seal_and_stick_are_flat_names(self) -> None:
        import robosimstudio as rss

        s = rss.seal("zip", "bag")
        self.assertEqual(
            (s.type, s.a, s.b, s.initial_state, s.states), ("seal", "bag", "", "closed", ("closed", "open"))
        )
        self.assertEqual(
            (s.points, s.inset, s.hold, s.break_force, s.pos_tol, s.release_tol), (3, 0, 500.0, 1.5, 0.003, 0.006)
        )
        t = rss.stick("glue", "label", "phone", break_force=0.05)
        self.assertEqual(
            (t.type, t.a, t.b, t.states, t.reach, t.hold),
            ("stick", "label", "phone", ("stuck", "peeled"), 0.004, 2000.0),
        )
        self.assertTrue(rss.SEAL_500HZ.backend_for("bag").solver == "superdex")
        self.assertEqual(rss.SEAL_500HZ.backend_for("rigid").solver, "mujoco")

    def test_they_refuse_what_cannot_be_built(self) -> None:
        import robosimstudio as rss
        from robosimstudio.specs import MechanismSpec

        for bad in (
            lambda: rss.seal("z", "bag", points=0),
            lambda: rss.seal("z", "bag", inset=-1),
            lambda: rss.seal("z", "bag", state="joined"),
            lambda: rss.seal("z", "bag", pos_tol=0.004, release_pos_tol=0.003),
            lambda: rss.stick("g", "label", "label"),
            lambda: rss.stick("g", "label", "phone", state="closed"),
            lambda: MechanismSpec(
                name="z",
                type="seal",
                a="bag",
                b="other",
                initial_state="closed",
                points=3,
                inset=0,
                pos_tol=0.003,
                rot_tol=0.3,
                hold=500.0,
            ),
            lambda: MechanismSpec(
                name="z",
                type="seal",
                a="bag",
                b="",
                initial_state="closed",
                points=3,
                inset=0,
                pos_tol=0.003,
                rot_tol=0.3,
                hold=500.0,
                break_torque=1.0,
            ),
            lambda: rss.join("j", "a", "b", break_force=1.0).__class__(
                name="j", type="join", a="a", b="b", initial_state="joined", points=3
            ),
        ):
            with self.assertRaises(ValueError):
                bad()

    def test_the_descriptors(self) -> None:
        import robosimstudio as rss

        d = rss.seal("zip", "bag", break_force=2.0).descriptor(
            bodies=("/root/Mechanisms/zip/bottom_0", "/root/Mechanisms/zip/top_0"),
            joints={"closed": ["/root/Mechanisms/zip/closed_0"]},
        )
        self.assertEqual((d["schema"], d["type"], d["initial_state"]), ("rss-mechanism/1", "seal", "closed"))
        self.assertEqual(d["states"], {"closed": {"joints": ["/root/Mechanisms/zip/closed_0"]}, "open": {"joints": []}})
        self.assertEqual(d["break"], {"force": 2.0, "torque": None, "from_state": "closed", "to_state": "open"})
        self.assertEqual(
            d["triggers"],
            {
                "close": {
                    "from_state": "open",
                    "to_state": "closed",
                    "pos_tol_m": 0.003,
                    "rot_tol_rad": 0.35,
                    "release_pos_tol_m": 0.006,
                }
            },
        )
        self.assertEqual(d["params"]["points_count"], 3)
        t = rss.stick("glue", "label", "phone", break_force=0.05).descriptor(extra_params={"attachments": ["/a"]})
        self.assertEqual((t["type"], t["bodies"], t["states"]["stuck"]["joints"]), ("stick", ["label", "phone"], []))
        self.assertEqual(t["break"]["force"], 0.05)
        self.assertEqual(t["params"]["attachments"], ["/a"])


class TestTheBagsRows(unittest.TestCase):
    def test_top_over_bottom_two_rows_a_column_split_across_the_mouth(self) -> None:
        from robosimstudio_materials.bag import bag, bag_mesh

        spec = bag(size=(0.16, 0.12), cells=(16, 12))
        rows = spec.seal_rows(3, inset=1)
        self.assertEqual([len(r["top"]) for r in rows], [8, 8, 6])  # columns 1..11 in three, two rows each
        vertices, *_ = bag_mesh(0.16, 0.12, (16, 12), spec.lip_cells, 0.008, spec.lip_angle)
        cols = np.concatenate([r["columns"] for r in rows])
        self.assertEqual(sorted(set(cols.tolist())), list(range(1, 12)))  # not the sewn sides (0, 12)
        for r in rows:
            vt, vb = vertices[r["top"]], vertices[r["bottom"]]
            np.testing.assert_allclose(vt[:, :2], vb[:, :2], atol=1e-12)  # each top node over its bottom one
            np.testing.assert_allclose(vt[:, 2] - vb[:, 2], 0.008, atol=1e-12)
            np.testing.assert_allclose(sorted(set(np.round(vt[:, 0], 6))), [0.14, 0.15])  # rows 14, 15 of 16
        with self.assertRaises(ValueError):
            spec.seal_rows(12)
        with self.assertRaises(ValueError):
            spec.seal_rows(3, inset=16)


class _Bag:
    """A built bag as add_mechanism_rows sees it: a name, a spec, its particles."""

    def __init__(self, name="bag", start=100) -> None:
        from robosimstudio_materials.bag import bag

        self.name = name
        self.spec = bag(name=name, size=(0.16, 0.12), cells=(16, 12))
        self.start = start

    def owned_particles(self) -> np.ndarray:
        return np.arange(self.start, self.start + 436)

    def owned_bodies(self) -> np.ndarray:
        return np.zeros(0, np.int32)


class _Body:
    def __init__(self, name, bodies) -> None:
        self.name = name
        self._bodies = np.asarray(bodies, np.int32)

    def owned_bodies(self) -> np.ndarray:
        return self._bodies

    def owned_particles(self) -> np.ndarray:
        return np.zeros(0, np.int64)


class TestTheBuild(unittest.TestCase):
    def test_a_seal_adds_no_row_and_names_its_pairs(self) -> None:
        import newton
        from newton.solvers import SolverMuJoCo

        import robosimstudio as rss
        from robosimstudio.scene.mechanisms import add_mechanism_rows

        builder = newton.ModelBuilder()
        SolverMuJoCo.register_custom_attributes(builder)
        box = builder.add_body(label="phone")
        builder.add_shape_box(box, hx=0.07, hy=0.035, hz=0.005)
        label = _Bag("label", start=0)
        label.owned_particles = lambda: np.arange(500, 563)
        parts = [_Bag(), _Body("phone", [box]), label]
        built = add_mechanism_rows(builder, parts, [rss.seal("zip", "bag"), rss.stick("glue", "label", "phone")])
        seal, glue = built
        self.assertEqual((seal.all_rows, glue.all_rows), ((), ()))
        self.assertEqual(seal.deformable, "bag")
        self.assertEqual([len(p.a_nodes) for p in seal.points], [8, 8, 6])
        self.assertTrue(all(p.a_nodes.min() >= 100 for p in seal.points))  # model particle indices
        self.assertEqual((glue.body_b, glue.deformable), (box, "label"))
        model = builder.finalize(device="cpu")
        self.assertEqual(int(model.mujoco.equality_constraint_type.numpy().size), 0)
        with self.assertRaisesRegex(TypeError, "not a bag"):
            add_mechanism_rows(builder, parts, [rss.seal("zip2", "phone")])
        with self.assertRaisesRegex(ValueError, "no particles"):
            add_mechanism_rows(builder, parts, [rss.stick("g2", "phone", "phone/phone")])


class TestTheNearestPointOfAnyCollider(unittest.TestCase):
    def test_box_capsule_and_mesh(self) -> None:
        import newton
        import warp as wp

        from robosimstudio.scene.mechanisms import nearest_on_body

        builder = newton.ModelBuilder()
        a = builder.add_body(label="a")
        builder.add_shape_box(a, hx=0.05, hy=0.03, hz=0.01)
        b = builder.add_body(label="b")
        builder.add_shape_capsule(b, radius=0.02, half_height=0.05)  # along its z
        c = builder.add_body(label="c")
        import trimesh

        ico = trimesh.creation.icosphere(subdivisions=3, radius=0.03)
        builder.add_shape_mesh(
            c,
            xform=wp.transform((0.0, 0.0, 0.01), wp.quat_identity()),
            mesh=newton.Mesh(np.asarray(ico.vertices, np.float32), np.asarray(ico.faces, np.int32).reshape(-1)),
        )
        model = builder.finalize(device="cpu")
        near, normal, dist = nearest_on_body(model, a, [[0.01, 0.0, 0.0115], [0.0, 0.0, 0.005]])
        np.testing.assert_allclose(near[0], [0.01, 0.0, 0.01], atol=1e-9)
        np.testing.assert_allclose(normal[0], [0, 0, 1], atol=1e-9)
        self.assertAlmostEqual(dist[0], 0.0015, places=9)
        self.assertAlmostEqual(dist[1], -0.005, places=9)  # inside: negative, the way out along +z
        np.testing.assert_allclose(normal[1], [0, 0, 1], atol=1e-9)
        near, normal, dist = nearest_on_body(model, b, [[0.03, 0.0, 0.0]])  # beside the cylinder part
        self.assertAlmostEqual(float(np.linalg.norm(near[0, :2])), 0.02, delta=0.001)  # tessellated: within 1 mm
        self.assertGreater(normal[0, 0], 0.95)
        near, normal, dist = nearest_on_body(model, c, [[0.0, 0.0, 0.05]])  # over the mesh's top
        self.assertAlmostEqual(dist[0], 0.05 - 0.04, delta=5e-4)
        self.assertGreater(normal[0, 2], 0.99)


def _bridge_cls():
    from robosimstudio.engines.superdex.bridge import SuperdexBridge

    return SuperdexBridge


def _rot(axis, angle):
    from robosimstudio.core.math import quat_from_axis_angle, quat_to_mat

    return quat_to_mat(quat_from_axis_angle(np.asarray(axis, float), angle))


class TestTheTieFrame(unittest.TestCase):
    """The pure part of ``SuperdexBridge.tie``: its frames, targets and stretch."""

    def setUp(self) -> None:
        # two columns of two pairs: top nodes 8 mm over bottom ones, rows 10 mm apart along x, columns along y
        xb = np.array([[0.0, 0.0, 0.0], [0.01, 0.0, 0.0], [0.0, 0.01, 0.0], [0.01, 0.01, 0.0]])
        self.xa, self.xb = xb + np.array([0.0, 0.0, 0.008]), xb
        self.offsets = self.xa - self.xb
        self.rest = np.concatenate([self.xa, self.xb])
        self.frames = np.array([0, 0, 1, 1])

    def stretch(self, xa, xb):
        bridge = _bridge_cls()
        turn = bridge._tie_turn(xa, xb, self.rest, self.frames)
        return (xa - xb) - np.einsum("nij,nj->ni", turn, self.offsets)

    def test_moved_and_turned_whole_it_reads_nothing(self) -> None:
        r = _rot([0.3, 1.0, 0.2], 0.9)
        shift = np.array([0.1, -0.2, 0.3])
        np.testing.assert_allclose(self.stretch(self.xa @ r.T + shift, self.xb @ r.T + shift), 0.0, atol=1e-12)

    def test_a_curled_column_does_not_read_as_a_pull_on_another(self) -> None:
        xa, xb = self.xa.copy(), self.xb.copy()
        r = _rot([0, 1, 0], 0.5)  # column 1 (pairs 2, 3) turned about its own row line, rigidly
        c = np.concatenate([xa[2:], xb[2:]]).mean(axis=0)
        xa[2:], xb[2:] = (xa[2:] - c) @ r.T + c, (xb[2:] - c) @ r.T + c
        np.testing.assert_allclose(self.stretch(xa, xb), 0.0, atol=1e-12)
        # one frame for all four would read the curl as a stretch of millimetres
        bridge = _bridge_cls()
        one = bridge._tie_turn(xa, xb, self.rest, np.zeros(4, np.int64))
        self.assertGreater(np.abs((xa - xb) - np.einsum("nij,nj->ni", one, self.offsets)).max(), 1e-3)

    def test_pulled_apart_it_reads_the_pull_and_aims_both_sides_back(self) -> None:
        xa = self.xa.copy()
        xa[:2, 2] += 0.002  # column 0's top nodes pulled 2 mm up
        s = self.stretch(xa, self.xb)
        self.assertGreater(np.linalg.norm(s[:2], axis=1).min(), 1e-3)
        bridge = _bridge_cls()
        targets = bridge._tie_targets(xa, self.xb, self.offsets, self.rest, self.frames)
        mid = 0.5 * (xa + self.xb)
        np.testing.assert_allclose(
            targets[:4] - targets[4:],
            np.einsum("nij,nj->ni", bridge._tie_turn(xa, self.xb, self.rest, self.frames), self.offsets),
            atol=1e-12,
        )
        np.testing.assert_allclose(0.5 * (targets[:4] + targets[4:]), mid, atol=1e-12)
        lead = np.full((4, 3), 1e-4)
        led = bridge._tie_targets(xa, self.xb, self.offsets, self.rest, self.frames, lead)
        np.testing.assert_allclose(led - targets, np.concatenate([lead, lead]), atol=1e-12)


class _FakeBridge:
    """The bridge calls the stepper makes, on a node array the test moves: ties, pins and their reads."""

    def __init__(self, positions: np.ndarray, start: int = 0) -> None:
        self.x = np.asarray(positions, float)
        self.start = start
        self.pins: dict[int, dict] = {}
        self.seq = 0
        self.unpinned: list[int] = []

    def _xy(self, a, b):
        return self.x[np.asarray(a) - self.start], self.x[np.asarray(b) - self.start]

    def tie(self, entity, a, b, *, stiffness, offsets=None, rest=None, frames=None):
        self.seq += 1
        self.pins[self.seq] = {"tie": True, "offsets": np.asarray(offsets, float), "rest": rest, "frames": frames}
        return self.seq

    def set_tie_offsets(self, pin, offsets):
        self.pins[pin]["offsets"] = np.asarray(offsets, float)

    def tie_stretch(self, entity, a, b, offsets, rest, frames=None, *, turned=False):
        xa, xb = self._xy(a, b)
        frames = np.zeros(len(xa), np.int64) if frames is None else frames
        held = np.einsum("nij,nj->ni", _bridge_cls()._tie_turn(xa, xb, np.asarray(rest), frames), offsets)
        return ((xa - xb) - held, held) if turned else (xa - xb) - held

    def tie_offsets_now(self, entity, a, b, rest, frames=None):
        xa, xb = self._xy(a, b)
        frames = np.zeros(len(xa), np.int64) if frames is None else frames
        turn = _bridge_cls()._tie_turn(xa, xb, np.asarray(rest), frames)
        return np.einsum("nji,nj->ni", turn, xa - xb)

    def pin_nodes(self, entity, nodes, targets, stiffness=2000.0):
        self.seq += 1
        self.pins[self.seq] = {"nodes": np.asarray(nodes), "k": stiffness}
        return self.seq

    def ride(self, pin, body, local, feedback=False, feedback_cap=None):
        self.pins[pin].update(body=body, local=np.asarray(local, float), cap=feedback_cap)

    def pin_pull(self, pin, positions=None):
        p = self.pins[pin]
        return p["k"] * (self.x[p["nodes"] - self.start] - p["local"])  # the body at the origin, unturned

    def has_pin(self, pin):
        return pin in self.pins

    def unpin(self, pin):
        self.pins.pop(pin)
        self.unpinned.append(pin)


class _Pipeline:
    control_hz = 50.0
    sim_time = 0.0

    def __init__(self, state) -> None:
        self.state_0 = state


class _State:
    def __init__(self, x, body_q=None) -> None:
        import warp as wp

        self.particle_q = wp.array(np.asarray(x, np.float32), dtype=wp.vec3, device="cpu")
        self.body_q = wp.array(
            np.asarray(body_q if body_q is not None else [[0, 0, 0, 0, 0, 0, 1]], np.float32),
            dtype=wp.transform,
            device="cpu",
        )


class _Model:
    def __init__(self) -> None:
        import warp as wp

        self.body_mass = wp.array([0.2], dtype=float, device="cpu")
        self.body_inertia = wp.array(np.eye(3, dtype=np.float32)[None] * 1e-4, dtype=wp.mat33, device="cpu")


class TestTheSealStepper(unittest.TestCase):
    def setUp(self) -> None:
        import robosimstudio as rss
        from robosimstudio.core.mechanisms import Mechanism, Mechanisms, SealPoint

        # one point of four pairs: tops (0..3) 8 mm over bottoms (4..7)
        xb = np.array([[0.0, 0.0, 0.0], [0.01, 0.0, 0.0], [0.0, 0.01, 0.0], [0.01, 0.01, 0.0]])
        self.x = np.concatenate([xb + np.array([0.0, 0.0, 0.008]), xb])
        self.spec = rss.seal("zip", "bag", points=1, break_force=1.0, pos_tol=0.003)
        point = SealPoint(a_nodes=np.arange(4), b_nodes=np.arange(4, 8), frames=np.array([0, 0, 1, 1]), stiffness=500.0)
        m = Mechanism(
            spec=self.spec,
            body_a=-1,
            body_b=-1,
            row=-1,
            rel_pose=np.array([0, 0, 0, 0, 0, 0, 1.0]),
            rows={"closed": (), "open": ()},
            points=[point],
            deformable="bag",
        )
        self.bridge = _FakeBridge(self.x)
        self.stepper = Mechanisms(_Model(), [m])
        self.stepper.pipeline = _Pipeline(_State(self.x))
        self.stepper.attach_host(lambda name: self.bridge)
        self.stepper.pin(_State(self.x))
        self.m, self.point = m, point

    def step(self, n=1):
        for _ in range(n):
            self.stepper.after(_State(self.bridge.x), 0.02)

    def test_tied_at_the_build_and_holds_at_rest(self) -> None:
        self.assertEqual(len(self.bridge.pins), 1)
        self.step(3)
        self.assertEqual((self.m.state, self.point.joined), ("closed", True))
        self.assertAlmostEqual(self.point.force, 0.0)

    def test_a_squeeze_does_not_pull_it_apart(self) -> None:
        self.bridge.x[:4, 2] -= 0.003  # the lips pressed 3 mm closer than closed
        self.step()
        self.assertEqual(self.m.state, "closed")
        self.assertLess(self.point.force, 1e-9)

    def test_peels_past_its_break_force_and_closes_only_once_apart_then_home(self) -> None:
        self.bridge.x[:4, 2] += 0.0009  # 0.9 mm up on four pairs: 0.5 * 500 * 4 * 0.0009 = 0.9 N
        self.step()
        self.assertEqual(self.m.state, "closed")
        self.assertAlmostEqual(self.point.force, 0.9, places=6)
        self.bridge.x[:4, 2] += 0.0002  # 1.1 N
        self.step()
        self.assertEqual((self.m.state, self.point.joined, self.point.breaks), ("open", False, 1))
        self.assertEqual(self.bridge.pins, {})  # untied
        self.step(3)  # still within pos_tol of closed, but never came apart: stays open
        self.assertEqual(self.m.state, "open")
        self.bridge.x[:4, 2] += 0.008  # 9 mm apart: armed
        self.step()
        self.assertTrue(self.point.armed)
        self.bridge.x[:4, 2] -= 0.0075  # pressed back to 1.6 mm over closed
        self.step()
        self.assertEqual((self.m.state, self.point.closes, self.point.zip_in), ("closed", 1, 0.0))
        tie = next(iter(self.bridge.pins))
        np.testing.assert_allclose(self.bridge.pins[tie]["offsets"][:, 2], 0.008 + 0.0016, atol=1e-9)  # where pressed
        self.step(2)
        self.assertLess(self.point.zip_in, 1.0)
        self.bridge.x[:4, 2] -= 0.0016  # the tie draws the lips in (here, by hand: no engine)
        self.step(10)  # over ZIP_IN (0.2 s at 50 Hz): drawn in to closed
        self.assertEqual(self.point.zip_in, 1.0)
        np.testing.assert_allclose(self.bridge.pins[tie]["offsets"][:, 2], 0.008, atol=1e-9)
        self.assertEqual([e[1:] for e in self.m.events], [("closed", "open"), ("open", "closed")])

    def test_set_state_and_reset(self) -> None:
        self.stepper.set_state("zip", "open")
        self.assertEqual((self.m.state, self.bridge.pins), ("open", {}))
        self.stepper.set_state("zip", "closed")
        self.assertEqual((self.m.state, len(self.bridge.pins)), ("closed", 1))
        self.bridge.x[:4, 2] += 0.01
        self.step()
        self.assertEqual(self.m.state, "open")
        self.bridge.pins.clear()  # what the engine's restore_rest does
        self.bridge.x[:] = self.x
        self.stepper.reset()
        self.assertEqual((self.m.state, self.m.breaks, len(self.bridge.pins)), ("closed", 0, 1))


class TestTheStickStepper(unittest.TestCase):
    def test_bonds_let_go_one_by_one_then_it_is_peeled(self) -> None:
        import robosimstudio as rss
        from robosimstudio.core.mechanisms import Mechanism, Mechanisms, Pin

        x = np.array([[0.0, 0.0, 0.001], [0.01, 0.0, 0.001], [0.02, 0.0, 0.001]])
        spec = rss.stick("glue", "label", "phone", break_force=0.5, hold=1000.0)
        m = Mechanism(
            spec=spec,
            body_a=-1,
            body_b=0,
            row=-1,
            rel_pose=np.array([0, 0, 0, 0, 0, 0, 1.0]),
            rows={"stuck": (), "peeled": ()},
            deformable="label",
        )
        m.make_pins = lambda model, state: [
            Pin(
                entity="label",
                nodes=np.arange(3),
                body=0,
                local=x.copy(),
                stiffness=1000.0,
                feedback=True,
                each=True,
                cap=0.5,
            )
        ]
        bridge = _FakeBridge(x)
        stepper = Mechanisms(_Model(), [m])
        stepper.pipeline = _Pipeline(_State(x))
        stepper.attach_host(lambda name: bridge)
        stepper.pin(_State(x))
        self.assertEqual((len(bridge.pins), m.bonds), (3, 3))
        self.assertTrue(all(p.get("cap") == 0.5 for p in bridge.pins.values()))
        bridge.x[0, 2] += 0.0006  # 0.6 N on the first bond
        stepper.after(_State(bridge.x), 0.02)
        self.assertEqual((m.state, m.bonds, m.peeled), ("stuck", 2, 1))
        bridge.x[1:, 2] += 0.001
        stepper.after(_State(bridge.x), 0.02)
        self.assertEqual((m.state, m.bonds, m.peeled), ("peeled", 0, 3))
        stepper.set_state("glue", "stuck")
        self.assertEqual((m.state, m.bonds, len(bridge.pins)), ("stuck", 3, 3))


if __name__ == "__main__":
    unittest.main()
