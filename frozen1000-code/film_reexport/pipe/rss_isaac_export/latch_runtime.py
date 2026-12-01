"""rss-mechanism/1 latch runtime: a device's electronic state (asleep / awake) stepped in Isaac Sim.

Copied into an export bundle as ``rss_latch_runtime.py`` when its scene has an ``rss.latch``. It needs ``pxr`` and
a way to read a rigid body's world pose; nothing else. Per control step, call ``LatchController.step(pose_of, t)``:
it reads each latch's key -- the stage's own joint, its coordinate from the two bodies' poses and the joint's frames
(degrees for a hinge, metres for a slide) -- counts a press when the key passes ``press`` (and has come back past
``release`` since the last one), steps the state, and writes it: ``rss:latch:state`` / ``rss:latch:presses`` on the
latch's scope, and each screen prim's material binding and ``primvars:displayColor`` for that state.

    from rss_latch_runtime import LatchController, physx_pose_of
    latches = LatchController(stage)
    pose_of = physx_pose_of(stage)          # omni.physx's rigid-body poses, the USD xform for a static prim
    for step in range(n):
        sim.simulate(dt, t); sim.fetch_results(); t += dt
        latches.step(pose_of, t)
    latches.state("printer_power"), latches.reading("printer_power", sequence=["awake", "asleep"], min_presses=2)

A ``mechanism_state`` check reads ``state``; with ``args.sequence`` / ``args.min_presses`` it reads ``reading``
(``"pending"`` until those states were entered in order and that many presses happened since the start), as
RoboSimStudio's ``Mechanism.reading`` does.
"""

from __future__ import annotations

import json
import math

__version__ = "1.1.0"  # 1.1.0 (2026-11-13): stamp latches record the body under the face per press


def _qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return [aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz]


def _conj(q):
    return [-q[0], -q[1], -q[2], q[3]]


def _rot(q, v):
    return _qmul(_qmul(q, [v[0], v[1], v[2], 0.0]), _conj(q))[:3]


def _compose(a, b):
    (pa, qa), (pb, qb) = a, b
    r = _rot(qa, pb)
    return [pa[i] + r[i] for i in range(3)], _qmul(qa, qb)


def _inverse(a):
    p, q = a
    qi = _conj(q)
    r = _rot(qi, p)
    return [-r[0], -r[1], -r[2]], qi


def usd_pose_of(stage):
    """A prim's world pose ``(xyz, xyzw)`` from the stage's xforms (static prims, or a stage not simulated)."""
    from pxr import UsdGeom

    def pose(path):
        prim = stage.GetPrimAtPath(path) if path else None
        if not prim:
            return [0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 1.0]
        m = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)
        t, q = m.ExtractTranslation(), m.ExtractRotationQuat()
        return [float(v) for v in t], [*map(float, q.GetImaginary()), float(q.GetReal())]

    return pose


def physx_pose_of(stage):
    """omni.physx's pose of a simulated rigid body (or articulation link), the USD xform for anything else."""
    from omni.physx import get_physx_interface

    physx, fallback = get_physx_interface(), usd_pose_of(stage)

    def pose(path):
        got = physx.get_rigidbody_transformation(path) if path else None
        if got and got.get("ret_val"):
            return [float(v) for v in got["position"]], [float(v) for v in got["rotation"]]
        return fallback(path)

    return pose


