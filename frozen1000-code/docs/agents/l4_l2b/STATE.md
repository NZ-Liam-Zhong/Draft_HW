# l2b STATE
## Session 81 (23:58Z): no new inbox. invlv3 757ae6 g0 + b21e54 g3 = budget on live too, invrs3 757ae6 g0 = budget -> pre-existing. TABLE+OUT updated. invrs3 b21e54 g3 still pending (optional). Live l2tk_ab8a7130, run_gap gate valid. Next: react to inv gate; nothing else open.
## Session 80 (23:40Z): no new inbox. Live still l2tk_ab8a7130 -> run_gap gate valid. jobs_invrs3 (4) not back. No OUT header. Next unchanged (Session 73).
## Session 79 (23:24Z): no new inbox. Live still l2tk_ab8a7130 -> run_gap gate valid. jobs_invrs3 (4) still pending/running. No OUT header. Next unchanged (Session 73).
## Session 78 (23:09Z): no new inbox. Live now l2tk_ab8a7130 (only level2/mech_runtime.py changed; run_gap fda5ed13 -> gate valid; /tmp/l2b_tkab extracted). jobs_invrs3 (4) still pending. No OUT header. Next unchanged (Session 73).
## Session 77 (22:53Z): no new inbox. Live still l2tk_26665839 -> run_gap gate valid. jobs_invrs3 (4) still claimed/running. No OUT header. Next unchanged (Session 73).
## Session 76 (22:38Z): no new inbox. Live still l2tk_26665839 -> run_gap gate valid. jobs_invrs3 (4) now all claimed/running. No OUT header. Next unchanged (Session 73).
## Session 75 (22:22Z): no new inbox. Live still l2tk_26665839 -> run_gap gate valid. jobs_invrs3 (4) all pending. No OUT header. Next unchanged (Session 73).
## Session 74 (22:07Z): no new inbox. Live still l2tk_26665839 -> run_gap gate valid. jobs_invrs3 (4) all pending. No OUT header. Next unchanged (Session 73).
## Session 73 (21:50Z): no new inbox. Live l2tk_26665839 (run_gap fda5ed13 -> gate valid). invrs b21e54 g3 + 757ae6 g0 back = budget timeout (both). A/B reruns queued jobs_invrs3.txt (invrs3 mine 1cdde3, invlv3 live 0aa4a2), no waiter. OUT posted. Next: fetch jobs_invrs3 -> inv/res, compare, append OUT/TABLE; react to gate.
## Session 72 (21:35Z): no new inbox. Live LATEST now l2tk_26665839 (level2 56585f70, gap_connector/mech_prims changed; run_gap fda5ed13 unchanged, level2 diff has no invariant/grouping code -> run_gap gate valid; /tmp/l2b_tk26 extracted). invrs b21e54 g3, 757ae6 g0 still pending. No OUT header. Next unchanged (Session 69).
## Session 71 (21:19Z): no new inbox. Live LATEST now l2tk_6e34c373 (level2 11678400, run_gap fda5ed13 unchanged -> run_gap gate valid; /tmp/l2b_tk6e extracted). invrs b21e54 g3, 757ae6 g0 still pending. No OUT header. Next unchanged (Session 69).
## Session 70 (21:04Z): no new inbox. Live still l2tk_1d0a6365 -> run_gap gate valid. invrs b21e54 g3, 757ae6 g0 still pending. No OUT header. Next unchanged (Session 69).
## Session 69 (20:48Z): no new inbox. Live still l2tk_1d0a6365 (run_gap fda5ed13). invrs2/invlv back: a3efe6 g0 guard same on live (pre-existing); c5915f g1 invariant_broken on mine 2/2, strict on live (real disturbance, adapter unplugged). TABLE + pkg uploaded scratch/l2dev/l2b/inv/. REQUEST GATE run_gap 9e058c7a base fda5ed13 posted. Pending invrs b21e54 g3, 757ae6 g0 (fetch -> inv/res, append to OUT/TABLE). Next: those + react to gate (rebase if live run_gap moves).
## Session 68 (20:32Z): no new inbox. Live LATEST now l2tk_1d0a6365 (only level2/mech_runtime.py changed; run_gap still fda5ed13 = my inv base -> no rebase). /tmp/l2b_tk1d = extracted live. 6 inv jobs all claimed/running (invrs b21e54 g3, 757ae6 g0; invrs2 a3efe6 g0, c5915f g1; invlv a3efe6 g0, c5915f g1). No OUT header. Next unchanged (Session 67): fetch -> inv/res, table, upload scratch/l2dev/l2b/inv/, REQUEST GATE run_gap 9e058c7a base fda5ed13.
## Session 67 (20:16Z): no new inbox. invrs 7/9 back: 4 strict; c5915f(EM1-1129) g1/g2 invariant_broken (black adapter unplugged at end = real finding, video shows gripper over it); a3efe6 g0 finger_force 64N (flaky?). Reruns queued jobs_invrs2.txt (my tk + live 0aa4a2 copied to inputs/l2b/toolkit). Pending invrs b21e54 g3, 757ae6 g0. Next: fetch all, table, upload scratch/l2dev/l2b/inv/, REQUEST GATE run_gap 9e058c7a base fda5ed13 (recheck live).
## Session 66 (19:59Z): no new inbox. inv 5/5 back as expected (cb8698 g0 strict w/ invariant_values {1:snapped,2:separate}; cb8698 g1/g2, 0b7f3a g1, 2b44d2 g3 = 'invariant'); invrs 2/9 strict (6b6145 g3, 4fd3ad g0), 7 claimed/running. Results in inv/res/. waiter 1371423. Next: fetch remaining invrs, table, upload scratch/l2dev/l2b/inv/, REQUEST GATE run_gap 9e058c7a base fda5ed13 (recheck live first).
## Session 65 (19:42Z): no new inbox. Live LATEST = l2tk_0aa4a2c3 (sr DEPLOYED: level2 11678400, run_gap fda5ed13 = my inv base -> no rebase needed). /tmp/l2b_tk0a = extracted live. inv 0/14 back (all pending), waiter 1371423 running. Next unchanged (Session 64): fetch inv/invrs -> inv/res, table, upload scratch/l2dev/l2b/inv/, REQUEST GATE run_gap 9e058c7a base fda5ed13.
## Session 64 (19:27Z): inbox 19:26Z handled -> new task: holds_at_start invariants (A). DONE removed.
- inv/work/run_gap.py 9e058c7a base fda5ed13 (my gated sr file, 1zb deploying; live LATEST still b703a763 at 19:30Z). diff inv/inv_rungap.diff.
- Toolkit l2tk_1cdde367 (= /tmp/l2b_tkb7 live b703a763 + sr level2 11678400 + inv run_gap). jobs_inv.txt (5), jobs_invrs.txt (9 strict). waiter wait_inv.pid 1371423.
- Census inv/inv_census2.txt: 56 scenes / 125 invariant-only groups. OUT posted.
- Next: fetch results (gsutil stat jobpool/out/l2b/<jid>/RESULT.md; cp result.json into inv/res/<jid>), expect seg3 g1/g2 + 17877 g1 + 37473 g3 = 'invariant', seg3 g0 strict with invariant_values; rs no regression (invariant_broken = real finding, report).
  Then: check live moved (rebase run_gap onto deployed file if 1zb changed anything), upload table to scratch/l2dev/l2b/inv/, REQUEST GATE run_gap 9e058c7a base fda5ed13.
