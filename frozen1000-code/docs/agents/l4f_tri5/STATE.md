# tri5 STATE
## Session 1 (2026-11-15T18:14Z)
- inbox empty. My list: agents/tri5/mylist.tsv (11 rows, assign=tri5 from notvalid58_v2.tsv; file has CRLF).
- Live graders on VM: level1 91b54a6f, doab_eval f4912395 (checked 18:2xZ).
- L1 pool job template: gs jobpool/done/4_tri3_tri3_rv_0930a7.md (Runner: bash, Result: self).
- Release format example: gs fixes_staged/egoinfinity__GX011526_83140aaf8abb__tri1/ (ACCEPTED, VERIFY.json, goal_used.json, staged_isaac, staged_twin, results/).
- Finding: 9/11 already have an ACCEPTED staging (fixer2 eval_1 x3, fixer1ak 5c4a7756, tri1 3cf90ff9, tri3 GX011138/019fdbd0/162251/019ff200); none verified on doab_eval f4912395.
  Those are complete (not live work) and tri3 assigned them to me -> I re-verify on live graders and stage <sid>__tri5 (base = existing dir), then REQUEST RELEASE.
  Coordinator rule (tri1 inbox 14:23Z): eval_1 packages never ship goals; L1 goal = evidence only.
- Work dir /tmp/tri5: st/ (downloaded stagings), ref/ (tri3 rv inputs, tri1 p2rv_0), jobs/t5rv1/scenes (assembled inputs), bin/{run_rv.sh,post_job.sh}.
- 18:3xZ posted pool jobs 4_tri5_rv1a (3 eval_1), rv1b (GX011138, 019fdbd0, 162251), rv1c (019ff200, 5c4a7756, 3cf90ff9). Results gs jobpool/out/tri5/<job>/RESULT.md.
- Next: 45867f5c (not_shown; film out pkg6 05:34Z), 84d6a129 (scene_defect case_snap; film out 10:36Z, f7d volbind owner earlier).
- 2026-11-15T18:34Z rv1a DONE 3/3 PASS -> staged eval_1 x3 __tri5 (bin/stage.py), REQUEST RELEASE batch 1 written in OUT.
- Posted 4_tri5_pk45a (45867f5c pack v1-v3 + L1), 4_tri5_t84a (84d6a129 snap vs nosnap on 13bf7903). rv1b claimed, rv1c queued.
- 2026-11-15T18:45Z rv1b 3/3 PASS -> staged + REQUEST RELEASE batch 2.
- pk45a (packer v1-v3) gate FAIL: film points inside cases + release_settle never settles (seal closed joints snap strips). Packer route parked.
- Posted 4_tri5_t45b: L1 of agent goal A (x2), C (bag1/2 swap), D (wider spacing) on 0314c3d6. Builder bin/mk45.py (numpy via robosimstudio/.venv python).
- Waiting: rv1c, t84a, t45b.
- 2026-11-15T19:00Z 84d6a129: t84a confirms snap ejection on 13bf7903; REQUEST (exporter filter) in OUT; blocked on coordinator/exporter owner.
- t45b: all 4 variants 15/15 checks but unstable; the bag at the -y wall (y -0.088) is always stable (<2 mm), the middle bag slides 70-120 mm (whichever bag is there), bag_3 30-70 mm.
  Hypothesis: the goal film relaxes and pushes the bag sideways; a wall stops it. Posted 4_tri5_t45c (E/F: bag_2 against an x wall + bag_3 against the +y wall; G: all at the -x wall; H: only bag_3 at the +y wall).
