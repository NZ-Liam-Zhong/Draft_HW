# SPDX-License-Identifier: Apache-2.0
"""Joins between two parts, stepped: a weld that breaks when pulled too hard, and a snap that re-forms.

The compiler builds one MuJoCo weld equality row per mechanism, between the two
parts' bodies, with the relative pose they were built at (the *mated* pose) and
switched on in the joined states (``robosimstudio.scene.mechanisms``). This
module is what switches it afterwards, once per control step, host-side, the
way :class:`~robosimstudio.core.suction.Suction` switches a cup's weld: write
``model.mujoco.equality_constraint_enabled`` (and ``_relpose``), then
:meth:`~newton.solvers.SolverMuJoCo.notify_model_changed` with
``CONSTRAINT_PROPERTIES``, which copies them into arrays a captured graph
already reads -- so a break and a re-snap cost no recapture.

**What the weld carries is read off its stretch.** A MuJoCo equality is a soft
constraint: under a steady load ``F`` it settles at a residual ``x`` with

    F = m_eff * k * x * d^2 / (1 - d)

where ``k = 1 / (dmax^2 tc^2 zeta^2)`` comes from the row's ``solref``
``(tc, zeta)``, ``d`` is its impedance at ``x`` (``solimp``; MuJoCo's reference
acceleration is ``-k d x``, and the regulariser is ``(1 - d) / d`` times the
row's inverse weight), and ``m_eff`` is the two bodies' reduced mass, the
inverse weight MuJoCo regularises the row with (its ``diagApprox``). The torque
is the same with the reduced rotational inertia (the mean inverse principal
moment) and the residual angle, times a quarter: the weld's rotational rows are
the half-angle, on a Jacobian scaled by a half. Measured on MuJoCo's C library
(``tests/test_mechanisms.py``): a 50 g and a 500 g part hung from the world by
a weld under 0-20 N and 0.05 N m read within 1 % of the load. This is suction's wrench-tier idea (the pull
a stiff seal would feel at its stretch), with the stiffness the weld actually
has rather than a chosen one. It is quasi-static: a hard impact reads as its
peak and can break a join, as a hard impact does.

A **join** goes ``joined`` -> ``broken`` past ``break_force`` or
``break_torque`` and stays broken. A **snap** goes ``snapped`` -> ``separate``
the same way, and back to ``snapped`` -- the row re-anchored to the mated pose
-- once the parts have first come apart past ``release_pos_tol`` (or twice
``rot_tol``) and are then brought within ``pos_tol`` and ``rot_tol`` of it: the
hysteresis that keeps a snap that just popped from re-forming on the spot.

A **screw** (``rss.screw``) has three states and three rows. ``seated`` is the
weld above (one row, the seated pose), cracked by the *loosening* torque about
the screw's axis -- the twist component of the weld's residual, read the same
way -- past ``crack_torque``, or by a pull past ``break_force``. ``threaded`` is
two more WELD rows with ``torquescale`` 0: each pins one point of the screw's
axis (its origin, and a point ``anchor_len`` along it) to a point on the hole's
axis, so together they lock the four off-axis degrees of freedom and the axial
position, and leave the turn about the axis free. MuJoCo has no helical
constraint, and a free body cannot change joint type at run time, so the helix
is closed here: every control step the stepper reads the turn (unwrapped from
the twist about the axis) and moves both rows' hole-side points to
``travel = pitch * turn / 2 pi`` along the axis. The screw lags its helix by at
most one control step's turn (a 1 mm pitch at 2 rev/s: 40 um), and it is not
back-driven: pushing it along the axis does not turn it, as a real thread's
friction does not. While threaded the screw's free joint carries
``thread_friction`` as MuJoCo ``frictionloss`` on its rotational dofs (an
implicit Coulomb torque), switched off in the other states. Turned out past
``thread_len`` it goes ``loose`` (every row off); turned back in to within
``seat_pos_tol`` of the seat (once it has been out by twice that) it seats, the
weld re-anchored at the seat with the turn it has. A loose screw brought within
``pos_tol`` and ``rot_tol`` of the axis, no further out than ``pos_tol`` past
the thread entry, engages at the depth it stands at (at most ``seat_pos_tol``
inside the entry, so it does not come free again on the next step) -- once it
has first got ``release_pos_tol`` away from there since it came free.

One world: rows and reads address world 0 (the compiler refuses to replicate a
scene with mechanisms).
"""