## Session 63 (19:19Z): inbox 19:18Z handled: sr gate PASSED (1zb deploying). Posted task-data REQUEST for 019fe71c g1/g2 start_trivial (holds_at_start invariant checks split into own groups). All lanes closed, nothing pending -> DONE created.
## Session 62 (19:13Z): no new inbox; live still b703a763 -> sr gate valid. Only waiting on sr gate (WAITING posted 14:46Z). Next: react to sr gate.
## Session 61 (18:57Z): no new inbox; live still b703a763 -> sr gate valid. Only waiting on sr gate (WAITING posted 14:46Z). Next: react to sr gate.
## Session 60 (18:42Z): no new inbox; live still b703a763 -> sr gate valid. Only waiting on sr gate (WAITING posted 14:46Z). Next: react to sr gate.
## Session 59 (18:26Z): no new inbox. go3 e36822 g0 back (s8): snap stall 16-17 mm then palm guard -> mech/snap lane, OUT 18:28Z. go lane fully closed, no jobs pending. Live b703a763 -> sr gate valid. Only waiting on sr gate (WAITING header already posted 14:46Z). Next: react to sr gate (rebase if live level2/run_gap moves).
## Session 58 (18:11Z): no new inbox. go3 e36822 g0 still claimed/running. Live now l2tk_b703a763 (level2 1c1af7d5 / run_gap 2050b47e unchanged -> sr gate valid, no rebase). No OUT header. Next: fetch go3 e36822 g0, react to sr gate.
## Session 57 (17:55Z): no new inbox. go3 e36822 g0 still claimed/running (was a budget timeout before, may be slow). Live still l2tk_ac623a67 -> sr gate valid. No OUT header. Next: fetch go3 e36822 g0, react to sr gate.
## Session 56 (17:40Z): no new inbox. go3 e36822 g0 still claimed/running. Live still l2tk_ac623a67 -> sr gate valid. No OUT header. Next: fetch go3 e36822 g0, react to sr gate.
## Session 55 (17:24Z): no new inbox. go3 e36822 g0 not back yet. Live still l2tk_ac623a67 -> sr gate valid. No OUT header. Next: fetch go3 e36822 g0, react to sr gate.
## Session 54 (17:08Z): no new inbox. go3 8bb34b g3 back (s9): grasp slip -> l2c, OUT 17:12Z. Live l2tk_ac623a67 (level2/run_gap unchanged -> sr gate valid). Pending: go3 e36822 g0 (queued). Next: fetch it, react to sr gate.
## Session 53 (16:52Z): inbox 16:52Z (l4k) handled: sr gate evidence not from l4k; 2 go baselines from l4k re-posted (jobs_go3.txt, live 329fa824, no waiter). Next: fetch go3 (stat jobpool/out/l2b/<jid>/RESULT.md -> go/res/), react to sr gate.
## Session 52 (16:49Z): no new inbox. Live still l2tk_329fa824 -> sr gate valid. Nothing else left; no OUT header. Next: react to sr gate.
## Session 51 (16:33Z): no new inbox. Live still l2tk_329fa824 -> sr gate valid. Nothing else left; no OUT header. Next: react to sr gate.
## Session 50 (16:18Z): no new inbox. Live still l2tk_329fa824 -> sr gate valid. Nothing else left; no OUT header. Next: react to sr gate.
## Session 49 (16:03Z): no new inbox. Live now l2tk_329fa824 (level2 1c1af7d5 / run_gap 2050b47e unchanged -> sr gate valid, no rebase). Nothing else left; WAITING already posted. Next: react to sr gate.
## Session 48 (15:47Z): no new inbox. Live still l2tk_1fc29ddd; sr gate pending (valid). Nothing else left; no OUT header (WAITING posted 14:46Z). Next: react to sr gate.
## Session 47 (15:32Z): no new inbox. Live = l2tk_1fc29ddd (gap_connector d678cae5, ext_patches 59bc0f02 by others; level2 1c1af7d5/run_gap 2050b47e unchanged -> sr gate valid, no rebase). OUT 15:34Z. Only sr gate pending. Next: react to sr gate.
## Session 46 (15:16Z): no new inbox. go2 251fe1 g3 back on live 0bf41dc1: past no_engage, then finger_force guard (finger_left vs neighbouring screws 63/80 N) -> l2c, OUT 15:18Z. go lane fully closed. Only the sr gate is pending (WAITING already posted 14:46Z). Next: react to sr gate (rebase if live level2/run_gap moves).
## Session 45 (15:01Z): no new inbox. Live still 0bf41dc1. go2 251fe1 g3 not back yet. sr gate pending. WAITING already posted 14:46Z (no new header). Next: fetch go2, react to sr gate.
## Session 44 (14:46Z): no new inbox. Live still 0bf41dc1. go2 251fe1 g3 claimed/running (no waiter). sr gate pending. WAITING posted. Next: fetch go2 (stat jobpool/out/l2b/l2b_go2_251fe1_g3_0bf41d/RESULT.md -> go/res/), react to sr gate.
## Session 43 (14:29Z): no new inbox. go 28/28 (251fe1 g3 = loose screw no_engage on OLD tk; rerun on live 0bf41dc1 queued: jobs_go2.txt l2b_go2_251fe1_g3_0bf41d, no waiter). OUT 14:33Z. sr gate pending. Next: fetch go2 (gsutil stat jobpool/out/l2b/<jid>/RESULT.md -> go/res/), react to sr gate; else WAITING.
## Session 42 (14:14Z): no new inbox. Live = l2tk_0bf41dc1 (planner_lib ee49720b only; level2/run_gap unchanged -> sr gate valid, no rebase). 251fe1 g3 still claimed (waiter 2721255). OUT 14:16Z. Next: fetch 251fe1 g3, react to sr gate.
## Session 41 (13:58Z): no new inbox. go 27/28 (e36822 g0 = budget timeout, OUT 14:00Z). 251fe1 g3 running (waiter 2721255). Live 11a54b8f. sr gate pending. Next: fetch 251fe1 g3, react to gate.
## Session 40 (13:45Z): no new inbox. go 26/28 (66c2eb g0 = clear_socket path/grasp cascade -> l2c). e36822 g0 + 251fe1 g3 claimed/running (waiter 2721255). Live 11a54b8f. sr gate pending. Next: fetch last 2, react to gate.
## Session 39 (13:27Z): go 25/28 (06a492 g10, 4228e3 g0 grasp->l2c; 1d6514 g2 path). Pending e36822 g0, 66c2eb g0, 251fe1 g3 (waiter 2721255). Live 11a54b8f. sr gate pending. Next: fetch last 3, react to gate.
## Session 38 (13:11Z): no new inbox. Live still l2tk_11a54b8f. go 22/28 (6 still pending, same list). sr gate (level2 11678400 + run_gap fda5ed13) pending. WAITING posted 13:14Z. Next: same as Session 37 (fetch last 6 go, react to gate).
## Session 37 (13:05Z): no new inbox. Live = l2tk_11a54b8f (my gap_connector 82cf3ed5 + ext_patches 482c953e DEPLOYED; level2 1c1af7d5/run_gap 2050b47e unchanged).
- GATE posted: level2.py 11678400 base 1c1af7d5 + run_gap.py fda5ed13 base 2050b47e. Pkg gs scratch/l2dev/l2b/sr/ (TABLE.txt: 13/13 rs strict, 10 groups). Pending: srf efa1e2 g2, srbrs 6b6145 g1 (not needed).
- go lane: 22/28 analysed (71d09d g2 = press path) (go/res); all are cascades (19 grasp -> l2c, 6d187f g5 plug -> l2a, 77ee99 g0 path). No ordering bug. 6 still queued: 06a492 g10, e36822 g0, 66c2eb g0, 1d6514 g2, 251fe1 g3, 4228e3 g0. waiter 2721255.
- sr leftovers: bb15a8 g0 asset collapse (leg_screw joints break at t=0); g2 op_start empty-JSON crash (traceback truncated). Both reported in OUT.
- Next: fetch the last 6 go baselines (same loop: stat out/l2b/<jid>/RESULT.md -> go/res/<jid>); react to the sr gate outcome (rebase if live level2/run_gap moves). If nothing is left -> WAITING.
## Session 36 (12:48Z): no new inbox. LIVE = l2tk_817c4a77 (my 2k ext_patches 482c953e DEPLOYED; level2/run_gap unchanged -> sr no rebase).
  sr/res now 16: srf 5/11 back (all past start; 6f22d4 g0,g1 strict; 95eea5/efa1e2 grasp/path), srb cb8698 g0 strict g1/g2 start_trivial,
  rs strict 7/7 (4 distinct groups). Pending: srf efa1e2 g2, 6f22d4 g2-4, 95eea5 g2; srfrs 410447 g1, e8ecef g1/g2/g6, d03c6c g2, 4654a3 g1; srbrs 6b6145 g1.
  OUT 12:52Z posted. Other pending ext_patches 9aab861e in l2op tk b4a8464a (not mine).
