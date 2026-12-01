"""The simulator side of the controller: everything it reads from or writes to a simulator."""

from __future__ import annotations

from typing import Optional, Sequence

try:
    from typing import Protocol, runtime_checkable
except ImportError:  # pragma: no cover - python < 3.8
    from typing_extensions import Protocol, runtime_checkable  # type: ignore

from ..poses import Pose


@runtime_checkable
class Adapter(Protocol):
    """What :class:`rss_mechanisms.Controller` needs from a simulator.

    Paths are the descriptor's prim paths (USD paths; RSS maps them to its body/equality indices).
    """

    def body_pose(self, path: str) -> Optional[Pose]:
        """World pose ``((x,y,z), (qx,qy,qz,qw))`` of a body *as simulated now*, or None when the body is
        missing (not in the scene / not simulated)."""

    def joint_broken(self, path: str) -> bool:
        """True when the simulator broke this joint since it was last enabled (sticky until re-enabled)."""

    def set_joint_enabled(self, path: str, enabled: bool) -> None:
        """Turn a joint on/off. Enabling clears its broken flag. Writing the current value must be harmless."""

    def set_joint_frames(self, path: str, rel_pose: Pose, bodies: Optional[Sequence[str]] = None) -> None:
        """Anchor a joint so it holds ``rel_pose`` = pose of ``bodies[1]`` in ``bodies[0]``'s frame (the
        descriptor's body order). Called right before the joint is enabled."""

    def now(self) -> float:
        """Simulation time in seconds (for the event log)."""

    # Optional (not part of the runtime-checked protocol): ``begin_tick()`` is called once at the start of every
    # ``Controller.step()`` if the adapter has it -- e.g. to pump simulator events or batch-read poses.
    # ``set_drive_target(path, value)`` (SI: m, rad) is called when a switch flips, for a simulator whose switch
    # joint has a drive rather than an over-centre spring (PhysX); a controller over a descriptor with such
    # targets needs it.
