openaoe__raw_019fe16c-3198-4636-9252-fb969e692a2f_seg_1__t0000: a1 packed-bag goal (fixer1y, 2026-11-14). Goal-only fix; the scene is the film agent's ACCEPTED export, unchanged.
- Scene bundle: gs://rss-frozen1000-sync/film_reexport/out/<sid>/isaac (scene.usda md5 306ec293).
- Goal: isaac_pack_new.py b9116092 (deployed packer), run y1, cfg (recorded layout tweak, cfg1y/<sid>.json):
  grid packing_sleeve {cols 1, rows 8, layers 1, gap 2 mm, align}: the 8 green pens turned parallel to the sleeve's long side and laid in
  ONE layer across it (8 x 8.8 mm + gaps = 84.8 mm block, centred). Same sleeve, same pens; no rule/threshold change.
  Why: default layout (fixer1u v1): pens a few degrees off-axis got overlapping 16.8 mm footprints and stacked 36 mm high (stretch 3.3,
  film inside pens 04-07); a 4x2 two-layer bundle (fixer1u v2) left the tent 0.28 mm clear (packer refused).
- Tent: edge stretch max 1.027 (relaxed), start clearance 0.63 mm at a seam (packer note: post-drape gate decides); drape 1.5 s.
- Gate (Release K, doab_eval 55662132): PASS (8/8 pens in sleeve 1.0, film supports, no film inside items).
- Level 1: same-session PASS; standalone level1.py (471fbd16) on the accepted bundle with goal_used.json: PASS 8/8, stable.
