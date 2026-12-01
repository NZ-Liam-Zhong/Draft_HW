fixer1aj state, 2026-11-14 ~03:10Z (continues fixer1ad; 4 a1 bag scenes). Nothing running at handoff; l4m idle.
Machine: rss-fix-l4m ~/rss/fixes1y. Every Isaac job runs under flock ~/rss/fixes/fx4f/isaac.lock.
My queues: f1aj/q1..q5.sh (marker-chained), f1aj/l1x3.sh (standalone L1 xN on the accepted bundle, under the lock).
Configs: cfg1aj/<sid>.<run>.json. Staging: f1aj/stage_pack_1aj.sh (stage_pack.sh copy, agent fixer1aj; refuses unless
l1_acc.log, l1_acc2.log, l1_acc3.log all read pass+checks_pass+stable; uploads all 3 level1 runs).
Evaluator on l4m: Release M confirmed by md5 (doab_eval 9187b244, level1 242f62f7). Shared packer isaac_pack_new.py 73a3fc43.
Every result below is under Release M (all of 1ad's K results were re-run).

1. 0ebed0ea (bundle 22ec3d7d, local settle0/): NOT STAGED. No VERIFY sent to the film agent, no ACCEPTED written.
   - m1 (= 1ad z4 under M) .. m4 (packer isaac_pack_1ad.py, since 73a3fc43 has no clear_m_bags; no release_settle):
     m1 z4 tents: gate fails, film in ring_1/4/7 (1/2/6 pts). m2 bags 1/4/7 at 5 mm: ring_4/7 (2/2). m3 all 5 mm, bag_6 6.5:
     ring_4/7 (2/2). m4 bags 1/4/7 at 6.5 mm: ring_4/7 (1/2). L1 3-4 rings fail each run; rings 3/4/7 pierced (3-4 pts)
     after release; ring_2/bag_2 (and ring_7 in m4) drift 37-40 mm -> unstable.
   - pen_diag (m4): ring colliders are physics:approximation convexHull (a solid ~20.8x20.5x5 mm puck in PhysX), and the
     flagged film vertices are 1.14-1.84 mm inside it (FILM_PEN_M = 1 mm). So it is real penetration of the PhysX collider,
     not an evaluator OBB artefact. Coarse film (279 pts/bag, ~8 mm spacing) vs 20 mm rings.
   - Including 1ad's z1-z7: 11 packs across 2.2-6.5 mm tents, release_settle and a 3 s drape; never passes. Escalated.
2. 019fe1e1 t0131: STAGED ACCEPTED (gs://rss-frozen1000-sync/fixes_staged/<sid>/: VERIFY.json PASS, FIX.md,
   goal_used.json md5 72ea38d9..., results/pack, results/level1{,_run2,_run3}, ACCEPTED).
   - Run n2: shared 73a3fc43 + {"release_settle": {"min_s":1,"max_s":4}}; gate PASS, settled 2.0 s.
   - Standalone L1 on the accepted bundle 77095cc4, 3/3: 4/4 (blue_pouch, sachet_14, sachet_18 = 1.0; blue_pouch_seal
     closed), stable, no joint breaks, deformable_goal_ok, nothing moved > 20 mm.
   - The K-era seal break is gone on 73a3fc43 + M. n1 (same cfg) did not settle by 4 s and was gate-refused (not used).
   - No inject.tsv row: the l1rs orchestrator re-scores automatically when the release agent releases the scene.
     If the release lands and no re-score follows, append "<sid>\tfixer1aj: staged ACCEPTED goal 72ea38d9 (Release M 3/3)".
3. 77a9ce61 (bundle 93d58ff2): NOT STAGED. Seals -> Level 2 (precedent). The band check is the blocker.
   - n1 (1ad z4 piles on 73a3fc43, M): gate PASS; L1 stable; only source_band_02 (bottom of the bag_empty_1 pile) at 0.75 (9/12 links).
   - n2 (+ gap_m 1.5 mm): gate PASS; band_01 0.83, band_05 0.75. n3 (flat 2x2 grid): gate FAIL, bands 0-0.33 (much worse).
   - Including 1ad's z1-z9: one pile band always reads 0.75-0.83 (needs >= 0.9 = 11/12). Every band footprint is well inside
     the bag interior (u -16..23 mm vs interior -56..64 mm), so these are probably pocket-test marginal links, not bands out
     of the bag, but there is no per-link detail. Escalated (options in the hand-back).
   - Staging would also need a stage_pack variant that takes seal-only failures as Level 2.
4. d678405 (bundle 907a2497; still on the release agent's do-not-release list): NOT STAGED.
   - n1 default (M, 73a3fc43): gate fails, film in box_1/box_3 (3/2 pts); L1 unstable; box_latch_3 separate, bag_seal_1 open.
   - n2 drape 3 s: gate fails, film in box_3 (2 pts). n3 drape 5 s: gate fails, film in box_1 (2 pts); L1 13/15
     (box_1/box_2 in their bags 0.0), unstable.
   - Same class as 0ebed0ea: film vertices inside rigid closed cases.

Fix queue: none of the 4 scenes has a queue row. No rows claimed: the unclaimed, unresolved NOT_VALID rows (lines 81, 107,
125, 128, 130, 131, 164, 167, 174, 184, 195) belong to the exporter, the evaluator or human review. The only plausible
fixer row is line 107 (GX011603 region-box-origin, scene_defect), and it is not a bag scene.
Desktop CSVs: not written.

=== SESSION 2 (coordinator decisions 2026-11-14, after hand-back) === Nothing running at end; l4m idle.
Tools added: f1aj/exp.sh SID LABEL TWINDIR [settle] (trial film-pipe export, flat rest bend, production isaac_check, under the lock;
copy of fixer1ah f1ah_exp.sh) -> SID/f1aj/LABEL/. scratchpad/f1g/claim1aj.py ID "note" (append-only superseding claim row).
Fine twins (bag cells only; size/material/lip/seal/settle unchanged; task.json unchanged; goals are pose-only):
  0ebed0ea twin_fine: bags (10,12)->(24,30) = 3.3 mm (scene.py 766e50f3). d678 twin_fine: plastic_bag_* (12,10)->(30,26) = 4.0 mm
  (scene.py 82067833; stock_sleeve unchanged). Uploaded gs://rss-frozen1000-sync/film_reexport/fixer1aj/<sid>/{twin_fine,trial_fine1}.
1. 0ebed0ea fine1 trial export (settle 0, 222 s): rest ok + STRICT, rigid_over 0, max drift 0.6 mm (rings), bags 6/7 soft peak 26 mm.
   Pack f1 (shared 73a3fc43, default): packer refused, bag_6 tent 2.30 mm clear (need 2.96). Pack f2 (1ad packer, z4 tents):
   gate FAIL, film inside ring_1/2/3/5/6/7 = 10/2/3/2/1/2 pts (coarse: ring_1/4/7 1/2/6); L1 0/7 rings, stable.
   pen_diag ring_1 (f2): 10 film pts 1.13-2.15 mm deep in the convexHull ring collider, a row at item y ~ -7 mm, z 2.7-3.9 mm
   (ring height 5 mm): the film cuts through the ring at mid-height. => penetration PERSISTS at 3.3 mm (worse). Per coordinator: exporter
   contact item for fixer 7b. Note: the export's soft_rest_fit lowers the bag film restOffset 0.5 -> 0.1 mm (contactOffset 1.2 mm).
   NOT sent to the film agent for re-export.
2. d678 fine1 trial export (default settle, 139 s): rest ok + STRICT, drift 0.0 mm. Packs f1 (default) and f2 (5 s drape): gate PASS
   (no film in any case; coarse: 2-3 pts). L1 FAILS badly: bags drift 0.2-0.43 m, cases (base/lid) and rings move up to 0.40 m,
   seals 1/3 break (4 joints), film in box_1 8 / box_2 48 pts at the end; 9/15. Coarse L1 was 13/15 with 13-26 mm drift.
   Held (not sent for re-export). Options: (i) intermediate spacing ~5 mm (24,21) (particle radius 2 mm = half of 4 mm spacing may
   be the trigger); (ii) route with 0ebed0ea to fixer 7b.
3. 77a9ce61: request sent to evaluator 2 (a7f35667289a6af98, the new owner). Verdict (b): the failing links are genuinely THROUGH the
   bottom film (link axis 0.1-0.2 mm under the film particles, 0 film pts below within 14 mm laterally; film spacing 7.5 mm); evaluator
   unchanged (no pocket tolerance). Per-link JSON: l4m ~/rss/eval2_dbg/n1_links.json (run on its private Release N copy 7bc4ab57).
   Same family as 0ebed0ea (thin item through coarse particle film). Seals -> Level 2.
4. GX011603 (fix queue line 107): claimed (appended row line 227). L1 is stale (EXPORTER re-release 2026-11-13T00:48Z after the
   11-12 run), so a targeted Release M re-score was appended to l1rs/inject.tsv. Not worked further: next owner reads the re-score; if
   the ram still cannot reach -0.0225 m with source_strip_01 centred in the die, fix as a goal/geometry stroke conflict.

=== SESSION 3 (coordinator decisions after session-2 hand-back) === Nothing running at end; l4m idle.
!! RELEASE N IS NOW LIVE on l4m and l4g (doab_eval 7bc4ab57, level1 9df9422c), seen ~04:00Z. Earlier "M" numbers above were on 9187b244/242f62f7.
Helpers: scratchpad/f1g/append1aj.py ROWS.json (append arbitrary fix-queue rows; flock+temp+os.replace); rows1aj_{a,b,c}.json = what I appended.
- 0ebed0ea, 77a9ce61: PARKED, appended rows 245/246, claimed_by "fixer1aj blocked: exporter film/rod-vs-rigid contact (f1zb backlog)".
  Coordinator routes the contact issue to fixer 1zb (a8ad70a3162e5dbd5).
- d678: 5 mm mesh (twin_fine5, (24,21), coordinator OK). Trial export rest ok + STRICT, drift 0.0. g1 default / g2 drape 5 s: gate PASS,
  L1 10/15, unstable: bags drift 0.21-0.38 m, seal joints break (3 / 1), film 1-9 pts inside cases. PARKED per the coordinator's rule:
  appended row 248 (same blocked label). twin_fine5 is NOT uploaded (twin_fine 4 mm is).
- GX011138: claimed (row 247). fixer1aa's staged goal on bundle 8912d69e under live N: 4/4 runs 4/4, stable, seal closed ->
  seal rule NOT applied (not needed). Evidence: fixes_staged/<sid>/results/level1_releaseN_fixer1aj_run1..4 (VERIFY/ACCEPTED untouched).
  Root cause of the NOT SHOWN flip: the NAS release (FILM 2026-11-13T15:46Z) has no goal file; the re-score did not run this goal
  (with the goal but without its 3 .npy points files it reads card/band 0.0). Asked the release agent (a9a5d1626ca41b2b5) to release
  the FILM+GOAL pair. Progress row 249. Local copy: l4m ~/rss/fixes1y/<sid>/{twin,ref_doab,s0}.
- 019fe1e1: re-checked the staged goal (72ea38d9) under live N: 3/3 pass 4/4 stable. Uploaded fixes_staged/<sid>/results/level1_releaseN_run1..3.
- GX011603: the targeted re-score (inject.tsv) has not run yet (orchestrator heartbeat 04:09Z: want=87 run=10). Fix after it lands.
- More rows: none fixer-shaped are open (exporter stick/peel x4, evaluator ignored-args x2, human_review x3, row 81 waits on an evaluator re-score).

- GX011138 (later): release agent released the GOAL (Usable_Scenes_1278/<sid>/level1/doability/goal.json + 3 .npy); targeted re-score appended to l1rs/inject.tsv.
