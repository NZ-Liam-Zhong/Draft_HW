fixer1af state, 2026-11-14 ~02:10Z (successor of fixer1ac; read STATE_1ac.md first). Work files: scratchpad/f1af/ (claim1af.py, swap.sh,
  waitM.sh); l4h ~/rss/fixes1g: reg1af.sh/.out, reg1afB.sh/.out, reg1af/ (3cf90ff/85eb/bad9 inputs + bucket bundles), q1afA..E.sh/.out,
  cfg1af_a..g (8c34603b), cfg1af_bA..bE (bec580c8), pg1af.sh / l1n_1af.sh (= pg1n / l1n_1ac with BDIR=<bundle dir under SID>), cmp1af.py.
CLAIMS (done, flock 0664): f36866f8, bec580c8, 8c34603b, 019fe1f5 = fixer1af. Resolved: 019fe0df(1k) 019ffb05(1i) ce2ee245(R4) 019fdbd0(1t)
  019feb95(1n) fe814b8a GX011141(1v) 019ff122(1q, L1 NOT APPLICABLE). fixer1ae: 019ff5d7 GX011422 GX011112 019ff5e2 019fd5ca (1ae acked).
1. PACKER SWAP DONE: isaac_pack_new.py cd9a565b -> 73a3fc43 (= 1ac3) on l4f fixes1x, l4g fixes1c, l4h fixes1g, l4m fixes1y; backups
   isaac_pack_new.py.bak_cd9a565b; copy gs://rss-frozen1000-sync/scratch/fixer1af/isaac_pack_1af_73a3fc43.py. md5 sent to 1aa,1ad,1ae.
   Regression (keys unset, same bucket bundles, A=cd9a565b B=73a3fc43): 3cf90ff A/B gate T L1 T, goals equal (pose 0, film <0.04 mm);
   85eb same; bad9 (bucket bundle to_gcp 2ade3968 - no film_reexport/out copy in bucket) gate F on both. c03acad4 (release_settle):
   rA/rB L1 F (bag_1_seal open), rA2/rB2 L1 T -> seal flake 1/2 on BOTH packers, not from the fix; staged goal w3 standalone L1 PASS again.
2. f36866f8: waiting for Release M (level1 still 471fbd16, doab_eval 55662132 at 02:05Z). Then: l1n_1af.sh f36866f8 a2/goal.json twin ...
   (bundle acc_bundle 97c12590 = bucket). Stage if passes.
3. bec580c8: film agent (ae01b53) made settled-start bundle 790d5b43 (gs film_reexport/fixer1af/<sid>/; only stock_bag_1..12 settled,
   they PUFF UP ~33 mm, z top .766->.799; bag_1..5 untouched but also puff 39.5 mm in rest check; offered to settle them too). 94408acd was
   a buggy first try (bag_1..5 changed) - discarded. Local: <sid>/fc_bundle. Packs on 790d5b43 (packer 73a3fc43, live): cases+rings
   +23/+33/+40 mm over cfg1ac_c (bB/bA/bC): release never settles (4 s), all cases flip 120-180 deg, film inside 3-5 cases, gate F.
   bD (+33 start mode): same, flips 180, 4 cases film inside. bE (cfg1ac_c +7 start, which gives 4/5 on old 9068a97c): flips 174,
   4 cases film inside. bF/bG (+33/+23, NO release_settle): L1 F, latch separate, unstable. => 7/7 packs fail on 790d5b43; settled stock
   (puffed) makes it WORSE. Film agent told to park 790d5b43 (out/ stays 9068a97c). DECISION for coordinator: keep 9068a97c (best a3
   cfg1ac_c start mode 4/5 standalone) vs also settle bag_1..5 (film agent offer) vs Level 2. Hypothesis: flat-rest film sheets puff
   33-40 mm in Isaac (artifact?) - the packed bags' own puffing may push the cases at release in both bundles.