class _Key:
    """One joint read as a key: pressed past ``press`` (signed), let go back past ``release``."""

    def __init__(self, stage, joint_path, press, release):
        from pxr import UsdPhysics

        prim = stage.GetPrimAtPath(joint_path)
        if not prim or not prim.IsA(UsdPhysics.Joint):
            raise ValueError(f"latch key {joint_path!r} is not a physics joint in the stage")
        j = UsdPhysics.Joint(prim)
        b0, b1 = j.GetBody0Rel().GetTargets(), j.GetBody1Rel().GetTargets()
        self.body0 = str(b0[0]) if b0 else ""
        self.body1 = str(b1[0]) if b1 else ""

        def frame(pos, rot):
            p, r = pos.Get(), rot.Get()
            p = [float(v) for v in p] if p is not None else [0.0, 0.0, 0.0]
            r = [*map(float, r.GetImaginary()), float(r.GetReal())] if r is not None else [0.0, 0.0, 0.0, 1.0]
            return p, r

        self.f0 = frame(j.GetLocalPos0Attr(), j.GetLocalRot0Attr())
        self.f1 = frame(j.GetLocalPos1Attr(), j.GetLocalRot1Attr())
        self.revolute = prim.IsA(UsdPhysics.RevoluteJoint)
        axis = (UsdPhysics.RevoluteJoint(prim).GetAxisAttr() if self.revolute
                else UsdPhysics.PrismaticJoint(prim).GetAxisAttr()).Get() or "X"
        self.axis = "XYZ".index(str(axis))
        self.press, self.release = float(press), float(release)
        self.down = False
        self.q = 0.0

    def coordinate(self, pose_of):
        """The joint's coordinate: frame 1 in frame 0, along (a slide, m) or about (a hinge, deg) its axis."""
        w0 = _compose(pose_of(self.body0), self.f0)
        w1 = _compose(pose_of(self.body1), self.f1)
        p, q = _compose(_inverse(w0), w1)
        if not self.revolute:
            return p[self.axis]
        return math.degrees(2.0 * math.atan2(q[self.axis], q[3]))

    def pressed(self, pose_of) -> bool:
        """Whether this step is a new press."""
        self.q = q = self.coordinate(pose_of)
        sign = 1.0 if self.press > 0 else -1.0
        if self.down:
            if sign * q <= sign * self.release:
                self.down = False
            return False
        if sign * q >= sign * self.press:
            self.down = True
            return True
        return False


def _descriptor(stage, scope):
    prim = stage.GetPrimAtPath(scope)
    raw = prim.GetCustomDataByKey("rss:mechanism") if prim else None
    return json.loads(raw) if raw else None


def _button_key(stage, name, joint):
    d = _descriptor(stage, f"/root/Mechanisms/{name}") or {}
    p = d.get("params") or {}
    return _Key(stage, joint, float(p.get("trigger_m", 0.0)), float(p.get("release_m", 0.0)))