from __future__ import annotations

import math
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .math import mat_to_quat, quat_from_axis_angle, quat_inverse, quat_multiply, quat_to_mat

__all__ = [
    "ROTATION_SCALE",
    "Mechanism",
    "Mechanisms",
    "pose_error",
    "relative_pose",
    "screw_coordinates",
    "twist_angle",
    "weld_force",
    "weld_impedance",
]

_MIN_IMP, _MAX_IMP = 1e-4, 0.9999
"""MuJoCo's clamp on a constraint's impedance (``mjMINIMP``, ``mjMAXIMP``)."""


def weld_impedance(x: float, solimp: Sequence[float]) -> float:
    """MuJoCo's impedance ``d`` at residual ``x`` for ``solimp = (d0, dwidth, width, midpoint, power)``."""
    d0, dwidth, width, mid, power = (float(v) for v in solimp[:5])
    x = abs(float(x))
    if width <= 0.0 or x >= width:
        d = dwidth
    else:
        y = x / width
        if power == 1.0:
            f = y
        elif y <= mid:
            f = y**power / mid ** (power - 1.0)
        else:
            f = 1.0 - (1.0 - y) ** power / (1.0 - mid) ** (power - 1.0)
        d = d0 + f * (dwidth - d0)
    return min(max(d, _MIN_IMP), _MAX_IMP)


def weld_force(
    x: float,
    inertia: float,
    solref: Sequence[float],
    solimp: Sequence[float],
    dt: float = 0.0,
    residual: float | None = None,
) -> float:
    """The steady load a MuJoCo weld row carries at residual ``x``: ``inertia * k * x * d^2 / (1 - d)``.

    Args:
        x: The residual: a distance [m] for the force, an angle [rad] for the torque.
        inertia: The reduced mass [kg] (or rotational inertia [kg m^2]) the row
            is regularised with.
        solref: ``(timeconst, dampratio)``; a negative pair is MuJoCo's direct
            ``(-stiffness, -damping)``.
        solimp: The row's impedance parameters.
        dt: The solver's step, for MuJoCo's floor of two steps on ``timeconst``.
        residual: What the impedance is read at: MuJoCo reads one for the
            whole weld, at the norm of all six residuals (the position, and
            the half-angle's sine); ``x`` when not given.
    """
    d = weld_impedance(x if residual is None else residual, solimp)
    tc, zeta = float(solref[0]), float(solref[1])
    if tc <= 0.0:
        k = -tc
    else:
        tc = max(tc, 2.0 * float(dt))
        dmax = float(solimp[1])
        k = 1.0 / max(dmax * dmax * tc * tc * zeta * zeta, 1e-12)
    return float(inertia) * k * abs(float(x)) * d * d / (1.0 - d)


ROTATION_SCALE = 0.25
"""A weld's rotational rows are the half-angle on a half-scaled Jacobian: the torque is a quarter of
:func:`weld_force` read on the whole angle with the rotational inertia."""


def _pose_inv(a: np.ndarray) -> np.ndarray:
    ra = quat_to_mat(a[3:7])
    return np.concatenate([-(ra.T @ a[:3]), mat_to_quat(ra.T)])


def _pose_mul(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    ra, rb = quat_to_mat(a[3:7]), quat_to_mat(b[3:7])
    return np.concatenate([a[:3] + ra @ b[:3], mat_to_quat(ra @ rb)])


def relative_pose(pose_a: Any, pose_b: Any) -> np.ndarray:
    """``b`` in ``a``'s frame, ``(x, y, z, qx, qy, qz, qw)``; ``None`` for either is the world frame."""
    ident = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0])
    a = ident if pose_a is None else np.asarray(pose_a, dtype=np.float64).reshape(7)
    b = ident if pose_b is None else np.asarray(pose_b, dtype=np.float64).reshape(7)
    return _pose_mul(_pose_inv(a), b)


def pose_error(rel: np.ndarray, mated: np.ndarray) -> tuple[float, float]:
    """How far ``rel`` is from ``mated``: ``(distance [m], angle [rad])``."""
    dp = float(np.linalg.norm(np.asarray(rel[:3]) - np.asarray(mated[:3])))
    dot = abs(float(np.dot(np.asarray(rel[3:7]), np.asarray(mated[3:7]))))
    return dp, 2.0 * math.acos(min(1.0, dot))


