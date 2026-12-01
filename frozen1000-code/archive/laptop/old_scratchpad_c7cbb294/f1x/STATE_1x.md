fixer1x state, 2026-11-13 (successor: read this, then f1g/STATE_1v.md). Laptop work files: scratchpad/f1x/ (claim1x.py, this file).
MACHINE: rss-fix-l4f.asia-southeast1-c.domino-514406, ~/rss/fixes1x. Level 2 still draining there (load ~46, Isaac slot limiter: 8 slots; pilots wait "waiting for an Isaac slot").
  Tools from l4g fixes1c (pilots4.sh l1_acc_sp.sh stage_pack.sh stage_ref.sh stage_twin.sh): paths -> fixes1x, agent -> fixer1x. q1x.sh = my queue (file lines: SID RUN CFG|- [PACKER]; one process, sequential).
  Scene dirs (twin, ref_doab, acc_bundle, old runs) + all cfg* dirs + isaac_pack_1t4.py (19ce3c16) + isaac_pack_f1vdbg.py + f1x_ana/ (1v analysis scripts) copied from l4h fixes1g.
  ana/flap.py = rest/start layer analysis of a bag mesh from scene.usda (run with ~/rss/isaac/bin/python).
  BUNDLES: 10/11 acc_bundle scene.usda md5 == gs://.../film_reexport/out/<sid>/isaac (checked after the coordinator's sync warning).
  c1bce19b: NO out/ bundle. Local = film_reexport/fixer1g (1363f336); the rebuilt rev-2 twin bundle = rebuilt_missing + to_gcp/doability (b41ec3c9). Which one is accepted? ASK before staging.
CLAIMS: 11 rows -> fixer1x (flock, 0664): film-bag-pouch 81aae 26552dad 5c4a7756 b9f27076 6dd5c6df 019fe1eb 019ff0a1 c1bce19b c06c7816 61ffc4dc + c1bce19b rebuild-l1-fail (was unclaimed).
  39fc7ea2 has NO queue row. fixer1w told + acked. Bag-specific scenes are now with fixer1aa (a4d82cc284f7357f7).
PACKER: deployed isaac_pack_new.py b9116092 UNCHANGED. Test copy isaac_pack_1x.py 5fc2ec24 = b9116092 + flat fold_after_pack reads its flap topology (layer split, mouth, flap) from
  omniphysics:restShapePoints (as mouth_roll already does at line ~925) instead of deform_ref (export START). On 6dd5c6df the sagged start layers interleave (both reach u 0.17, so "flap vertices
  not found"); from the rest, mouth u 0.1285, 26 flap vertices, all 9 tips found. Tested: the fold now runs (x5b). NOT swapped: no scene passes with it yet. Swap needs 1w + 1aa coordination.
  fixer1w is testing isaac_pack_1w.py f48e3168 (cfg release_settle: held items released inside the draped film and settled, goal = settled state) and will swap after regression. Candidate tool for b9f27076.
RESULTS (batches A-E, 9 runs, 0 pass, 0 staged):
 6dd5c6df: x5 (clear_m .005): tents clear on all 3 mailers, then fold error (fixed in 1x). x75 (.0075): 0.98 mm worse. x5b (1x): fold ok, gate F: film in cartons on all 3 mailers (1-10 pts each),
   flap tip drops 4-8 cm after the settle, mailer_06 out of stack region 0.59. CAPACITY: cartons 238 mm long, 25 mm tall; top film needs >= 238+2*sqrt(15.5^2+12.5^2) = 277.8 mm even with mid-height
   seams vs a 269 mm mailer interior (3.3% short) -> lifted tent stretch 1.53x. Report: geometry fix only if the source shows it fits.
 c06c7816: cause = stacked mailers. mailer_02 (tilted 2.7 deg, wallet 30 mm along its normal) tents 33.5 mm under mailer_04 only 38 mm above -> -1.81 mm on wallet_04.
   y6 (cfg1x/..y6.json: mailer/wallet 04/06/08 z +6 mm, recorded layout tweak): mailer_02 ok, mailer_03 2.07<2.20. y6c (+clear_m .003): ALL tents ok, GATE PASS; L1 FAIL: all 8
   wallet containments 0, stable. L1 detail wallet_01: film_points_inside_item 0, film_points_under 64, item_bottom 0.6796 vs mailer box z .75-.7707 (goal pose z .7771; gate said supported).
   NEXT: dump L1 end poses (isaac_doab_f1v-style) to see if the wallets fall through the bottom film in L1, or if the collider bottom is offset from the prim.
 c1bce19b: x5 (clear_m .005) 1.35 mm; w1 (nut column x -1.5 mm) 1.12 mm, still lifted. Both on the fixer1g bundle (see BUNDLES). My keep_length estimate was wrong; recheck the item footprints in
   v3/pack_result.json before more layout. Capacity is borderline (items_to_seam 5.8 mm).
 61ffc4dc: DIAGNOSED = same family as 019fe1f5 (ruling 3, bbox FP, HOLD FOR RELEASE L). hair_tie_card_1/2 = SURFACE deformable sheets 96x66 mm (restOffset .5 mm), bent to 2.5/2.9 mm z-extent.
   Gate dump (x1d, dbg/): 123/126 film pts inside each card's bbox(+0.5 mm), all within -1.0..+1.1 mm of the card plane on both sides (rest-offset contact), nearest card vertex 1.6 mm.
   Gate 7/47 pts, L1 containment 0. Not yet marked in the queue CSV (do it with ruling 3's rows).
 019ff0a1: z1 (1v) L1 checks all pass, unstable: clear_bag film drifts from the goal (median 14 mm, p95 23, max 30 mm); seal top strip moves 22 mm after the settle; gate 1 film pt in purple_card.
   An older staged dir exists (fixes_staged/<sid>: BAG-FLAT note: closed 3.3 mm 2-layer pouch, AABB containment). Not run by me.
 81aae: ALREADY STAGED (fixes_staged, seal release_pos_tol + upright restored), "NOT ACCEPTED: awaits Level 2" (L1 cannot place the charms in the closed pouch). Left with L2.
 b9f27076: not run. ref_doab/DOABILITY_L1.md measured: bags 110 mm vs a 64 mm wall; every wall lean folds ~29% of the film out of the box (10 deg: cont .71/.74/.71, up .68; 18 deg: .71, up .57-.64);
   0 deg falls inward (up -0.18); on the stock bags it slides flat (up .25). Upright bar 0.8 (<= 36.9 deg). Free floor = 4.5 cm strips along the y walls (6 flat stock bags cover the middle).
   Untried: the three bags leaning on EACH OTHER (tripod/A-frame, ~20-25 deg, bottoms on the stock bags, no wall) -> make_goal.py (ref_doab) style rigid poses + standing cfg, ideally with 1w's release_settle.
 39fc7ea2, 26552dad, 019fe1eb, 5c4a7756: not started this session (see STATE_1v for the prior results; 26552dad n1 = "bag normal not up" on plastic_bag_1, t1 = rubber_band_022 0.69 unstable).
QUEUES on l4f: qA-qE all DONE. Nothing of mine running.
