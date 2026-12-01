# l2a STATE (palm guard lane: pick-place + bag insert)
Updated 2026-11-15 06:35 UTC
## Done
- Census read: 157 palm-guard groups in my lane (mine.tsv in ~/rss/l2dev/l2a). Clusters by what the palm touched:
  robot_links 35 (scene's recorded robot arms), objects 34, palm_contact_short 27, no_grasp 20, touched_other 16, no_path 14, static 4.
- Cluster 1 "overhead robot arm" (32 groups /root/Robots/{left,right}_arm): root cause in level2/planner_lib.py
  A) free_gripper_to: when no clear height, fell back to Hs[-1] and descended blind through the arm (14 groups)
  B) _release: blind 12 cm rise after placing under the arm (9 groups)
  C) plan_transit: RRT only after >=6 cm vertical lift (part under a wrist) -> no_path
- Fix: work/planner_lib.py md5 5228fc81 (base live 23ca8515, toolkit 340c8a78). Diff ~/rss/l2dev/l2a/palm_overhead.diff
  Test toolkit l2tk_08d6e3e3273068246fe90192c2cf76bb.tgz in jobpool/inputs/l2a/toolkit/ (+ base 340c8a copy, l2a_job.sh = l2op l2job.sh with own paths, publish off)
## Running (pool, prio 6): 27 jobs queued 23:19 UTC: oh1 (14 cluster, patched), ctl1 (10 strict controls, patched), base1 (3 baseline repro)
  lists: runs_cluster1.txt runs_ctrl1.txt ; results: scripts/collect.sh
- 23:35 diag1: 6 jobs, diag toolkit l2tk_2db980cce4432ecb087666a261479edc (= patched + DIAG log lines after the 3 cm lift:
  tilt, gravity lever/torque about jaw axis, palm gap). Groups: GX011319_8c56:1 GX011319_49df:1 GX011079:2 GX011416:1 EM1-0697:1 GX011520:3
  Hypothesis cluster 2 "palm touches the HELD object" (~10 groups): object pivots in the grasp at lift (COM lever) into the palm.
  At 23:36 none of my 33 jobs claimed yet (101 other jobs queued ahead).
- 23:21 check: pool has 132 queued (33 mine, none claimed), 206 claimed. Ended session to wait.
- 23:58 bag1: 5 jobs, toolkit l2tk_3d7456cbd5700f70046749cadbb93dbf (= 340c8a + work/gap_connector.py md5 21819492, base fd38c9ae).
  Fix: bag lip strip choice by palm clearance (diff bag_lip.diff). Groups 0953 g3,g4; 39fc g2,g9; GX011440 g0.
- 23:58 queue starved: 504 queued, prio 4/5 film flood; 0 of my 38 jobs claimed. REQUEST in OUT.md for prio bump (waiting on coordinator).
## Other findings (not yet worked)
- (DONE->bag1) bag lip pinch palm hits (gap_connector.bag_open_insert, l2op file): blind descent to the strip / lift; strips near bin walls
  (0953 g3, e0c9 g3, GX011440 g0). Small (~3-4). Option: pick a strip whose palm pose+descent is clear (P._clear palm_only).
- many "objects" palm cases are furniture screw_out (l2op lane) -> skip.
## Next
- collect bag1 too; if bag cases pass + controls pass, upload bag_lip.diff + work/gap_connector.py to scratch/l2dev/l2a/bag_lip/ and REQUEST GATE (bag controls: reuse ctl1 list, gap_connector only affects bag_open_insert).
- next session: ~/rss/l2dev/l2a/scripts/collect.sh (oh1/ctl1/base1/diag1 results). If cluster improves and ctl1 all strict:
  upload palm_overhead.diff + work/planner_lib.py + md5 + table to gs://rss-frozen1000-sync/scratch/l2dev/l2a/palm_overhead/,
  check LATEST toolkit (rebase if planner_lib moved from 23ca8515), then REQUEST GATE in OUT.md.
- diag1 -> design cluster 2 fix (grasp choice vs COM lever / palm gap), test via pool.
## Inbox handled: 23:20Z toolkit pinning -> checked l2a_job.sh: already carries own tarball, no live-md5 refusal; noted in OUT.md 23:24.
- 23:24 check: still 33 mine queued, 0 claimed/done. Session ended to wait.
- 23:38 check: pool queue 217 (33 mine), 0 of mine claimed/done. Latest l2op toolkit still 340c8a78 (22:46), so no rebase needed. Session ended to wait.
- 00:05 inbox 00:02Z priority bands HANDLED: re-banded all my queued jobs (cat->edit header->rm old->cp new; skip if claimed):
  oh1(14, two batches 10+4) ctl1(10) diag1(6) bag1(5) -> prio 4; base1(3 baseline repro) -> prio 5. queue.sh now defaults PRIO=4 (env PRIO overrides).
- 00:15 re-band verified: 38/38 moved, none double. Within minutes runners claimed bag1 (5) + ctl1 (5+) at prio 4; 26 at 4 + 3 at 5 still queued.
  Next session: run scripts/collect.sh (check that it globs the 4_/5_ names, not 6_), then the gate steps above for bag_lip and palm_overhead.
- 00:25 collect.sh fixed (trailing-slash bug made every job show PENDING). 7 done, all strict (5 ctl1, 2 oh1 cluster: 04293b g1, 2d0b67 g12).
  All 35 prio-4 jobs claimed/running (~8 min each); base1 (3, prio 5) still queued.
- 00:50 results 21/38: oh1 12/12 done strict, ctl1 6/6 done strict. bag1 0953 g3 FAIL guard finger_closing_speed (strip switch NOT taken:
  outermost strip judged clear; t1 ring grasp all-collide, t2 pinch too fast) -> not caused by bag_lip; palm hit not reproduced.
  diag1 2ef0b8 g1, 6029ad g2: relaxed, palm on held object (roller_unit_1 / tea_white) -> analyze DIAG lines.
  Toolkit LATEST still 340c8a78 -> no rebase. Background poll b73v0nvzr waiting for >=35 results.
- 01:12 collect (res/collect_0112.txt): oh1 12 strict + 1 start_refused (EM1-0366 g0, op_start probe hang = infra); ctl1 8 strict + 1 FAIL
  833f6d g0 (job 477d2a) tag_socket_1 slipped (done/ strict 11-13 needed t1-t4+tmpl). base1 8a3fd8/f817d1 still palm-on-arm (fix confirmed).
  Queued 01:20 prio 4: oh2 (EM1-0366:0 + 833f6d:0 patched 08d6e3), base2 (833f6d:0 on 340c8a). Decide gate when these + ctl1 4f3aa9 g7, 8f13a9 g0 + oh1 b55038 g0 are done.
  If base2 also fails -> flaky, gate. If base2 strict and oh2 fails -> regression: inspect slip path (_escape_up after slip / _free_plan approach).
- bag1: lip-strip switch never fired (0953 g3: ring grasp all-collide then pinch closing speed; 0953 g4 ring grasp all-collide; 39fc g2 palm hit).
  39fc g2 real cause: bag_open_insert g0 (item gripper) BLIND move_to descent to item case centre (cc, gz+0.03) at t 11.4 -> palm on
  /root/Robots/right_arm/right_link_6/right_cam_col at t 12.5. Candidate fix #2 (l2op file!): collision-checked g0 descent / alternative item grasp pose.
  Pending bag1 722ffb g9, c22f60 g0. If switch never fires -> withdraw bag_lip.diff.
