"""Isaac Sim 6.2 (Kit 110, omni.physx 110.4) adapter.

Reads
- body poses from PhysX itself, ``omni.physx.get_physx_interface().get_rigidbody_transformation(path)``: the
  simulated pose now, independent of whether PhysX writes back to USD or to Fabric (USD can be stale). A prim
  that exists but is not a simulated rigid body (a static collider, a world fixture) is read from USD -- it does
  not move. A prim that does not exist, or a rigid body PhysX did not create, is "missing".
- joint breaks from PhysX's ``SimulationEvent.JOINT_BREAK`` on ``get_simulation_event_stream_v2()`` (payload
  ``jointPath`` = encoded SdfPath). PhysX keeps a broken joint as a dead constraint and does not change any USD
  attribute, so the event is the only native signal. We subscribe with ``create_subscription_to_pop`` and pump
  the stream at the start of each controller tick (``begin_tick``), so it also works when the evaluation loop
  steps PhysX directly without Kit's update loop. Do NOT use ``create_subscription_to_push``: PhysX pushes the
  break event from a worker thread inside ``fetch_results`` while the main thread holds the GIL -> deadlock
  (seen on Isaac 6.2 / omni.physx 110.4).
- Backup (``residual_check``): for an enabled FixedJoint, the distance/angle between its two joint frames
  computed from the live body poses; if it stays above ``residual_pos_m`` / ``residual_rot_rad`` for
  ``residual_ticks`` ticks the joint is treated as broken even if no event arrived (e.g. the event stream was
  consumed elsewhere, or the stage was re-attached).

Writes (USD attributes; omni.physx's USD change listener applies them at the next simulate)
- ``physics:jointEnabled`` (only when the value changes -- rewriting the same value would make PhysX recreate it),
- a joint's drive damping with it, when the joint carries customData ``rss:drive_damping`` (a screw's turn
  joint): the value while enabled, 0 while disabled -- omni.physx keeps a disabled joint that has a drive acting
  (a disabled, damped revolute still held a screw up in Isaac Sim 6.2);
- a switch's drive target (``drive:angular:physics:targetPosition``, degrees) as it flips (``set_drive_target``);
- ``physics:localPos0/localRot0`` for re-anchoring (``localPos1/localRot1`` are kept; the body-0 frame is
  recomputed so the joint holds the requested relative pose; body scale is taken into account). A joint that
  connects other bodies than the descriptor's two (a screw's carrier) is anchored with those bodies where they
  are now and the descriptor's body b where ``rel_pose`` puts it; a gear or rack-and-pinion joint has no frames
  to anchor and is left alone.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional, Sequence, Set, Tuple

from ..poses import Pose, angle_between, compose, distance, inverse, q_normalize

_FIXED = "PhysicsFixedJoint"
_NO_FRAMES = ("PhysxPhysicsRackAndPinionJoint", "PhysxPhysicsGearJoint")
DRIVE_DAMPING_KEY = "rss:drive_damping"


def _gf_quat_to_xyzw(q: Any) -> Tuple[float, float, float, float]:
    im = q.GetImaginary()
    return (float(im[0]), float(im[1]), float(im[2]), float(q.GetReal()))


class _JointInfo:
    __slots__ = ("prim", "body0", "body1", "fixed")

    def __init__(self, prim: Any, body0: Optional[str], body1: Optional[str], fixed: bool):
        self.prim, self.body0, self.body1, self.fixed = prim, body0, body1, fixed


class IsaacAdapter:
    """Adapter for a stage simulated by omni.physx (attached directly or through the timeline).

    Args:
        stage: the ``Usd.Stage`` PhysX simulates.
        time_fn: returns simulation time (s). Default: accumulate the dt of PhysX step events.
        residual_check / residual_pos_m / residual_rot_rad / residual_ticks: the backup break detector.
        pump_events: pump the PhysX simulation event stream each tick (needed when nothing runs Kit's update
            loop; harmless when something does -- pumping just delivers queued events earlier).
    """

    def __init__(self, stage: Any, *, time_fn: Optional[Callable[[], float]] = None, residual_check: bool = True,
                 residual_pos_m: float = 0.02, residual_rot_rad: float = 0.35, residual_ticks: int = 3, pump_events: bool = True):
        from omni.physx import get_physx_interface
        from omni.physx.bindings._physx import SimulationEvent
        from pxr import PhysicsSchemaTools, Sdf, UsdGeom, UsdPhysics

        self._Sdf, self._UsdGeom, self._UsdPhysics = Sdf, UsdGeom, UsdPhysics
        self._decode = PhysicsSchemaTools.decodeSdfPath
        self._JOINT_BREAK = int(SimulationEvent.JOINT_BREAK)
        self.stage = stage
        self._physx = get_physx_interface()
        self._broken: Set[str] = set()
        self.break_source: Dict[str, str] = {}  # joint -> "physx_event" | "residual" (diagnostics)
        self._joints: Dict[str, _JointInfo] = {}
        self._scale: Dict[str, Tuple[float, float, float]] = {}
        self._over: Dict[str, int] = {}
        self.residual_check = residual_check
        self.residual_pos_m, self.residual_rot_rad, self.residual_ticks = residual_pos_m, residual_rot_rad, residual_ticks

        self._stream = self._physx.get_simulation_event_stream_v2()
        self._subs = [self._stream.create_subscription_to_pop(self._on_event)]
        self.pump_events = pump_events
        self._time = 0.0
        self._time_fn = time_fn
        self._step_sub = None
        if time_fn is None:
            self._step_sub = self._physx.subscribe_physics_on_step_events(self._on_step, False, 0)

    def close(self) -> None:
        self._subs = []
        self._step_sub = None

    def begin_tick(self) -> None:
        """Called by the controller at the start of each tick: deliver queued PhysX events (joint breaks)."""
        if self.pump_events:
            self._stream.pump()

    # --- PhysX callbacks -------------------------------------------------------------------------------------
    def _on_event(self, event: Any) -> None:
        if event.type != self._JOINT_BREAK:
            return
        try:
            jp = event.payload["jointPath"]
            path = str(self._decode(jp[0], jp[1]))
        except Exception:  # noqa: BLE001 - a malformed payload must not kill the physics step
            return
        if path not in self._broken:
            self._broken.add(path)
            self.break_source.setdefault(path, "physx_event")

    def _on_step(self, dt: float) -> None:
        self._time += float(dt)

    # --- helpers ---------------------------------------------------------------------------------------------
    def _usd_world_pose(self, prim: Any) -> Pose:
        m = self._UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)
        from pxr import Gf
        tf = Gf.Transform(m)
        p = tf.GetTranslation()
        q = tf.GetRotation().GetQuat()
        return ((float(p[0]), float(p[1]), float(p[2])), q_normalize(_gf_quat_to_xyzw(q)))

    def _body_scale(self, path: str) -> Tuple[float, float, float]:
        s = self._scale.get(path)
        if s is None:
            prim = self.stage.GetPrimAtPath(path)
            s = (1.0, 1.0, 1.0)
            if prim and prim.IsValid() and prim.IsA(self._UsdGeom.Xformable):
                from pxr import Gf
                v = Gf.Transform(self._UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)).GetScale()
                s = (float(v[0]), float(v[1]), float(v[2]))
            self._scale[path] = s
        return s

    def _joint(self, path: str) -> _JointInfo:
        info = self._joints.get(path)
        if info is None:
            prim = self.stage.GetPrimAtPath(path)
            if not prim or not prim.IsValid():
                raise KeyError(f"joint prim {path} not in the stage")
            j = self._UsdPhysics.Joint(prim)
            t0 = j.GetBody0Rel().GetTargets()
            t1 = j.GetBody1Rel().GetTargets()
            info = _JointInfo(prim, str(t0[0]) if t0 else None, str(t1[0]) if t1 else None,
                              prim.GetTypeName() == _FIXED)
            self._joints[path] = info
        return info

    def _local(self, info: _JointInfo, k: int) -> Pose:
        """Joint frame ``k`` in its body's (unscaled, metric) frame."""
        p = info.prim.GetAttribute(f"physics:localPos{k}").Get()
        r = info.prim.GetAttribute(f"physics:localRot{k}").Get()
        body = info.body0 if k == 0 else info.body1
        s = self._body_scale(body) if body else (1.0, 1.0, 1.0)
        pv = (0.0, 0.0, 0.0) if p is None else (float(p[0]) * s[0], float(p[1]) * s[1], float(p[2]) * s[2])
        qv = (0.0, 0.0, 0.0, 1.0) if r is None else q_normalize(_gf_quat_to_xyzw(r))
        return (pv, qv)

    def _residual(self, path: str) -> Optional[Tuple[float, float]]:
        info = self._joint(path)
        if not info.fixed or not info.body0 or not info.body1:
            return None
        p0, p1 = self.body_pose(info.body0), self.body_pose(info.body1)
        if p0 is None or p1 is None:
            return None
        f0, f1 = compose(p0, self._local(info, 0)), compose(p1, self._local(info, 1))
        return distance(f0[0], f1[0]), angle_between(f0[1], f1[1])

    def _enabled_attr(self, path: str) -> bool:
        v = self._joint(path).prim.GetAttribute("physics:jointEnabled").Get()
        return True if v is None else bool(v)  # UsdPhysics default: enabled

    # --- Adapter protocol ------------------------------------------------------------------------------------
    def body_pose(self, path: str) -> Optional[Pose]:
        tf = self._physx.get_rigidbody_transformation(path)
        if tf and tf.get("ret_val"):
            p, q = tf["position"], tf["rotation"]
            try:
                return ((float(p[0]), float(p[1]), float(p[2])),
                        q_normalize((float(q[0]), float(q[1]), float(q[2]), float(q[3]))))
            except ValueError:
                return None
        prim = self.stage.GetPrimAtPath(path)
        if not prim or not prim.IsValid() or not prim.IsActive():
            return None
        if prim.HasAPI(self._UsdPhysics.RigidBodyAPI):
            enabled = prim.GetAttribute("physics:rigidBodyEnabled").Get()
            if enabled is None or enabled:
                return None  # a rigid body PhysX does not simulate (not parsed / removed): missing
        return self._usd_world_pose(prim)  # static: USD is the truth

    def joint_broken(self, path: str) -> bool:
        if path in self._broken:
            return True
        if self.residual_check and self._enabled_attr(path):
            r = self._residual(path)
            if r is not None and (r[0] > self.residual_pos_m or r[1] > self.residual_rot_rad):
                self._over[path] = self._over.get(path, 0) + 1
                if self._over[path] >= self.residual_ticks:
                    self._broken.add(path)
                    self.break_source.setdefault(path, f"residual (dp={r[0]:.4g} m, dr={r[1]:.4g} rad)")
                    return True
            else:
                self._over.pop(path, None)
        return False

    def set_joint_enabled(self, path: str, enabled: bool) -> None:
        info = self._joint(path)
        if enabled:
            self._broken.discard(path)
            self.break_source.pop(path, None)
            self._over.pop(path, None)
        self._sync_drive(info.prim, enabled)
        attr = info.prim.GetAttribute("physics:jointEnabled")
        cur = attr.Get() if attr and attr.IsValid() else None
        if cur is not None and bool(cur) == bool(enabled):
            return
        if not attr or not attr.IsValid():
            attr = self._UsdPhysics.Joint(info.prim).CreateJointEnabledAttr()
        attr.Set(bool(enabled))

    def _sync_drive(self, prim: Any, enabled: bool) -> None:
        """A joint with a nominal drive damping (customData): that damping while enabled, 0 while disabled."""
        nominal = prim.GetCustomDataByKey(DRIVE_DAMPING_KEY)
        if nominal is None:
            return
        want = float(nominal) if enabled else 0.0
        for attr in prim.GetAttributes():
            name = attr.GetName()
            if name.startswith("drive:") and name.endswith(":physics:damping"):
                cur = attr.Get()
                if cur is None or abs(float(cur) - want) > 1e-12:
                    attr.Set(want)

    def _rel_for(self, info: _JointInfo, rel_pose: Pose, bodies: Sequence[str]) -> Optional[Pose]:
        """body1 in body0 for a joint that does not connect exactly the descriptor's two bodies: its other
        bodies where they are now, the descriptor's body b where ``rel_pose`` (b in a) puts it."""
        a, b = bodies[0], bodies[1]
        pa = self.body_pose(a)
        if pa is None:
            return None
        target_b = compose(pa, rel_pose)

        def where(body: Optional[str]) -> Optional[Pose]:
            if body is None:
                return ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0))  # the world
            return target_b if body == b else self.body_pose(body)

        w0, w1 = where(info.body0), where(info.body1)
        if w0 is None or w1 is None:
            return None
        return compose(inverse(w0), w1)

    def set_joint_frames(self, path: str, rel_pose: Pose, bodies: Optional[Sequence[str]] = None) -> None:
        from pxr import Gf

        info = self._joint(path)
        if info.prim.GetTypeName() in _NO_FRAMES:
            return  # a gear couples two other joints: nothing of its own to anchor
        rel01 = rel_pose  # body1 in body0
        if bodies is not None and len(bodies) == 2:
            if (info.body0, info.body1) == (bodies[1], bodies[0]):
                rel01 = inverse(rel_pose)
            elif (info.body0, info.body1) != (bodies[0], bodies[1]):
                got = self._rel_for(info, rel_pose, bodies)
                if got is None:
                    raise ValueError(f"joint {path}: a body of {info.body0}, {info.body1} is missing; cannot anchor")
                rel01 = got
        # frame0 (in body0) = rel01 * frame1 (in body1): the joint is satisfied exactly at rel_pose.
        f0 = compose(rel01, self._local(info, 1))
        s0 = self._body_scale(info.body0) if info.body0 else (1.0, 1.0, 1.0)
        lp = Gf.Vec3f(*(f0[0][i] / (s0[i] if s0[i] else 1.0) for i in range(3)))
        x, y, z, w = f0[1]
        lr = Gf.Quatf(w, Gf.Vec3f(x, y, z))
        j = self._UsdPhysics.Joint(info.prim)
        j.CreateLocalPos0Attr().Set(lp)
        j.CreateLocalRot0Attr().Set(lr)

    def set_attachment_enabled(self, path: str, enabled: bool) -> None:
        """Switch an ``OmniPhysicsVtxXformAttachment`` (a stick's bonds) on or off: ``omniphysics:attachmentEnabled``."""
        from pxr import Sdf

        prim = self.stage.GetPrimAtPath(path)
        if not prim or not prim.IsValid():
            raise KeyError(f"attachment prim {path} not in the stage")
        attr = prim.GetAttribute("omniphysics:attachmentEnabled")
        if not attr or not attr.IsValid():
            attr = prim.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool)
        if attr.Get() is None or bool(attr.Get()) != bool(enabled):
            attr.Set(bool(enabled))

    def set_drive_target(self, path: str, value: float) -> None:
        """A joint's drive target, SI (m; rad, written in degrees for an angular drive): a switch flipping."""
        import math

        prim = self._joint(path).prim
        angular = prim.GetTypeName() == "PhysicsRevoluteJoint"
        token = "angular" if angular else "linear"
        drive = self._UsdPhysics.DriveAPI.Get(prim, token)
        if not drive:
            raise KeyError(f"joint {path} has no {token} drive to set a target on")
        want = math.degrees(float(value)) if angular else float(value)
        attr = drive.GetTargetPositionAttr()
        cur = attr.Get() if attr and attr.IsValid() else None
        if cur is None or abs(float(cur) - want) > 1e-9:
            drive.CreateTargetPositionAttr(want)

    def now(self) -> float:
        return float(self._time_fn()) if self._time_fn is not None else self._time