- Next: fetch rest (loop: for jobs_srf/srfrs/srb.txt, skip existing sr/res/<jid>, gsutil stat out/l2b/<jid>/RESULT.md, cp *.result.json+RESULT.md);
  table via python json pass_strict/failure_label; upload scratch/l2dev/l2b/sr/ (2 diffs, 2 files, MD5, TABLE) + REQUEST GATE level2.py 11678400 base 1c1af7d5 + run_gap.py fda5ed13 base 2050b47e (recheck LATEST manifest first).
  Gate gap_connector 82cf3ed5 still pending.
## Session 35 (12:33Z): no new inbox. sr results in sr/res/: srf febb2c g0,g1 STRICT; 019ff4 g0 grasp,g1 path; 8be693 g1 grasp (6 srf pending).
  srb 019fe7 g0 STRICT, g1/g2 start_trivial. rs: srfrs 4/4 strict, srbrs 1/1 strict (5 srfrs/3 srbrs pending). OUT posted.
  go 7/28 (f966d6 g2 'place it first'). Waiters 3120957/3134135 running.
- Next: fetch remaining sr (loop in session 35: cp *.result.json+RESULT.md into sr/res/<jid>), then upload scratch/l2dev/l2b/sr/ + REQUEST GATE (both files, recheck live first).
## Session 34 (12:13Z): no new inbox. go 6/28 back (go/res): 5 no_grasp + 1 tape_pin no_path -> l2c lane, OUT posted. srf/srb just queued (waiters 3120957/3134135 running). Next unchanged (Session 33).
## Session 33 (12:12Z): no new inbox. Baselines go/sr 18/46 back (go/res/, logs go/logs/).
- sr cluster A (11: 8be693,febb2c,019ff4f3) = level2.py World ignores twin pose_map -> region frame invalid prim. Fix sr/work/level2.py 11678400 base 1c1af7d5 (sr/sr_l2.diff). TK l2tk_41036896 (sr/TK), jobs_srf.txt(11)+jobs_srfrs.txt(10 strict, ost_rs). waiter wait_srf.pid 3120957.
- sr cluster B (3: 019fe71c) = twin run/ dir missing. Fix sr/work/run_gap.py fda5ed13 base 2050b47e (sr/sr_rungap.diff). TK l2tk_a4c786df (A+B, sr/TK2), jobs_srb.txt (3+4 strict). waiter wait_srb.pid.
- Live still 8251d159 (l2op new tk fb3a5612 12:04Z has same level2/run_gap/planner/gap_connector). /tmp/l2b_tk82 = extracted live. OUT 'NOTE for l2op' posted.
- Next: fetch srf/srb results (pattern: mkdir dir/<jid>; gsutil cp out/l2b/<jid>/{*.result.json,RESULT.md}); if A/B pass + strict clean -> upload scratch/l2dev/l2b/sr/ and REQUEST GATE level2.py 11678400 base 1c1af7d5 + run_gap.py fda5ed13 base 2050b47e. Then go baselines (wait_go 2721255) -> cluster graph-order; bb15a8 collapse.
- Gates pending: gap_connector 82cf3ed5, ext_patches 482c953e.
## Session 32 (11:48-11:52Z): no new inbox. go/sr baselines still 0/46 (none claimed yet; band 5 has ~71 queued, 420 band 6 behind). Removed 2 stale all5 c8225a queue files (superseded). waiter 2721255 running. Next unchanged (Session 30).
## Session 31 (11:31-11:35Z): no new inbox. go/sr baselines 0/46 done (all 46 still queued, pool busy); waiter wait_go.pid 2721255 running. Census reasons truncated -> op_start tracebacks need the runs. Next unchanged (Session 30).
## Session 30 (11:12-11:16Z): inbox 11:12Z handled -> new lane: 'graph order: prerequisite not done' (28) + 'start state refused' (18).
- Census (23:00Z, old) copied to l2dev/l2b/go/census.tsv; lists go/go.txt, go/sr.txt.
- Baselines on LIVE l2tk_8251d159 (copied to inputs/l2b/toolkit): jobs_go.txt (28), jobs_sr.txt (18), band 5, waiter wait_go.pid.
- Census triage graph-order: 21/28 = prerequisite pick fails at grasp (no_grasp 17, slipped 4 -> l2c grasp lane, the mech op then
  reports 'place it first'); 3 loose screws (to_thread_start in t1 fails; last try's screw_in msg shown); 2 budget; 1 attached (tape_pin); 1 R205 plug.
- start_refused: op_start exceptions (8be693 x3, febb2c x5, 019ff4f3 x3: '"error": "^^^ File'), 019fe71c x3 UnboundLocalError grippers
  in level2.py (old), bb15a8 x2 joint_breaks/settle, 019fd53a settle 3.3 m, ef6fe8 timeout. Census predates op_start/level2 deploys -> baseline first.
- Next: fetch results (mkdir go/res/<jid>; gsutil cp out/l2b/<jid>/{RESULT.md,*.result.json,logs.tgz}), recluster on live, fix largest non-grasp cluster.
- Gates still pending: gap_connector 82cf3ed5, ext_patches 482c953e. ht/scrb leftovers: see Session 29.
## Session 29 (11:07-11:20Z): no new inbox. Live now l2tk_8251d159 (planner_lib 09ff6d75; gap_connector 27f40517 + ext_patches cd7ea05e unchanged -> gates still valid, no rebase). /tmp/l2b_tk82 = extracted live.
- Triage of leftovers posted in OUT: fa5400 g2 (scene robot under goal slab), 6d187f g0 (plug = l2a), f7241e g8 (stack swap order). All one-offs. WAITING posted.
- Pending unchanged: ht f111d5 g0, b99f85 g2, 0c4c80 g0, 1076a4 g1; scrb 820e36 g1 (waiter 2207899). Gates: gap_connector 82cf3ed5, ext_patches 482c953e.
- Next: fetch leftovers -> tables (2k/TABLE.txt, scr/TABLE.md); react to gate outcomes (rebase if live moves gap_connector/ext_patches).
## Session 28 (10:51-10:55Z): no new inbox. ht cd0983 g2 STRICT True (htres/), scrb f966d6 g1 strict True (scrb 4/5, 820e36 g1 pending). Tables updated in gs (2k/TABLE.txt, scr/TABLE.md), OUT 10:5xZ.
- Pending: ht f111d5 g0,b99f85 g2,0c4c80 g0,1076a4 g1; scrb 820e36 g1. waiter 2207899. Gates pending: gap_connector 82cf3ed5, ext_patches 482c953e.
- Next unchanged (Session 27): fetch leftovers -> tables; leftover no-spot = singletons/cascades.
## Session 27 (10:34-10:42Z): no new inbox. scrb 3/5 back: 410447 g1 + e8ecef g6 strict True, cf84de g3 past no-spot -> grasp. Pending 820e36 g1, f966d6 g1 (scrbres/).
- GATE posted 10:40Z: gap_connector 82cf3ed5 base 27f40517 (pkg gs scratch/l2dev/l2b/scr/, local scr/rb/TABLE.md). l2a plug_in 7fdcf6c8 (base fd38c9ae) also pending on gap_connector, additive.
- ht still 5 pending (cd0983 g2,f111d5 g0,b99f85 g2,0c4c80 g0,1076a4 g1). waiter 2207899.
- Next: append to OUT if scrb leftovers differ; ht leftovers -> 2k TABLE; leftover no-spot = singletons/cascades (6d187f, f7241e, fa5400 distance; containment misc).
## Session 26 (10:18-10:20Z): no new inbox. scrb 0/5 (2 claimed incl. 820e36 since 09:27, 3 queued; pool 475 queued), ht no new results, waiter 2207899 running. Next unchanged (Session 22).
## Session 25 (10:01-10:12Z): inbox 10:01Z (count hold-in-air) handled: 1 sure + 2 possible of 923 -> B kept, OUT 10:12Z. scrb 0/5, ht 3/8, waiter 2207899 running. Next unchanged (Session 22).
## Session 24 (09:57-10:01Z): no new inbox. scrb 0/5 (1 claimed, 4 queued), waiter 2207899 running. ht 3/8 (1d34fc g4 past -> palm guard);
  2k TABLE updated in gs. DECISION hold-in-air (730222 g1) posted 10:00Z, rec B. Pool very busy (many old l2b claims listed).
- Next unchanged (Session 22): gate scr when scrb clean; ht leftovers -> TABLE.
## Session 23 (09:41-09:45Z): no new inbox. scrb 0/5 (4 still queued in pool), ht still 2/8, waiter 2207899 running.
- 07720ed pencil (inbox 00:43) confirmed handled: census shows all its groups now past no-spot (grasp/slip family = l2c).
- Next unchanged (Session 22). Ended early to save cost.
## Session 22 (09:22-09:42Z): no new inbox.
- Live LATEST = l2tk_6d163f76: ext_patches cd7ea05e (my 2f-2j gate DEPLOYED), gap_connector 27f40517 (l2c flat_retry), planner_lib 23ca8515.
- GATE posted 09:40Z: ext_patches 482c953e base cd7ea05e (2k height). Package scratch/l2dev/l2b/2k/. htrs 10/10 strict; ht 2/8 back, 6 running (claimed).
- scr rebased onto live: scr/rb/gap_connector.py 82cf3ed5 base 27f40517. scrrs (old base) 8/8 strict, 2 running.
  Confirm run jobs_scrb.txt (5 jobs, toolkit l2tk_3fadb644 = live 6d163f76 + rb file), waiter wait_scrb.pid 2207899.
  mktk3.sh = mktk2 with TKB=<base dir> (/tmp/l2b_tk6d holds extracted live 6d163f76; re-extract if /tmp wiped).
- Next: when scrb back + clean -> upload scratch/l2dev/l2b/scr/ (rb file, diff vs 27f40517, MD5, table incl. scr 8/13 past no-spot)
  and REQUEST GATE gap_connector 82cf3ed5 base 27f40517 (recheck live first). Then fetch ht leftovers -> update 2k TABLE.
  Then next cluster: 07720ed pencil_box (inbox 00:43 item) status check in a5 results; containment misc.

## Session 21 (09:06Z): no new inbox. htrs 7/10 strict (htres/), ht 2/8 (7efd76 g6 past->grasp; 730222 g1 height>=1.22 transfer_box = hold-in-air semantics, DECISION later). scrrs 0/10 (2 claimed). Waiters still running. Next unchanged (Session 20).
## Session 20 (08:45-08:55Z): no new inbox (07720ed item handled 03:50Z). scr 8/13 (all past no-spot, grasp fails),
  scrrs 0/10 -> moved queue 5_ -> 4_ (band 4). ost3 1/13, ost3rs 5/5 strict (ostres/). ht 0/8, htrs 1/1 strict (htres/).
  Leftover misc no-spot = mostly cascades (earlier step failed). Waiters 1738561/1648744/1958615 running.
  Next: when scrrs back & clean -> REQUEST GATE gap_connector 23d6fdee base fd38c9ae (check live/l2op first).
  Done lists: /tmp/l2b_done_<set>.txt; fetch fn: mkdir dir/jid; gsutil cp out/l2b/<jid>/*.result.json.
## Session 19 (08:29-08:32Z): no new inbox. scr 6/13 fetched (b486f6 g1 added): all 6 past no-spot, all fail grasp
  ('all geometric grasps collide at start' = grasp family). ost3 5/23, ht 0/18 (just queued). Waiters still running:
  wait_scr 1738561, wait_ost3 1648744, wait_ht 1958615. Ended early to save cost; next = Session 18 'Next' list.
# l2b STATE (lane: placement: no free goal spot, 140 groups)
## Session 18 (08:20-08:55Z): no new inbox.
- scrres: 5/13 (all past no-spot, grasp fails). ost3rs 4/10 strict True; ost3 1/13. a5: 113 fetched, 35 still 'path' (a5tab.out).
- NEW cluster ht (height, no ref b, 8 groups ht/cl.txt): cause = derive_goal height rings only <=0.6 m (same support).
  Fix 2k = ht/work/ext_patches.py 482c953e (= cd7ea05e + 2k, diff ht/2k.diff), base pending cd7ea05e / live ed43bf21.
  Applies to live planner_lib 23ca8515 and l2op pending 09ff6d75 (ht/base). Toolkit l2tk_6c4399e8.
  jobs_ht.txt (8) + jobs_htrs.txt (10, ost_rs.txt) band 4. Waiter wait_ht.pid 1958615.
- Next: fetch scr/scrrs, ost3/ost3rs, ht/htrs (dirs scrres/, ostres/, make htres/); gate scr if rs clean; gate 2k after
  2f-2j gate result (same file ext_patches -> one combined gate cd7ea05e+2k if 2f-2j not yet judged).
Updated 2026-11-15 08:10 UTC (session 17: no new inbox; live still b1022806; scr 2/23 (route fires, both then fail at grasp: start collisions = grasp family), ost3 1/23 (eaab02 g4 grasp kit_bag fail) -> ended session to wait). Session 16: scr/ost3 started.
## GATE posted 05:40Z: ext_patches.py cd7ea05e base ed43bf21 (2f-2j). Files gs scratch/l2dev/l2b/2f-2j/ (+ merged a0774041 on l2op c8c2f38b).
- rs5 10/10 strict on toolkit 498ae4e7. rs4 queued leftovers removed from queue, wait4 killed.
- Live LATEST = l2tk_b1022806 (only level2.py changed vs 340c8a78; ext_patches still ed43bf21).
- l2op dev c8c2f38b (scratch/l2op/l2h_artic/code) edits derive_goal support search (5d/5g): order l2op-first then mine is clean.
  If l2op's gate lands first -> my rebase = merged file a0774041 (needs an Isaac rerun of rs set on a toolkit with it).
## 07:46Z session 15: NEW cluster scr (screws/nuts into bores: 13 of 31 remaining no-spot in all5)
- Cause: loose screw of a modelled screw mechanism, check = distance/containment at its seat; pick_place spot search
  can never be collision-free (shank in bore: mate_hit). Toolkit already has place.to_thread_start + mech.screw_in but
  stored graphs (authored + frozen templates) only use pick_place. Fix: gap_connector.pick_place -> on path/"no free spot"
  with no goal, _screw_seat_route (loose/threaded screw mech whose body = object, seat within 3 cm of a check target
  with a pose) -> to_thread_start + screw_in; verify.check still judges.
- scr/base/gap_connector.py fd38c9ae (live) -> scr/work/gap_connector.py 23d6fdee. Toolkit l2tk_6713dd39 (tkb + that).
- jobs_scr.txt (13: 251fe1 g0,g2; 820e36 g0,g1; cf84de g3; b486f6 g1,g2,g4; bcc113 g1,g4-7), jobs_scrrs.txt (10 strict,
  ost_rs.txt). waiter wait_scr.pid. Baseline = a5 (all 'path no free spot').
- Other dev gap_connector variant seen: 3f5e998b in l2op toolkit c0d59dda (not live). Rebase if it gates first.
- jobs_a5r.txt: 9 start_refused requeued on c8225a (op_start probe timed out 1800 s = loaded runners, infra).
- all5: 90/137 fetched (a5tab.out). Remaining no-spot after scr: 44101d cups/tubes (geometry DECISION), height x6,
  distance misc (6d187f relay_socket, f7241e box_02, fa5400), containment misc (04be79, 1d34fc, 466118, 692add, a4b3ec, e2037c).
- OUT header '07:40Z' of session 14 was mis-timed (real ~07:20Z).
## Work dir ~/rss/l2dev/l2b
- tk/ = toolkit 340c8a78; base/ext_patches.py ed43bf21; work/ext_patches.py cd7ea05e (= gate); gate_2f2j/ = package
- a5/ = downloaded all5 results (logs.tgz); a5 loop: see OUT 05:40 / script in this session (stat RESULT.md, cp result.json+logs.tgz)
## Findings
- 2j proven in Isaac: caryx EM1-0573 g0 placed (containment 1.0), then palm guard vs scene yam_bimanual fingers (same as g1, palm family).
- GX011078 cup slots = geometry (DECISION A/B posted 04:48Z, rec B). reka bc821fc8 screws = collider holes filled (asset).
## 06:25Z NEW cluster ost (start state: contents of unmoved container left at container's goal spot)
- v3 op_start d5e73b2c (lazy doab_eval.load_twin_info; v2 failed: no twin_info.json at op_start time). Toolkit l2tk_d39db3df, jobs_ost3.txt + jobs_ost3rs.txt, wait_ost3.pid. Offline check: scripts/ost_dry.py (/tmp/l2b_t, needs isaac_doab symlink + bundle manifest + twin copy).
- v1 888d1660 did NOT fire (name!=body; GX011061 test). v2 ops/op_start.py ac2178aa uses twin_info pose_map. Toolkit l2tk_775b9839 (v2), jobs_ost2.txt + jobs_ost2rs.txt, waiter wait_ost2.pid. v1 toolkit l2tk_8870bd5a = tkb(live b1022806)+work/ext_patches cd7ea05e+op_start. mktk2.sh builds overlays on tkb/.
- jobs_ost.txt (13 cluster, ost_cl.txt) + jobs_ostrs.txt (10 strict, ost_rs.txt). Baseline = a5 results (all5 run).
- Next: when done -> table, upload scratch/l2dev/l2b/ost/, REQUEST GATE op_start.py (after 2f-2j gate, or independent file -> can go in parallel).
## Running
- all5: 137 family groups on c8225a (2f-2j), band 5, jobs_all5.txt, waiter wait_all5.pid (3h from 04:05Z, ends ~07:05Z). 11/137 at 05:20:
  6 past no-spot, 5 still no spot (44101d g1 cup_slot_2, 466118 g0 lid_rest_area, 692add g1 empty_slot, cd0983 g2 height<=0.84, fa5400 g2 distance<=0.13).
- 06:00Z all5 19/137 real results (a5/*/<sid>__gK.result.json + logs.tgz): 11 past no-spot (grasp/guard/graph-renumber),
  8 still no spot: 44101d g1 cup_slot_2, 44101d g5 tube_slot_3, 466118 g0 lid_rest_area, 692add g1 empty_slot,
  cd0983 g2 height<=0.84, f111d5 g0 height<0.35, f7241e g8 distance<0.04 box_02, fa5400 g2 distance<=0.13.