4. 8c34603b: ziplock_bag_3 lowered sweep (cfg1ac_b base, 73a3fc43 live): -10 f1 23 pts, -17.5 fe 78, -20 f2 3 pts (drift 0.3 mm,
   supports T), -22.5 fg 42, -25 f3 gate T BUT bag_3 film z min .7657 (below wrapper bottom .7745 = through floor?) and L1 fails
   containment(ziplock_bag_3, output_interior) 0.87, -30 f4 40. Box3 settles at z .774-.778 whatever the offset; release drift now <2 mm,
   so the drop is gone but film-inside is chaotic (a3 diag: a contiguous film patch idx 563-720 inside the case at local z 3-10 mm).
   Candidate to re-check under M (L's film-inside fix): f2 (cfg1af_b). Not solved.
5. 019fe1f5 (~/rss/fixes1g/openaoe__raw_019fe1f5...t0152): re-gate when M live (queue row held "[HELD for Release L ...]").
Nothing staged.
COORDINATOR RULING (~02:20Z): bec580c8 -> (a) keep out/ at 9068a97c; no bag_1..5 settle, no Level 2; puff = exporter bug, given to
  fixer 7b. Parked: queue claimed_by "fixer1af blocked: film rest puff (exporter, f7b)"; film agent told (790d5b43 stays parked).
  Re-pack when 7b's fix lands; never stage at 4/5. 8c34603b: re-check f2 under M; reject any run with film through the bin floor even
  if the gate passes. f36866f8 / 019fe1f5 as planned once M live.
RELEASE M LIVE on l4h (~02:40Z): level1 242f62f7, doab_eval 9187b244. Queue q1afG/q1afH on l4h:
 019fe1f5: re-pack m1 (73a3fc43 + cfg1n_c3) gate T, L1 T; standalone L1 6/6 stable 3/3 -> STAGED (fixes_staged/<sid>, stage1af.sh),
   status row + queue resolved. Release agent told.
 f36866f8: goal a2 standalone L1 (twin_l2) 12/12 stable 3/3 under M -> STAGED (staged_twin = twin_l2, seal -> level2_checks_fixer2).
   Fresh re-pack m3 (73a3fc43 + cfg1w_c) gate F (case_1 flip 169 deg at release) = release is chaotic; staged file is a2 (gate T under K).
   status row + queue resolved. Release agent told.
 8c34603b: f2 re-check under M (m2, cfg1af_b -20 mm): gate F, 7 film pts inside plastic_box_3 (supports T), drift 0.4 mm, bag_3 zmin
   .7743 vs wrapper .7745 (no floor breach). NOT solved; still claimed fixer1af.
 bec580c8: parked per ruling (claimed_by "fixer1af blocked: film rest puff (exporter, f7b)").
~03:10Z: ACCEPTED markers written (coordinator) for f36866f8 (+ VERIFY/FIX note "pack not reproducible (release_settle chaotic); a2 is
 the verified file") and 019fe1f5. 8c34603b SOLVED: bag_3 moved -12 mm y wholly onto wrapper_1 (cfg1af_p1, -20 mm z): p1/p3/p4 gate T
 + L1 T, p2 (-24 y) 1 pt; standalone L1 p1 17/17 stable 3/3 -> STAGED (not accepted), status + queue resolved, release agent told.
 Remaining: bec580c8 parked (f7b exporter puff fix).
~03:20Z: 8c34603b ACCEPTED marker written (coordinator). Resting; bec580c8 waits for f7b puff fix.
== NEW ROWS (coordinator ~03:30Z: take more; from now on claims/resolutions = LITERAL APPENDED queue rows: f1af/append1af.py SID CB) ==
Claimed (in place, before the append rule): 26d5f014, GX011128, 3da8c7b7. Helpers: f1af/append1af.py, f1af/status1af.py (status row
 + optional in-place queue edit; pass "-" as 4th arg to skip), l4h fixes1g/stage1af.sh.
 3da8c7b7: already ACCEPTED 2026-11-12 (zero-margin); re-run on released state (NAS isaac 860e8e09 = bucket to_gcp/doability, staged twin)
  under M: 66/66 stable 3/3 -> appended resolved row + status "verified"; injected into scratchpad/l1rs/inject.tsv for the L1_STATUS refresh.
 26d5f014 (ring_box hinged+latch in work_bag): cfg1af_e1 (carried ring + release_settle) gate T, standalone L1 5/5 stable 3/3 -> STAGED
  (not accepted), status + appended resolved row, release agent told.
 GX011128 (2 soft wrist weights folded, in zipper_bag, in bubble_mailer, flap closed, 2 seals): OPEN, work on l4h fixes1g/<sid>
  (acc_bundle 64a3764e = NAS = bucket out; twin = bucket film_reexport/src (task a2014390 = NAS); ref_doab/goal.json + prior_goal.json from
  from_gcp/doability_level1). Coordinator APPROVED new goal tooling: isometric fold/wrap reshape for VOLUMETRIC soft bodies (points only,
  rest unchanged, no new mechanism, threshold 0.13 stays; volume + edge lengths within tolerance, no self-intersection, must settle
  stably in Isaac at L1). Shape from source: instruction "Fold the two purple wrist weights together"; final_state "Both wrist weights
  are folded into one compact bundle inside the zipper bag"; frame twin/ref/t012.60.jpg shows a compact folded purple block in the bag
  -> FOLD IN HALF (record frames + task text in FIX.md). Mesh: twin/assets/weight_{1,2}.npz vertices 500, tets 1176; slab 270(290) x 75
  x 14 mm, x along length, z 0..0.014; 8 thick pads (z to 14 mm) on a thin strap (z ~0-3.5 mm); pad gap (strap only) near
  x in [-0.025,-0.005] (bins of 10 mm with 0 points at x -0.025..-0.005) -> fold there, pads face to face (stack ~28 mm, strap hinge
  radius ~14 mm, face strain ~10%). Particle sets tail = x min, head = x max. Implement as packer reshape mode "fold" next to fixer1p's
  "roll" (isaac_pack_new.py ~line 319; roll only accepts row-major cloth grids) in a TEST COPY, regression with keys unset, then use
  with grid zipper_bag (both folded weights side by side or stacked), nested_profile bubble_mailer (precedent GX011138 cfg1p:
  grid zip_bag 1x1x2 gap 3 mm, nested_profile bubble_mailer cell 0.01, drape_s 3). Seals (zipper_bag_seal, bubble_mailer_seal) and
  the mailer flap_edge/flap_landing distance: if they can't be closed at L1 -> level2_checks unchanged (seal rule; precedent twin_l2
  of f36866f8: move check to task.json level2_checks_fixer2 with predicate + note). Deploying the fold mode into the shared
  isaac_pack_new.py later needs regression (keys unset) + md5 to bag fixers.
~03:45Z: 26d5f014 ACCEPTED marker written (coordinator). STOPPED. Fixer 1ai takes GX011128 and bec580c8.
