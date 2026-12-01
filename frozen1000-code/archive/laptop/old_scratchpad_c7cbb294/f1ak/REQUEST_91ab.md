egoinfinity__91ab9c2539bd46ebaf0843b5df371dbd - flat-rest film re-export request (fixer1ak, 2026-11-14)
Twin: gs://rss-frozen1000-sync/film_reexport/fixer1ak/egoinfinity__91ab9c2539bd46ebaf0843b5df371dbd/twin/ (full twin dir)
= fixer1k twin_w85 (ROUND 3 collider=components + ROUND 4 zip bags 75 -> 85 mm wide) + ONE change (ROUND 5):
  zip_bag_1 / zip_bag_2 (one loop in scene.py): cells (12,10) -> (12,12). Size (.09,.085), lip, seal (3 points), material, poses unchanged.
  Charms, capsules, colliders, finished_bag_*, task.json: unchanged.
Why: the bag-drop regression (capsule_base_1 -> zip_bag_1 "through"/UNDER) comes from the widened bag, not the components colliders:
  the shipped/accepted bundle has the SAME 49 component colliders on capsule_base_1, and the only zip-bag difference is the width at
  the same 10 cells across = 8.5 mm particle spacing (shipped 7.5 mm); the capsule base passes between the particles to the table.
Trial exports on l4f (film pipe read-only, RSS_FR_REST_BEND=flat RSS_SOFT_UNCAP=off, then tools/bag_test.py drop):
  c10 (w85 as is)  rest ok STRICT 6.7 mm | drop through (bottom .75004 < film .7501, 60 film pts under)
  c11 (cells 12,11) rest ok STRICT 6.5 mm | drop through (.74978 < .75029, 72 pts)
  c12 (cells 12,12) rest ok STRICT 6.5 mm | drop in_or_on x3 (bottom .75027/.75026/.75025 > film .7501, 84 pts = shipped's 84)
Wanted: flat rest + RSS_SOFT_UNCAP=off + full VERIFY, to film_reexport/out/<sid>/ when accepted. Roundtrip arena overflow = tool_limit (ruled).
