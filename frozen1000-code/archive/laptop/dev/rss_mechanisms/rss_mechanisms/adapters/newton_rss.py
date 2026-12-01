"""RoboSimStudio (Newton + MuJoCo solver) adapter -- interface stub.

The RSS side (MechanismSpec -> MuJoCo weld equality rows) is being written separately. This adapter fixes the
interface it has to fill; the TODOs say where each call lands in RSS. It mirrors how RSS already toggles welds
for suction (``robosimstudio/core/suction.py::_weld``):

    enabled = model.mujoco.equality_constraint_enabled.numpy(); enabled[row] = on
    relpose = model.mujoco.equality_constraint_relpose.numpy(); relpose[row] = (p xyz, q xyzw)  # b in a
    model.mujoco.equality_constraint_*.assign(...)
    solver.notify_model_changed(int(newton.ModelFlags.CONSTRAINT_PROPERTIES))

Mapping: a descriptor joint path (``/root/Mechanisms/<name>/<state>_<n>``) is one weld equality row; a body
path is one Newton body index. RSS builds both maps when it builds the mechanism rows and passes them in.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional, Sequence

from ..poses import Pose


class NewtonRSSAdapter:
    """Args:
        model: the ``newton.Model`` (with ``model.mujoco.equality_constraint_enabled`` / ``_relpose``).
        solver: the MuJoCo solver (``notify_model_changed``).
        state_fn: returns the current ``newton.State`` (its ``body_q`` holds world poses p xyz, q xyzw).
        body_index: body prim path -> Newton body index.
        joint_rows: joint prim path -> MuJoCo equality row.
        broken_fn: joint path -> bool. MuJoCo has no native break: RSS decides it (e.g. from the row's
            constraint force vs break.force/torque) and reports it here, sticky until re-enabled.
        time_fn: simulation time in seconds.
    """

    def __init__(self, model: Any, solver: Any, state_fn: Callable[[], Any], body_index: Dict[str, int],
                 joint_rows: Dict[str, int], broken_fn: Callable[[str], bool], time_fn: Callable[[], float]):
        self.model, self.solver, self.state_fn = model, solver, state_fn
        self.body_index, self.joint_rows = dict(body_index), dict(joint_rows)
        self.broken_fn, self.time_fn = broken_fn, time_fn

    def body_pose(self, path: str) -> Optional[Pose]:
        # TODO(RSS): read state_fn().body_q[self.body_index[path]] (wp.transform: p xyz, q xyzw) -- batch the
        # .numpy() once per tick if many mechanisms; return None for an unknown/removed body.
        raise NotImplementedError("NewtonRSSAdapter.body_pose: wire to newton State.body_q")

    def joint_broken(self, path: str) -> bool:
        # TODO(RSS): RSS's break check for the weld row self.joint_rows[path] (force/torque over break limits).
        return bool(self.broken_fn(path))

    def set_joint_enabled(self, path: str, enabled: bool) -> None:
        # TODO(RSS): model.mujoco.equality_constraint_enabled[row] = enabled (write only on change), then
        # solver.notify_model_changed(int(newton.ModelFlags.CONSTRAINT_PROPERTIES)). Batch per tick if needed.
        raise NotImplementedError("NewtonRSSAdapter.set_joint_enabled: wire to equality_constraint_enabled")

    def set_joint_frames(self, path: str, rel_pose: Pose, bodies: Optional[Sequence[str]] = None) -> None:
        # TODO(RSS): model.mujoco.equality_constraint_relpose[row] = rel_pose (body b in body a, the descriptor
        # order; invert if the row was built with the bodies swapped), then notify_model_changed as above.
        raise NotImplementedError("NewtonRSSAdapter.set_joint_frames: wire to equality_constraint_relpose")

    def now(self) -> float:
        return float(self.time_fn())
