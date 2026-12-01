#!/usr/bin/env python3
"""evaluator2 L2 suite: make an arm self-contained (run on the build VM). arm_patch.py ARM_DIR
- run_gap.py: level2 dir from LEVEL2GAP_L2; op_start/l2op_common from OP_START_DIR (default ~/rss, unchanged).
- planner.py: op_start.py from OP_START_DIR.
- op_start.py (copied into the arm root): its settle probe runs LEVEL2GAP_L2/level2.py (the arm's), not the live one.
Fails loudly if any anchor is missing (a changed file must be looked at, not silently left on live paths)."""
import shutil, sys
from pathlib import Path
A = Path(sys.argv[1]); H = Path.home() / "rss"


def sub(p, old, new, count=None):
    s = p.read_text()
    n = s.count(old)
    if n == 0 or (count is not None and n != count):
        sys.exit(f"arm_patch: anchor {old!r} found {n}x in {p}")
    p.write_text(s.replace(old, new))


for f in ("op_start.py", "l2op_common.py"):
    shutil.copy2(H / f, A / f)
rg = A / "level2gap" / "run_gap.py"
sub(rg, 'L2 = RSS / "isaac_doab" / "level2"\n',
    'L2 = Path(os.environ.get("LEVEL2GAP_L2", str(RSS / "isaac_doab" / "level2")))\n'
    'OPS = Path(os.environ.get("OP_START_DIR", str(RSS)))  # evaluator2 suite: op_start/l2op_common of the arm\n', 1)
sub(rg, ', RSS])', ', OPS])')
sub(rg, 'RSS / "op_start.py"', 'OPS / "op_start.py"')
sub(A / "level2" / "planner.py", 'RSS / "op_start.py"',
    'Path(__import__("os").environ.get("OP_START_DIR", str(RSS))) / "op_start.py"')
sub(A / "op_start.py", 'str(Path.home() / "rss" / "isaac_doab" / "level2" / "level2.py")',
    'str(Path(__import__("os").environ.get("LEVEL2GAP_L2", str(Path.home() / "rss" / "isaac_doab" / "level2"))) / "level2.py")', 1)
print("arm_patch ok", A)
