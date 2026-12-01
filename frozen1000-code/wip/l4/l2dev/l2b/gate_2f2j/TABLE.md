# l2b gate 2f-2j: level2gap/ext_patches.py cd7ea05e on base ed43bf21 (live, unchanged in LATEST l2tk_b1022806)
Only ext_patches.py changes (derive_goal spot search). No checks/guards/physics touched.
Dev toolkit used for tests: jobpool/inputs/l2b/toolkit/l2tk_498ae4e75e17a814b8d91ab83caf936f.tgz (= base 340c8a78 + this file)

## No regression: 10 strict groups (out/l2b/l2b_rs5_*_498ae4) -> 10/10 strict
410447 g0, fa5400 g14, fa5400 g9, 5d700e g17, 69c2ca g0, 69c2ca g2, 69c2ca g3, 638558 g6, cd0983 g0, 7ea073 g1: all strict

## Family groups (no free goal spot): failing -> now past the goal spot (earlier dev toolkits, same patches)
2f evaluator point (deformables): 5 of 14 test groups past no-spot (now fail at grasp/guard: other lanes)
2g soft supports: 02b365 g4, g5 past no-spot (now grasp slip, physics lane)
2i goal yaw variants: 07720ed g1, g13 past no-spot (now no_grasp -> l2c slide-to-free)
2j hanging seat: caryx EM1-0573 g0 (bottle into bowl_interior) past no-spot: placed, containment 1.0, then
   guard:palm_contact with the scene's yam_bimanual fingers at t=7.68s -- identical to the same scene's g1 (palm family).
Family sweep on c8225a (2f-2j), 11/137 done so far: 6 past no-spot (5 no_grasp, 1 relaxed guard), 5 still no spot.
Not fixable here (reported): GX011078 cup slots (geometry: cup wider than ring), reka bc821fc8 screws (collider holes filled).

## Rebase / overlap with l2op
Live LATEST l2tk_b1022806: ext_patches.py still ed43bf21 (only level2.py changed: volume_bind_pose, unrelated) -> diff applies as is.
l2op dev ext_patches c8c2f38b (scratch/l2op/l2h_artic/code, patches 5/5c/5d/5g) touches the same derive_goal support search.
Merged file ext_patches_merged_on_l2op_c8c2f38b.py (a0774041) = c8c2f38b + my entries appended AFTER l2op's: all 29 PLANNER
anchors match once on planner_lib 23ca8515 and the result compiles. (My entries first breaks two l2op anchors -> order matters.)
Semantics: 2h only lowers the search start height under a slot roof; l2op's 5d/5g then filter the support found; 2j runs after.
The merged file is NOT Isaac-tested (no l2op artic toolkit with my entries yet).
