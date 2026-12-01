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

A **seal** (``rss.seal``) closes a bag's mouth: its two lips' mouth nodes held
in pairs, each top node at its offset from the bottom one under it, in the host
engine's own solve (``SuperdexBridge.tie``). The pairs are grouped in
``points`` across the mouth (:class:`SealPoint`), each a snap of its own: its
pull is ``hold`` times half of every pair's stretch, summed, and past
``break_force`` it is untied; untied, it is tied again (at the offsets it was
first tied at) once its pairs have come ``release_pos_tol`` apart and are then
pressed back within ``pos_tol``. Pressing the lips together does not pull them
apart: a pair's squeeze along its offset is left out. The seal is ``closed`` while every point is,
``open`` otherwise. A **stick** (``rss.stick``) holds a sheet's nodes to points
on a body's surface by one pin per node (:class:`Pin`); a bond pulled past
``break_force`` (its constraint's stiffness times its stretch) is unpinned for
good, and the stick is ``peeled`` once none holds. A **re-sticking** stick
(``restick=True``) lays one bond slot per node of the sheet; every control step
a node that is not bonded, and has been ``release_pos_tol`` off the body's
surface since it last let go, bonds where it lies if it is pressed within
``pos_tol`` of the surface (past a contact radius): one engine pin made then,
riding the body with feedback, as laid bonds do. Ties and pins are the host
engine's (:meth:`Mechanisms.attach_host`), made once the scene's rest is
captured and again after every reset, which takes them away.

A join, snap or plug with a **soft part** (a deformable with no rigid body on
one side, ``soft_side``) has no row either: a patch of its nodes is held on
the rigid part's body by one host-engine pin that rides it with feedback (a
stick's pin, holding the whole patch). Its pull is the patch's nodes' pulls
summed (less any push into the surface, along each node's surface normal), its
twist their moment about the patch's centre; past ``break_force`` /
``break_torque`` it is unpinned. A snap's or plug's patch brought back -- its
centre within ``pos_tol`` of where it is held, its best-fit turn (Kabsch; a
patch along a line, the turn of its line) within ``rot_tol``, after first
coming ``release_pos_tol`` (or twice ``rot_tol``) away -- is pinned again from
where it stands and drawn home over :data:`ZIP_IN`, as a plug is, and does not
break while it is drawn in nor for :data:`ZIP_SETTLE` after.

A **plug** (``rss.plug``) is a snap named ``plugged`` / ``unplugged``; with an
insert axis it re-seats only lined up on it (within ``pos_tol`` of the axis
sideways, ``rot_tol`` of aligned, at most ``pos_tol`` short of home along it).
Its row is a screw's stiff one (a connector is a gram-scale part held hard),
so a plug that seats is anchored where it is and drawn home over
:data:`ZIP_IN`, as a seal's point is (anchored home at once, its row read the
pull-in from up to ``pos_tol`` off as a load past its break force); pushed home
faster than that, the row follows it in; and it does not unplug while it is
being drawn in, nor for half as long again (:data:`ZIP_SETTLE`: the stretch of a
row in motion is no steady load).

A **button** and a **switch** (``rss.button``, ``rss.switch``) are not welds:
their part is on a real joint to its device (the world for a static one; the
device's own body, as a link of its articulation, for one that moves), a prismatic one along the
button's push or a revolute one about the lever's hinge, with limits at its
stops and a spring that is MuJoCo's own passive joint spring
(``mujoco:dof_passive_stiffness`` about ``dof_springref``: a button's pushes it
out with a preload, a switch's has a negative stiffness about the centre of its
throw -- an over-centre spring). Nothing here moves them; the stepper reads the
joint's coordinate every control step and keeps the state: a momentary button
``pressed`` past its trigger depth and ``released`` above its release depth, a
latching one toggled on each press, a switch ``on`` / ``off`` by the side of
centre the lever is on (with a tenth of its throw of hysteresis). A reset puts
the joint back where it was built.

A **latch** (``rss.latch``) is a state with no joint of its own: every control
step (after the buttons) it reads its key -- an asset's joint coordinate, or a
button's press count -- and each press (past ``press``, after having come back
past ``release``) steps it to its next state. Each state has a look: the
latch's screen shapes' ``model.shape_color`` rows are written when it changes
(the as-built colours for a state whose look is ``None``), so a dark screen
lights when the printer wakes. A reset puts it back in its initial state and look.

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
    "ZIP_IN",
    "Mechanism",
    "Mechanisms",
    "Pin",
    "SealPoint",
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


ZIP_IN = 0.2
"""How long [s] a seal's point that has just closed takes to draw its lips from where they were pressed together
to closed. Tied at once at closed, the tie pulled a pair pressed within ``pos_tol`` (3 mm) in with its stiffness
times that gap -- 6 N on eight pairs at 500 N/m a node, past a 2 N break force -- and it popped open again on the
next step; drawn in over 0.2 s it closes and stays closed (``verify_rss.py``)."""

ZIP_SETTLE = 1.5
"""A plug drawn home (:data:`ZIP_IN`) is not let go for half as long again once home: the row's last steps bring an
8 g plug to rest from 25 mm/s, and its stretch then read 40 N for a step (a 3 N plug popped out again)."""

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
class SealPoint:
    """One place a seal holds across the mouth: pairs of lip nodes, tied or not, a snap of its own."""

    a_nodes: np.ndarray
    """The top lip's nodes (model particle indices)."""
    b_nodes: np.ndarray
    """The bottom lip's, ``b_nodes[i]`` under ``a_nodes[i]``."""
    stiffness: float
    joined: bool = True
    armed: bool = False
    offsets: np.ndarray | None = None
    """Each pair's offset ``a - b`` [m, world] where they were first tied: what closed means."""
    rest: np.ndarray | None = None
    """The pairs' nodes ``[a; b]`` where they were first tied: what the offsets turn from."""
    frames: np.ndarray | None = None
    """Per pair, which pairs turn with it (a column of the mouth): see ``SuperdexBridge.tie``."""
    tie: int = -1
    """The engine's tie, -1 while untied."""
    held: np.ndarray | None = None
    """The offsets the tie holds now: :attr:`offsets`, or on the way there after closing (:data:`ZIP_IN`)."""
    closing: np.ndarray | None = None
    """Where the pairs stood (in the rest frame) when it closed: what the tie starts from as it zips in."""
    zip_in: float = 1.0
    """How far [0, 1] the tie has drawn the pairs from :attr:`closing` to :attr:`offsets` since it closed."""
    force: float = 0.0
    """The pull [N] holding it closed at the last step: ``stiffness`` times half of each pair's stretch, summed."""
    peak_force: float = 0.0
    gap: float = 0.0
    """The largest pair's distance [m] from its offset at the last step."""
    breaks: int = 0
    closes: int = 0


@dataclass
class Pin:
    """Nodes of a host-engine deformable held to points fixed in a body (or the world).

    A seal's lip riding its strip (one pin, every node, fed back to the strip), or a stick's bonds (one
    pin per node, so each lets go alone).
    """

    entity: str
    """The deformable's entity: the host actor the nodes are in."""
    nodes: np.ndarray
    """Model particle indices ``[n]``."""
    body: int
    """The Newton body the nodes ride; -1 holds them in the world."""
    local: np.ndarray
    """Each node's target ``[n, 3]``, in the body's frame (world for -1)."""
    stiffness: float
    feedback: bool = False
    """Whether the body feels the nodes' pull (:meth:`SuperdexBridge.ride`)."""
    each: bool = False
    """One engine pin per node, so a node can let go alone (a stick's bonds)."""
    alive: np.ndarray | None = None
    """Per node: still held. ``None`` is all."""
    ids: list[int] = field(default_factory=list)
    """The engine's pin ids: one, or one per node."""
    cap: float | None = None
    """The most force [N] one node hands back to the body (a bond's strength), or ``None``."""
    laid: np.ndarray | None = None
    """A re-sticking stick's: per node, bonded as built (what a reset makes again). ``None``: every node."""

    def __post_init__(self) -> None:
        self.nodes = np.asarray(self.nodes, dtype=np.int64).reshape(-1)
        self.local = np.asarray(self.local, dtype=np.float64).reshape(-1, 3)
        if self.alive is None:
            self.alive = np.ones(len(self.nodes), dtype=bool)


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

    # -- a seal, a stick ---------------------------------------------------------
    points: list[SealPoint] = field(default_factory=list)
    """A seal's welds, across the mouth."""
    pins: list[Pin] = field(default_factory=list)
    """Nodes held to bodies in the host engine: a seal's lips on its strips, a stick's bonds."""
    deformable: str = ""
    """A seal's bag, a stick's sheet: the entity its pins hold."""
    peeled: int = 0
    """A stick: how many of its bonds have let go since the last reset."""
    make_pins: Any = None
    """A seal or a stick: ``(model, state) -> [Pin]``, which lays its pins out the first time it is pinned."""
    radius: float = 0.0
    """A stick: its sheet's contact radius [m]."""
    bond_ids: dict = field(default_factory=dict)
    """A re-sticking stick: node slot -> its engine pin, for every bond that holds."""
    armed_nodes: np.ndarray | None = None
    """A re-sticking stick: per node, free to bond (it has been ``release_pos_tol`` off the surface since it let go)."""
    surface: Any = None
    """A re-sticking stick: its body's colliders, read once (``body_surface``), and their bounds."""
    sticks: int = 0
    """A re-sticking stick: how many bonds formed since the last reset (pressed on)."""
    laid_local: np.ndarray | None = None
    """A re-sticking stick: its bonds' anchors as laid at build (a bond pressed on elsewhere moves its slot's)."""
    bond_normal: np.ndarray | None = None
    """A re-sticking stick: per slot, the surface's outward normal at its anchor (body frame): a bond pressed
    into the surface is squeezed, not pulled, and does not let go for it. A soft join's: per held node (zero
    for a node off the surface)."""
    soft_side: str = ""
    """A join, snap or plug whose part ``a`` or ``b`` is a soft part (a deformable with no body): which one.
    Its other part's body is the one held (``body_a`` / ``body_b``; the soft side's is -1)."""
    patch_hold: float = 0.0
    """A soft join: its patch's stiffness [N/m] in all (each held node's is this over their count)."""
    patch_from: np.ndarray | None = None
    """A soft join drawing its patch home: where the patch stood (body frame) when it re-formed."""

    # -- a plug --------------------------------------------------------------------
    held: np.ndarray | None = None
    """A plug that has just seated: the pose its row holds now, on its way from where it seated to home."""
    closing: np.ndarray | None = None
    """Where it seated (``b`` in ``a``'s frame)."""
    zip_in: float = 1.0
    """How far [0, 1] its row has drawn it from :attr:`closing` home (:data:`ZIP_IN`)."""

    # -- a button, a switch --------------------------------------------------------
    joint: int = -1
    """Its part's joint to the device (model index), -1 for every other type."""
    coord: int = -1
    """That joint's coordinate in ``joint_q``."""
    dof: int = -1
    """And its velocity in ``joint_qd``."""
    articulation: int = -1
    """The articulation the joint is the root of (what a reset's forward kinematics updates)."""
    q: float = 0.0
    """The joint's coordinate at the last step: a button's depth [m] in, a switch's angle [rad] from as built."""
    peak_q: float = 0.0
    """A button: the deepest it went since the last reset."""
    down: bool = False
    """A latching button: pushed past its trigger and not yet back above its release depth."""
    presses: int = 0
    """A button: how many times it was pressed past its trigger since the last reset."""
    flips: int = 0
    """A switch: how many times it flipped since the last reset."""

    # -- a latch ----------------------------------------------------------------------
    screen_shapes: np.ndarray | None = None
    """A latch: the shapes whose colour shows its state (model indices)."""
    base_colors: np.ndarray | None = None
    """A latch: those shapes' colours as built (a state whose look is ``None`` shows these)."""
    seen: dict = field(default_factory=dict)
    """A latch on buttons: each button's presses it has counted."""
    stamp_body: int = -1
    """A stamp latch: the body whose underside is the stamp face (-1: not a stamp)."""
    stamp_points: np.ndarray | None = None
    """A stamp latch: probe start points across the face footprint, in the face body's frame (its -z is down)."""
    stamp_shapes: list = field(default_factory=list)
    """A stamp latch: the shapes a probe can hit, ``(body, shape xform (7), local box centre, half extents, name)``."""
    stamped: list = field(default_factory=list)
    """A stamp latch: the names of the bodies stamped, one per press that had a body under the face."""
    stamp_events: list = field(default_factory=list)
    """A stamp latch: ``(time, name or None)`` for every press."""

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
    def is_seal(self) -> bool:
        return self.spec.type == "seal"

    @property
    def is_stick(self) -> bool:
        return self.spec.type == "stick"

    @property
    def is_device(self) -> bool:
        """A button or a switch: a joint read, not a weld switched."""
        return self.spec.type in ("button", "switch")

    @property
    def is_latch(self) -> bool:
        """A latch: an electronic state stepped by presses of a key it reads."""
        return self.spec.type == "latch"

    def reading(
        self, sequence: Sequence[str] = (), min_presses: int = 0, history: Sequence[str] = (), stamped: str | None = None,
        **_args: Any,
    ) -> str | bool:
        """The state, or ``"pending"`` while the history a check asks for is not there yet.

        ``sequence`` (or ``history``): states that must have been entered in this order since the last reset
        (other states may come between); ``min_presses``: how many presses (a latch's or a button's) at least.
        What a ``mechanism_state`` check with ``args.sequence`` / ``args.min_presses`` compares --
        ``m.reading(**check["args"])`` (other args are ignored): a wake-then-sleep task's ``"asleep"`` holds at
        the start, ``reading(sequence=("awake", "asleep"), min_presses=2)`` does not.
        """
        if stamped is not None:
            # a stamp latch: was this part stamped (any press since the reset with it under the face)
            return str(stamped) in self.stamped
        cursor, wanted = 0, [str(s) for s in (sequence or history or ())]
        for _, _, to in self.events:
            if cursor < len(wanted) and to == wanted[cursor]:
                cursor += 1
        if cursor < len(wanted) or int(self.presses) < int(min_presses or 0):
            return "pending"
        return self.state

    @property
    def restick(self) -> bool:
        """A stick whose bonds form again where it is pressed on."""
        return self.is_stick and bool(getattr(self.spec, "restick", False))

    @property
    def is_soft(self) -> bool:
        """A join, snap or plug holding a soft part's patch of nodes (host-engine pins, no weld row)."""
        return bool(self.soft_side)

    @property
    def soft_body(self) -> int:
        """A soft join: the rigid part's body its patch is held on."""
        return self.body_b if self.soft_side == "a" else self.body_a

    @property
    def bonds(self) -> int:
        """A stick: how many of its bonds hold now."""
        return int(sum(int(p.alive.sum()) for p in self.pins)) if self.is_stick else 0

    @property
    def all_rows(self) -> tuple[int, ...]:
        """Every weld row it owns, in every state."""
        return tuple(r for rows in self.rows.values() for r in rows)

    @property
    def joined(self) -> bool:
        """Whether its weld is on (a button or a switch has none: never)."""
        return self.state == self.spec.joined_state and not self.is_device and not self.is_latch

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
        if self.is_seal:
            out.update(
                points_closed=sum(int(p.joined) for p in self.points),
                points=[
                    {
                        "closed": p.joined,
                        "force_n": round(p.force, 6),
                        "peak_force_n": round(p.peak_force, 6),
                        "gap_m": round(p.gap, 6),
                        "breaks": p.breaks,
                        "closes": p.closes,
                    }
                    for p in self.points
                ],
            )
        if self.is_soft:
            out.update(
                soft=self.deformable,
                soft_side=self.soft_side,
                patch_nodes=int(sum(len(p.nodes) for p in self.pins)),
                hold_n_per_m=round(float(self.patch_hold), 3),
                held=bool(any(p.ids for p in self.pins)),
            )
        if self.is_stick:
            total = int(sum(len(p.nodes) for p in self.pins))
            out.update(bonds=self.bonds, bonds_built=total, peeled=self.peeled)
            if self.restick:
                out.update(restick=True, stuck_on=self.sticks)
        if self.spec.type == "button":
            out.update(depth_m=round(self.q, 6), peak_depth_m=round(self.peak_q, 6), presses=self.presses)
        if self.spec.type == "switch":
            out.update(angle_rad=round(self.q, 6), flips=self.flips)
        if self.is_latch:
            out.update(
                source=self.spec.source,
                source_kind=self.spec.source_kind,
                q=round(self.q, 6),
                presses=self.presses,
                stamped=list(self.stamped),
                screen_shapes=[int(s) for s in (self.screen_shapes if self.screen_shapes is not None else ())],
                look=None if self.spec.look.get(self.state) is None else list(self.spec.look[self.state]),
            )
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


def _xform_points(xf: np.ndarray, p: np.ndarray) -> np.ndarray:
    """Points ``p`` (n,3) through a ``(px, py, pz, qx, qy, qz, qw)`` transform."""
    x, y, z, w = (float(v) for v in xf[3:7])
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    return p @ R.T + np.asarray(xf[:3], float)


def _xform_inv_points(xf: np.ndarray, p: np.ndarray) -> np.ndarray:
    x, y, z, w = (float(v) for v in xf[3:7])
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    return (p - np.asarray(xf[:3], float)) @ R


def _compose(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """``a * b`` for ``(p, q xyzw)`` transforms."""
    p = _xform_points(a, np.asarray(b[:3], float)[None])[0]
    ax, ay, az, aw = (float(v) for v in a[3:7]); bx, by, bz, bw = (float(v) for v in b[3:7])
    q = (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
         aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)
    return np.array([*p, *q])


def _stamp_probe(m: "Mechanism", body_q: np.ndarray, samples: int = 11) -> str | None:
    """A stamp latch's press: the body under its face. From each footprint point, a probe runs ``stamp_reach`` down
    the face body's -z (starting 0.2 mm below the face); the first shape box it enters is that point's hit. The
    stamped body is the one most footprint points hit (nearest on a tie); None if no point hits anything."""
    face = np.asarray(body_q[m.stamp_body], float)
    pts = _xform_points(face, np.asarray(m.stamp_points, float))
    down = _xform_points(np.array([0, 0, 0, *face[3:7]]), np.array([[0.0, 0.0, -1.0]]))[0]
    reach = float(m.spec.stamp_reach or 0.005)
    s = np.linspace(0.0002, reach, samples)
    votes: dict[str, list[float]] = {}
    for p0 in pts:
        ray = p0[None, :] + s[:, None] * down[None, :]
        best = None
        for body, sxf, centre, half, name in m.stamp_shapes:
            xf = sxf if body < 0 else _compose(np.asarray(body_q[body], float), sxf)
            loc = _xform_inv_points(xf, ray) - centre
            inside = np.all(np.abs(loc) <= half + 1e-4, axis=1)
            if inside.any():
                d = float(s[int(np.argmax(inside))])
                if best is None or d < best[0]:
                    best = (d, name)
        if best is not None:
            votes.setdefault(best[1], []).append(best[0])
    if not votes:
        return None
    return max(votes, key=lambda n: (len(votes[n]), -min(votes[n])))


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
        self._eq_solref = self._eq_solimp = None
        if mujoco is not None and getattr(mujoco, "eq_solref", None) is not None:
            self._eq_solref = mujoco.eq_solref.numpy()
        if mujoco is not None and getattr(mujoco, "eq_solimp", None) is not None:
            self._eq_solimp = mujoco.eq_solimp.numpy()
        for i, m in enumerate(self.items.values()):
            if m.row >= 0 and self._eq_solref is not None:
                self._solref[i] = self._eq_solref[m.row]
            if m.row >= 0 and self._eq_solimp is not None:
                self._solimp[i] = self._eq_solimp[m.row]
            m.state = m.spec.initial_state
            m.armed = m.joined
            if m.is_screw:
                self._init_screw(m)
            if m.is_seal:
                self._init_seal(m)
        self._init_looks()
        self.bridge_of: Any = None
        """Entity name -> the host engine's bridge stepping it (:meth:`attach_host`)."""
        self._pinned = False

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

    # ---------------------------------------------------------------- looks
    def _init_looks(self) -> None:
        """Every latch's screen colours as built, then the look of its initial state."""
        latches = [m for m in self.items.values() if m.is_latch and m.screen_shapes is not None and len(m.screen_shapes)]
        colors = getattr(self.model, "shape_color", None)
        if not latches or colors is None:
            return
        table = np.asarray(colors.numpy(), dtype=np.float32)
        for m in latches:
            m.base_colors = table[m.screen_shapes, :3].copy()
        self._show(latches)

    def _show(self, latches: Sequence[Mechanism]) -> None:
        """Write each latch's screen colours for the state it is in (``model.shape_color``)."""
        latches = [m for m in latches if m.base_colors is not None]
        colors = getattr(self.model, "shape_color", None)
        if not latches or colors is None:
            return
        table = np.asarray(colors.numpy(), dtype=np.float32)
        for m in latches:
            look = m.spec.look.get(m.state)
            table[m.screen_shapes, :3] = m.base_colors if look is None else np.asarray(look, dtype=np.float32)
        colors.assign(table.astype(colors.numpy().dtype, copy=False))

    def _button_presses(self, m: Mechanism, button: str) -> int:
        """A latch: how many new presses of ``button`` since it last looked (a button reset on its own restarts)."""
        key = self.items.get(button)
        if key is None:
            return 0
        now, seen = int(key.presses), int(m.seen.get(button, 0))
        m.seen[button] = now
        return max(0, now - seen)

    def _step_latch(self, m: Mechanism, joint_q: Any, time: float) -> bool:
        """One control step of a latch: count presses of its keys, step its state. Returns whether it changed.

        Its toggling key (a button's presses, or a joint pressed past ``press`` and back past ``release``) steps
        it to the next state per press; a key of ``sets`` puts it in that key's state.
        """
        spec = m.spec
        toggles = 0
        if spec.source_kind == "button":
            toggles = self._button_presses(m, spec.source)
            key = self.items.get(spec.source)
            m.q = 0.0 if key is None else float(key.q)
        elif spec.source_kind == "joint":
            q = float(joint_q[m.coord])
            if math.isfinite(q):
                m.q = q
                sign = 1.0 if float(spec.press) > 0.0 else -1.0
                depth = sign * q
                m.peak_q = max(m.peak_q, depth)
                if m.down:
                    if depth <= sign * float(spec.release):
                        m.down = False
                elif depth >= sign * float(spec.press):
                    m.down = True
                    toggles = 1
        if toggles and m.stamp_body >= 0 and self.pipeline is not None:
            hit = _stamp_probe(m, self.pipeline.state_0.body_q.numpy())
            m.stamp_events.append((float(time), hit))
            if hit is not None:
                m.stamped.append(hit)
        target, sets = None, 0
        for button, to in spec.sets or ():
            n = self._button_presses(m, button)
            if n:
                sets += n
                target = to
        if not toggles and not sets:
            return False
        state = m.state
        for _ in range(toggles):
            state = spec.next_state(state)
        if target is not None:
            state = target
        m.presses += toggles + sets
        self._switch(m, state, time)
        return True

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
            if m.is_device:
                island = next((i for i in islands if m.body_b in set(np.asarray(i.bodies).tolist())), None)
                if island is None or island.backend.solver != "mujoco":
                    raise RuntimeError(
                        f"{m.spec.type} {m.name!r}: its part ({self._label(m.body_b)}) is not stepped by MuJoCo, "
                        "whose joint spring it is on -- build the scene with physics=rss.MUJOCO_500HZ"
                    )
                continue
            if not m.all_rows:
                continue  # a seal or a stick: the host engine's ties and pins, on whatever steps the body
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
        if not any(m.all_rows for m in self.items.values()):
            return  # only sticks: nothing to weld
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

    # ------------------------------------------------------------ host pins
    @property
    def holds_deformables(self) -> bool:
        """Whether any mechanism holds a host engine's deformable (a seal, a stick)."""
        return any(m.is_seal or m.is_stick or m.is_soft for m in self.items.values())

    def attach_host(self, bridge_of: Any) -> None:
        """Learn which bridge steps each deformable, and check there is one.

        ``bridge_of(entity)`` is the host engine's bridge stepping that entity, or ``None``. Called once the
        host engines exist, before anything settles.

        Raises:
            RuntimeError: A seal's bag or a stick's sheet is not on a host engine that can pin nodes.
        """
        self.bridge_of = bridge_of
        for m in self.items.values():
            if not (m.is_seal or m.is_stick or m.is_soft):
                continue
            bridge = bridge_of(m.deformable) if callable(bridge_of) else None
            if m.is_soft and (bridge is None or not hasattr(bridge, "pin_nodes")):
                raise RuntimeError(
                    f"{m.spec.type} {m.name!r}: its soft part {m.deformable!r} is not on SuperDex, which holds its "
                    "nodes on the rigid part; route its kind to SuperDex (physics=rss.SEAL_500HZ, or "
                    ".with_backend('<kind>', rss.backend('superdex', substeps=2)))"
                )
            if bridge is None or not hasattr(bridge, "pin_nodes"):
                raise RuntimeError(
                    f"{m.spec.type} {m.name!r}: {m.deformable!r} is not on SuperDex, which a {m.spec.type} holds its "
                    "nodes in; build the scene with physics=rss.SEAL_500HZ (or rss.BAG_60HZ for a seal)"
                )

    def pin(self, state: Any) -> None:
        """Make every seal's and stick's pins in the host engine, where the nodes and bodies are in ``state``.

        The first time, each mechanism's ``make_pins`` lays them out (a seal's lips on their strips where they
        stand, a stick's bonds on the body's surface); after that the same pins are made again, as laid. Called
        once the scene's rest is captured and after every reset, which takes the engine's pins away.
        """
        if self.bridge_of is None:
            return
        for m in self.items.values():
            if not (m.is_seal or m.is_stick or m.is_soft):
                continue
            bridge = self.bridge_of(m.deformable)
            if m.is_soft:
                if not m.pins and callable(m.make_pins):
                    m.pins = list(m.make_pins(self.model, state))
                self._drop_patch(bridge, m)
                if m.joined:
                    self._make_patch(bridge, m, state)
                continue
            if m.is_seal:
                for point in m.points:
                    self._untie(bridge, point)
                    if point.offsets is None:
                        q = state.particle_q.numpy().astype(np.float64)
                        point.offsets = q[point.a_nodes] - q[point.b_nodes]
                        point.rest = np.concatenate([q[point.a_nodes], q[point.b_nodes]])
                    if point.joined:
                        self._tie(bridge, m, point)
                continue
            if not m.pins and callable(m.make_pins):
                m.pins = list(m.make_pins(self.model, state))
            if m.restick:
                self._make_bonds(bridge, m, state)
                continue
            for pin in m.pins:
                for pid in pin.ids:
                    if bridge.has_pin(pid):
                        bridge.unpin(pid)
                pin.ids = []
                if m.is_stick and m.state == m.spec.free_state:
                    pin.alive[:] = False
                    continue
                self._make(bridge, pin, state)
        self._pinned = True

    @staticmethod
    def _tie(bridge: Any, m: Mechanism, point: SealPoint, *, zip_in: bool = False) -> None:
        """Tie ``point`` closed; ``zip_in``: from where its pairs stand, drawn to closed over :data:`ZIP_IN`."""
        if zip_in:
            point.closing = bridge.tie_offsets_now(m.deformable, point.a_nodes, point.b_nodes, point.rest, point.frames)
            point.held, point.zip_in = point.closing.copy(), 0.0
        else:
            point.held, point.closing, point.zip_in = point.offsets, None, 1.0
        point.tie = int(
            bridge.tie(
                m.deformable,
                point.a_nodes,
                point.b_nodes,
                stiffness=float(point.stiffness),
                offsets=point.held,
                rest=point.rest,
                frames=point.frames,
            )
        )

    @staticmethod
    def _untie(bridge: Any, point: SealPoint) -> None:
        if point.tie >= 0 and bridge is not None and bridge.has_pin(point.tie):
            bridge.unpin(point.tie)
        point.tie = -1

    @staticmethod
    def _targets(pin: Pin, body_q: np.ndarray) -> np.ndarray:
        if pin.body < 0:
            return pin.local.copy()
        pose = np.asarray(body_q[pin.body], dtype=np.float64)
        return pose[:3] + pin.local @ quat_to_mat(pose[3:7]).T

    def _make(self, bridge: Any, pin: Pin, state: Any) -> None:
        """One :class:`Pin` in the engine: its live nodes held where the body holds them now."""
        targets = self._targets(pin, state.body_q.numpy())
        groups = [[k] for k in np.flatnonzero(pin.alive)] if pin.each else [list(np.flatnonzero(pin.alive))]
        for group in groups:
            if not group:
                continue
            pid = bridge.pin_nodes(pin.entity, pin.nodes[group], targets[group], stiffness=float(pin.stiffness))
            if pin.body >= 0:
                bridge.ride(pid, pin.body, pin.local[group], feedback=bool(pin.feedback), feedback_cap=pin.cap)
            pin.ids.append(pid)

    # ---------------------------------------------------------------- switch
    def _init_seal(self, m: Mechanism) -> None:
        """A seal as built: every point closed, or every point open (and not yet armed to close)."""
        closed = m.spec.initial_state == m.spec.joined_state
        for point in m.points:
            point.joined = closed
            point.armed = False
            point.force = point.peak_force = point.gap = 0.0
            point.breaks = point.closes = 0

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
            return {m.row: np.asarray(m.rel_pose if m.held is None else m.held, dtype=np.float64)}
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
        if m.is_seal:
            bridge = self.bridge_of(m.deformable) if self.bridge_of is not None else None
            for point in m.points:
                point.joined = state == m.spec.joined_state
                point.armed = False
                self._untie(bridge, point)
                if point.joined and bridge is not None and point.offsets is not None:
                    self._tie(bridge, m, point)
            self._switch(m, state, time)
            return
        if m.is_stick:
            self._switch(m, state, time)
            self._set_stick(m, state == m.spec.joined_state)
            return
        if m.is_soft:
            self._switch(m, state, time)
            bridge = self.bridge_of(m.deformable) if self.bridge_of is not None else None
            if m.pins and bridge is not None:
                self._drop_patch(bridge, m)
                if m.joined and self.pipeline is not None:
                    # held now: drawn home from where the patch stands, over ZIP_IN
                    self._make_patch(bridge, m, self.pipeline.state_0, zip_in=True)
            m.armed = m.joined
            if not m.joined:
                m.force = m.torque = 0.0
            return
        if m.is_latch:
            self._switch(m, state, time)
            self._show([m])
            return
        if m.is_device:
            self._switch(m, state, time)
            if m.spec.type == "switch" and self.pipeline is not None:
                # the lever is put at that stop: its spring then holds it there
                off, on = m.spec.ends
                self._place_joint([m], {m.name: on if state == "on" else off})
            return
        m.held = m.closing = None
        m.zip_in = 1.0
        if m.spec.type == "plug" and state == m.spec.joined_state and self.pipeline is not None:
            # plugged in now: drawn home from where it is over ZIP_IN, not yanked there by its stiff row
            q = self.pipeline.state_0.body_q.numpy()
            rel = relative_pose(q[m.body_a] if m.body_a >= 0 else None, q[m.body_b] if m.body_b >= 0 else None)
            m.closing, m.held, m.zip_in = rel, rel.copy(), 0.0
        if self._switch(m, state, time):
            self._write([m], friction=[m] if m.is_screw and "threaded" in (before, state) else ())
        if not m.is_screw:
            m.armed = m.joined
        elif state == "loose":
            m.armed = False

    # ------------------------------------------------------------ soft joins
    @staticmethod
    def _drop_patch(bridge: Any, m: Mechanism) -> None:
        """A soft join's engine pin unmade (where it still stands)."""
        for pin in m.pins:
            for pid in pin.ids:
                if bridge is not None and bridge.has_pin(pid):
                    bridge.unpin(pid)
            pin.ids = []
        m.patch_from = None

    def _patch_local(self, m: Mechanism, state: Any) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """A soft join's held nodes now: ``(in the body's frame [n, 3], in the world [n, 3], body pose [7])``."""
        pin = m.pins[0]
        pose = np.asarray(state.body_q.numpy()[pin.body], dtype=np.float64)
        world = state.particle_q.numpy().astype(np.float64)[pin.nodes]
        return (world - pose[:3]) @ quat_to_mat(pose[3:7]), world, pose

    def _make_patch(self, bridge: Any, m: Mechanism, state: Any, *, zip_in: bool = False) -> None:
        """Pin a soft join's patch on its body: at its places, or (``zip_in``) from where it stands, drawn there
        over :data:`ZIP_IN`."""
        pin = m.pins[0]
        if zip_in:
            m.patch_from, _, _ = self._patch_local(m, state)
            m.zip_in, held = 0.0, m.patch_from
        else:
            m.patch_from, m.zip_in, held = None, ZIP_SETTLE, pin.local
        pose = np.asarray(state.body_q.numpy()[pin.body], dtype=np.float64)
        targets = pose[:3] + held @ quat_to_mat(pose[3:7]).T
        pid = bridge.pin_nodes(pin.entity, pin.nodes, targets, stiffness=float(pin.stiffness))
        bridge.ride(pid, pin.body, held, feedback=bool(pin.feedback), feedback_cap=pin.cap)
        pin.ids = [pid]

    @staticmethod
    def _patch_error(local: np.ndarray, anchors: np.ndarray) -> tuple[float, float]:
        """How far a soft join's patch is from its places: ``(centre distance [m], best-fit turn [rad])``.

        The turn is Kabsch's rotation taking the anchors to the nodes about their centres; a patch along a line
        (a cord's end) has no turn about it, so its turn is its line's. One node has none.
        """
        c0, c1 = anchors.mean(axis=0), local.mean(axis=0)
        gap = float(np.linalg.norm(c1 - c0))
        p, q = anchors - c0, local - c1
        if len(p) < 2:
            return gap, 0.0
        sv = np.linalg.svd(p, compute_uv=False)
        if sv[0] < 1e-9:
            return gap, 0.0
        if len(sv) < 2 or sv[1] < 1e-3 * sv[0]:
            u0 = np.linalg.svd(p, full_matrices=False)[2][0]
            u1 = np.linalg.svd(q, full_matrices=False)[2][0]
            return gap, float(math.acos(min(1.0, abs(float(np.dot(u0, u1))))))
        u, _, vt = np.linalg.svd(p.T @ q)
        d = np.sign(np.linalg.det(vt.T @ u.T)) or 1.0
        r = vt.T @ np.diag([1.0, 1.0, d]) @ u.T
        return gap, float(math.acos(min(1.0, max(-1.0, 0.5 * (float(np.trace(r)) - 1.0)))))

    @staticmethod
    def _patch_seats(m: Mechanism, local: np.ndarray, gap: float, angle: float) -> bool:
        """Whether a separate soft snap's or plug's patch is back in place (a plug with an insert axis: lined up
        on it, at most ``pos_tol`` short of home along it)."""
        spec = m.spec
        pos_tol, rot_tol = float(spec.pos_tol), float(spec.rot_tol)
        if angle > rot_tol:
            return False
        axis = getattr(spec, "axis", None)
        if spec.type != "plug" or axis is None:
            return gap <= pos_tol
        d = local.mean(axis=0) - m.pins[0].local.mean(axis=0)
        out = float(np.dot(d, axis))
        side = float(np.linalg.norm(d - out * np.asarray(axis, dtype=np.float64)))
        return side <= pos_tol and out <= pos_tol

    def _step_soft(self, m: Mechanism, state: Any, time: float) -> None:
        """One control step of a soft join: draw a re-formed patch home, read its pull and let go past the break,
        or re-form a separate snap's or plug's patch brought back."""
        spec = m.spec
        bridge = self.bridge_of(m.deformable) if self.bridge_of is not None else None
        if bridge is None or not m.pins:
            return
        pin = m.pins[0]
        local, world, pose = self._patch_local(m, state)
        if not np.isfinite(local).all():
            return
        gap, angle = self._patch_error(local, pin.local)
        m.gap, m.angle = gap, angle
        if m.joined:
            if not pin.ids:
                return
            pid = pin.ids[0]
            zipping = m.zip_in < ZIP_SETTLE
            if zipping:
                m.zip_in = min(ZIP_SETTLE, m.zip_in + self._control_dt() / ZIP_IN)
                if m.patch_from is not None:
                    z = min(1.0, m.zip_in)
                    f = z * z * (3.0 - 2.0 * z)
                    held = (1.0 - f) * m.patch_from + f * pin.local
                    bridge.ride(pid, pin.body, held, feedback=bool(pin.feedback), feedback_cap=pin.cap)
                    if z >= 1.0:
                        m.patch_from = None
            pull = bridge.pin_pull(pid)
            if pull is None:
                return
            pull = np.asarray(pull, dtype=np.float64).reshape(-1, 3)
            normal = (m.bond_normal if m.bond_normal is not None else np.zeros_like(pull)) @ quat_to_mat(pose[3:7]).T
            # a node pushed into the surface squeezes the join; it does not pull it off
            along = np.minimum(np.einsum("ij,ij->i", pull, normal), 0.0)
            pull = pull - along[:, None] * normal
            m.force = float(np.linalg.norm(pull.sum(axis=0)))
            m.torque = float(np.linalg.norm(np.cross(world - world.mean(axis=0), pull).sum(axis=0)))
            m.peak_force = max(m.peak_force, m.force)
            m.peak_torque = max(m.peak_torque, m.torque)
            over_f = spec.break_force is not None and m.force > float(spec.break_force)
            over_t = spec.break_torque is not None and m.torque > float(spec.break_torque)
            if (over_f or over_t) and not zipping:
                self._drop_patch(bridge, m)
                m.breaks += 1
                m.armed = False
                self._switch(m, spec.free_state, time)
            return
        m.force = m.torque = 0.0
        if spec.type not in ("snap", "plug"):
            return
        if not m.armed and (gap > float(spec.release_tol) or angle > 2.0 * float(spec.rot_tol)):
            m.armed = True
        elif m.armed and self._patch_seats(m, local, gap, angle):
            m.snaps += 1
            self._make_patch(bridge, m, state, zip_in=True)
            self._switch(m, spec.joined_state, time)

    def _drop_bonds(self, bridge: Any, m: Mechanism) -> None:
        """Every engine pin of a re-sticking stick's bonds unmade (its ``alive`` left as it is)."""
        for pid in m.bond_ids.values():
            if bridge is not None and bridge.has_pin(pid):
                bridge.unpin(pid)
        m.bond_ids = {}

    def _bond(self, bridge: Any, m: Mechanism, pin: Pin, slots: np.ndarray, body_q: np.ndarray) -> None:
        """One engine pin per slot of ``slots`` (a re-sticking stick's), at its anchor on the body, riding it."""
        targets = self._targets(pin, body_q)
        for k in np.asarray(slots, dtype=np.int64).reshape(-1):
            pid = bridge.pin_nodes(pin.entity, pin.nodes[[k]], targets[[k]], stiffness=float(pin.stiffness))
            bridge.ride(pid, pin.body, pin.local[[k]], feedback=bool(pin.feedback), feedback_cap=pin.cap)
            m.bond_ids[int(k)] = pid
            pin.alive[k] = True

    def _make_bonds(self, bridge: Any, m: Mechanism, state: Any) -> None:
        """A re-sticking stick's bonds made in the engine, as its ``alive`` says (after a reset: as laid)."""
        self._drop_bonds(bridge, m)
        pin = m.pins[0]
        if m.laid_local is None:
            m.laid_local = pin.local.copy()
        if m.bond_normal is None:
            m.bond_normal = np.zeros((len(pin.nodes), 3))
            if pin.alive.any():
                slots, _, normal, _ = self._near_surface(m, state, pin, float(m.spec.reach), slots=np.flatnonzero(pin.alive))
                m.bond_normal[slots] = normal
        if m.armed_nodes is None or len(m.armed_nodes) != len(pin.nodes):
            m.armed_nodes = np.zeros(len(pin.nodes), dtype=bool)
        self._bond(bridge, m, pin, np.flatnonzero(pin.alive), state.body_q.numpy())

    def _near_surface(self, m: Mechanism, state: Any, pin: Pin, reach: float, slots: np.ndarray | None = None):
        """``(slots, nearest, normal, signed distance)`` of the nodes within ``reach`` (past a radius) of the body's
        bounds, in its frame (of ``slots`` only, if given); the rest are further off."""
        from robosimstudio.scene.mechanisms import body_surface, nearest_on_surface

        if m.surface is None:
            pieces = body_surface(self.model, pin.body)
            vertices = np.concatenate([np.asarray(p.vertices) for p in pieces])
            m.surface = (pieces, vertices.min(axis=0), vertices.max(axis=0))
        pieces, lo, hi = m.surface
        pose = np.asarray(state.body_q.numpy()[pin.body], dtype=np.float64)
        q = state.particle_q.numpy().astype(np.float64)[pin.nodes]
        local = (q - pose[:3]) @ quat_to_mat(pose[3:7])
        pad = float(reach) + float(m.radius)
        inside = np.flatnonzero(np.all((local >= lo - pad) & (local <= hi + pad), axis=1) & np.isfinite(local).all(axis=1))
        if slots is not None:
            inside = np.intersect1d(inside, np.asarray(slots, dtype=np.int64))
        if not len(inside):
            return inside, np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0)
        nearest, normal, distance = nearest_on_surface(pieces, local[inside])
        return inside, nearest, normal, distance

    def _step_restick(self, m: Mechanism, state: Any, time: float) -> None:
        """One control step of a re-sticking stick: bonds pulled past ``break_force`` let go (that node disarmed);
        a node that has been ``release_pos_tol`` off the surface is armed; an armed node pressed within ``pos_tol``
        of it bonds there."""
        spec = m.spec
        bridge = self.bridge_of(m.deformable) if self.bridge_of is not None else None
        if bridge is None or not m.pins or m.armed_nodes is None:
            return
        pin = m.pins[0]
        positions: dict[str, np.ndarray] = {}
        peak = 0.0
        rot = quat_to_mat(np.asarray(state.body_q.numpy()[pin.body], dtype=np.float64)[3:7])
        for k, pid in list(m.bond_ids.items()):
            pull = bridge.pin_pull(pid, positions)
            if pull is None:
                continue
            # the node off its anchor, less any push into the surface: a press squeezes a bond, it does not peel it
            d = np.asarray(pull, dtype=np.float64).reshape(-1, 3)[0]
            n = rot @ m.bond_normal[k]
            force = float(np.linalg.norm(d - min(float(d @ n), 0.0) * n))
            peak = max(peak, force)
            if spec.break_force is not None and force > float(spec.break_force):
                if bridge.has_pin(pid):
                    bridge.unpin(pid)
                del m.bond_ids[k]
                pin.alive[k] = False
                m.armed_nodes[k] = False
                m.peeled += 1
                m.breaks += 1
        m.force = peak
        m.peak_force = max(m.peak_force, peak)
        release, press, radius = float(spec.release_tol), float(spec.pos_tol), float(m.radius)
        slots, nearest, normal, distance = self._near_surface(m, state, pin, max(release, press))
        # every free node off the measured band is further than release from the surface: armed
        far = ~pin.alive.copy()
        far[slots] &= distance > release + radius
        m.armed_nodes |= far
        if len(slots):
            press_now = (~pin.alive[slots]) & m.armed_nodes[slots] & (distance <= press + radius)
            new = slots[press_now]
            if len(new):
                lie = distance[press_now]
                offset = np.where((lie >= 0.0) & (lie <= radius), lie, radius)
                pin.local[new] = nearest[press_now] + offset[:, None] * normal[press_now]
                m.bond_normal[new] = normal[press_now]
                self._bond(bridge, m, pin, new, state.body_q.numpy())
                m.sticks += len(new)
        want = spec.joined_state if pin.alive.any() else spec.free_state
        if want != m.state:
            if want == spec.joined_state:
                m.snaps += 1
            self._switch(m, want, time)

    def _set_stick(self, m: Mechanism, stuck: bool) -> None:
        """Every bond of a stick made again (``stuck``), or let go.

        A re-sticking stick stuck now bonds every node within ``reach`` of the surface where it lies; let go,
        every node must first come ``release_pos_tol`` off before it bonds again."""
        bridge = self.bridge_of(m.deformable) if self.bridge_of is not None else None
        if m.restick:
            self._drop_bonds(bridge, m)
            if not m.pins:
                return
            pin = m.pins[0]
            pin.alive[:] = False
            if m.armed_nodes is not None:
                m.armed_nodes[:] = False
            if stuck and bridge is not None and self.pipeline is not None:
                state = self.pipeline.state_0
                slots, nearest, normal, distance = self._near_surface(m, state, pin, float(m.spec.reach))
                near = distance <= float(m.spec.reach) + float(m.radius)
                lie = np.where((distance >= 0.0) & (distance <= m.radius), distance, m.radius)
                pin.local[slots[near]] = (nearest + lie[:, None] * normal)[near]
                if m.bond_normal is not None:
                    m.bond_normal[slots[near]] = normal[near]
                self._bond(bridge, m, pin, slots[near], state.body_q.numpy())
            return
        for pin in m.pins:
            for pid in pin.ids:
                if bridge is not None and bridge.has_pin(pid):
                    bridge.unpin(pid)
            pin.ids = []
            pin.alive[:] = stuck
            if stuck and bridge is not None and self.pipeline is not None:
                self._make(bridge, pin, self.pipeline.state_0)

    def reset(self) -> None:
        """Every mechanism back to its initial state, its counters cleared, its pins made again."""
        self._read_masses()
        for m in self.items.values():
            m.state = m.spec.initial_state
            m.armed = m.joined
            m.breaks = m.snaps = m.cracks = m.unthreads = m.engages = m.seats = m.peeled = 0
            m.force = m.torque = m.peak_force = m.peak_torque = 0.0
            m.events.clear()
            if m.is_screw:
                self._init_screw(m)
            if m.is_seal:
                self._init_seal(m)
            for pin in m.pins:
                pin.alive[:] = True if pin.laid is None else pin.laid
                if m.restick and m.laid_local is not None:
                    pin.local[:] = m.laid_local
                    m.bond_normal = None  # read again for the laid bonds when they are made
            if m.armed_nodes is not None:
                m.armed_nodes[:] = False
            m.sticks = 0
            m.held = m.closing = m.patch_from = None
            m.zip_in = 1.0
            if m.is_device or m.is_latch:
                m.q = m.peak_q = 0.0
                m.down = False
                m.presses = m.flips = 0
                m.seen = {}
                m.stamped = []
                m.stamp_events = []
        screws = [m for m in self.items.values() if m.is_screw]
        self._write([m for m in self.items.values() if m.all_rows], friction=screws)
        devices = [m for m in self.items.values() if m.is_device]
        if devices and self.pipeline is not None:
            self._place_joint(devices, {m.name: 0.0 for m in devices})
        self._show([m for m in self.items.values() if m.is_latch])
        if self._pinned and self.pipeline is not None:
            # The host engine's reset took its ties and pins away (``restore_rest``).
            self.pin(self.pipeline.state_0)

    def _place_joint(self, devices: Sequence[Mechanism], q: dict[str, float]) -> None:
        """Put each device's joint at ``q[name]``, at rest, in both of the pipeline's states, and its part there."""
        import newton
        import warp as wp

        pipeline, model = self.pipeline, self.model
        arts = sorted({int(m.articulation) for m in devices if m.articulation >= 0})
        for st in (pipeline.state_0, getattr(pipeline, "state_1", None)):
            if st is None or getattr(st, "joint_q", None) is None:
                continue
            for m in devices:
                if m.coord >= 0:
                    st.joint_q[m.coord : m.coord + 1].assign(np.array([q[m.name]], dtype=np.float32))
                if m.dof >= 0 and getattr(st, "joint_qd", None) is not None:
                    st.joint_qd[m.dof : m.dof + 1].assign(np.zeros(1, dtype=np.float32))
            if arts:
                newton.eval_fk(
                    model, st.joint_q, st.joint_qd, st, indices=wp.array(arts, dtype=wp.int32, device=st.joint_q.device)
                )
        for m in devices:
            m.q = float(q[m.name])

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
        joint_q = None
        latches: list[Mechanism] = []
        for i, m in enumerate(self.items.values()):
            if m.is_latch:
                latches.append(m)
                continue
            if m.is_device:
                if joint_q is None:
                    joint_q = state.joint_q.numpy()
                self._step_device(m, float(joint_q[m.coord]), time)
                continue
            pa = body_q[m.body_a] if m.body_a >= 0 else None
            pb = body_q[m.body_b] if m.body_b >= 0 else None
            if (pa is not None and not np.isfinite(pa).all()) or (pb is not None and not np.isfinite(pb).all()):
                continue
            if m.is_seal:
                self._step_seal(m, time)
                continue
            if m.is_soft:
                self._step_soft(m, state, time)
                continue
            if m.restick:
                self._step_restick(m, state, time)
                continue
            if m.is_stick:
                self._step_stick(m, state, time)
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
                zipping = m.held is not None
                if zipping:
                    # a plug drawing itself home: the load is the stretch off where its row holds it now
                    if self._zip(m, rel):
                        changes.append(m)
                    if m.held is not None:
                        gap, angle = pose_error(rel, m.held)
                residual = math.hypot(gap, math.sin(0.5 * angle))
                m.force = weld_force(gap, m.mass, self._solref[i], self._solimp[i], self.dt, residual)
                m.torque = ROTATION_SCALE * weld_force(
                    angle, m.inertia, self._solref[i], self._solimp[i], self.dt, residual
                )
                m.peak_force = max(m.peak_force, m.force)
                m.peak_torque = max(m.peak_torque, m.torque)
                over_f = spec.break_force is not None and m.force > float(spec.break_force)
                over_t = spec.break_torque is not None and m.torque > float(spec.break_torque)
                if (over_f or over_t) and not zipping:
                    m.breaks += 1
                    m.armed = False
                    m.held = m.closing = None
                    m.zip_in = 1.0
                    if self._switch(m, spec.free_state, time):
                        changes.append(m)
            elif spec.type in ("snap", "plug"):
                if not m.armed and (gap > float(spec.release_tol) or angle > 2.0 * float(spec.rot_tol)):
                    m.armed = True
                elif m.armed and self._seats(m, rel, gap, angle):
                    m.snaps += 1
                    if spec.type == "plug":
                        # seated where it is, then drawn home over ZIP_IN (its stiff row, anchored at home at once,
                        # read its pull-in from 2 mm off as a load past any break force)
                        m.closing = np.asarray(rel, dtype=np.float64).copy()
                        m.held, m.zip_in = m.closing.copy(), 0.0
                    if self._switch(m, spec.joined_state, time):
                        changes.append(m)
        self._write(changes, friction=friction)
        # Latches after the buttons they may read, so a press counts on the step it happens.
        if latches:
            if joint_q is None and any(m.spec.source_kind == "joint" for m in latches):
                joint_q = state.joint_q.numpy()
            stepped = [m for m in latches if self._step_latch(m, joint_q, time)]
            self._show(stepped)

    def _zip(self, m: Mechanism, rel: np.ndarray) -> bool:
        """A plug that has just seated: its row's pose a step nearer home; returns whether it moved.

        A plug pushed home faster than its row draws it (a hand still pressing it in) takes its row with it: the
        row starts again from where the plug is, rather than holding it back.
        """
        m.zip_in = min(ZIP_SETTLE, m.zip_in + self._control_dt() / ZIP_IN)
        mated = np.asarray(m.rel_pose, dtype=np.float64)
        if m.zip_in < 1.0 and pose_error(rel, mated)[0] < pose_error(m.held, mated)[0]:
            m.closing = np.asarray(rel, dtype=np.float64).copy()
        if m.zip_in >= ZIP_SETTLE:
            m.held = m.closing = None
            return False
        # eased in and out (smoothstep): the row brings the plug home at rest, rather than stopping it dead
        z = min(1.0, m.zip_in)
        f = z * z * (3.0 - 2.0 * z)
        q0, q1 = m.closing[3:7], mated[3:7]
        if float(np.dot(q0, q1)) < 0.0:
            q1 = -q1
        q = (1.0 - f) * q0 + f * q1
        m.held = np.concatenate([(1.0 - f) * m.closing[:3] + f * mated[:3], q / np.linalg.norm(q)])
        return True

    @staticmethod
    def _seats(m: Mechanism, rel: np.ndarray, gap: float, angle: float) -> bool:
        """Whether a separate snap or plug is back in place: within ``pos_tol`` / ``rot_tol`` of its mated pose.

        A plug with an insert axis: lined up on it -- ``pos_tol`` off it sideways at most, and no more than
        ``pos_tol`` short of home along it (pushed in further is home).
        """
        spec = m.spec
        pos_tol, rot_tol = float(spec.pos_tol), float(spec.rot_tol)
        if angle > rot_tol:
            return False
        axis = getattr(spec, "axis", None)
        if spec.type != "plug" or axis is None:
            return gap <= pos_tol
        d = np.asarray(rel[:3], dtype=np.float64) - np.asarray(m.rel_pose[:3], dtype=np.float64)
        out = float(np.dot(d, axis))
        side = float(np.linalg.norm(d - out * np.asarray(axis, dtype=np.float64)))
        return side <= pos_tol and out <= pos_tol

    def _step_device(self, m: Mechanism, q: float, time: float) -> None:
        """One control step of a button or a switch: its state from where its joint stands."""
        if not math.isfinite(q):
            return
        spec = m.spec
        m.q = q
        rest, pushed = spec.states
        if spec.type == "button":
            m.peak_q = max(m.peak_q, q)
            trigger, release = float(spec.trigger), float(spec.release)
            if spec.latch:
                if not m.down and q >= trigger:
                    m.down = True
                    m.presses += 1
                    self._switch(m, pushed if m.state == rest else rest, time)
                elif m.down and q <= release:
                    m.down = False
            elif m.state == rest and q >= trigger:
                m.presses += 1
                self._switch(m, pushed, time)
            elif m.state == pushed and q <= release:
                self._switch(m, rest, time)
            return
        off, on = spec.ends
        centre, h = 0.5 * (off + on), float(spec.hysteresis)
        if m.state == "off" and q > centre + h:
            m.flips += 1
            self._switch(m, "on", time)
        elif m.state == "on" and q < centre - h:
            m.flips += 1
            self._switch(m, "off", time)

    def _step_seal(self, m: Mechanism, time: float) -> None:
        """One control step of a seal: each point a snap on its node pairs' stretch."""
        spec = m.spec
        bridge = self.bridge_of(m.deformable) if self.bridge_of is not None else None
        if bridge is None:
            return
        for point in m.points:
            if point.offsets is None:
                continue
            if point.joined and point.zip_in < 1.0:
                # closing: the tie draws the pairs in from where they were pressed together
                point.zip_in = min(1.0, point.zip_in + self._control_dt() / ZIP_IN)
                point.held = (1.0 - point.zip_in) * point.closing + point.zip_in * point.offsets
                bridge.set_tie_offsets(point.tie, point.held)
            delta, held = bridge.tie_stretch(
                m.deformable,
                point.a_nodes,
                point.b_nodes,
                point.held if point.joined and point.held is not None else point.offsets,
                point.rest,
                point.frames,
                turned=True,
            )
            if not np.isfinite(delta).all():
                continue
            point.gap = float(np.linalg.norm(delta, axis=1).max(initial=0.0))
            if point.joined:
                # what pulls it apart: the pairs' stretch less any squeeze (lips pressed closer than closed)
                along = held / np.maximum(np.linalg.norm(held, axis=1, keepdims=True), 1.0e-12)
                squeeze = np.minimum(np.einsum("ij,ij->i", delta, along), 0.0)
                pull = np.linalg.norm(delta - squeeze[:, None] * along, axis=1)
                point.force = 0.5 * float(point.stiffness) * float(pull.sum())
                point.peak_force = max(point.peak_force, point.force)
                if spec.break_force is not None and point.force > float(spec.break_force):
                    self._untie(bridge, point)
                    point.joined = False
                    point.armed = False
                    point.breaks += 1
                    m.breaks += 1
            else:
                point.force = 0.0
                if not point.armed and point.gap > float(spec.release_tol):
                    point.armed = True
                elif point.armed and point.gap <= float(spec.pos_tol):
                    self._tie(bridge, m, point, zip_in=True)
                    point.joined = True
                    point.closes += 1
        joined = [p for p in m.points if p.joined]
        m.force = max((p.force for p in joined), default=0.0)
        m.peak_force = max(m.peak_force, m.force)
        m.gap = max((p.gap for p in m.points), default=0.0)
        want = spec.joined_state if len(joined) == len(m.points) else spec.free_state
        if want != m.state:
            if want == spec.joined_state:
                m.snaps += 1
            self._switch(m, want, time)

    def _control_dt(self) -> float:
        hz = float(getattr(self.pipeline, "control_hz", 0.0) or 0.0)
        return 1.0 / hz if hz > 0.0 else 0.02

    def _step_stick(self, m: Mechanism, state: Any, time: float) -> None:
        """One control step of a stick: a bond pulled past ``break_force`` lets go for good."""
        spec = m.spec
        bridge = self.bridge_of(m.deformable) if self.bridge_of is not None else None
        if bridge is None or not m.pins:
            return
        positions: dict[str, np.ndarray] = {}
        peak = 0.0
        for pin in m.pins:
            if not pin.ids:
                continue
            # a stick's body is a body (the build refuses the world), so every bond rides it
            pulls = [bridge.pin_pull(pid, positions) for pid in pin.ids]
            if any(p is None for p in pulls):
                continue
            force = np.linalg.norm(np.concatenate(pulls).reshape(-1, 3), axis=1)
            peak = max(peak, float(force.max(initial=0.0)))
            if spec.break_force is None:
                continue
            over = np.flatnonzero(force > float(spec.break_force))
            if not len(over):
                continue
            live = np.flatnonzero(pin.alive)
            gone = set(over.tolist())
            for k in over:
                bridge.unpin(pin.ids[k])
                pin.alive[live[k]] = False
            pin.ids = [pid for k, pid in enumerate(pin.ids) if k not in gone]
            m.peeled += len(over)
            m.breaks += len(over)
        m.force = peak
        m.peak_force = max(m.peak_force, peak)
        if m.state == spec.joined_state and m.bonds == 0:
            self._switch(m, spec.free_state, time)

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
