
## fixer3c 2026-11-13: catch regression re-done with a corrected catch_test.py (coordinator ruling: accept with the shipped 0.12 N*m catch)
The FALSE relatch above was a test-harness defect, not a catch defect. catch_test.py pushed along normalise(lid bbox centre - base bbox centre, xy).
For this tool case the lid sits concentric on its base, so that direction is float noise: the push shoved the whole free case sideways instead of swinging the lid.
Fix to catch_test.py (fixer3c, installed on l4h with owner fixer 1e's OK; backup catch_test.py.bak_10ca1fc4): when the lid and base centres are near-concentric (horizontal offset < 10% of the lid half-size), push at the midpoint of the lid's free edge (the top edge farthest from the hinge) along the lid normal, with F = 2 x cap / lever about the hinge (here F 1.69 N, lever 0.142 m). Off-centre covers are unchanged: on 9b0e, 59e4 and a0b9 the results, forces and phase states are identical to their stored catch_test.json.
Result on this scene: 3/3 pass (f04b_1..3.json): holds at rest, opens over the cap, relatches on close. Same as fixer3b's f3b/catch_lid.py vertical-push run (3/3).
The catch value is the shipped 0.12 N*m. No scene, task or goal change.