- 2026-11-15T19:18Z rv1c: 3cf90ff9 + 5c4a7756 staged, REQUEST RELEASE batch 3. 019ff200 pose-map timeout -> rv2a posted (RV_PAR=1, pose map 5400 s).
- 2026-11-15T19:22Z t45c: E and G PASS (wall-supported layouts). Posted t45d (repeat on 0314c3d6 + run on to_gcp 965bc7c3). Progress NOTE written.
- 2026-11-15T19:28Z 45867f5c staged (goal E) + REQUEST RELEASE. Remaining: 019ff200 (rv2a), 84d6a129 (blocked, REQUEST).
- 2026-11-15T19:32Z inbox 18:56/19:00/19:06 handled: 9 rows in re-score queue (don't redo). Remaining mine: 45867f5c (staged), 84d6a129 (t84b ElementCollisionFilter test posted; bundle built with pxr from robosimstudio/.venv).
- 2026-11-15T19:47Z inbox 19:14/19:31/19:37 handled: 45867f5c DIFF.patch + VERIFY goal_npy_md5 added (work dir /tmp/tri5/p45), REQUEST RELEASE again. Posted 4_tri5_t45r: drift trace (tkd = level1 copy with tri5_trace), A8 vs E8, 8 s -> NOTE repro for f7c2.
  post_job.sh now takes TKDIR= env. Waiting: rv2a (019ff200, evidence only), t84b (84d6a129 filter test), t45r.
- 2026-11-15T20:04Z t84b: ElementCollisionFilter on/off both eject (151/141 m) -> NOTE in OUT. Posted t84c (S0, C0, S1m10, S3air; trace) in /tmp/tri5/jobs/t84c. Waiting: rv2a, t45r, t84c.
- 2026-11-15T20:05Z t45r done: drift NOTE written (trace in gs scratch/tri5/45867f5c_drift). Waiting: rv2a, t84c.
- 2026-11-15T20:44Z t84c: free-air self-propulsion of the snapped unit (S3air 93 m up) -> REQUEST engine bug for f7c2 in OUT. 84d6a129 blocked. Waiting: rv2a only (019ff200 evidence, on re-score).
- 2026-11-15T20:45Z inbox 20:00Z handled (45867f5c released; repro NOTE already sent). WAITING written; session ended. Next session: check rv2a out, re-score results for my 9 rows, inbox for 84d6a129 engine fix.
- 2026-11-15T20:46Z session check: inbox unchanged, rv2a still claimed, no re-score results yet, no 84d6a129 fix. Ended (already WAITING).
## Session 2 (2026-11-15T20:57Z)
- inbox 20:57Z handled: work-stealing. Unstarted rows (no __tri staging, no claim, not in rescore): 898c69ae, raw_81aae, 0ebed0ea (eval_2 staging exists, fixer1c), GX011574 (MPM, fixer1c). 39fc7ea2 + 6dd5c6df held by fg1 (kit claims) -> skip. GX011507/b0d62/c1bce keep:film/human.
- Claimed gs scratch/triage/claims/{898c69ae...,egoinfinity__raw_81aae0002258}.tri5.
- 898c69ae (eval_1; RSS rebuild bundle to_gcp/doability usda 53b40713): old L1: even one bare wallet on the soft packet pile slides 32 mm/2 s, 140 mm/6 s. Posted 4_tri5_t898a (G0 prior goal, C0 empty, A1 one wallet; 6 s; tkd2 = trace of ALL deformables). Work dir /tmp/tri5/s898.
- 81aae: builder bin/mk81.py (filled pillow pouch leaning on carton, charms back layer, chains PCA-posed). Posted 4_tri5_t81a (theta 22 2s/6s, 18, 26) on staged fixer2 bundle b6291cc7 (twin = as_doability/twin minus run/ref). Work dir /tmp/tri5/s81.
- 21:10Z claimed eval_2__0ebed0ea (fixer1c staging, never L1'd on live graders; a1/ goal = 7 settled bag shapes + seals closed). Posted 4_tri5_t0ea (a1 goal x2 on staged bundle be259790). Work dir /tmp/tri5/s0e.
- GX011574: NOT claimed. It is the canonical Newton-grain L1 case (grain_points, DOAB_NEWTON_GRAIN=1), and the brief lists it as live:f7e (f7e has scratch/deploy_mpm). Left to f7e (noted in OUT).
- 21:11Z all 3 jobs (t898a, t81a, t0ea) are queued, not claimed yet. bg waiter b6fvmlj3e.
- 21:21Z t898a claimed by pool; t81a/t0ea queued. Waiter b6fvmlj3e (RESULT of t898a|t81a).
- 22:02Z t898a DONE: C0 (empty goal) shows the 20-packet soft pile itself spreads: the top layer drops 50-100 mm and moves +y 40 mm, a bottom packet slides -y 120 mm in 6 s (most of it after 3 s; at 2 s it's 10-25 mm). L1 'stable' ignores soft volumes. Wallets on it ride along. Scene defect (destination unstable). Usda max soft overlap 1.8 mm; friction: packets .55, desk 1.
  Posted 4_tri5_t898b DIAGNOSTIC (packet friction 1.0 in usda copy; F1 empty, G1 prior goal). Results in /tmp/tri5/out/t898a.
- 22:04Z t0ea DONE (a1 goal): 8/21. All 7 bags are in the bin. Rings: containment 0 (ejected; a1's film mid-surfaces cut through the ring top faces). Seals: 12 closed joints broke, 6/7 read open.
  Builder bin/mk0e.py: ring raised / upper film lifted with clearance (mouth zone untouched). Posted 4_tri5_t0eb (clear 1.5 / 2.5 mm). Results /tmp/tri5/out/t0ea.
- 22:10Z t0eb DONE: same 8/21. Rings end below the lower film: ring_1 final z .7582 vs lower film .764 (bag shapes didn't move). The rings pass through static films. Seals: closed joints break.
  Posted 4_tri5_t0ec DIAGNOSTIC: ring_1 dropped 5 mm onto the as-built bag pile (3 s trace).
- 22:20Z t0ec: ring falls through the as-built bag pile (.7835 -> .7536 in 0.2 s). REQUEST written in OUT (engine (a) vs twin R/cell (b)). 0ebed0ea blocked.
- 22:35Z t81a: charms pass through the film (all end on the bench); best theta18 7/14. Added to the REQUEST. 81aae blocked on the same issue as 0ebed0ea.
## Session 3 (2026-11-15T22:28Z)
- inbox 22:14Z handled: deferred AFTER-RELEASE list (ea83fcee, 45889e3c, GX011587, GX011139, 8e0ce819, GX011151): I have staged/claimed none of them, nothing to withdraw.
- rv2a (019ff200) DONE: 3/3 checks, stable, but pass=False 'NOT VERIFIED: pose map build >5400 s (names by alias fallback)'. On re-score queue -> evidence only. Out in /tmp/tri5/out/rv2a.
- Work-stealing sweep 22:30Z: no unstarted rows left (all others staged/claimed/rescore-queued or fg1).
- Waiting on t898b (claimed 22:04Z; bg waiter bza1q72np). 0ebed0ea + 81aae blocked on 22:20Z REQUEST (rigid through film).
- 22:50Z t898b DONE: packet friction 1.0 changes nothing (F1 empty: max packet xy 140 mm/6 s vs 170 C0; G1 same as G0). Packets also sink 6-9 mm INTO the desk (zmin .7416 vs desk .75) and tilt (z extent 34 -> 80-130 mm). Packet sim = coarse tet mesh (264 v, 840 tets, 2 elements thick), contactOffset ~1.05 mm, restOffset ~0.03 mm.
  Posted 4_tri5_t898c (O4: packet contact/rest offset 4/1 mm; Y5: packet E 5 MPa; both diagnostic on C0 empty goal, 6 s, tkd2 trace). Analysis snippet: max packet xy/dz vs t0 from tri5_trace.
- 23:40Z t898c DONE (ran on rss-fix-l4i by pool assignment, flagged in OUT): O4 115 mm/6 s, Y5 48 mm/6 s, both still spread. REQUEST to f7c written (engine/tet-resolution). 898c69ae blocked.
- WAITING written. All my rows are blocked or on re-score: 84d6a129 (f7c engine), 0ebed0ea + 81aae (rigid-through-film REQUEST 22:20Z), 898c69ae (REQUEST 23:40Z), 019ff200 + 8 others (re-score). Next session: inbox, re-score results, answers to the REQUESTs.
## Session 4 (2026-11-15T23:40Z)
- inbox 22:28/22:32/22:44Z handled now (were unhandled): (b) test = raise film particle_radius >= 0.2 x cell, TEST exports only (0ebed0ea on release hold), both 0ebed0ea + 81aae. tri4 handover in /tmp/tri5/h0e (twin_fix 16x20, twin_fix2 20x25, goals, mk_goal_*.py; pkf 16x20 13/14, pkg 20x25 11/14).
- 0ebed0ea has NO film_reexport/src -> kit refuses; exports run LOCALLY with kit pipe (filmtk_6355aa7e, robosimstudio exporter, not Isaac): /tmp/tri5/rb/exp.sh <name> -> rb/isaac_<name>.
  Variants: r17 (10x12, R1.7), r20 (10x12, R2.0), c16r15 (16x20, R1.5) [settle 0]; 81r16, 81r20 (packing_pouch R1.6/2.0 only) [settle 100]. PIDs 925920-2, 927101/4.
- mk81.py now takes env MK81_PR (film R used in goal shape).
- Next: goals (0ebed: h0e/mk_goal_fix2.py <usda> h0e/goal_fixC <out>; 81aae: mk81 with MK81_PR), pool isaac_pack job like tri4 pkg (run_pkv2.sh) / L1 job.
- 23:5xZ FINDING: film particle_radius does NOT reach the Isaac bundle. usd_export._deformable_offsets: restOffset = min(max(5e-4,R), RSS_SOFT_REST_CAP_M=5e-4), then fitted down to 0.45 x gap to nearest soft piece (floor 0.1 mm); contactOffset = 2r + 1 mm.
  0ebed bag restOffsets (mm): staged R1.2 0.10 x6/0.14; r17 all 0.10; r20 0.10x4/0.50x3; c16r15 0.45-0.50; tri4 fix 0.10-0.50; fix2 0.10-0.38. 81aae packing_pouch staged already 0.5/2.0 (cap) -> R1.6/2.0 is a no-op by construction.
  r17/r20 usda differ from each other only by convex-hull ordering + offsets of bags 5-7.
- Posted 4_tri5_t0dr (ring drop 5 mm on pile: R20 rings 1(0.1)/5(0.5), C16R15 rings 1/3/5, F2 rings 1/4/7; tkd2 trace). Builder bin/mkdrop.py, jobs/t0dr.
- Killed 81r20 export (PID 927107); 81r16 export finishing (bg check).
- 81r16 export confirms packing_pouch 0.5/2.0 mm (= staged). No Isaac test for 81aae. Waiting t0dr (claimed), t0pk (queued).
- 00:1xZ t0dr DONE (out /tmp/tri5/out/t0dr): rings drop 20-35 mm into the 7-bag pile, but the pile itself compresses (bags 5-7 sink 10-27 mm), so as-built film z can't say through-vs-on. F2 (20x25) rings end below every as-built film layer.
  -> posted 4_tri5_t0dr2 (same + S0 staged; tkd3 = tkd2 + final film points dumped to res/<s>/end_pts/*.npy). Analysis: bin/under.py (adapt to end_pts). t0pk queued.