def _wrap(angle: float) -> float:
    return (float(angle) + math.pi) % (2.0 * math.pi) - math.pi


def twist_angle(q: Any, q_ref: Any, axis: Any) -> float:
    """The twist [rad] about ``axis`` taking ``q_ref`` to ``q`` (both xyzw, ``axis`` in their common frame), in (-pi, pi]."""
    dq = quat_multiply(q, quat_inverse(q_ref))
    return _wrap(2.0 * math.atan2(float(np.dot(dq[:3], axis)), float(dq[3])))


def screw_coordinates(rel: Any, seat: Any, axis_a: Any, axis_b: Any) -> tuple[float, float, float, float]:
    """Where a screw stands against its hole: ``(travel [m], lateral [m], tilt [rad], twist [rad])``.

    ``rel`` is the screw in the hole's frame, ``seat`` its seated pose there;
    ``axis_a`` the axis in the hole's frame (pointing out), ``axis_b`` the same
    axis in the screw's frame. Travel is how far out of its seat along the
    axis, lateral how far off the axis, tilt the angle between the screw's axis
    and the hole's, twist its turn about the axis from the seated orientation.
    """
    rel = np.asarray(rel, dtype=np.float64)
    seat = np.asarray(seat, dtype=np.float64)
    d = rel[:3] - seat[:3]
    travel = float(np.dot(d, axis_a))
    lateral = float(np.linalg.norm(d - travel * np.asarray(axis_a)))
    now = quat_to_mat(rel[3:7]) @ np.asarray(axis_b)
    tilt = math.acos(min(1.0, max(-1.0, float(np.dot(now, axis_a)))))
    return travel, lateral, tilt, twist_angle(rel[3:7], seat[3:7], axis_a)


