# b9f27076 twin change (fixer1ag, 2026-11-14) -- coordinator ruling 2 option (a) APPROVED: start-state geometry fix
Change (scene.py only): the 6 filled stock bags (stock_bag_1..6, closed seals, 3 loops each) no longer lie flat (REPORT.md line 7 recorded
this as a simplification; user rule: no simplifications). They stand mouth-up in the left bin, shingled, leaning back 30 deg from vertical
toward the bin back (+x) wall: two rows of 3 at y=.16 / .30; the back bag of each row rests on the back-wall rim (its +x face meets the
wall inner face x=.26 at rim height .072); each next bag parallel, 12 mm in front (10 mm filled thickness incl. film skin + 2 mm).
Bottom edge at z .014 (lowest particle ~.010 > floor .008). Loops stand in the bag plane (band normal = bag normal), same in-plane
offsets/colours/material/contact settings as before. Bag size/cells/lip/film/seal/settle unchanged. Added `import math`, `import numpy as np`.
Targets (bag_1..3), loose loops, trays, task.json unchanged.
Why: source t030/t065/t070 (f1ae/src/b9_*.jpg): the filled stock bags stand in the left bin in dense shingled rows, mouths up, leaning on
each other -- the real support the target bags lean on. Fixers 1ab/1ae showed soft target bags cannot stand alone (A-frame/wall-lean fail).
Pipeline: film agent re-export (flat rest, full VERIFY) -> goal: targets lean on the stock rows (upright >=.8 unchanged) -> pack -> L1 -> stage.
