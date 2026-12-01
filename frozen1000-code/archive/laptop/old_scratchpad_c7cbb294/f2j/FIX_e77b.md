# fixer2j, 2026-11-13: eval_1__e77b8baf86e146188f6bf05daa75271f, NEEDS DECISION (scene defect behind the check defect)
- The check defect is confirmed: the converted Inside boxes sit on the bin origin, which is compartment 3. A fix is ready but not applied: f2j/comp_ord_prose.py with map_e77b.json and --floor-tol 0.02, ordinal 4 for part_1/2 and 5 for part_3..7, world +x = right (no camera); part_1/part_3 Upright becomes on-edge (c780 precedent).
  - The bin mesh is tilted 8 deg in its body frame. With comp_ord's 8 mm floor tolerance, the compartment boxes cover only 62 of 99 mm, so --floor-tol 0.02 is needed (96 mm).
- Physical blocker: part_1..7 colliders are 19-22 mm thick (PCA), 57 mm diameter. The static pre-existing discs (asset_0009) are ~16 mm thick: section at x=-0.15 shows 7 upright discs per compartment at a 16 mm pitch.
  - C5 (inner 99 mm along the row): part_3..7 sum to 105 mm, so "5 upright in a row" cannot exist.
  - C4: 4 static discs at y -0.176..-0.128. The -y gap (~46 mm) holds a low static piece (z <= 0.502 at y -0.206..-0.186), so 2 x 20 mm on-edge discs do not fit cleanly.
- The source state matches 16 mm discs (6 in C4, 5 in C5). The task parts look about 25% too thick (asset scale/shape mismatch).
- Options for the user: (a) rescale part_1..7 thickness to match the pile discs (task-object geometry change, no precedent); (b) accept a non-row arrangement (task change); (c) mark as a scene defect for rebuild.