- cluster 2 (held object vs palm): tea_white grasped 10 cm off COM (tilt 13.7 deg, slips); retry centered grasp still palm-contacts during
  transit (6.1 s at 0.1 m/s) with 3.7 deg pre-tilt; roller_unit_1 side grasps lever 0.108 m torque 0.95 Nm. 4 diag jobs pending.

## 02:00 session
- base2 (833f6d g0 baseline 340c8a) STRICT; ctl1 patched FAIL slip. Both runs: t1 identical fail (3 slips); t2 differs (part pose after slips). 
  Looks marginal/flaky (6 g part). oh2_477d2a (patched rerun) claimed 01:15 by s7, pending. Gate palm_overhead when oh2 + ctl1 4f3aa9 g7, 8f13a9 g0 done
  (if oh2 strict -> gate; if fail -> inspect free_gripper_to straight-leg change on retry, res/r477p vs res/r477b logs).
- Stale-looking claims (00:04-00:17): bag1 722ffb g9, ctl1 4f3aa9 g7, 8f13a9 g0, diag1 16877b g1, b55038 g3, oh1 b55038 g0 (+690f84/cd304c lock leftovers, those are done).
- bag_lip WITHDRAWN (never fired). New: work/gap_connector.bagitem.py md5 b3f39302 (base fd38c9ae), diff bag_item.diff: centre-pinch descent swept
  (_sweep_clear + palm_only at pinch) else planner grasp. Toolkit l2tk_d7fcfae380f93779fbbbcace6f6a6713 (= 340c8a + bagitem; planner_lib base 23ca8515).
  Queued 02:00 prio 4: bi1 (9 bag cluster groups), bic1 (10 controls, runs_bic1.txt; 6 strict bag + 4 pick_place).
- Next: collect; gate palm_overhead; if bi1 improves w/o regressions -> upload bag_item to scratch/l2dev/l2a/bag_item/ + REQUEST GATE.
  Then cluster 2 (held object vs palm) from diag lines.
## 02:20
- ctl1 8f13a9 g0 (Video_1ddaa6de304d:0) FAIL palm (support_ring/tray_top t=240): patched rrt_low transit carried tray, slipped 4.8 cm, palm hit.
  Scan of all oh1/ctl1 logs: rrt_low used ONLY there, never in cluster -> branch C DROPPED.
  planner_lib v2 md5 a5ad9105 (v1 kept as work/planner_lib.v1.py), toolkit l2tk_d2a7426171c0d9a53316771c70e4c8fa (= 340c8a + v2).
  Queued oh3 (prio 4): 8f13a9 g0, 595c1f g10 (control), EM1-0379:0, EM1-0525:0, EM1-0573:1 (cluster).
  base3 (340c8a): 8f13a9 g0, 1cae9d g2 (GX011128:2 bag control that failed no_path "no Level 1 goal pose" on bagitem tk -> unrelated?).
- Gate palm_overhead with v2 once oh3 strict + oh2/4f3aa9 resolved.
## 03:05
- oh2 (833f6d g0 patched v1) FAIL slip again; deterministic divergence: t1 attempt-2 grasp yaw 201.4 (patched, 2 runs) vs 206.4 (base) ->
  patched retry motion moves the 6 g part differently. Suspect _escape_up (target_pos start / sideways escape) after failed close.
  v3 = v2 + log line on sideways escape: planner_lib md5 3d7d4113, toolkit l2tk_0cd176a5f7d410a8e1edd1c20e734cd6. Queued oh4 (833f6d:0 on v3), base4 (833f6d:0 on 340c8a).
  If oh4 logs "sideways" at t1 -> fix: ignore soft part for the straight-up check after failed grasp (pads open, rising off it), or start from gr.tcp().
- ctl1 4f3aa9 g7 still no RESULT at 03:05 (claimed 00:05 by s9; Timeout 150) -> report stuck claim.
## 03:35
- Collected: oh3 (v2 d2a742) 4/4 strict (04293b g1, 8a3fd8 g0, f817d1 g0, 595c1f g10); base4 833f6d strict.
- 833f6d g0 (477d2a) analysed: base vs patched gripper commands identical until t=24.63 (level2_log.json); only 6 g part's
  resting pose differs after failed lift 2 -> chaotic marginal group, not a regression. Documented in gate table.
- Gate package staged: gate/palm_overhead/ (planner_lib.py = v2 a5ad9105, palm_overhead.diff vs 23ca8515, MD5, table.md).
  Waiting only on oh3 8f13a9 g0 (v2, claimed 02:13) -> bg wait loop. Then upload + REQUEST GATE (fill PENDING_8F in table.md).
- bag_item (bi1): 0/6 cluster pass; pinch check fires on neighbouring rods/bin walls -> fallback planner grasp all-collide/no_path.
  WITHDRAWN. bic1 failures: 6/7 are pick_place-only groups or pre-planner L1-goal fails (base3 1cae9d same fail on 340c8a) ->
  the "controls" list ref/ctrl_cands is not strict on live; do not reuse it for controls (use ctl1 list).
- Next: cluster 2 (held object pivots into palm) from diag1 lines.
## 03:40
- v4 = v2+v3 log + _EscFree in _escape_up (released part ignored only for pads within 4 cm of start; palm always checked vs it).
  Cause: GX011416 g1 roller: escape via RRT with soft-ignored part -> palm swept into roller. planner_lib v4 md5 88076fc3,
  toolkit l2tk_987cdfe00f03edaf909735dc9ba36850 (= 340c8a + v4). Queued 03:38 prio 4: v4h (8 held-object cluster), v4c (8 controls
  incl. 3 overhead-cluster groups). This becomes a follow-up gate (palm_overhead2) after palm_overhead (v2) gate.
- cluster 2 other findings: massage_gun 9c300e: palm touched during 3 cm lift after close (palm-gap 1.2 cm); tea_white: palm touched
  mid-transit (object pivots in grip, gap 1.5 cm); grasp_candidates palm margin only 8 mm static. Possible fix: prefer grasps with
  palm clearance under a +-10-15 deg pivot about the jaw axis (ranking only, fallback to others). Not done yet.
- bg wait loop for oh3 8f13a9 result (task barg1zpk4).
## 04:40
- GATE REQUESTED palm_overhead v2 a5ad9105 (scratch/l2dev/l2a/palm_overhead/). Pending evidence: oh3 8f13a9 g0 + oh4 requeued (lost claims) -> append result to OUT when done.
- v4 (88076fc3) DROPPED: v4c 8/8 strict, but v4h roller unchanged (contact identical t=29.754), tea_white/oolong/massage_gun still relaxed.
- ctl1 4f3aa9 g7 = budget timeout.
- Next: held-object cluster (relaxed only): roller probably rolls after release (check pose after release); tea/massage pivot -> grasp ranking by pivot palm clearance idea.
- Lead for roller (GX011416 g1): after release the roller ends 4.6 cm off in xy and 6.3 cm HIGHER (PLANNER placed dz 0.0627) ->
  the gripper drags/lifts it during back-off/escape (two side grippers, opened only +2 cm over 0.036 grip). Next: check obj pose
  after open vs after back-off (add log), consider opening wider (room permitting) before back-off. Logs: ~/rss/l2dev/l2a/res/v4_roller.
