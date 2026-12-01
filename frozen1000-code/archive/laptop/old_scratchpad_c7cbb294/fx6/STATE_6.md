# fixer6 state (2026-11-14 ~00:30Z), machine rss-fix-l4h (asia-southeast1-c). Work dir: l4h ~/rss/fixes6/<sid>

## Tools (scratchpad fx6/, copies on l4h ~/rss/fixes6)
- Queue/status helpers:
  - claim6.py IDSUB.. claims unclaimed fix-queue rows.
  - resolve6.py IDSUB VALUE sets claimed_by.
  - st6.py SID CAT STATUS NOTE upserts a status row.
  - addq6.py adds new queue rows.
  All of them flock + read-modify-write, mode 0664.
- run6.sh SID GOAL TAG: level1 + measure_start on src/isaac with staged_twin. Output in <sid>/<TAG>, summary from sum6.py.
- runev.sh SID GOAL TAG EVDIR: the same as run6.sh, but with an evaluator copy (evtest/ = doab_eval 55662132 + the lever patch, md5 8089b54f).
- stage6.py SID GOAL RUNS "kind" builds <sid>/out (VERIFY, DIFF.patch, staged_twin, results). Then put FIX.md in out/ and run up6.sh SID "note", which uploads to fixes_staged and writes ACCEPTED on PASS.
- Twin src is copied from the NAS by laptop tar pipe. The L1 agents' goals are on l4e/l4d/l4f (doab_level1/<sid>/out/doability or l1eval/work); rss-fix-l4 is in asia-southeast1-a.
- run579.sh / stage579.py: the eval-package (task_rss) variant.

## DONE (staged ACCEPTED, rows written, release agent a9a5d16 told)
- Video_8256a6813d4b: max_joint_position split into joint_position(tray_1); cover_latch break/snap check moved to L2. RELEASED to the NAS.
- GX011187_3a3f68cfc2e6: history/event checks moved to L2; folded final state kept at L1 (holds at start). RELEASED to the NAS.
- 019fd53f t0201: held height check moved to L2[held_lifted]. RELEASED to the NAS.
- GX011579_402110b7df75: aligned_with_guide geometry corrected (fixes_staged/GX011579_402110b7df75__fixer6). RELEASED to the NAS.

## Routed / parked
- GX011566 (lever): evaluator bug, rel_pose = as-built initial stop. Diff accepted by a61367a for Release M; the re-score is the evaluator's.
- EM1-0316: needs containment mode "volume" (Release M). The staged tweak is ready in l4h fixes6/caryx__EM1-0316/staged_twin. After M deploys: run6.sh r1/r2, stage6, FIX.md, up6, rows, tell the release agent.
- EM1-0369 cylinder row: duplicate; inline cylinder is implemented in Release L, so only a re-score is needed.
- GX011127: needs exporter particle_sets; parked.
- fc14daef: a bag (mailer pockets) row; unclaimed and left to the bag fixers.
- Parked for the coordinator:
  - 8b05e381, raw_7543ceeac700 and GX011574 (fixer1s; STATE fx1s/STATE_1s.md). They wait on fixer 7's band-tension, crease and MPM-tray deploys.
  - fb51a9f7 (fixer 7 crease) and 20747e74 (Release L; l4m eval_2__20747e74, isaac.lock).
- raw_df2bca5499d8 (misc NOT SHOWN, timeout): L1 r1 is running on l4h with the prior goal (fixes6/egoinfinity__raw_df2bca5499d8, staged_twin = unchanged copy).
  - If it passes, nothing needs staging: ask for an L1 re-score / report the result.
- fb51a9f7 (user decision 2026-11-14: film folds are L2): on l4m ~/rss/fixes/egoinfinity__fb51a9f7..., staged/twin/task.json now has the 5 flap checks in L2[flap_folded].
  - Backup: task.json.pre_fixer6. Script: fx4f/efb51_fixer6.py.
  - pack_cfg_nofold.json -> pack13 (isaac_pack_4h, under isaac.lock).
  - Next: if L1 passes, run start + 2nd L1, then stage with fin4g-style VERIFY: scene bundle = film re-export 1e9d6d2b (NAS still 97ddd04a), npys.
  - FIX.md must say "user decision 2026-11-14: film folds are Level 2".
- raw_df2bca5499d8: r1 on l4h had all 6 checks pass and stable, but pass=False with "NOT VERIFIED: name map degraded" because the twin pose-map build took over 600 s.
  - r2 is running with DOAB_POSE_MAP_TIMEOUT_S/RETRY=3000 and L1TO=4000 (run6.sh now honours L1TO).
  - If r2 passes with a real pose map: ship staged_twin/twin_info.json (valid pose map) as a twin-file fix, or ask the evaluator to raise the timeout for this scene.
- fb51a9f7 pack13 (no fold): gate true, L1 PASS 25/25, stable, deformable_goal_ok. Next: start run + a 2nd L1, then stage (fin4g-style: VERIFY, FIX.md with the user decision, npys + goal_used), status row, release agent.

