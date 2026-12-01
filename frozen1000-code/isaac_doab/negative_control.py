"""grader v3 NEGATIVE CONTROL: judge a task's CORE checks on the START state (no goal applied), after the settle.

    <isaac python> negative_control.py --bundle <isaac dir> --twin <twin dir> --out <dir> [--seconds S] [--gpu N]

= level1.py --negative-control. Writes <out>/negative_control.json; result["negative_control"]:
core_already_passing (must be empty), core_failing_without_clear_margin (rubric #5: fail by > 25% of the
threshold or > 2 cm), core_conjunction_passes_at_start (must be false), per-check value / fail_margin. pass = ok.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import level1  # noqa: E402

if __name__ == "__main__":
    sys.exit(level1.main(list(sys.argv[1:]) + ["--negative-control"]))
