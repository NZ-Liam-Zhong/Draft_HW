"""In-memory adapter for tests and dry runs: poses and breaks are set by hand."""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Set, Tuple

from ..poses import Pose


class FakeAdapter:
    def __init__(self, poses: Optional[Dict[str, Pose]] = None, enabled: Optional[Dict[str, bool]] = None):
        self.poses: Dict[str, Pose] = dict(poses or {})
        self.enabled: Dict[str, bool] = dict(enabled or {})
        self.frames: Dict[str, Tuple[Pose, Tuple[str, ...]]] = {}
        self.broken: Set[str] = set()
        self.attachments: Dict[str, bool] = {}
        self.targets: Dict[str, float] = {}
        self.time = 0.0
        self.calls: List[tuple] = []

    # test helpers
    def break_joint(self, path: str) -> None:
        """What a simulator does when a joint exceeds its break force: it stops acting, flag set."""
        if self.enabled.get(path):
            self.broken.add(path)

    def advance(self, dt: float) -> None:
        self.time += dt

    def enabled_joints(self) -> Set[str]:
        return {j for j, on in self.enabled.items() if on and j not in self.broken}

    # Adapter protocol
    def body_pose(self, path: str) -> Optional[Pose]:
        return self.poses.get(path)

    def joint_broken(self, path: str) -> bool:
        return path in self.broken

    def set_joint_enabled(self, path: str, enabled: bool) -> None:
        self.calls.append(("enable", path, bool(enabled)))
        self.enabled[path] = bool(enabled)
        if enabled:
            self.broken.discard(path)

    def set_joint_frames(self, path: str, rel_pose: Pose, bodies: Optional[Sequence[str]] = None) -> None:
        self.calls.append(("frames", path, rel_pose))
        self.frames[path] = (rel_pose, tuple(bodies or ()))

    def now(self) -> float:
        return self.time

    def set_attachment_enabled(self, path: str, enabled: bool) -> None:
        self.calls.append(("attachment", path, bool(enabled)))
        self.attachments[path] = bool(enabled)

    def set_drive_target(self, path: str, value: float) -> None:
        self.calls.append(("target", path, float(value)))
        self.targets[path] = float(value)