## 04:50 session
- oh3 8f13a9 g0 (v2) + oh4 477d2a re-claimed 04:36 (lost claims before) -> collect, append result to gate in OUT.
- roller (GX011416 g1): before release obj at goal+7mm; contact t=29.754 during the 5 cm back-off (move issued 29.23), roller ends +6.3 cm higher
  -> roller follows/wedges in pads. Diag d5 queued: work/planner_lib.d5.py (v2 + DIAG5 obj pose pre_open/opened/settled/backed_off/escaped),
  toolkit l2tk_2fc80e072994b012a90ed4fa069d64bf, job l2a_d5_2ef0b8_g1_2fc80e.
- held-object pivot (tea/massage): tilt 16-19 deg at lift even with lever 0.5 mm (torsional slip of round parts) -> grasp-quality problem,
  relaxed only -> deprioritised.
- NEW cluster furniture pick-place (Video_* leg_frame/seat/frame palm hits, ~20 guard FAILS). Repro fu1 queued on v2 tk d2a742:
  c5e968:2 7f5dc5:3 bb38f9:6 575325:3.
## 05:20
- d5 diag result: roller rides on the LOWER pad (jaw axis vertical: side grasp on a horizontal rim). After open obj dropped 1.1 cm with the pad;
  5 cm back-off dragged it 4.9 cm; RRT escape then lifted it -> palm contact. 
- v5 = v2 + _release: re-centre pads on settled grip point along jaw axis (<=2 cm) + back-off in 1 cm steps with drag watch/re-centre.
  planner_lib v5 md5 10bd81d9dd366720dd4283e4af42a660, toolkit l2tk_107afc3524dd4265048e5a423f3f758c. Queued 05:18 v5h (GX011416:1) + v5c (8 controls = v4c list).
  If roller strict + controls strict -> gate "release_recentre" as follow-up to palm_overhead (same file; diff vs v2 or vs live if v2 deployed).
- oh3 8f13a9 / oh4 / fu1 still running (claimed 04:36-04:55), nothing uploaded yet.
## 06:05
- v5c: 6/6 strict where run; 4486ab g1 + 595c1f g10 = start_refused (op_start probe timeout 1800 s, infra) -> requeued v5c2 (2 jobs).
- v5h roller claimed 05:16, pending. oh3 8f13a9 / oh4 / fu1 13a7d0, 9afb2c still claimed since 04:36-04:55, no output.
- fu1: 575325 g3 palm hit is in mech.screw_out (seat_screw_front_thread) after correct "attached" pick-place fails -> l2op lane.
  c5e968 g2 on v2: no palm hit any more, now physics slip leg_frame_a (not my family). Furniture cluster = mostly not mine; noted for l2op.
- 06:10 queued mx1 (v5 tk 107afc): EM1-0713:0 jar, 0e4b..d54302:1 usb_cable, 2ae0..8344c8:1 power_adapter_cable, GX011105:3 white_seat_shell
## 06:35 session
- Inbox 05:17Z shared-file rule HANDLED: l2op pending planner 4cf66e0a (scratch/l2op/planner/, on 23ca8515) rewrote free_gripper_to.
  LATEST tk b1022806 still planner 23ca8515. Rebased: work/planner_lib.v2r.py md5 aa1a08f1 on 4cf66e0a (keeps l2op free_gripper_to,
  adds _free_rrt fallback before its return False, _Free, _escape_up in failed-grasp open + _release; my pre-plan block dropped).
  diff rebase/v2r_on_4cf66e0a.diff. Mock test OK (scripts/mock_test_v2r.py, run with ~/rss/isaac/bin/python).
  Toolkit l2tk_b9c5d859994dd738711b7c9f97bb149d (= l2op 45fea946 + v2r). l2d also rebases onto 4cf66e0a (scratch/l2dev/l2d/).
- Queued 06:30 prio 4: rh1 (10 cluster) rh2 (4 cluster) rc1 (8 controls) on b9c5d8; rb1 (5 cluster on l2op 45fea946 alone).
- v5h roller GX011416 g1 STRICT on v5. v5r = v2r + release recentre: md5 559adb94, tk 7e20862c49d08fe296e76736d4dc2ed1, queued r5 (roller + 2 ctl).
- OUT: 06:35 rebase note (04:40 gate superseded), NOTE for l2op, roller result.
- Next: collect rh*/rc1/rb1/r5 -> upload scratch/l2dev/l2a/palm_overhead_r/ (v2r file, diff, MD5, table) + REQUEST GATE base 4cf66e0a.
  Then release_recentre gate (v5r on v2r). Check whether l2op 4cf66e0a got gated/deployed (LATEST manifest) and if planner moved again (09ff6d75 in l2op dev tk 69b1d2/824bfa).
## 06:20 session (clock 06:14 UTC; earlier "06:35" header was mislabelled)
- Inbox: nothing new since 05:17Z (handled).
- Live/LATEST toolkit 64f89648 (06:13) still planner 23ca8515, gap_connector fd38c9ae -> v2r base 4cf66e0a still right; no rebase.
- No new results: rh1 (some claimed), rh2, rc1, rb1, r5 queued (23 jobs, pool queue 442); mx1 4/4 claimed; oh3 8f13a9, oh4, fu1 13a7d0/9afb2c still claimed.
- fu1 28dbf9 g2 (c5e968) relaxed palm on leg_frame_a + slip -> already reported for l2op; fu1 9751e6 g3 = screw_out (l2op).
- Next: collect rh*/rc1/rb1/r5/mx1 -> gate palm_overhead_r (v2r aa1a08f1 on 4cf66e0a), then release_recentre (v5r 559adb94).
## 06:32 session
- Inbox: nothing new. All my queued jobs now CLAIMED (rh1 rh2 rc1 rb1 r5 mx1 oh4 fu1; 0 in queue). collect.sh running (bg).
- 06:50 res/collect_0650.txt: rh1 6/6 strict (+4452a8 g3 infra no twin), rh2 2d0b67 strict, rh2 595c1f g4 FAIL no_grasp at FIRST op
  (grasp_ok start collisions vs wheels; oh1 v1 strict) -> before any of my code runs; queued rb2 (595c1f:4 on l2op 45fea946 alone) to confirm base.
  rc1 5/5 strict, v5c2 2/2 strict, rb1 371bd3/8a3fd8 strict on l2op alone. Pending: rc1 3, rh1 3, rh2 2, rb1 3, r5 3, rb2.
