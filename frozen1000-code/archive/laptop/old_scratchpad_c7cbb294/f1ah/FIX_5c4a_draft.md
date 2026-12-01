# 5c4a7756 fix (fixer1ah, 2026-11-14) -- DRAFT until a goal passes
Twin: twin_l2r = twin_l2 (fixer1ae: rolled_closed distance checks moved unchanged to level2_checks_fixer2, user decision 2026-11-14 "film
folds are Level 2") + one recorded region tweak:
- REGION (coordinator-approved 2026-11-14): the two checks containment(plastic_bag_1/2, packet_area) >= 0.95 use an explicit region
  {ranges [0.34,-0.20,0.51,0.23], z_range [0,0.1]} instead of the scene RegionSpec packet_area (x .34-.51, y -.10-.23, z 0-.1).
  Why: this follows directly from the Level-2 ruling. Level 1 now holds UNROLLED packets (bag rest films 214 / 208 x 130 mm); the area was
  sized for ROLLED packets (source t079: small rolled packets on the right). Two unrolled bags cannot lie in 170 x 330 mm without overlapping
  (side by side 260 > 170; end to end 422 > 330), and the overlapping layout (u3) blows up in Isaac (bag_1 film to z 124 m, Release M).
  Extended ONLY toward the front (-y) by 100 mm, into empty table (checked against the bundle: nothing in x .34-.51, y -.20..-.10 below
  z .83); x range, z range and the 0.95 threshold unchanged; same right-side destination. The scene RegionSpec packet_area is unchanged
  (scene.py identical), and the Level 2 copy (level2_checks_fixer2, native_coverage_fixer2) is unchanged.
- Layout (recorded goal-pose tweak): bags flat on the table end to end along y, 4 mm apart, clasps 3x4 grid at the closed end.
L1: <pending>