@dataclass
class Mechanism:
    """One built mechanism: its spec, its weld row, and the state it is in.

    ``spec`` is the :class:`~robosimstudio.specs.mechanism.MechanismSpec`,
    read by attribute (this layer names nothing above it).
    """

    spec: Any
    body_a: int
    """Body ``a``'s model index; -1 is the world (a static part)."""
    body_b: int
    row: int
    """The weld row in ``model.mujoco.equality_constraint_*``."""
    rel_pose: np.ndarray
    """The mated pose: ``b`` in ``a``'s frame as built, ``(x, y, z, qx, qy, qz, qw)``."""
    state: str = ""
    armed: bool = True
    """A snap in its free state may re-form: it has come apart past the release tolerance since it broke."""
    breaks: int = 0
    """How many times it broke since the last reset."""
    snaps: int = 0
    """How many times a snap re-formed since the last reset."""
    force: float = 0.0
    """The pull [N] its weld carried at the last step, 0 while off."""
    torque: float = 0.0
    """The twist [N m] its weld carried at the last step, 0 while off."""
    peak_force: float = 0.0
    """The largest :attr:`force` since the last reset."""
    peak_torque: float = 0.0
    gap: float = 0.0
    """How far [m] from the mated pose the parts were at the last step."""
    angle: float = 0.0
    """How far [rad] in rotation."""
    mass: float = 0.0
    """The reduced mass [kg] the stretch is read against."""
    inertia: float = 0.0
    """The reduced rotational inertia [kg m^2]."""
    events: list[tuple[float, str, str]] = field(default_factory=list)
    """``(sim time, from state, to state)`` for every switch since the last reset."""
    rows: dict[str, tuple[int, ...]] = field(default_factory=dict)
    """State -> the weld rows on in it. A join or snap: ``{joined: (row,), free: ()}``."""

    # -- a screw ---------------------------------------------------------------
    axis: np.ndarray | None = None
    """A screw: its unit axis in ``a``'s (the hole's) frame, pointing out of the hole."""
    axis_b: np.ndarray | None = None
    """The same axis in ``b``'s (the screw's) frame."""
    anchor_len: float = 0.0
    """How far [m] along the axis the second threaded row's point is from the screw's origin."""
    friction_dofs: tuple[int, ...] = ()
    """The screw's free-joint rotational dofs that carry the thread friction (model dof indices)."""
    friction_weights: tuple[float, ...] = ()
    """``thread_friction`` times these is each dof's ``frictionloss`` while threaded."""
    travel: float = 0.0
    """How far [m] out of its seat along the axis the screw stood at the last step."""
    lateral: float = 0.0
    """How far [m] off the axis."""
    tilt: float = 0.0
    """The angle [rad] between its axis and the hole's."""
    turn: float = 0.0
    """Its turn [rad] about the axis from the seated orientation, unwrapped while threaded."""
    thread_travel: float = 0.0
    """Where the helix holds it [m] out of its seat (the threaded rows' anchor)."""
    seat_q: np.ndarray | None = None
    """The orientation (xyzw, in ``a``'s frame) the seated weld holds: the mated one, turned as it seated."""
    cracks: int = 0
    unthreads: int = 0
    engages: int = 0
    seats: int = 0
    _entry: tuple[float, float] = (0.0, 0.0)
    """``(travel, turn)`` the helix is referenced to."""
    _twist_prev: float = 0.0

    def __post_init__(self) -> None:
        if not self.rows:
            states = self.spec.states
            self.rows = {state: ((self.row,) if state == states[0] else ()) for state in states}

    @property
    def name(self) -> str:
        return self.spec.name

    @property
    def is_screw(self) -> bool:
        return self.spec.type == "screw"

    @property
    def all_rows(self) -> tuple[int, ...]:
        """Every weld row it owns, in every state."""
        return tuple(r for rows in self.rows.values() for r in rows)

    @property
    def joined(self) -> bool:
        """Whether its weld is on."""
        return self.state == self.spec.joined_state

    def report(self) -> dict[str, Any]:
        """What it is doing, JSON-ready."""
        out = {
            "name": self.name,
            "type": self.spec.type,
            "state": self.state,
            "joined": self.joined,
            "breaks": self.breaks,
            "snaps": self.snaps,
            "force_n": round(self.force, 6),
            "torque_nm": round(self.torque, 6),
            "peak_force_n": round(self.peak_force, 6),
            "peak_torque_nm": round(self.peak_torque, 6),
            "gap_m": round(self.gap, 6),
            "angle_rad": round(self.angle, 6),
            "break_force_n": self.spec.break_force,
            "break_torque_nm": self.spec.break_torque,
            "events": [list(e) for e in self.events],
        }
        if self.is_screw:
            out.update(
                travel_m=round(self.travel, 6),
                thread_travel_m=round(self.thread_travel, 6),
                turns=round(self.turn / (2.0 * math.pi), 6),
                lateral_m=round(self.lateral, 6),
                tilt_rad=round(self.tilt, 6),
                cracks=self.cracks,
                unthreads=self.unthreads,
                engages=self.engages,
                seats=self.seats,
                crack_torque_nm=self.spec.crack_torque,
            )
        return out