- mx1 431b52 g1 / e7f65c g1 (power adapter -> wall outlet): no plug primitive in toolkit, pick_place drops adapter -> DECISION in OUT (plug_in primitive, l2op lane). Not mine unless assigned.
- waiting bg bc8y6rnwi (rb2 595c1f g4 + rh2 cd9cc2 g1). If rb2 also no_grasp -> base issue (l2op), gate palm_overhead_r.
## 2026-11-15 07:47
- rb2: 595c1f g4 no_grasp also on l2op 45fea946 alone -> base issue, noted for l2op in gate post.
- GATE REQUESTED palm_overhead_r (aa1a08f1 base 4cf66e0a), scratch/l2dev/l2a/palm_overhead_r/. Pending evidence: rc1 595c1f g10, 8f13a9 g0; rh2 cd9cc2 g1; rh3 (5 requeued infra) -> append to OUT.
- r5 (v5r 559adb94 release recentre on v2r): 1e8670 g1, 4f9243 g0 strict; roller 2ef0b8 g1 start_refused (infra) -> requeue r6.
- Next: release_recentre gate (v5r on v2r) once roller strict on v5r. Then GX011105 snaps (mx1 76264d g3 result).
- bg watcher bamciujy9 (2h) for rc1 x2, rh2 cd9cc2, rh3 x5, r6 roller (r6 job l2a_r6_2ef0b8_g1_7e2086, SID egoinfinity__GX011416_ef8252a90cd4:1).

## 2026-11-15 08:45 session
- Inbox 06:51Z (plug_in assigned to me) + 07:55Z (rebase onto l2op 09ff6d75) HANDLED.
- Rebase: 09ff6d75 = 4cf66e0a + grasp_candidates only; v2r applies at offset +7. planner_lib.v2r9 0548311e, v5r9 (=+recentre) 1c00d991.
  Uploaded scratch/l2dev/l2a/planner_on_09ff6d75/ (README, MD5, files, diffs); NOTE for l2op in OUT 08:15. Files: ~/rss/l2dev/l2a/rebase/on09/.
  Smoke queued: p9 (9 jobs, tk 5596ac98 = LATEST b1022806 + v2r9), r9 (roller GX011416:1, tk 14cb39b7 = + v5r9).
