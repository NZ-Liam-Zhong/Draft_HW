"""Mechanism primitives for the level-2 floating gripper (contact only, deterministic, parameters from the manifest).

Call them from routine.py (or planner.py) instead of improvising contact-heavy steps:

    import sys; sys.path.insert(0, "/home/test/rss/isaac_doab/level2"); import primitives as P
    r = P.screw_in(g, world, "thread_12")              # threaded -> seated
    r = P.screw_out(g, world, "seat_screw_right_thread")  # seated -> cracked -> loose, lifted and set aside
    r = P.snap(g, world, "box_latch_1")                 # hinge/press the part onto its seat until snapped
    r = P.hinge(g, world, "lid", target_angle=0.0)      # push a jointed body along its arc (rad, joint coords)
    r = P.slide(g, world, "drawer", target=0.10)        # push a prismatic body along its axis (m, joint coords)
    r = P.press(g, world, "electric_driver_button")     # button / latch press along its axis
    log(r)   # {'status': 'engaged'|'no_engage'|'stalled'|'guard:<reason>', 'reason': ..., ...}

Every primitive takes (gripper handle, world, mechanism-or-body name, ...) and returns a dict with ``status``
(engaged / no_engage / stalled / needs_tool / guard:<reason>), ``reason`` (one line), ``ok`` (status == engaged), ``t`` (sim
seconds used) and primitive-specific numbers. Nothing is hand-tuned per scene: screw axis, pitch, seat pose, thread
length and the triggers come from the scene's ``manifest.json`` mechanisms (via ``world.mechanisms``); grasp poses are
chosen by PhysX overlap queries so the palm never touches the scene (strict palm rule) and the fingers only touch the
part being worked. Guards (palm contact, finger force/closing-speed violations) are checked after every stroke; a
primitive stops, backs off and returns ``guard:<reason>`` as soon as the harness records a violation.
"""
from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gripper as G  # noqa: E402

# ----------------------------------------------------------------------------------------------- small vector math
_qmul, _rot = G._qmul, G._rot


def _conj(q):
    return (-q[0], -q[1], -q[2], q[3])


def _add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _mul(a, s):
    return tuple(x * s for x in a)


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    n = math.sqrt(_dot(a, a)) or 1.0
    return tuple(x / n for x in a)


def _aa(axis, ang):
    axis = _norm(axis)
    s = math.sin(ang / 2)
    return (axis[0] * s, axis[1] * s, axis[2] * s, math.cos(ang / 2))


def _rot_about(p, axis, ang, pivot):
    return _add(pivot, _rot(_aa(axis, ang), _sub(p, pivot)))


def _quat_from_cols(X, Y, Z):
    m00, m01, m02 = X[0], Y[0], Z[0]
    m10, m11, m12 = X[1], Y[1], Z[1]
    m20, m21, m22 = X[2], Y[2], Z[2]
    tr = m00 + m11 + m22
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        q = ((m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s, 0.25 * s)
    elif m00 > m11 and m00 > m22:
        s = math.sqrt(1.0 + m00 - m11 - m22) * 2
        q = (0.25 * s, (m01 + m10) / s, (m02 + m20) / s, (m21 - m12) / s)
    elif m11 > m22:
        s = math.sqrt(1.0 + m11 - m00 - m22) * 2
        q = ((m01 + m10) / s, 0.25 * s, (m12 + m21) / s, (m02 - m20) / s)
    else:
        s = math.sqrt(1.0 + m22 - m00 - m11) * 2
        q = ((m02 + m20) / s, (m12 + m21) / s, 0.25 * s, (m10 - m01) / s)
    return G.qnorm(q)


def _perp_basis(a):
    a = _norm(a)
    h = (1.0, 0.0, 0.0) if abs(a[0]) < 0.9 else (0.0, 1.0, 0.0)
    e1 = _norm(_cross(a, h))
    return e1, _cross(a, e1)


def _twist(q_new, q_old, axis):
    """Signed rotation (rad) from q_old to q_new about the world ``axis``."""
    dq = _qmul(q_new, _conj(q_old))
    if dq[3] < 0:
        dq = tuple(-v for v in dq)
    return 2 * math.atan2(_dot(dq[:3], axis), dq[3])


# ----------------------------------------------------------------------------------------------- results and guards
def _res(world, t0, status, reason, **kw):
