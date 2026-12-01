# win08de.py STAGED : widen part_1..5 Inside(compartment_3) origin window along the row axis (y) for on-edge parts (fixer2c)
import json, sys
from pathlib import Path
S = Path(sys.argv[1]); tr = json.loads((S / "doab/task_rss.json").read_text())
for c in tr["success"]["checks"]:
    if c["measure"] == "containment" and c.get("predicate") == "Inside" and c["pred_args"][0] in ("part_1", "part_2", "part_3", "part_4", "part_5"):
        xy = c["args"]["b"]["xy_ranges"]; old = list(xy); xy[1], xy[3] = -0.066, 0.066
        c["window_fixer2c"] = (f"y window {old[1]}..{old[3]} -> -0.066..0.066: the converter shrank the compartment interior (body y half 0.084, ~3 mm wall) "
                               "by the part's 35 mm half-size; standing on edge in the row the part's half-extent along the row is 11.5 mm. x window unchanged.")
(S / "doab/task_rss.json").write_text(json.dumps(tr, indent=1)); print("ok")
