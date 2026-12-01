openaoe__raw_019fd53f-e168-4f2d-988e-d864ce8af2c8_seg_1__t0201: held check moved to Level 2 (fixer6, 2026-11-14; held-clause precedent: fixer1i 019ffb05, fixer1q 019ff122). Task change only; scene.usda and scene.py unchanged.

The check is height(cleaning_wipe) >= 0.785 m, hold 0.5 s: the wipe's lowest particle 35 mm above the table (0.750).
The clause it encodes is final_state[2], "The cleaning wipe is lifted above the table to the right of the housing at the end". In the reference, the hand holds the wipe. The task notes call both checks "proxies for the lifted end pose".
No resting state can meet it. The wipe is a limp 7 x 9.5 cm sheet. Every support within the 0.2 m distance bar is under 24 mm tall. The 57 mm screw bowl is 0.206 m away; the L1 agent tested it in Isaac and measured a distance of 0.218.
Change (staged_twin/task.json only): the check is moved UNCHANGED to level2_checks_fixer2[held_lifted], and native_coverage_fixer2 records the split. distance(cleaning_wipe, housing) <= 0.2 stays at Level 1. Nothing is dropped or weakened.
Level 1 (level1 471fbd16 + doab_eval 55662132, shipped bundle, the L1 agent's goal with the wipe set down to the right of the housing): PASS on 2 runs, stable, 0 breaks. Distance 0.1387.
Start: stable; the distance check agrees with holds_at_start (false).
