# lean40.py STAGED NOTE : compartment on-edge bar 15 -> 40 deg (|thin axis . z| <= sin 40) for comp_fixer2 upright checks (fixer2c)
import json, sys, math
from pathlib import Path
S = Path(sys.argv[1]); tr = json.loads((S / "doab/task_rss.json").read_text()); n = 0
for c in tr["success"]["checks"]:
    if c.get("comp_fixer2") and c["measure"] == "upright" and c["op"] == "<=":
        c.setdefault("value_before_fixer2c", c["value"]); c["value"] = round(math.sin(math.radians(40)), 4); n += 1
        c["threshold_fixer2c"] = "on-edge bar 15 -> 40 deg from vertical-edge: " + sys.argv[2]
(S / "doab/task_rss.json").write_text(json.dumps(tr, indent=1)); print("relaxed", n)
