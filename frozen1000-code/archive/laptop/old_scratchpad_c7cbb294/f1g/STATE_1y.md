fixer1y state, 2026-11-14 (a1 packed-bag list, taken from fixer1u; bag rows of 1u -> fixer1aa a4d82cc284f7357f7, who holds none of these 7)
Machine: rss-fix-l4m (asia-southeast1-c) ~/rss/fixes1y. Every Isaac job: flock ~/rss/fixes/fx4f/isaac.lock (shared with fixer4h).
Queues: f1y/q*.sh (marker-chained, one Isaac job at a time under the lock). Nothing running at handoff.
Packer: isaac_pack_new.py now cd9a565b (fixer1w swap = b9116092 + cfg release_settle + 1x fold_after_pack flat-rest fix); backup .bak_b9116092.
  e0c9/016c/0953 were packed with b9116092. release_settle cfg: {"release_settle": {"min_s":1.0,"max_s":4.0}}; check pack_result["release_settle"].
Evaluator on l4m ~/rss/isaac_doab: Release K (doab_eval 55662132, level1 471fbd16). Release L (gating 8590f82a) fixes deformable-AABB film-inside;
  send its deployed md5 to fixer1aa when you hear it.
Bundles: ALWAYS gs://.../film_reexport/out/<sid>/isaac -> <sid>/acc_bundle (l4g local out/ is stale).
Claims: none of the 7 are rows in ~/Desktop/frozen1000_fix_queue.csv.
Scripts: stage_*.sh / l1_acc*.sh repointed to fixes1y, agent fixer1y. Status rows: ~/Desktop/frozen1000_fixes_status.csv (flock .lock).

STAGED (ACCEPTED, status row, release agent a9a5d1626ca41b2b5 told) = 3
- e0c9e555 y1 (no cfg) on 19031384: gate PASS, standalone L1 9/9. (Old backing_card hollow failure was the stale export.)
- 019fe16c t0000 y1 (grid 1x8x1 aligned pens) on 306ec293: gate PASS, standalone L1 8/8.
- 0953fb97 y2 (drape 3 + bag_2 rings 2x2 grid du +12 mm off the bin slope) on 8987e243: gate PASS, standalone L1 18/18 in 2/2 runs.
  Cause: bag_2 lies on a ~12 deg slope in the bin; rings on the high side tip onto edge through the film (evaluator confirmed, no eval bug). du 18 mm failed.

OPEN
- 0ebed0ea: START STATE FIXED by film agent export --settle 0 (RSS 100-step settle dropped all 7 rings ~21 mm through the static ring_tray in
  MuJoCo -> rings inside tray CoACD hulls in Isaac). Test bundle gs://.../film_reexport/fixer1y/<sid>/settle0/isaac (22ec3d7d): rest ok, max drift 0.59 mm.
  Film agent will record per_scene_override "--settle 0" and run full VERIFY once the twin is staged (twin unchanged, l4h fixes/<sid>/twin 2fa53ec2).
  Pack: ref goal = l4h fixes/<sid>/l1agent/goal.json (copied to l4m <sid>/ref_doab/goal.json). y1 (default): "bag_2 tent 2.18 mm clear (need 2.20)";
  y2 (clear_m .0035): "bag_6 tent 1.56 mm". Next: try clear_m .0025-.003, or grid per bag; then gate + standalone L1, then ask film agent for VERIFY/ACCEPT
  of the settle0 export, then stage_twin/stage_pack. Note RSS-side defect (rings fall through static mesh tray) also matters for Level 2.
- 019fe1e1 t0131 (out 77095cc4 ACCEPTED, rest ok; no start-state fix needed - the fixer1b flat export is not used): sachets marginal in white_pouch pocket.
  y1 (default): K gate false only on deformable film-inside (L removes); L1 sachet_18 0.0 (K) / sachet_14 0.0, 18 0.61 (L, evaluator run).
  y2 drape 3: both 0.0. y3 grid 2x1 gap 6mm: tent 1.67 mm (packer refused). Needs a layout giving pocket margin (e.g. grid with smaller gap/du, or 1x2).
- 77a9ce61: seals -> Level 2 (user rule). Band containment: film agent CCD variants (ccd a6421468, ccd_uncap 8fa39af1) did NOT help (band_01 0.75 at gate,
  0.42-0.5 in L1); losses happen in drape/settle, not only tunnelling; bag_empty_2 tent stretch 1.29 in default layout. No export rule needed (film agent told).
- d678405: film export HOLD (a2f2408b, old build cf4c0f97, on do-not-release list) -> not stageable until film agent accepts a bundle.
  Not worked. Idea: release_settle (box_latch_3 lid ~175 deg off in L1).