class Mechanisms:
    """Every mechanism of one scene, stepped once per control step.

    Built by the compiler when a scene declares any, reached as
    ``sim.mechanisms`` (and ``sim.scene.mechanisms``), and stepped from the
    pipeline's ``after`` phase -- the scene's own, so a scene with no robot
    steps them too.

    Args:
        model: The finalized model.
        mechanisms: One per spec, as the build resolved them.
    """

    def __init__(self, model: Any, mechanisms: Sequence[Mechanism]) -> None:
        self.model = model
        self.items: dict[str, Mechanism] = {m.name: m for m in mechanisms}
        self.solver: Any = None
        """The MuJoCo solver every mechanism's weld is a row of."""
        self.dt = 0.0
        self.pipeline: Any = None
        self._solref = np.tile(np.array([0.02, 1.0]), (len(self.items), 1))
        self._solimp = np.tile(np.array([0.9, 0.95, 0.001, 0.5, 2.0]), (len(self.items), 1))
        self._read_masses()
        self._screws = any(m.is_screw for m in self.items.values())
        mujoco = getattr(model, "mujoco", None)
        for i, m in enumerate(self.items.values()):
            if mujoco is not None and getattr(mujoco, "eq_solref", None) is not None:
                self._solref[i] = mujoco.eq_solref.numpy()[m.row]
            if mujoco is not None and getattr(mujoco, "eq_solimp", None) is not None:
                self._solimp[i] = mujoco.eq_solimp.numpy()[m.row]
            m.state = m.spec.initial_state
            m.armed = m.joined
            if m.is_screw:
                self._init_screw(m)

    # ------------------------------------------------------------- container
    def __getitem__(self, name: str) -> Mechanism:
        try:
            return self.items[name]
        except KeyError:
            raise KeyError(f"no mechanism {name!r}; the scene has {sorted(self.items)}") from None

    def __iter__(self) -> Iterator[Mechanism]:
        return iter(self.items.values())

    def __len__(self) -> int:
        return len(self.items)

    def __contains__(self, name: str) -> bool:
        return name in self.items

    def states(self) -> dict[str, str]:
        """Name -> the state it is in now."""
        return {name: m.state for name, m in self.items.items()}

    def report(self) -> dict[str, dict[str, Any]]:
        return {name: m.report() for name, m in self.items.items()}

    def __repr__(self) -> str:
        return f"Mechanisms({self.states()})"

    # ---------------------------------------------------------------- wiring
    def _read_masses(self) -> None:
        mass = self.model.body_mass.numpy()
        inertia = self.model.body_inertia.numpy()

        def inv(b: int, rot: bool) -> float:
            if b < 0:
                return 0.0
            if rot:
                moments = np.linalg.eigvalsh(np.asarray(inertia[b], dtype=np.float64).reshape(3, 3))
                return float(np.mean(1.0 / moments)) if (moments > 0.0).all() else 0.0
            return 1.0 / float(mass[b]) if float(mass[b]) > 0.0 else 0.0

        for m in self.items.values():
            lin = inv(m.body_a, False) + inv(m.body_b, False)
            rot = inv(m.body_a, True) + inv(m.body_b, True)
            m.mass = 1.0 / lin if lin > 0.0 else 0.0
            m.inertia = 1.0 / rot if rot > 0.0 else 0.0

    def bind(self, program: Any, *, sim_dt: float = 0.0) -> None:
        """Find the MuJoCo solver stepping both parts of every mechanism, or refuse the scene.

        A weld row is a constraint inside one solver, so both bodies must be
        stepped by the same MuJoCo island; a part on VBD (``GENERIC`` puts free
        bodies there) would be welded to a mirror that does not move it.
        """
        self.dt = float(sim_dt)
        islands = list(getattr(program, "islands", []) or [])
        found: Any = None
        for m in self.items.values():
            names = []
            for body in (m.body_a, m.body_b):
                if body < 0:
                    continue
                island = next((i for i in islands if body in set(np.asarray(i.bodies).tolist())), None)
                if island is None or island.backend.solver != "mujoco":
                    on = "no solver" if island is None else f"{island.backend.solver!r} (island {island.name!r})"
                    raise RuntimeError(
                        f"mechanism {m.name!r}: body {body} ({self._label(body)}) is stepped by {on}; a mechanism's "
                        "weld needs both parts on MuJoCo -- build the scene with physics=rss.MUJOCO_500HZ"
                    )
                names.append(island.name)
            if len(set(names)) > 1:
                raise RuntimeError(
                    f"mechanism {m.name!r}: its parts are on two MuJoCo islands {names}; a weld needs one"
                )
            solver = program.solver_of_island(names[0])
            if found is not None and solver is not found:
                raise RuntimeError("mechanisms on two different MuJoCo solvers are not supported yet")
            found = solver
        if found is None or getattr(getattr(found, "model", None), "mujoco", None) is None:
            raise RuntimeError("the scene's mechanisms found no MuJoCo solver to weld on")
        self.solver = found

    def _label(self, body: int) -> str:
        labels = list(getattr(self.model, "body_label", []) or [])
        return labels[body] if 0 <= body < len(labels) else "world"

    def contribute_hooks(self, hooks: Any) -> None:
        """Step every mechanism once per control step, after the substeps."""
        hooks.after.append(self.after)

    def attach(self, pipeline: Any) -> None:
        self.pipeline = pipeline

    # ---------------------------------------------------------------- switch
    def _init_screw(self, m: Mechanism) -> None:
        """A screw as built: on its seat, or ``travel`` out on its helix, or loose (not yet free to engage)."""
        spec = m.spec
        m.seat_q = np.asarray(m.rel_pose[3:7], dtype=np.float64).copy()
        m.turn = m._twist_prev = 0.0
        m.travel = m.thread_travel = float(spec.travel)
        m._entry = (float(spec.travel), 0.0)
        m.armed = spec.initial_state == "threaded" and float(spec.travel) > 2.0 * float(spec.seat_pos_tol)

    def _row_poses(self, m: Mechanism) -> dict[int, np.ndarray]:
        """The relpose each of ``m``'s rows holds now (``b`` in ``a``'s frame, the hole-side point for a threaded row)."""
        if not m.is_screw:
            return {m.row: np.asarray(m.rel_pose, dtype=np.float64)}
        seat = np.asarray(m.rel_pose, dtype=np.float64)
        out = {m.row: np.concatenate([seat[:3], m.seat_q])}
        base = seat[:3] + m.thread_travel * m.axis
        for k, row in enumerate(m.rows["threaded"]):
            out[row] = np.concatenate([base + k * m.anchor_len * m.axis, seat[3:7]])
        return out

    def _write(self, changed: Sequence[Mechanism], *, friction: Sequence[Mechanism] = ()) -> None:
        """Switch every row of ``changed`` to what its state wants (re-anchored), then tell the solver.

        ``friction``: screws whose thread friction switches (threaded or not).
        """
        if not changed and not friction:
            return
        import newton

        flags = 0
        if changed:
            rows = self.solver.model.mujoco if self.solver is not None else self.model.mujoco
            enabled = rows.equality_constraint_enabled.numpy()
            poses = rows.equality_constraint_relpose.numpy()
            for m in changed:
                on = set(m.rows.get(m.state, ()))
                targets = self._row_poses(m)
                for row in m.all_rows:
                    enabled[row] = row in on
                    if row in on:
                        poses[row] = targets[row].astype(poses.dtype)
            rows.equality_constraint_relpose.assign(poses)
            rows.equality_constraint_enabled.assign(enabled)
            flags |= int(newton.ModelFlags.CONSTRAINT_PROPERTIES)
        if friction:
            model = self.solver.model if self.solver is not None else self.model
            values = model.joint_friction.numpy()
            for m in friction:
                mu = float(m.spec.thread_friction or 0.0) if m.state == "threaded" else 0.0
                for dof, w in zip(m.friction_dofs, m.friction_weights, strict=True):
                    values[dof] = mu * w
            model.joint_friction.assign(values)
            flags |= int(newton.ModelFlags.JOINT_DOF_FORCE_PROPERTIES)
        if self.solver is not None:
            self.solver.notify_model_changed(flags)

    def _switch(self, m: Mechanism, state: str, time: float) -> bool:
        """Move ``m`` to ``state``; returns whether its rows change."""
        if state == m.state:
            return False
        before = m.state
        changes = set(m.rows.get(before, ())) != set(m.rows.get(state, ())) or m.is_screw
        m.state = state
        m.events.append((round(float(time), 6), before, state))
        if not m.joined:
            m.force = m.torque = 0.0
        return changes

    def _enter_thread(self, m: Mechanism, travel: float, turn: float) -> None:
        """Put ``m`` on its helix at ``travel`` out, referenced to its turn now."""
        travel = min(max(float(travel), 0.0), float(m.spec.thread_len))
        m.thread_travel = travel
        m._entry = (travel, float(turn))
        m.turn = m._twist_prev = float(turn)
        m.armed = travel > 2.0 * float(m.spec.seat_pos_tol)

    def _seat_at(self, m: Mechanism, turn: float) -> None:
        """Re-anchor the seated weld at the seat, turned by ``turn`` about the axis: nothing spins back."""
        mated = np.asarray(m.rel_pose[3:7], dtype=np.float64)
        m.seat_q = quat_multiply(quat_from_axis_angle(m.axis, float(turn)), mated)
        m.thread_travel = 0.0

    def set_state(self, name: str, state: str) -> None:
        """Put one mechanism in ``state`` now: a snap or join re-forms at its mated pose, or lets go.

        What a controller (or a test) calls; the parts are not moved, so a
        snap re-formed far from its mated pose pulls them together. A screw
        seated now seats with the turn it has; threaded now, it engages where
        it stands along the axis (pulled onto the axis if it is off it).
        """
        m = self[name]
        if state not in m.spec.states:
            raise ValueError(f"mechanism {name!r} is {' or '.join(m.spec.states)}, not {state!r}")
        time = float(getattr(self.pipeline, "sim_time", 0.0) or 0.0)
        before = m.state
        if m.is_screw:
            if state == "seated":
                self._seat_at(m, m.turn)
            elif state == "threaded":
                self._enter_thread(m, m.travel, m.turn)
        if self._switch(m, state, time):
            self._write([m], friction=[m] if m.is_screw and "threaded" in (before, state) else ())
        if not m.is_screw:
            m.armed = m.joined
        elif state == "loose":
            m.armed = False

    def reset(self) -> None:
        """Every mechanism back to its initial state, its counters cleared."""
        self._read_masses()
        for m in self.items.values():
            m.state = m.spec.initial_state
            m.armed = m.joined
            m.breaks = m.snaps = m.cracks = m.unthreads = m.engages = m.seats = 0
            m.force = m.torque = m.peak_force = m.peak_torque = 0.0
            m.events.clear()
            if m.is_screw:
                self._init_screw(m)
        screws = [m for m in self.items.values() if m.is_screw]
        self._write(list(self.items.values()), friction=screws)

    # ------------------------------------------------------------------ step
    def after(self, state: Any, dt: float) -> None:
        """Break what is pulled too hard and re-form what is pushed home. An ``after``-phase hook."""
        if not self.items:
            return
        body_q = state.body_q.numpy()
        body_qd = state.body_qd.numpy() if self._screws and getattr(state, "body_qd", None) is not None else None
        time = float(getattr(self.pipeline, "sim_time", 0.0) or 0.0) + float(dt)
        changes: list[Mechanism] = []
        friction: list[Mechanism] = []
        for i, m in enumerate(self.items.values()):
            pa = body_q[m.body_a] if m.body_a >= 0 else None
            pb = body_q[m.body_b] if m.body_b >= 0 else None
            if (pa is not None and not np.isfinite(pa).all()) or (pb is not None and not np.isfinite(pb).all()):
                continue
            rel = relative_pose(pa, pb)
            if m.is_screw:
                before = m.state
                spin = self._spin(m, pa, body_qd) * float(dt)
                if self._step_screw(m, i, rel, time, spin):
                    changes.append(m)
                if "threaded" in (before, m.state) and before != m.state:
                    friction.append(m)
                continue
            gap, angle = pose_error(rel, m.rel_pose)
            m.gap, m.angle = gap, angle
            spec = m.spec
            if m.joined:
                residual = math.hypot(gap, math.sin(0.5 * angle))
                m.force = weld_force(gap, m.mass, self._solref[i], self._solimp[i], self.dt, residual)
                m.torque = ROTATION_SCALE * weld_force(
                    angle, m.inertia, self._solref[i], self._solimp[i], self.dt, residual
                )
                m.peak_force = max(m.peak_force, m.force)
                m.peak_torque = max(m.peak_torque, m.torque)
                over_f = spec.break_force is not None and m.force > float(spec.break_force)
                over_t = spec.break_torque is not None and m.torque > float(spec.break_torque)
                if over_f or over_t:
                    m.breaks += 1
                    m.armed = False
                    if self._switch(m, spec.free_state, time):
                        changes.append(m)
            elif spec.type == "snap":
                if not m.armed and (gap > float(spec.release_tol) or angle > 2.0 * float(spec.rot_tol)):
                    m.armed = True
                elif m.armed and gap <= float(spec.pos_tol) and angle <= float(spec.rot_tol):
                    m.snaps += 1
                    if self._switch(m, spec.joined_state, time):
                        changes.append(m)
        self._write(changes, friction=friction)

    def _spin(self, m: Mechanism, pose_a: np.ndarray | None, body_qd: np.ndarray | None) -> float:
        """How fast [rad/s] the screw turns about its axis relative to the hole, from the bodies' velocities."""
        if body_qd is None or m.body_b < 0:
            return 0.0
        w = np.asarray(body_qd[m.body_b][3:6], dtype=np.float64)
        axis = m.axis
        if pose_a is not None:
            w = w - np.asarray(body_qd[m.body_a][3:6], dtype=np.float64)
            axis = quat_to_mat(pose_a[3:7]) @ axis
        value = float(np.dot(w, axis))
        return value if math.isfinite(value) else 0.0

    def _step_screw(self, m: Mechanism, i: int, rel: np.ndarray, time: float, spin: float = 0.0) -> bool:
        """One control step of a screw; returns whether its rows need writing (a switch, or the helix moved).

        ``spin`` is the turn [rad] its angular velocity predicts over the step: the twist read off the pose
        only says where it is modulo a turn, so the step's turn is the prediction plus the wrapped residual
        -- which tracks a screw spinning many turns a step, not only under half a turn.
        """
        spec = m.spec
        seat = np.asarray(m.rel_pose, dtype=np.float64)
        travel, lateral, tilt, twist = screw_coordinates(rel, seat, m.axis, m.axis_b)
        m.travel, m.lateral, m.tilt = travel, lateral, tilt
        delta = spin + _wrap(twist - m._twist_prev - spin)
        m._twist_prev = twist
        pitch, thread_len, seat_tol = float(spec.pitch), float(spec.thread_len), float(spec.seat_pos_tol)

        if m.state == "seated":
            m.turn += delta
            held = np.concatenate([seat[:3], m.seat_q])
            gap, angle = pose_error(rel, held)
            m.gap, m.angle = gap, angle
            residual = math.hypot(gap, math.sin(0.5 * angle))
            loosen = twist_angle(rel[3:7], m.seat_q, m.axis)
            m.force = weld_force(gap, m.mass, self._solref[i], self._solimp[i], self.dt, residual)
            m.torque = ROTATION_SCALE * weld_force(
                abs(loosen), m.inertia, self._solref[i], self._solimp[i], self.dt, residual
            )
            m.peak_force = max(m.peak_force, m.force)
            m.peak_torque = max(m.peak_torque, m.torque)
            over_f = spec.break_force is not None and m.force > float(spec.break_force)
            over_t = spec.crack_torque is not None and loosen > 0.0 and m.torque > float(spec.crack_torque)
            if over_f or over_t:
                m.cracks += 1
                m.breaks += int(over_f)
                self._enter_thread(m, 0.0, m.turn)
                return self._switch(m, "threaded", time)
            return False

        if m.state == "threaded":
            m.turn += delta
            # the force the rows carry: their stretch off the helix point they held this step
            target = seat[:3] + m.thread_travel * m.axis
            r = quat_to_mat(rel[3:7])
            gap0 = float(np.linalg.norm(rel[:3] - target))
            gap1 = float(np.linalg.norm(rel[:3] + r @ (m.anchor_len * m.axis_b) - target - m.anchor_len * m.axis))
            m.gap, m.angle = max(gap0, gap1), tilt
            m.force = weld_force(m.gap, m.mass, self._solref[i], self._solimp[i], self.dt)
            m.torque = 0.0
            m.peak_force = max(m.peak_force, m.force)
            entry_travel, entry_turn = m._entry
            want = entry_travel + pitch * (m.turn - entry_turn) / (2.0 * math.pi)
            if want < 0.0:  # turned in hard against the seat before it ever came out: it stays there
                self._enter_thread(m, 0.0, m.turn)
                want = 0.0
            if spec.break_force is not None and m.force > float(spec.break_force):
                m.breaks += 1
                m.armed = False
                return self._switch(m, "loose", time)
            if want > thread_len:
                m.unthreads += 1
                m.armed = False
                return self._switch(m, "loose", time)
            if not m.armed and want > 2.0 * seat_tol:
                m.armed = True
            if m.armed and want <= seat_tol:
                m.seats += 1
                self._seat_at(m, m.turn)
                return self._switch(m, "seated", time)
            moved = abs(want - m.thread_travel) > 1e-7
            m.thread_travel = want
            return moved

        # loose
        m.turn = twist
        m.force = m.torque = 0.0
        release, pos_tol, rot_tol = float(spec.release_tol), float(spec.pos_tol), float(spec.rot_tol)
        if not m.armed:
            if lateral > release or travel > thread_len + release or tilt > 2.0 * rot_tol:
                m.armed = True
            return False
        if lateral <= pos_tol and tilt <= rot_tol and -pos_tol <= travel <= thread_len + pos_tol:
            m.engages += 1
            # one seat tolerance inside the entry: a screw that just engaged does not come free on the next step
            self._enter_thread(m, min(travel, thread_len - seat_tol), twist)
            return self._switch(m, "threaded", time)
        return False
