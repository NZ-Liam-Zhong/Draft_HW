egoinfinity__e0c9e5559be64fd9b2bc1140c9b1e301: a1 packed-bag goal (fixer1y, 2026-11-14). Goal-only fix; the scene is the film agent's ACCEPTED export, unchanged.
- Scene bundle: gs://rss-frozen1000-sync/film_reexport/out/<sid>/isaac (scene.usda md5 19031384, ACCEPTED 11:48Z).
- Goal: isaac_pack_new.py b9116092 (deployed packer), run y1, default settings (no cfg): plastic_bag_1 draped in Isaac over its items;
  tent stretch max 1.014, tent clear ok, drape 1.5 s. The draped film points are in goal_used.json (deformable_points).
- Gate (Release K, doab_eval 55662132): PASS; film_points_inside_items empty.
- Level 1: same-session PASS; standalone level1.py (471fbd16) on the accepted bundle with goal_used.json: PASS 9/9, stable.
- History: the earlier gate failure (80 film points in backing_card's hollow, runs m1/o1) was on a STALE local copy of the export
  (l4g ~/rss/film_reexport/out, older than the bucket). On the current accepted bundle the gate passes with no cfg, no rule or threshold change.
