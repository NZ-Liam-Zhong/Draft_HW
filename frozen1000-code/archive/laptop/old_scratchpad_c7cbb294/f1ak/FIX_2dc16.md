# 2dc16d71 fix (fixer1aa / fixer1ah runs, completed by fixer1ak 2026-11-14)
Twin: twin_d95 = the released twin + one capacity change (fixer1m 2026-11-13, capacity precedent): the two small zip bags 100 x 75 ->
100 x 95 mm (source t=19.5-21 s: a closed 52 x 48 mm case hangs inside a bag about two case sizes deep). scene.py size + task.json notes
sentence only; no check changed. Film bundle bf2fadd0 = film_reexport/out/<sid> ACCEPTED (exported from twin_d95).
Goal: rN1 pack (packer 71a8cdae, cfg1p clear_m .004: zip bags placed by goal deformable_points with the cases inside, both zip bags inside the
open collection sack in the white bin, hinges closed pi) + ONE recorded goal-pose tweak (coordinator-approved 2026-11-14): ring_03 and
ring_04 re-seated in case_2 at z .7750 (was .7745) with the y offset of case_1 rings (case_2 sits 0.5 mm differently; the rings rested
0.3 mm above the case_2 box floor and dipped out transiently in the hold window in 2 of 3 runs). zip_bag_*_points.npy and
collection_bag_points.npy unchanged from rN1.
Evaluator: Release O (doab_eval 3ba10266, twin_info dd087855, level1 9df9422c): bag_pocket tests "film on both sides" along the bag's LAYER
axis (open_collection_bag remaps its layers to the +-y walls; evaluator2 defect fix). Rule unchanged.
L1 (standalone level1.py on bf2fadd0, twin_d95, goal dde07398): 5/5 PASS, all stable, deformable_goal_ok (rB_r1..r3, rBx_r1..r2).
Before the tweak (rN1 goal, Release O): 1/3 (ring_03/04 in case_2 transient). Variant z .7740: 2/3 (ring_02 transient).