## New (coordinator 2026-11-14 ~01:10Z)
- 019ff59e t0160: DONE. The "library limit" label is stale: HANDFIX added 2 rss.screw, Isaac is strict, and L1 under K passes 5/5 with the start agreeing. Queue row resolved; the release agent was told it's ready for Usable.
- GX011116 (stock_blanks 117 mm at Isaac rest, relaxed):
  - Diagnosis: the export's START shape has 102 stock points below the floor top (min z -0.0067) and spills over the left wall. The authored stock_seated.obj min z is 0.0128, so the RSS settle (settle_frames=30 + export --settle 100) drives the sheet through the carton floor, and Isaac then depenetrates it upward/-x.
  - Test exports with settle 0 / 100 are in l4h fixes6/egoinfinity__GX011116.../exp. Next: compare the start shapes, then run ic6.py (instrumented isaac_check) on each.
  - Separately, the L1 checks need particle_sets (erect/tuck "held" family per the status note).
- z095: parked on fixer1z's screw exporter deploy. Notes: fixer2 FIX in fixes_staged/<sid>, seat_review.txt.
- raw_df2bca: rebuilding the pose map with a 5400 s limit (fixes6/pm_df2b.sh, pm.log). The r2 env vars were ignored because level1 uses a warm worker; set DOAB_NO_WARM=1.
- fb51a9f7: start + 2nd L1 running on l4m (f6run.sh -> f6/start, f6/l1b).
- 019ff59e: MOVED into Usable by the release agent.
- fb51a9f7: staged ACCEPTED at fixes_staged/<sid>__fixer6. The release agent is assembling it together with film re-export 1e9d6d2b.
- GX011116:
  - The --settle 0 export (exp/out_s0) passes Isaac STRICT. Gates (isaac x3, roundtrip, grain) are running: exp/gates.sh, results in exp/gates.status.
  - Asked the coordinator whether box folds/tucks (c0-c2) go to L2 like film folds. If yes: move c0-c2 to L2, use a flat-blank goal on the left stack for c3/c4 (check the particle_centroid/points arg names under K), then stage.

## GX011116: coordinator ruling (~01:40Z)
1. `--settle 0` is APPROVED as a per-scene export override (precedent: 0ebed0ea). Record it in VERIFY as per_scene_export_override {"settle": 0, "why": "default 100-step RSS settle drives stock_blanks through the carton floor (102 pts below floor, min z -0.0067); settle 0 starts at the authored rest (min z 0.0117); Isaac strict (stock 79 mm)"}.
   - Gates: exp/gates.sh (IC1 rc=0 so far); results in exp/gates.status and exp/ic_r*/isaac_check.json. out_s0 gets isaac_check.json from ic_r1.
2. Cardboard folds/tucks stay at L1 (the user's film ruling covers FILM only). The approved plan:
   - Build an erect-box goal tool: fold along the crease rows, tuck the end flaps, keep edge lengths. This is goal tooling in the same category as the fold/roll modes.
   - Get fixer 7b's (a1f0170406004f9d7) crease rule for the hinge rows. ASKED (crease rule, deploy md5, whether a tuck needs friction/interlock).
   - Particle sets: NOT NEEDED from the film agent. The current exporter already writes all 6 (end0_tuck, end0_lip, end1_tuck, end1_lip, broad_bottom, broad_top) under manifest particle_sets.cardboard_blank_1 in exp/out_s0.
   - Check 2: convert the refused keys particle_set/reference_particle_set to supported measures, keeping the meaning: the mean perpendicular distance of broad_top from the broad_bottom plane > 0.035.
     - Read doab_eval height (point_a/point_b/axis/feature/method are allowed keys) and distance (a_set/b_set, axes, reduction).
     - Watch out: a plain centroid distance would also pass a sheared collapsed sleeve. The value must be measured along the broad_bottom normal.
   - Checks 0/1 use particle_set_a/_b (distance; allowed keys).
   - Run L1 when the crease feature deploys.
3. If a tucked flap needs friction or an interlock that RSS doesn't model, REPORT to the coordinator before going further.
Twin data: assets/blank_topology.npz and blank_on_stock_tags.npz (set sizes: tuck 32, lip 12, broad_bottom 270, broad_top 324; 1498 points).
- GX011116 Isaac x3 on out_s0: STRICT x3 (stock 78.6 mm, blank 40-44 mm, pile 28.6 mm). Roundtrip + grain still running (gates.status).

## Fixer 7b crease answer (GX011116)
- No crease rows exist. Every interior hinge of the paper/cardboard yields (paper.py _crease_kernel).
  - At L1 load, crease_runtime.apply_before_attach (after apply_goal) gives any hinge bent past the yield a new rest shape. Edge lengths are kept.
  - The goal needs only the posed deformable points; nothing goes into the twin.
- board yield = 0.25 rad (14.3 deg, CARDBOARD default); stock_board = 0.5.
  - A hinge posed at theta holds about theta - yield. To hold 90 deg, pose about 104 deg.
  - Measured on raw_7543: 110 deg held at 90-97 deg.
- Tucks stay in by contact + friction only. PhysX and RSS both model these; there is no interlock. So no new mechanism; whether it holds is an empirical L1 result.
  - Risk: the ~14 deg springback can push the tuck out. Over-fold by the yield and seat the tuck with some overlap.
- Deploy: about 2-3 h of comparison left, then fixer 1z deploys after its screw exporter.
  - Watch for rss_isaac_export/crease_runtime.py and a level1.py change from 471fbd16. 7b will message the md5s.
  - On GX011116 the current deploy is identical (8 stock hinges creased).
- Goal tool plan: fold the blank along its hinge rows to an erect box with over-fold (~+14 deg), tuck the end flaps with overlap, and keep edge lengths. Output deformable_points for cardboard_blank_1.
  - Then convert check 2 and run L1 after the deploy.
