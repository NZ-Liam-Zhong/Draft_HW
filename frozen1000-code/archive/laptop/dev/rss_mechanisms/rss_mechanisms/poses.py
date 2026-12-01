"""Tiny rigid-transform helpers (pure Python, no numpy) shared by the machines and the adapters.

A pose is ``(p, q)``: ``p`` = (x, y, z), ``q`` = (x, y, z, w) unit quaternion (the descriptor's and PhysX's order).
"""

from __future__ import annotations

import math
from typing import Sequence, Tuple

Vec3 = Tuple[float, float, float]
Quat = Tuple[float, float, float, float]  # x, y, z, w
Pose = Tuple[Vec3, Quat]

IDENTITY: Pose = ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0))


def pose(p: Sequence[float], q: Sequence[float] = (0.0, 0.0, 0.0, 1.0)) -> Pose:
    return (tuple(float(v) for v in p), q_normalize(q))  # type: ignore[return-value]


def q_normalize(q: Sequence[float]) -> Quat:
    n = math.sqrt(sum(float(v) * float(v) for v in q))
    if not n > 0.0 or not math.isfinite(n):
        raise ValueError(f"not a valid quaternion: {tuple(q)}")
    return tuple(float(v) / n for v in q)  # type: ignore[return-value]


def q_mul(a: Quat, b: Quat) -> Quat:
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    )


def q_conj(q: Quat) -> Quat:
    return (-q[0], -q[1], -q[2], q[3])


def q_rotate(q: Quat, v: Sequence[float]) -> Vec3:
    x, y, z, w = q
    # v' = v + 2w (u x v) + 2 u x (u x v)
    tx = 2.0 * (y * v[2] - z * v[1])
    ty = 2.0 * (z * v[0] - x * v[2])
    tz = 2.0 * (x * v[1] - y * v[0])
    return (
        v[0] + w * tx + (y * tz - z * ty),
        v[1] + w * ty + (z * tx - x * tz),
        v[2] + w * tz + (x * ty - y * tx),
    )


def compose(a: Pose, b: Pose) -> Pose:
    """a * b (apply b, then a)."""
    pa, qa = a
    pb, qb = b
    r = q_rotate(qa, pb)
    return ((pa[0] + r[0], pa[1] + r[1], pa[2] + r[2]), q_mul(qa, qb))


def inverse(a: Pose) -> Pose:
    p, q = a
    qi = q_conj(q)
    r = q_rotate(qi, p)
    return ((-r[0], -r[1], -r[2]), qi)


def relative(a_world: Pose, b_world: Pose) -> Pose:
    """Pose of body b in body a's frame."""
    return compose(inverse(a_world), b_world)


def angle_between(q0: Quat, q1: Quat) -> float:
    """Smallest rotation angle (rad) taking q0 to q1 (double cover handled)."""
    d = abs(sum(x * y for x, y in zip(q0, q1)))
    return 2.0 * math.acos(min(1.0, d))


def distance(p0: Sequence[float], p1: Sequence[float]) -> float:
    return math.sqrt(sum((float(x) - float(y)) ** 2 for x, y in zip(p0, p1)))


def pose_error(a: Pose, b: Pose) -> Tuple[float, float]:
    """(translation error m, rotation error rad) between two poses expressed in the same frame."""
    return distance(a[0], b[0]), angle_between(a[1], b[1])


def is_finite(p: Pose) -> bool:
    return all(math.isfinite(v) for v in p[0]) and all(math.isfinite(v) for v in p[1])