- plug: ~/rss/l2dev/l2a/plug/work/{mech_prims,gap_connector,author}.py (+ .base.py = live 2852c47f/fd38c9ae/0a5e5aa1), diffs plug/*.plug.diff.
  md5 mech_prims 93fea4bb, gap_connector 7fdcf6c8, author d4f408b3. Toolkit l2tk_1634c5444ad96676e07bf375b6bce7e2 (live b1022806 + 3 files).
  Queued pl1 (9): 0e4b68eb g0,1,2 (431b52) / 2ae0bd3f g0,1,2 (e7f65c) / 1f6dace3 g0,1 (8d734e) / EM1-1129 g0 (e123a3).
  Template unit test: plug/t/run_t.py. Next: collect pl1 -> debug (logs: grep 'plug_in\|plug_out\|GAPNODE') -> 10 strict controls -> REQUEST GATE (3 files).
- Pending from before: rc1 595c1f g10 / 8f13a9 g0, rh2 cd9cc2 g1, rh3 x5, r6 roller (now superseded by r9 on 09ff base).
## 09:45
- pl1 useless: jobs run the SHARED pre-authored graph (gs level2gap/graphs/<sid>) -> plug_in never called. l2a_job.sh now takes arg6 GM
  (tmpl = author.py --template-only from the toolkit); queue.sh passes env GM. Backup l2a_job.sh.bak0940. Queued pl2 (9 plug groups, GM=tmpl).
- plc1 controls 7/7 strict (EM1-0697 g0, EM1-0572 g1, EM1-0409 g1, 84a4d2 g0,g2, 7af68b g10,g13); 4f3aa9 g7 pending.
- p9 (09ff+v2r9): 7/9 strict; b55038 g0 closing_speed, 8f13a9 g0 needs_tool. r9 roller strict. Reported OUT 09:45.
- bg waiter b5qg5k8ej (pl2 >=4). Results: loop over gs out/l2a/l2a_pl2_* RESULT.md (strip trailing slash!).
## 09:35 session (clock 09:33; the 09:45 header in OUT was mislabelled)
- Inbox: nothing new. pl2 (9 plug groups, GM=tmpl, tk 1634c5) all claimed 09:24-09:27, running. bg waiter bck3x202o (>=7 of 9).
- Next: collect pl2 (out/l2a/l2a_pl2_<grp>_1634c5/RESULT.md) -> debug plug_in (grep plug_in|plug_out|GAPNODE) -> REQUEST GATE (3 files) with plc1 controls.
## 10:55
- pl2 (tk 1634c5, GM=tmpl) results: plug_in RUNS now. 0e4b68eb g1/g2 + (2ae0bd3f same scene type): joint forms at dp 2 mm then
  "breaks" on open (part falls 11 cm). Cause: joint forms 2 mm off while the part is held in a stiff 15 N grip -> PhysX breaks it
  (break_force 15) at once; runtime only notices when the part drops at open. g1 "strict" was via fallback pick_place on a
  check subset, not a plug. EM1-1129 g0 strict (plug_out task, fallback pick_place). 0e4b68eb g0: no_engage "121 mm from seat".
  1f6dace3 g0 no clear path to press pose; g1 all grasps collide at mated (charger must turn 90 deg: needs regrasp) -> deferred.
- Fix pl3: mech_prims 512896c3 (plug/work/mech_prims.py, prev = mech_prims.pl1.py 93fea4bb): grip 4 N/finger during push
  (friction < break force, joint pulls part home), settle trace settle_mm. Toolkit l2tk_c6cd03e5b4d6fabeaca3b20018e121eb (build_pl3).
  Queued pl3 (6): 0e4b68eb g1,g2; 2ae0bd3f g1,g2; 1f6dace3 g1; EM1-1129 g0.
## 11:15 session
- Inbox: nothing new. Live LATEST 8251d159 (10:36): planner 09ff6d75 (deployed), mech_prims 045e4aff (l2c), gap_connector 27f40517, author 0a5e5aa1.
- Rebased plug (3-way merge, no conflicts): ~/rss/l2dev/l2a/plug/on825/ mech_prims 9f15a280 (base 045e4aff), gap_connector 20acfc0e
  (base 27f40517), author d4f408b3 (base 0a5e5aa1 unchanged); diffs on825/*.plug.diff. Toolkit l2tk_493e45623c47b10e3efc6d4a1da2d466
  (= LATEST 8251d1 + 3 files; build dir build_p825). pl3 (old base, unclaimed) REMOVED from queue.
- Queued 11:15 prio 4: pl4 (6 plug groups, GM=tmpl) + pc4 (8 controls, shared graph) on 493e45.
- Next: collect out/l2a/l2a_pl4_* / l2a_pc4_* -> if plug groups plug+stay after release and controls strict -> upload
  scratch/l2dev/l2a/plug_in/ (3 files, diffs, MD5, table, scene list for re-authoring) + REQUEST GATE (bases above).
- Old queued fu1 13a7d0 g6 (d2a742) left in queue (furniture, l2op lane).
## 11:22 session
- Inbox: nothing new. pl4 6/6 claimed (running), pc4 2 claimed + 6 queued (pool queue 522). No results yet. Session ended to wait.
- Next: same as 11:15 (collect pl4/pc4 -> plug_in gate).
## 11:33 session
- Inbox 11:30Z (stick lay/peel + soft unplug, AFTER plug_in; peel waits on f7c tape-peel runtime) NOTED, not started.
- pl4: 4/4 adapter groups STRICT via plug_in; 1f6dace3 g1 relaxed (needs regrasp); EM1-1129 g0 pending. pc4 6/6 strict, 16877b g0 + 4f3aa9 g7 pending.
- GATE REQUESTED plug_in (scratch/l2dev/l2a/plug_in/, staged gate/plug_in/). Append pending results (pl4 e123a3 g0, pc4 16877b g0, 4f3aa9 g7) to OUT.
- Next: soft-attachment unplug (raw_6dd48 g0, ef6fe8 g1, raw_019ff06f g3), mech.plug_out may cover it -> check those groups' mechanisms.
- Soft unplug analysis: raw_019ff06f g3 pickup_ribbon_plug = plug whose b body is a FILM deformable (Deformables/pickup_ribbon).
  mech_runtime skips params.soft.attachment mechanisms as "unsupported (soft attachment)" -> state can never change -> needs a runtime
  model first (like _Stick bonds released by pull). raw_6dd48 g0 (label stick) + ef6fe8 g1 (liner peel) are stick = f7c runtime.
  Diag su1 queued (019ff06f g3, tk 493e45, GM=tmpl) to confirm the unsupported line + read manifest params. bg waiter b39jqiu27.
## 12:02
- pl4 EM1-1129 g0 (e123a3) FAIL finger_force power_strip t=32.076 (plug_out top grasp 0.3 mm over strip). Fix: plug_out grasp head-room
  (PLUG_OUT_TIP 3 mm deeper + 2 mm/side), mech_prims plug/on825/mech_prims.py md5 48a94a73 (prev 9f15a280 kept as mech_prims.g1.py),
  diff plug/plug_out_headroom.diff, toolkit l2tk_5a9082be5d0f8999d433e1e92e334e20 (build_po1). Queued po1 EM1-1129:0 GM=tmpl.
  If strict -> upload new mech_prims + diffs to scratch/l2dev/l2a/plug_in/ (MD5, table) and post gate UPDATE in OUT.
- pc4 16877b g0 strict (7/7); 4f3aa9 g7 no result yet (historically budget timeout).
- su1 confirmed soft plug unsupported in mech_runtime -> DECISION posted (runtime ext, recommend f7c/_Stick owner). Waiting.
## 12:26
- po1 (headroom fix): plug_out now unplugs with no finger violations; next fail = carry_held palm_contact wall t=41.2:
  derive_goal's spot ignores the gripper (palm 1 mm from the wall). Fix carry_fit: planner_lib derive_goal(name, chk, fit=None)
  (ch/planner_lib.py 14e0de90, base 09ff6d75) + gap_connector carry_held passes palm fit at place/+3/+5.8 cm
  (ch/gap_connector.py 109991bb, base = my plug 20acfc0e). Diffs ch/carry_fit.*.diff. Toolkit l2tk_f5be685e5bfbf2f92cb78fefa517d127 (build_ch1).
- Only shared graph using carry_held: EM1-0114 g9 (strict) -> control. Queued ch1 (EM1-1129 g0, 0e4b68eb g1, 2ae0bd3f g2; GM=tmpl)
  + cc1 (EM1-0114 g9, EM1-0572 g1, EM1-0409 g1, 84a4d2 g0, 7af68b g10).
- If all good: plug_in gate UPDATE = mech_prims 48a94a73 + gap_connector 109991bb + author d4f408b3 + planner_lib 14e0de90 (base 09ff6d75; NOTE l2op for merge).
- 12:45 ch1/cc1 ALL 8 fail: my planner_lib derive_goal edit broke ext_patches' anchor 'def derive_goal(name, chk):' (level2gap
  replaces derive_goal at load). planner_lib change DROPPED. Now: ext_patches 2k patch (_EXT["goal_fit"] hook, ch/ext_patches.py
  bbc54aea base cd7ea05e) + gap_connector carry_held sets/clears it (ch/gap_connector.py 8c0890f6 base 20acfc0e). Offline apply test OK.
  Toolkit l2tk_ce7b5bffc1c4d29af23c12d2c9ae7a09 (build_ch2). Queued ch2 (3, GM=tmpl) + cc2 (5 controls).
## 12:55
- ch2/cc2 (ce7b5b) 8/8 STRICT. LATEST moved to 817c4a77 (ext_patches 482c953e, others same) -> rebased ext_patches (my patch now 2l)
  ch/ext_patches.r817.py 59bc0f02. Gate pkg gate/plug_in_v2 uploaded scratch/l2dev/l2a/plug_in_v2/. GATE REQUESTED (v2).
- Rebase check queued: g8 (EM1-1129:0, 0e4b68eb:2, 2ae0bd3f:1 GM=tmpl) + gc8 (EM1-0114:9, 84a4d2:2, 7af68b:13) on tk 7613de51 (build_g817).
  -> append results to OUT.
- Then: waiting on DECISION soft unplug (runtime) + f7c peel runtime. Charger regrasp (1f6dace3 g1) possible next item.
## 13:10
- Inbox 12:55Z (rebase gap_connector onto l2b 82cf3ed5) HANDLED. LATEST = 11a54b8f (contains 82cf3ed5). reb82/gap_connector.py d678cae5
  (merge of my 8c0890f6 onto 82cf3ed5, clean). Toolkit l2tk_bd8087f1 (build_g82). Package gate/plug_in_v3 -> scratch/l2dev/l2a/plug_in_v3/. GATE REQUESTED v3.
- g8/gc8 (7613de): 4/4 strict; e123a3 g0 + e7f65c g1 still claimed.
- Queued g82 (EM1-1129:0, 0e4b68eb:2, 2ae0bd3f:1, GM=tmpl) + gc82 (EM1-0114:9, 84a4d2:2, 7af68b:13) on bd8087 -> append results to OUT.
- Then: waiting on soft-unplug DECISION + f7c peel runtime; possible next item = charger regrasp (1f6dace3 g1).
- 13:25 g82/gc82 6/6 strict (bd8087), g8/gc8 6/6 strict. Gate v3 evidence complete, posted in OUT. Waiting: gate verdict, soft-unplug DECISION, f7c peel runtime.
  Optional next: charger regrasp 1f6dace3 g1.
## 13:30
- Inbox 13:03Z HANDLED: re-merged 8c0890f6 onto 82cf3ed5 -> byte-identical d678cae5; confirmed in OUT 13:30.
- Queued g82b (bd8087, GM=tmpl): 0e4b68eb g1, 2ae0bd3f g2, 1f6dace3 g1 (rest of plug targets). bg waiter bajejievp (res/wait_g82b.log).
  -> append full plug-target table to OUT (+ table.md in scratch/l2dev/l2a/plug_in_v3/).
- Then: waiting on gate verdict, soft-unplug DECISION, f7c peel runtime. Optional: charger regrasp 1f6dace3 g1.
## 13:40
- g82b: 0e4b68eb g1 + 2ae0bd3f g2 STRICT, 1f6dace3 g1 relaxed (palm on charger cable t=15.05, needs regrasp). Table posted (OUT 13:40, gs table.md).
- plug_in v3 gate evidence complete. Waiting: gate verdict, soft-unplug DECISION, f7c peel runtime. Optional: charger regrasp 1f6dace3 g1.
## 13:45
- Inbox: nothing new. DECISION posted: charger regrasp (1f6dace3 g1) = new mech.regrasp, recommended deferring. Waiting on the answer.
- Back to palm lane: queued lid1 (bd8087, shared graph): EM1-0697 g1,g2,g3, EM1-0713 g0, GX011520_9d50 g3 (jar/lid/cup palm hits), to check what still fails on live.
  Next: collect out/l2a/l2a_lid1_* -> cluster -> fix. Still waiting: plug_in v3 gate, soft-unplug DECISION, f7c peel runtime.
## 13:55 session
- Inbox 13:43Z HANDLED: charger parked; regrasp count posted (<=9 candidates, unproven; recommend no build yet, offered probe).
- Stick: offline bundle read (soft/b_ef6, soft/b_6dd scene.usda; soft/man manifests). ef6fe8 g1 liner+strip exported INSIDE bag_bin floor collider (scene defect?).
  raw_6dd48 g0 label: free film on table, restick, pos_tol 1 mm -> stick_lay = pick device, place flat on label, force-limited press.
- stick_lay v1: ~/rss/l2dev/l2a/stick/work (base = plug_in v3 files in stick/base: mech_prims 48a94a73, gap_connector d678cae5, author d4f408b3)
  -> mech_prims df7835bf, gap_connector d08f90df, author 65709a73; diffs stick/*.stick.diff. Toolkit l2tk_78271be0466ec33fa52e2eebbf259d3c (build_st1).
- Queued: sd1 diag x2 (FAILED: EULA env; fixed, requeued as sd2_ef6/sd2_6dd) (soft/diag/diag_job.sh + stick_diag.py in inputs/l2a/toolkit; out l2a_sd1_ef6, l2a_sd1_6dd: diag.json) ; st1 (6dd48 g0, GM=tmpl).
- lid1 (5) still running. Next: read sd1 diag.json (settled liner z vs bin floor), st1 log (grep stick_lay), lid1 results.
- Liner peel (ef6fe8 g1): if settled liner still inside/under the bin floor -> report scene defect (film_reexport owner), else design stick_peel.
- Soft unplug (019ff06f g3): DECISION pending (runtime).
## 14:35
- sd2 diag: ef6 liner/strip stay inside bag_bin floor (z<0.770) -> REQUEST re-export posted in OUT. Label flat on table (0.7685) ok.
- st1 failed: _mech() doesn't know sticks -> stick_lay method resolves via rt.sticks. gap_connector 9b028f28, toolkit l2tk_25b5ed41630e317da403d683b80952b8 (build_st1 updated). Queued st2 (6dd48 g0, GM=tmpl).
- Next: st2 log (res/st2: grep "stick_lay" in live/*/doability/*.log) -> tune; then 10 controls + gate stick_lay (3 files on plug_in v3 base).
- 15:00 st2 failed: ndarray.ptp (numpy2) -> np.ptp; mock test /tmp/l2a_mock_stick.py OK. mech_prims beba5577, toolkit a8590d81b1cff5d96494a6edc9eed9e3, queued st3.
## 15:30 session
- Inbox: nothing new. st3 (stick_lay, 6dd48 g0, tk a8590d) still claimed, no result. lid1: 14d5c7 g0 (EM1-0713) FAILED no shared graph;
  16877b g3 (EM1-0697) STRICT on live; b55038 g3 (GX011520 cup wrapped in tissue) FAIL palm on deformables newspaper/tissue t=11.6
  (top rim grasp under the tissue; rigid overlap checks don't see deformables). 16877b g1,g2 still claimed.
- LATEST toolkit now 0bf41dc1 (planner_lib ee49720b, ext 482c953e, gap 82cf3ed5, mech 045e4aff, author 0a5e5aa1).
- softpalm fix: planner_lib grasp_ok also rejects grasp/approach/goal poses whose palm (+5 mm) holds deformable points
  (soft_points via world.scene.deform_points, refreshed per attempt). Files ~/rss/l2dev/l2a/softpalm/: planner_lib.ee49.py md5 66f70eb8
  (base ee49720b), diff softpalm.ee49.diff (09ff version planner_lib.py 2999b48c). ext_patches apply test OK (/tmp/l2a_apply.py).
  Toolkit l2tk_934f8d688e66198368194161a6acea33 (build_sp1 = LATEST 0bf41d + softpalm). Base 0bf41d copied to inputs/l2a/toolkit.
  Queued 15:30 prio 4: sp1 (GX011520:3, raw_6dd48:3 patched), sb1 (same on base 0bf41d).
- Next: collect st3, sp1/sb1, lid1 g1/g2. If sp1 fixes palm-on-soft and base still fails -> 10 controls (ctl1/v4c list) on 934f8d -> gate softpalm
  (base ee49720b; NOTE l2op, shared planner_lib). Stick: rebase onto live when plug_in v3 deploys.
## 15:35 session
- Inbox: nothing new. sp1 FAILED both (infra, mine): toolkit tarball built without MANIFEST.txt and manifest still had base planner md5.
  Rebuilt build_sp1 (MANIFEST fixed, tar MANIFEST.txt+rss) -> l2tk_8cfb4c7ac48a93d522e812bd65f1d13d. Queued sp2 (GX011520:3, raw_6dd48:3).
  LESSON: build = fix MANIFEST line + `tar czf X MANIFEST.txt rss` + md5sum -c check before upload.
- Running: sb1 x2 (base 0bf41d), st3, lid1 16877b g1/g2 claimed. bg waiter for sp2/sb1/st3 (res/wait_1535.log).
## 16:58
- sp2: GX011520 g3 no_grasp (palm-on-tissue now rejected, all others hit cups), base sb1 budget; raw_6dd48 g3 strict both -> softpalm WITHDRAWN (OUT 16:58).
- plug_in v3 DEPLOYED (LATEST 329fa824: mech 48a94a73 gap d678cae5 author d4f408b3 ext 59bc0f02; mech_runtime fe9961e8 = peel runtime live).
  Copy at tk/329fa8. Stick files sit directly on live.
- st3 strict run2 only; press F=0 bug (travel vs timeout). Fix mech_prims 2ad4a6d4 (stick/work; prev mech_prims.st3.py beba5577).
  st4 (old base d1b86b) claimed; st5 (toolkit aa5870b8 = 329fa8 + stick 3 files, build_st5) + sc5 (10 controls, shared graph) queued.
- Next: collect st5/sc5 -> if strict + controls strict -> gate stick_lay (3 files, bases above) to scratch/l2dev/l2a/stick_lay/.
  Cleanup idea: many old l2tk_*.tgz (~43 MB each) in ~/rss/l2dev/l2a can be deleted (all in gs inputs/l2a/toolkit).
## 17:05 session
- Inbox 16:52Z (l4k missing gap_src) checked: of my recent jobs only ch2 431b52 g1 ran on l4k, and it is rc=0 strict (own toolkit) and superseded by g82b anyway -> no re-post needed.
- sc5 controls 7/7 strict (aa5870); 16877b g0/g3, 4f3aa9 g7 + st5 (6dd48 g0) still claimed.
- Next: st5 result -> if strict, gate stick_lay (mech_prims 2ad4a6d4, gap_connector 9b028f28, author 65709a73; bases 48a94a73/d678cae5/d4f408b3).
## 18:20
- st4 (d1b86b, same 3 stick files) STRICT: t1 5 N press (F~4.3) gap 1.47 mm no bond; t2 10 N bonded. sc5 9/10 strict; 4f3aa9 g7 finger_force in pick_place (no stick_lay, unrelated).
- st5 claim stuck on l4i since 16:51 -> twin st5c queued (tk aa5870b8050df8abfdd5b33cc7956e1d; NOTE queue.sh needs the FULL md5, check gsutil ls). bg waiter bvzv7c1i6.
- Gate pkg gate/stick_lay staged (diffs regenerated + verified, table.md draft). When st5/st5c strict: fill table, upload scratch/l2dev/l2a/stick_lay/, REQUEST GATE.
- Live LATEST ac623a67: my stick bases unchanged.
## 18:40
- st5 STRICT (l4i, 5167 s; 1-node bond at t=44.4 in run2, budget in final check). GATE REQUESTED stick_lay (scratch/l2dev/l2a/stick_lay/).
- DECISION posted: restick bond pos_tol 1 mm vs equilibrium film gap ~1.5 mm (runtime owner). st5c twin still queued (extra bond-rate sample) -> append result.
- Waiting: stick_lay gate, restick-tolerance DECISION, soft-unplug DECISION, ef6fe8 re-export.
## 18:25 session
- Inbox: nothing new. st5c twin claimed (running). lid1 16877b g1/g2 = budget timeouts (not palm), g3 strict.
- Live LATEST b703a763: planner ee49720b CONTAINS my overhead fix (_free_rrt/_Free); stick bases unchanged (mech 48a94a73, gap d678cae5, author d4f408b3).
  Copied to inputs/l2a/toolkit. Deleted 27 old local l2tk_*.tgz (all present in gs).
- Queued lv1 (6, live b703a7, shared graph): 690f84 (sunglasses) g18,g24,g27,g9 (palm on right_link_6 / frame at tray place),
  c9d98c (3da8c7b7 box) g4,g7 (palm on tuck_tab + slip) -> re-census my lane on live, then pick next real cluster.
- Stale gs claimed locks of mine (bag1 722ffb g9, base4, oh1 690f84/cd304c, v4c x3) left alone (pool-managed).
## 18:28 session
- Inbox 18:26Z HANDLED: restick -> (a) f7c fixes bond distance (re-test raw_6dd48 after deploy); soft-unplug DECISION restated in OUT 18:28
  (open = approve mech.soft_unplug primitive once f7c gate2 deploys). lv1 x6 + st5c claimed, no results. Next: collect lv1 -> palm re-census on live.
## 18:45 session
- Inbox 18:29Z HANDLED: (1) raw_6dd48 g0 graph uploaded scratch/l2dev/l2a/stick_lay/graphs/<sid>/ (wf 3f499c8d). (2) mech_prims hand-rebased onto l2op port 62e11ffd
  -> 7b7a0571 (stick/on62/mech_prims_stick_on62.py, uploaded stick_lay/on62e11ffd/). gap merged on 965dc5c4 -> 61961c7e (stick/on62/gap_stick_on965d.py, local).
- Smoke toolkit l2tk_acfbd39e1c2e93cdee0d6da1d3952b41 (build_s62 = b703a7 + those + author 65709a73). Queued s62 x3 (GM=tmpl) + sc62 x3 -> append results to OUT.
- Still pending: lv1 x6 (palm re-census on live), st5c. Waiting: stick_lay gate (re-gate after l2op port lands), f7c rest-offset fix, soft-unplug DECISION, ef6fe8 re-export.
## 18:36 session (clock 18:33)
- Inbox 18:31Z (soft unplug hub-first) HANDLED: no roboskillhub CLI/docs on VM -> REQUEST location in OUT 18:36. Start soft_unplug only after f7c gate2 live + hub search.
- s62 x3 / sc62 x3 queued (acfbd3), lv1 x6 + st5c claimed; no results. Next: collect (scripts/wait_tag.sh s62 3 etc.) -> append s62/sc62 to OUT; lv1 -> palm re-census on live.
## 18:50 session
- Inbox: nothing new. lv1 690f84 g9,g18,g24,g27 (sunglasses, was palm on right_link_6) ALL STRICT on live b703a7 -> overhead fix confirmed live. c9d98c g4,g7 pending.
- s62 431b52 g2 strict (acfbd3); other 2 s62 + sc62 x3 pending.
- Live re-census: level2gap/done records for my 157 groups are mostly Nov-13 (old toolkits) -> useless. 34 groups strict in my own runs;
  remaining 133 (rc/todo.txt) queued prio 5 on live b703a7 shared graph, tags rc0/rc1/rc2 (rc/part_0*). Results -> rc/res via gsutil cat of
  out/l2a/l2a_rc?_*/RESULT.md; then cluster what still fails (palm) and pick next fix.
