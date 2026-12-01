"""grader v3 GOAL-SETTLE: apply a goal, simulate, and write the RESTED state as a new goal file (same format).

    <isaac python> goal_settle.py --bundle <isaac dir> --twin <twin dir> --goal goal.json --out <dir>
                                  --settle-out <new goal dir> [--seconds 6.0] [--sample-dt 0.05] [--gpu N]

Runs level1.run(mode="goal_settle"): the goal is applied exactly as Level 1 applies it, PhysX steps --seconds
(at least the task's settle_s + its hold windows) with nothing holding anything, and then
  <new goal dir>/goal.json                 poses from the final PhysX poses (each goal pose's own body), joint
                                           coordinates re-measured, mechanisms / other keys copied
  <new goal dir>/<name>_goal_points.npy    each deformable the goal names: its final points (world frame)
  <new goal dir>/goal_settle_report.json   per pose moved_m / turned_deg, core_hold_on_rested, failing checks
  <out>/goal_settle_result.json            the full Level 1 style record of this run
core_hold_on_rested = every CORE check (success.checks) held over its last hold window of this run. Verify the new
goal with an ordinary level1.py run (L1 x3) before using it.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import level1  # noqa: E402


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--settle-out" not in argv:
        print("goal_settle.py: --settle-out <dir> is required", file=sys.stderr)
        return 2
    if "--seconds" not in argv:
        argv += ["--seconds", "6.0"]
    return level1.main(argv)


if __name__ == "__main__":
    sys.exit(main())
