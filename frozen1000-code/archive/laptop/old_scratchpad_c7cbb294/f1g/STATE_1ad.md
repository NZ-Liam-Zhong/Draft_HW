fixer1ad state, 2026-11-14 (continues fixer1y; 4 a1 bag scenes). Nothing staged. Nothing running at handoff.
Machine: rss-fix-l4m (asia-southeast1-c) ~/rss/fixes1y. Every Isaac job runs under flock ~/rss/fixes/fx4f/isaac.lock.
Queues: f1ad/q1..q14.sh (marker-chained). Configs: cfg1ad/<sid>.<run>.json. Run dirs: <sid>/<run>/.
Evaluator on l4m: still Release K (level1 471fbd16, doab_eval 55662132). Release M is staged (it includes L's fix for film-inside on deformable AABBs).

Packers (my own copies; I never touched isaac_pack_new.py):
- isaac_pack_1ad.py, md5 37b5af07: cd9a565b plus two cfg options, both default off and approved by the coordinator:
  - clear_m_bags {bag: m}: per-bag tent clearance, as in fixer 4h's packer.
  - release_settle.keep_deformables [names]: those deformables, and the seal/stick strips on their lips, are not written at the settled state.
  - Regression with the keys unset (019fe1e1 r0 vs z1): same goal keys, and the same set of deformables written.
- isaac_pack_1ad2.py, md5 391a83a3: 1ad plus fixer1ac's patch1ac (other deformables are re-attached at their live shape at release).
- fixer1af swapped the shared isaac_pack_new.py to 73a3fc43 on l4m, l4f, l4g and l4h, with backup .bak_cd9a565b. 73a3fc43 is 1ac + 1ac2 + 1ac3.
  - Its release_settle.other_deformables "start" overlaps keep_deformables. Rebase any release_settle goal onto 73a3fc43 before staging it.
- ~/rss/isaac_doab/level1_1actest.py (79608521) is fixer1ac's TEST copy of level1. It is not deployed and is for diagnosis only.

SCENES
1. 0ebed0ea (bundle 22ec3d7d, settle0; local dir settle0/):
   - The film agent will publish 22ec3d7d itself as ACCEPTED once I stage and send it a VERIFY request (agreed).
   - Tent clearance: bag_6 rises with its clearance setting (0.23 / 0.84 / 1.56 mm at 2.2 / 2.8 / 3.5 mm). bag_4 fails at the default setting (1.54 mm).
   - Run z4 (clear_m .0035, bag_6 .005) packs, but the gate fails: rings 1, 4 and 7 have 1–6 film points inside them.
   - L1 puts 3/7 rings in their bags, and ring_2 moves 37 mm. z6 (release_settle) and z7 (drape 3 s) give the same result.
   - Film points are inside the ring walls (7.8–10 mm radial; wall 7.9–10.4 mm), so the film genuinely pierces the rings.
   - Likely cause: the film mesh spacing (~8 mm) is coarser than the 20 mm rings.
   - Not a packing fix. This needs a decision: Level 2, or a finer bag mesh (a new export rule).
2. 019fe1e1 t0131 (ACCEPTED bundle 77095cc4):
   - With release_settle, both sachets read 1.0 in every run (10+ runs).
   - But blue_pouch_seal breaks in L1 (3 joints) in every release_settle run: z1, z2, r0, k1, k2, k5, k6, a1, a2.
   - The breaks persist when blue_pouch and packed_sachet are kept (k1), with a 3 s settle (k5/k6), with the live re-attach (1ad2) and under level1_1actest.
   - The seal held only when all neighbouring deformables were kept (k3, k4), but then white_pouch drifts 30 mm and L1 is unstable.
   - Without release_settle the seal holds (y1, y2, d5) but the sachets fail. Neither drape 3 s nor drape 5 s helps.
   - Decision needed: send the seal to Level 2 by the user rule, or another route.
   - Staging also needs Release M, because the gate fails under K on sachet film-inside.
3. 77a9ce61 (bundle 93d58ff2; seals go to Level 2):
   - Centred pile of 3 bands per bag (grid 1x1x3, no release_settle): the gate PASSES (z4, z4b, z5, z6–z9).
   - L1: 4 or 5 of 6 bands pass every run. source_band_05 (bottom of the bag_empty_2 pile) reads 0.75 in 5/6 runs (0.83 in z9). source_band_02 reads 0.75–0.83 when the pile is shifted.
   - release_settle makes it worse (z1–z3). Pile shifts du/dv ±12 mm don't fix it.
   - Best cfg: cfg1ad/<sid>.z4.json.
   - A stage_pack variant would also be needed that accepts seal-only failures as Level 2 (the precedent is "GOAL VALID except ... needs Level 2").
4. d678405 (new ACCEPTED bundle 907a2497 from the film agent; old bundle kept in acc_bundle.a2f2408b; still on the release agent's do-not-release list):
   - d1 (default cfg): L1 13/15. box_latch_3 is snapped, so the lid problem is gone with the new export.
   - box_1 and box_2 read 0.0 in their bags: 1–3 film points inside the cases, and L1 is unstable (bag drift 13–26 mm).
   - d2 (release_settle), d3 (clear .0045) and d4 (clear .006) are all worse.
   - Seal held notes: the seal is certified at Level 2.
   - Next: a layout tweak (case orientation or position), or a longer drape.