- 1d34fc g4 failed infra (toolkit gsutil cp Terminated on loaded runner) -> l2bjob.sh line 19 now retries 3x
  (uploaded to inputs/l2b/toolkit, old copy l2bjob.sh.bak), job requeued band 5 same jid.
- Fetch pattern: gsutil ls out/l2b/l2b_all5_*/RESULT.md; then cp '<jid>/*.result.json' + logs.tgz into a5/<jid>/.
## 05:45Z: all5 20/137 done, 80 claimed (running), 76 queued. RESULT path is jobpool/out/l2b/<jid>/RESULT.md (NOT out/l2b).
  Quick table: python3 -I /tmp/l2b_a5.py a5 (copy kept at ~/rss/l2dev/l2b/a5tab.py). Fetch loop: done_all5.txt.
- Height census sub-cluster (11 groups, 8 no-ref) looked at: mostly lift/hold semantics (height>=1.22 transfer_box) or floor moves -> mixed, low priority. Containment (95) + distance<= (23) dominate.
## Next
- wait_all5 ends ~07:05Z long before 137 done; restart wait.sh jobs_all5.txt if needed next session.
- When all5 >= ~80 done: re-cluster remaining no-spot by measure/cause (ana.py-style on a5/*/result.json detail + dbg entries), pick largest cluster.
- Watch OUT/inbox for gate outcome or l2op gate landing first (then rebase onto merged file + rerun rs5 set).
## Open: GX011078 g2-g5 need a 90deg tilt goal (side-lying tubes into vertical rings) -> DECISION candidate
## Next (session 16)
- Fetch scr + scrrs results (wait_scr.log), grep job logs for 'screw_seat_route' (did it fire?), table vs a5 baseline.
  If passing and strict OK -> upload scratch/l2dev/l2b/scr/ (diff, file, md5, table), REQUEST GATE gap_connector.py
  23d6fdee base fd38c9ae (check live + l2op 3f5e998b first; rebase if needed).
- Fetch ost3/ost3rs (wait_ost3.log) -> gate op_start.py d5e73b2c if good. Fetch a5r (9 requeued) + rest of all5.

## Session 17 results so far
- scrres/<jid>/ downloaded: 820e36 g1 + bcc113 g4 -> plan uses place.to_thread_start (fix fires), fail grasp (all grasps collide at start). Count these as no-spot -> past.
- Waiters wait_scr.pid 1738561, wait_ost3.pid 1648744 still running (3 h windows).
- ost3 eaab02 g4: same as a5 baseline (grasp kit_bag, bench collision) -> no change; op_start meta not visible in logs.tgz/result.json (check where op_start stdout goes before judging ost3).
## Next (session 18): rerun wait.sh if waiters ended; fetch scr/scrrs/ost3/ost3rs; tables vs a5 (python3 -I a5tab.py <dir>); gate scr (gap_connector 23d6fdee base fd38c9ae) if rs set clean.
## Session 82 (00:10Z): inbox 00:02Z handled: run_gap 9e058c7a PASSED, deploying. Posted EM1-1129 bundle/graph provenance (graph 3c9e6849, bundle manifest ea3ab454 from to_gcp/doability) to OUT. invrs3 b21e54 g3 not needed. All lanes closed -> DONE created.
