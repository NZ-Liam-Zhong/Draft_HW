egoinfinity__7ea35b0d99a940c7837851d9715e0339: evaluator/twin-info fix. The scene and goal are unchanged (fixers 1g/1m/1u, 2026-11-13/14).

User decision 2026-11-13: open cases get a cavity. staged_twin/twin_info_overrides.json (fixer1g) gives each open soft case
(case_01..08) a seating cavity: the twin's authored seating cavity bounds (run/cavity_geometry.json cavity_bounds_m), in the case's local frame.
The bag_pocket rule is unchanged, and the cases stay soft. No check or threshold changed. scene.py and task.json are identical to the baseline twin.

Evaluator: Release K (doab_eval 55662132, level1 471fbd16). The soft-case cavity follows the case points, and its start frame is fitted
from the asset rest nodes. Before K, the cavity frames sat at the twin spec pose, while the exported cases had settled 0.4-2.9 mm lower,
so inserts 03-08 read 1-3 mm below the cavity floor (fixer1m root cause).

Result: standalone level1.py on the ACCEPTED film bundle out/egoinfinity__7ea35b0d99a940c7837851d9715e0339/isaac (scene.usda md5 864d19fe), twin with the overrides, and
goal_used.json (= the reference goal) gave PASS 23/23, stable (results/level1).

Earlier staging (rest-check only, "no edit needed") is backed up at l4g ~/rss/fixes1c/egoinfinity__7ea35b0d99a940c7837851d9715e0339/staged_bak_1u/.
