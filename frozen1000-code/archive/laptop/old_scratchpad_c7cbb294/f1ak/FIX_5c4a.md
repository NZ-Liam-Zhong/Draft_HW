# 5c4a7756 fix (fixer1ah draft, completed by fixer1ak 2026-11-14)
Twin: twin_l2r = twin_l2 (fixer1ae: the rolled_closed distance checks moved unchanged to level2_checks_fixer2, user decision 2026-11-14
"film folds are Level 2") + one recorded region tweak. scene.py identical to the to_gcp twin; only task.json success.checks differ.
- REGION (coordinator-approved 2026-11-14, extension to 110 mm approved): the two checks containment(plastic_bag_1/2, packet_area) >= 0.95
  use an explicit region {ranges [0.34,-0.21,0.51,0.23], z_range [0,0.1]} instead of the scene RegionSpec packet_area (x .34-.51,
  y -.10-.23, z 0-.1). Why: follows from the Level-2 ruling. Level 1 now holds UNROLLED packets (bag rest films 214 / 208 x 130 mm); the
  area was sized for ROLLED packets (source t079). Two unrolled bags cannot lie in 170 x 330 mm without overlapping, and the overlapping
  layout (u3) blew up in Isaac (bag_1 film to z 124 m). Extended ONLY toward the front (-y) by 110 mm into empty table; x range, z range
  and the 0.95 threshold unchanged; same right-side destination. Scene RegionSpec packet_area and the Level 2 copy unchanged.
- GOAL SHAPE (coordinator decision 3, 2026-11-14; precedent "bag rest as-built counts as flat"): both plastic bags are placed in the goal
  by an EXPLICIT FLAT goal shape = the bag's as-built rest shape (omniphysics:restShapePoints, 2.2 mm thick), translated only (no
  rotation, no reshaping) to centre x .4258, y +.1245 (bag_1) / -.1030 (bag_2), lowest point on the table (z .75 + restOffset + 0.5 mm);
  20 mm apart, end to end along y, mouths toward -y as at the start (goal f1ak/goal_flat2.json). Before, the packer fitted the flat rest
  onto each bag's draped START shape: bag_1 is the top of the 8-bag start stack (film drooped 12 mm over the stack edges, tilted 1.7 deg)
  -> NaN / 0.25-1.0 m/s jolts in every drape (n5-n10); with only bag_1 explicit (p1) bag_2 jolted 3 m/s. Clasps: 3x4 grid at the closed
  end of each bag (cfg f1ak/cfg_p2.json, packer 71a8cdae, drape_s 4).
Pack p2: gate PASS, L1 PASS, stable, deformable_goal_ok (no film interpenetration; bag films z >= .7506, above the table).
L1 (standalone level1.py, live Release N doab_eval 7bc4ab57 / level1 9df9422c, film bundle d86a4506 = out/<sid> ACCEPTED, twin_l2r,
goal p2/goal.json 641467cb): 3/3 PASS, all stable (p2L1_r1..r3).