class Latch:
    def __init__(self, stage, descriptor: dict, scope: str):
        self.stage, self.d, self.scope = stage, descriptor, scope
        self.name = descriptor["name"]
        self.states = list(descriptor["states"])
        trig = descriptor.get("triggers", {}).get("toggle")
        self.cycle = list(trig["cycle"]) if trig else self.states
        isaac = descriptor["params"]["isaac"]
        self.looks = isaac["looks"]
        src = isaac.get("source") or {}
        self.toggle = None
        if src.get("kind") == "joint":
            self.toggle = _Key(stage, src["joint"], src["press"], src["release"])
        elif src.get("kind") == "button":
            self.toggle = _button_key(stage, src["button"], src["joint"])
        self.sets = [(_button_key(stage, s["button"], s["joint"]), s["to_state"]) for s in isaac.get("sets", [])]
        self.stamp = isaac.get("stamp")  # a stamp latch (2026-11-13): the body under the face is recorded per press
        self.reset()

    def reset(self):
        self.state = self.d["initial_state"]
        self.presses = 0
        self.events: list[tuple[float, str, str]] = []
        self.stamped: list[str] = []
        self.stamp_events: list[tuple[float, str | None]] = []
        for k in [self.toggle, *[k for k, _ in self.sets]]:
            if k is not None:
                k.down = False
        self.write()

    def step(self, pose_of, t: float) -> bool:
        state, n = self.state, 0
        if self.toggle is not None and self.toggle.pressed(pose_of):
            state = self.cycle[(self.cycle.index(state) + 1) % len(self.cycle)]
            n += 1
            if self.stamp:
                hit = self._probe(pose_of)
                self.stamp_events.append((round(float(t), 6), hit))
                if hit:
                    self.stamped.append(hit)
        for key, to in self.sets:
            if key.pressed(pose_of):
                state, n = to, n + 1
        if not n:
            return False
        self.presses += n
        if state != self.state:
            self.events.append((round(float(t), 6), self.state, state))
            self.state = state
        self.write()
        return True

    def _probe(self, pose_of):
        """A stamp latch's press: the rigid body under the face. A PhysX ray from each footprint point, starting 3 mm
        INSIDE the stamp part (a ray that starts inside a shape does not report it: the pressed card is in contact
        with the face) and running along the face body's -z to ``reach_m`` below the face; hits on the key's own
        bodies are skipped. The stamped body is the one most rays hit first (nearest on a tie); None when no ray hits
        anything."""
        try:
            import carb
            from omni.physx import get_physx_scene_query_interface
        except Exception:  # noqa: BLE001 - no PhysX here (a USD-only reader)
            return None
        sq = get_physx_scene_query_interface()
        st = self.stamp
        p, q = pose_of(st["face_body"])
        down = _rot(q, tuple(st.get("down_local") or (0.0, 0.0, -1.0)))
        reach = float(st.get("reach_m") or 0.005)
        skip = set(st.get("exclude_bodies") or []) | {st["face_body"]}
        votes: dict[str, list[float]] = {}
        for pt in st["points_local"]:
            w = _rot(q, tuple(pt))
            back = 0.003
            o = tuple(p[i] + w[i] - back * down[i] for i in range(3))
            hits = []
            try:
                sq.raycast_all(carb.Float3(*o), carb.Float3(*down), reach + back, lambda h: hits.append(h) or True)
            except Exception:  # noqa: BLE001 - older API: the closest hit only
                h = sq.raycast_closest(carb.Float3(*o), carb.Float3(*down), reach + back)
                if h and h.get("hit"):
                    hits = [type("H", (), {"rigid_body": h.get("rigidBody"), "collision": h.get("collision"),
                                           "distance": h.get("distance")})()]
            best = None
            for h in hits:
                body = str(getattr(h, "rigid_body", "") or "") or str(getattr(h, "collision", "") or "")
                if not body or any(body == s or body.startswith(s + "/") for s in skip):
                    continue
                d = float(getattr(h, "distance", 0.0) or 0.0)
                # a loose part in the press zone wins over the fixed surface it lies on: under a press a thin card
                # can sink a little into the bench's contact, so the bench's face may come first along the ray
                rank = (0 if self._movable(body) else 1, d)
                if best is None or rank < best[0]:
                    best = (rank, body)
            if best:
                votes.setdefault(best[1], []).append(best[0][1] + 10.0 * best[0][0])
        if not votes:
            return None
        return max(votes, key=lambda k: (len(votes[k]), -min(votes[k])))

    def _movable(self, path):
        """A dynamic (not kinematic) rigid body: a loose part, not a fixture."""
        try:
            from pxr import UsdPhysics
            prim = self.stage.GetPrimAtPath(path)
            if not prim or not prim.HasAPI(UsdPhysics.RigidBodyAPI):
                return False
            k = UsdPhysics.RigidBodyAPI(prim).GetKinematicEnabledAttr().Get()
            return not bool(k)
        except Exception:  # noqa: BLE001
            return False

    def write(self):
        from pxr import Gf, UsdShade

        sp = self.stage.GetPrimAtPath(self.scope)
        sp.GetAttribute("rss:latch:state").Set(self.state)
        sp.GetAttribute("rss:latch:presses").Set(int(self.presses))
        if self.stamp and sp.GetAttribute("rss:latch:stamped"):
            sp.GetAttribute("rss:latch:stamped").Set(list(self.stamped))
        for path, look in (self.looks.get(self.state) or {}).items():
            prim = self.stage.GetPrimAtPath(path)
            if not prim:
                continue
            mat = UsdShade.Material(self.stage.GetPrimAtPath(look["material"]))
            UsdShade.MaterialBindingAPI.Apply(prim).Bind(mat)
            attr = prim.GetAttribute("primvars:displayColor")
            if attr:
                attr.Set([Gf.Vec3f(*look["display_color"])])

    def stamped_paths(self):
        """A stamp latch: the stamped bodies' prim paths, one per press with a body under the face."""
        return list(self.stamped)

    def reading(self, sequence=(), min_presses=0, history=(), **_):
        cursor, wanted = 0, list(sequence or history or ())
        for _, _, to in self.events:
            if cursor < len(wanted) and to == wanted[cursor]:
                cursor += 1
        if cursor < len(wanted) or self.presses < int(min_presses or 0):
            return "pending"
        return self.state


class LatchController:
    """Every rss.latch of a stage (``/root/Mechanisms/*`` whose descriptor is ``type: latch``)."""

    def __init__(self, stage):
        self.items: dict[str, Latch] = {}
        mech = stage.GetPrimAtPath("/root/Mechanisms")
        for child in (mech.GetChildren() if mech else []):
            d = _descriptor(stage, str(child.GetPath()))
            if d and d.get("type") == "latch":
                self.items[d["name"]] = Latch(stage, d, str(child.GetPath()))

    def step(self, pose_of, t: float) -> list[str]:
        return [name for name, l in self.items.items() if l.step(pose_of, t)]

    def reset(self):
        for l in self.items.values():
            l.reset()

    def state(self, name):
        return self.items[name].state

    def reading(self, name, **args):
        return self.items[name].reading(**args)