- 19:00 all 133 rc jobs queued OK (5_l2a_l2a_rc{0,1,2}_*). Nothing else runnable: waiting on rc census, s62/sc62, lv1 c9d98c, st5c,
  stick_lay re-gate (after l2op port), f7c rest-offset fix, soft-unplug (f7c gate2 + hub location), ef6fe8 re-export. Session ended to wait.
- Next session: pull rc results (gsutil cat out/l2a/l2a_rc?_*/RESULT.md into rc/res), tabulate fail reasons for non-strict ones
  (palm target body from result.json invalid_reasons), cluster, fix biggest. Append s62/sc62 results to OUT.
## 19:00 session
- Inbox: nothing new. s62 2/3 strict, sc62 3/3, st5c strict, lv1 690f84 x4 strict -> posted OUT 19:00.
- NOTE: tag rc1 collides with old rc1 controls (b9c5d8); census jobs are l2a_rc?_*_b703a7 -> filter on suffix b703a7.
- Waiting: rc census (0 results yet), s62 e? 3rd, lv1 c9d98c g4/g7, gates/decisions as before.
## 19:18 session
- Inbox: nothing new. lv1 c9d98c g4/g7 = slip (bottle_05/08), no palm -> posted OUT 19:18. rc census 133 still queued (0 claimed; queue 983, 156 at prio 5).
- Next: same as 19:00 (pull rc results filtered on suffix _b703a7, cluster palm fails). s62 3rd result still pending.
- s62 3/3 strict (61be26 raw_6dd48 g0 stick strict) -> posted OUT 19:18. Session ended to wait.
## 19:32 session
- Inbox: nothing new. rc census: 1 result, 12 claimed, 126 queued -> wait. LATEST 0aa4a2c3 (19:27): mech 48a94a73, gap d678cae5, author d4f408b3
  unchanged (l2op port not landed; stick_lay gate files still apply); only ext_patches moved to 48d2757f (stick doesn't touch it).
- Next: same as 19:00 (pull rc results filtered on suffix _b703a7, cluster palm fails). Session ended to wait.
## 19:47 session
- Inbox: nothing new. rc census: 5 results (2770f5 g1, c82bb9 g0, f817d1 g1 strict; 722ffb g2 fail bag mouth direction (pouch seal);
  8d734e g1 = charger palm on cable, parked regrasp), 20 claimed, 117 queued -> too few to cluster. Session ended to wait.
- Next: same as 19:00 (pull rc results filtered on suffix _b703a7, cluster palm fails). Watch whether the pouch "mouth direction" fail repeats (bag insert, could be mine).
## 20:15 session
- Inbox: nothing new. rc census 10/133 results. Repeating cluster in my lane: 0953 (07a4ac) g3,g4,g5 bag_open_insert:
  t1 pin ok -> ring "288 geometric grasps, all collide" (_valid_grasps, centre pinch fails: ring hole); t2+ pin travel "no collision-free path"
  (grippers left in place after t1 fail?). Diag dg1 queued (tk 30fd18d04d07a5be0db330c4fc26d97e = LATEST 0aa4a2 + gap_connector DIAGG/DIAGT
  log lines, build_dg1, gap 388b9ee9): 0953 g3, g5. Logs -> res/rc_0953. grep DIAGG/DIAGT.
- 567026 g2 (EM1-0310): bottle placed on glass_table goal z 1.166 falls 0.39 m (dz -0.39) -> goal/physics, not palm (palm only in last tmpl). Note for l2op.
- Next: dg1 -> fix ring grasp (what blocks: bin walls / bag / other grippers) + reset grippers after failed attempt.
## 20:45
- dg1 0953 g3 diag: ring_01 is 2.4 mm thick, flat on white_bin_floor among rings 02/03/08. Centre pinch pads (tips lo+4 mm) pass OVER it;
  planner grasps hit neighbour rings / bin floor / table. Pin gripper left pressed on the floor after a failed try -> every later try
  "no collision-free path" (start hits white_bin_floor). Same cascade in 6899141 g8 (dada00) + 77a9ce g4 (5a2f35) bag groups.
- Fix thin_item: ~/rss/l2dev/l2a/thin/gap_connector.py md5 44dd97c7 (base live d678cae5), diff thin/thin_item.diff:
  (1) bag_open_insert wrapper (functools.wraps) -> on failure _bag_release: lip opens + checked lift; pin back up its own descent column
  (sweep checked from +1 cm). (2) _thin_item_grasp for items < 8 mm: straddle at planner thin-part height (hits_gripper checked,
  12 yaws), force-limited touch-down 2 N/4 mm, gentle close.
  Toolkit l2tk_f26686f398499691bb13f1dbfce3359f (build_th1 = LATEST 0aa4a2 + thin). Queued th1 (5 targets) + thc1 (9 controls, runs_ctrl_th.txt).
- Next: collect th1/thc1 (scripts/wait_tag.sh th1 5) -> grep 'thin item|failed try|GAPNODE fail' -> gate thin_item (gap_connector, base d678cae5) if ok.
## 21:25
- th1 (f26686): thc1 controls 7/7 strict so far (EM1-0697 g0/g3 pending). 0953 g3-g5: pin release WORKS (pin goes back up its column);
  thin grasp executed but my log line crashed (_r on a float -> TypeError), g0 left closed at the floor -> later travels blocked.
- th2 fix: thin/gap_connector.py md5 cd3cfcff (prev th1 = gap_connector.th1.py 44dd97c7): log fixed; item gripper added to
  failure cleanup (opens, back up its pick column; dropped once it leaves the column). Mock: /tmp/l2a_mk/mock_thin.py OK.
  Toolkit l2tk_2dd6172e642cdc9a0239a9019e89fcb9 (build_th2). Queued th2: 5 targets + 2 controls. th1 dada00 g8/5a2f35 g4 still running.
- Next: collect th2 (wait_tag th2 5) -> grep 'thin item|failed try|GAPNODE' -> gate thin_item (base d678cae5) if targets improve + controls strict.
## 21:55 session
- Inbox 21:26Z/21:27Z/21:32Z HANDLED. LATEST = l2tk_26665839 (planner 3ee30fe8, mech 62e11ffd, gap 965dc5c4, author d4f408b3, ext 48d2757f, runtime 43871c51); copy tk/266658.
- v5r9 twist regression (1ddaa g0): my code does NOT run during the twist; v5r9 sequential escape (wait per gripper) delays the twist start 2.4 s,
  marginal twist then spikes 122 N (base 09ff = needs_tool, fails either way). Fix twistfix/planner_lib.py 7af7be81 (base live 3ee30fe8):
  parallel rise when all columns clear. gs scratch/l2dev/l2a/twist_parallel_rise/. tk l2tk_911cf350 (build_tw1). Queued tw1 (1ddaa g0, roller, 8 ctl1) + tw1b (1ddaa g0 on live).
  -> if 1ddaa g0 back to needs_tool (not guard) and controls strict: REQUEST GATE planner_lib 7af7be81 base 3ee30fe8 + NOTE l2op.
- stick_lay: live = my rebase bases, files uploaded scratch/l2dev/l2a/stick_lay/on_live_266658/, REQUEST GATE posted 21:56. Smoke s26 (3) + sc26 (3) on l2tk_60eb9e9e -> append to OUT.
- thin_item: thc1 9/9 strict; th2 targets (5) claimed/running. Rebased onto 965dc5c4: thin/on965/merged.py 5d545b58 (same hunks, clean).
  NOTE: stick_lay also touches gap_connector -> whichever gates second rebases.
## 22:30
- tw1 (911cf3): 1ddaa g0 STRICT, roller strict, controls 8/8 (4f3aa9 g7 pending). GATE REQUESTED twist_parallel_rise planner 7af7be81 base 3ee30fe8 (OUT 22:25). tw1b pending -> append.
- s26/sc26 6/6 strict -> posted OUT 22:25 (stick_lay re-gate request 21:56 stands).
- th2: rings still fail. Causes: pads land on neighbour rings (press stops at 4.3 N after 1.4 mm, close misses -> width 0);
  item gripper registered for cleanup only if holding -> stayed at floor -> later tries "no collision-free path".
  th3 = thin/on965/thin2.py 9a4a8319 (base live 965dc5c4): pin=True hits check at grasp height + item registered before descent.
  Toolkit l2tk_b610682d (build_th3). Queued th3: 5 targets + 4 controls. -> collect (wait_tag th3 9), if targets improve -> gate thin_item.
## 23:05 session
- Inbox: nothing new. tw1 final: 10/11 strict (1ddaa g0, roller, 8 controls); 4f3aa9 g7 lost claim (no result, historically budget). tw1b (1ddaa g0 on live 266658) claimed, pending.
- th3 controls 4/4 strict (0de508 g9, 16877b g3, 4f9243 g2, 595c1f g10); 5 ring targets (07a4ac g3-5, 5a2f35 g4, dada00 g8) claimed/running.
  bg waiter bpsdk3i1h (res/wait_th3.log). Next: grep 'thin item|failed try|GAPNODE' in th3 target logs -> gate thin_item (thin2.py 9a4a8319 base 965dc5c4) if targets improve.
