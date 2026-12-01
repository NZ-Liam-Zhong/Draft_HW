# l2c STATE (L2 dev lane: no collision-free grasp + approach/no IK)
## Setup (done)
- Census copy + my 161 groups: ~/rss/l2dev/l2c/ref/mine.tsv (124 no-grasp, 37 approach/no-IK)
- Base toolkit = l2op LATEST l2tk_340c8a78 extracted in ~/rss/l2dev/l2c/base (planner_lib md5 23ca8515)
- bin/mktk.sh <overlay> -> builds+uploads l2c toolkit to jobpool/inputs/l2c/toolkit/ ; bin/q.sh <md5> <tag> <rep> SID:K.. queues
  jobs (owner l2c, never publish) using bin/l2cjob.sh (copy of l2job.sh: inputs/l2c, out/l2c, $6 repeats). jobs.txt = queued list.
- bin/glog.sh SID K : prints planner lines of the published fleet run.
## Findings so far
- no-grasp sub-clusters by top blocker: neighbours 36, container 32, support 25, wall 21. Biggest scene: pencil bench 07720ed (27 grp):
  pencils 6.4 mm with 1.4 mm gaps (pads 12 mm can't fit) and rows 2/3 within 70 mm of back_wall (palm half-length 70 mm along jaw axis).
  -> needs a separate/slide-away step before grasp (existing press-drag mechanism slide_to_edge is the closest) = DECISION likely.
## Running
- snap jobs (toolkit 5d5b62d5 = base + primitives.py snap press-pose search over roll x contact offset; diff ~/rss/l2dev/l2c/snap.diff,
  overlay ov_snap) on 5 snap 'no clear path to the press pose' groups; out jobpool/out/l2c/l2c_snap_*
- (23:15Z) none of the 13 l2c jobs claimed yet; ~59 prio-5 jobs queued. No local processes left running.
- diag jobs (toolkit b5cb57e4 = base + L2CDIAG logging only in planner_lib) on 8 groups; out in jobpool/out/l2c/l2c_diag_*
- (23:20Z) press jobs (toolkit cf74b573 = snap change + same search used by press() for buttons; diff press.diff, overlay ov_press)
  on 4 button groups (Video_0892 g0, Video_f5ba g0/g4, ae9b57 g0) + 4 seal groups whose check 0 fails on the snap press pose
  (0953fb g0, de8119 g0, e0c9e5 g0, 019fdcba g6); out jobpool/out/l2c/l2c_press_*. If press works it supersedes snap (gate cf74b573 file).
## Slide-to-free (DECISION A approved 23:31Z) -- (23:58Z)
- overlay ~/rss/l2dev/l2c/ov_slide (gap_connector 3a3b8c9e base fd38c9ae; mech_prims fef2bc75 base 2852c47f), diff slide.diff, toolkit 1e115174.
- queued l2c_slide_41d4e6_g{23,18,19,30,35,12,13,1}_1e1151 (repeats 1). Expect top-layer g18-23,g30-35 fixed; bottom-layer (covered) fail.
- q.sh bug fixed (unescaped $(md5sum) in heredoc broke setup check); slide jobs re-queued. Earlier 21 jobs OK.
- next: results -> if top-layer pass: run remaining top-layer groups + 10 strict-passing regression -> REQUEST GATE (2 files).
  bottom-layer: DECISION (task order top-first vs B) after g12/g13/g1 confirm.
## Bag cluster (approach/no-IK, ~10 groups) -- (2026-11-14T23:44Z)
- bec580 g2/g5/g7/g9/g11, 45336 g2/g3, bad978 g0, GX011138 g1, 019fe1f5 g0: all fail in gap_connector.bag_open_insert, FIRST _travel
  (lip gripper to 12 cm above lip pinch, or pin gripper) -> every chain incl. up-over fails => start or target pose itself in contact.
- diag toolkit 5e7c0021 (base + L2CDIAG travel hit logging in gap_connector._travel only; overlay ov_bagdiag) queued:
  l2c_bagdiag_{c39f94_g2,db926c_g2,3a7b1e_g0}_5e7c00. Read 'L2CDIAG travel' lines -> fix. NOTE gap_connector also touched by slide overlay -> merge.
- (2026-11-14T23:44Z) pool: 359 queued (63 prio-4 ahead), 0 l2c claimed, 32 l2c queued. Base LATEST still 340c8a78. Nothing running locally.
## Next
- (23:26Z) pool saturated (206 claimed/131 queued); 21 l2c jobs queued, none started. DECISION pencil bench (opt A slide-to-free) posted in OUT.md, waiting coordinator.
- on restart: gsutil ls jobpool/out/l2c/ ; snap results -> if fixed & no regression (queue 10 strict-passing groups with 5d5b62d5)
  -> upload to scratch/l2dev/l2c/snap_roll/ + REQUEST GATE (primitives.py). Check LATEST toolkit md5 (rebase if moved).
- read L2CDIAG lines (palm vs pad, which prim) -> choose fixable cluster.
## Inbox handled: 23:31Z DECISION A -> implemented (slide-to-free).
## Inbox handled (old): 23:20Z toolkit pinning -> q.sh now fetches l2cjob_dfda9f8f.sh by md5 (never overwrite shared l2cjob.sh; new script versions = new md5 file)
## (00:10Z 11-15) session 
- 36 l2c jobs claimed/running, 11 queued. diag results: GX011117 g0 coaster_01 on a coaster stack -> every side grasp hits lower coasters with padB (real; top pinch too wide?) -> candidate for slide_free too.
  41d4e6 g23 on base: now fails PLACE (no goal pose in pencil_box_2, 165 cands), not grasp -> compare with slide job.
- res/ = downloaded job outputs. bg watcher waits for >=4 slide outputs.
- (2026-11-15T00:14Z) snap 0/3 -> pdiag jobs (tk 2d402bd1, overlay ov_pdiag, result json carries pdiag hits) on 5 groups.
  bag fix: overlay ov_bag (= ov_slide + _stage_z in gap_connector; bag.diff vs ov_slide), tk aa5bc1cd, 8 jobs l2c_bag_*.
  pink_mat aabb scene issue reported in OUT.
- (2026-11-15T00:36Z) pencil slide jobs: all fail at doab_eval goal pose (not grasp) -> slide gate HELD; asked in OUT who owns goal pose.
  snap cause = horizontal press dir -> body in table. ov_tilt (primitives.py, tilt.diff vs base cde58177), tk e8949905, 13 jobs l2c_tilt_*.
  pending: l2c_bag_* (aa5bc1), l2c_tilt_*, pdiag 18e68f/5ccf64 (buttons). Next: slide-to-free on non-pencil no-grasp groups (pick top-layer/neighbour clutter).
- (00:37Z) slide 1e1151 queued on d40ab1 g1,2,4,6,8,15 + tray_top ae4dd8 g3, 706f31 g5, 47a947 g2, 626e54 g2. Watch: l2c_slide_*, l2c_bag_*, l2c_tilt_*.
- (00:54Z) bag v1 (aa5bc1): 0/6 pass; g2 got to lip pinch -> guard finger contact right_link_3 (arm sits at mouth end). bag v2 = lip pinch spot search
  (both mouth ends then lip spots, first with clear column+drop+pinch pose) in ov_bag, tk a4384edd, 10 jobs l2c_bag2_*.
  tilt (e89499): de3d7c still blocked, buttons 18e68f/5ccf64 still blocked. tdiag (tk 91a1f971 = tilt + pose hits) on de3d7c g0, 5f6a08 g0.
  slide d40ab1/tray_top results pending.
- (01:17Z) SNAP ROOT CAUSE: part lies beside & below its seat (push dir z>0.1) -> push can't lift; 9c300e stalled 'offset 26.6 mm'.
  Fix ov_seat (primitives.py base cde58177; seat.diff, 5 lines): snap returns 'place it first' when dist>8mm & d_z>0.1 -> existing gap_connector._seat_place.
  tk f474021e, 9 jobs l2c_seat_* (5 snap + 4 seal). Tilt/press-search overlays (ov_tilt/ov_press/ov_snap) = superseded unless buttons need them.
  Bag: scene arm at lip; 0 pass after v2 -> deprioritised. Pencils d40ab1: slide refused (press touches neighbours) -> end-push idea needs DECISION.
- (2026-11-15T01:34:31Z) NEW CLUSTER flat parts (~35 no-grasp groups: target <=5 mm thick lying flat -- fragments, tags, cards, rings, leaflets,
  hex key, refills): fleet graphs only tried pick_place; existing fence_scoop+carry_held passes EM1-0114 g9 (L2g hand graph).
  Fix ov_flat: gap_connector.pick_place -> on final 'all collide' grasp failure of a flat part: fence_scoop, else edge_pinch(lift),
  then carry_held (GuardViolation re-raised). diff flat.diff, file md5 979489bf base fd38c9ae, tk 00236be9. 10 jobs l2c_flat_* prio 4
  (groups in /tmp/l2c_flat.txt, also in jobs.txt). q.sh now PRIO env (default 4).
  Pending: l2c_seat_* (9, claimed), l2c_bag2_* (claimed), l2c_flat_* (queued). Next: seat+flat results -> regression 10 strict -> GATE.
  ov_flat and ov_slide both touch pick_place in gap_connector -> merge if both gate.
- (2026-11-15T01:36:56Z) seat 9c300e g0 (f47402): seat_place now runs ('placed 8 mm above its seat') but snap after it still 'no clear path to the press pose'.
  -> ov_sdiag = ov_pdiag + seat.diff (tk 0e7db5c9), jobs l2c_sdiag_{9c300e,5f6a08}_g0_0e7db5 (prio 4): read pdiag hits in result json.
  tray_top/support_ring slide jobs (ae4dd8 g3, 626e54 g2, 47a947 g2, 706f31 g5): slide finds no spot (ring is UNDER tray_top, 540 hits) -> not slide;
  graph order ring-before-tray + tray_top top pinch slips (0.65 kg, 494 mm) -> reported as not-my-lane.
  Still running: 9 seat, 6 flat, bag2 3a7b1e. On restart: res for l2c_flat_*, l2c_seat_*, l2c_sdiag_* (gsutil ls jobpool/out/l2c/).
- (2026-11-15T01:54Z) flat 347354 g0: fallback ran, fence_scoop no placement (pads/window hit heap tags), edge_pinch no room -> heap clutter.
  seat: 0953fb g0 + c2674e g0 still 'no clear path to the press pose'; e0c9e5 g0 start_trivial. Awaiting sdiag.
  NEW ov_auto = ov_flat + auto clear_blockers (pick_place: graph clear_blockers=0 & 'all collide' -> move up to 2 loose blockers aside,
  skipping supports/containers via _supports) ; auto.diff vs ov_flat; gap_connector md5 31cfdf76 (base fd38c9ae); tk 453dd889.
  57 non-pencil groups with loose Object as top blocker; fleet graphs almost never set clear_blockers. 10 jobs l2c_auto_* prio 4.
  If auto passes -> it supersedes ov_flat as the gap_connector gate file (contains flat too).
- (2026-11-15T02:20Z) flat results (00236b): 0 wins so far. 0ed167 g3 strict pass but via graph t2 (flat fallback failed first) -> not attributable.
  hex_key (601d78 g6): fence presser never loads (press_n 0 at dz -0.8 mm), drag stalls; end pinch closes past it. ring_1 (bec580 g0): drag hits 35 N (tray rim).
  1ded8d workpiece: palm hits machine bed. 1a0282: start_refused (scene/runner, not mine). -> flat deprioritised (primitive-level fence_scoop work).
  auto (453dd8): reka 1b4829 g4 nut_02 now past grasp -> fails path (goal mate hits cover_1, not my lane); 019fd6be yellow_clip: blocker frame ungraspable.
- (2026-11-15T03:10Z) FLAT WIN: EM1-0114 g10 (fragment_03) strict pass via flat_retry fence_scoop(end_pinch)+carry_held (l2c_flat_0de508_g10_00236b).
  flat total: 1 win / 9 run (others: fence presser press_n 0 everywhere -> stalls; heaps; 2 timeouts 1ac43a g3, 94dc01 g5).
  auto (453dd8): 0 wins / 8: blockers are themselves blocked (tag heaps, rings, fragments) or are assemblies (media_player!) -> DROPPED (risk > value).
  regression: 10 strict groups (reg10.txt, distinct scenes, seed 20261115) with flat tk 00236be9: jobs l2c_reg_*_00236b prio 4.
  next: reg all strict -> upload flat to scratch/l2dev/l2c/flat_fallback/ + REQUEST GATE gap_connector 979489bf base fd38c9ae.
  sdiag 5f6a08 g0: still 'no clear path to the press pose' -> read pdiag hits from result json.
- sdiag 5f6a08 g0: seat_place leaves head 9 mm off & below seat -> snap refuses again; later attempts slip (round_massage_head 'slipped', 0.113 m off grasp in transit) -> seat cluster PARKED (slip/grasp physics, not approach).
- (2026-11-15T03:30Z) reg (00236b) 4/10 back: 2 pass (ba7f32 g7, e62645 g0), 2 fail WITHOUT flat fallback firing:
  71e703 g0 (doab_eval no L1 goal pose, paper_stack) and c051e1 g1 (motherboard_screw all collide; not flat). Likely not my diff ->
  base controls queued with base tk 340c8a78 (copied to inputs/l2c/toolkit): l2c_regbase_{71e703_g0,c051e1_g1}_340c8a.
  6 reg still claimed. Gate flat only after controls confirm base also fails these 2.
- (2026-11-15T03:41:16Z) reg (00236b) 7/10 back: pass 3 (ba7f32 g7, e62645 g0, 19a2cd g2); fail 4: 71e703 g0 (goal pose), c051e1 g1 (screw; flat fallback DID fire
  but failed - grasp fail either way), 8f13a9 g2 (palm guard support_ring, no flat), ce73a4 g1 (bag lip guard, no flat). 3 reg still claimed
  (ce7cac g1, d6b7f1 g13, fd1cba g4). Base controls: l2c_regbase_{71e703_g0,c051e1_g1,8f13a9_g2,ce73a4_g1}_340c8a. Gate flat only if base fails these too.
  Open question: does flat fallback's physical scoop on c051e1 change later graph attempts? compare with base control.
- NEW cluster hinge arc (6-7 groups: sunglasses 16a5a5 g8/11/14/17, 7af68b g0, GX011176 g0, 3da8c7 g13): mech_prims.hinge_arc returned
  'no clear path to a X push pose' on the FIRST clear push pose whose pre-pose travel failed, never trying other poses or width pinch.
  ov_arc: skip unreachable poses (set), continue; cap 60. arc.diff, mech_prims 045e4aff base 2852c47f, tk 3409abc1. jobs l2c_arc_* (5).
- Inbox: nothing new since 00:02Z.
- (2026-11-15T03:57:32Z) regbase 8f13a9 g2 died in toolkit fetch ('Terminated', runner-side) -> requeued as l2c_regbase2_8f13a9_g2_340c8a.
  arc 7af68b g0 (3409ab): new code ran, all poses tried: 'no palm-clear push pose or width pinch at value 0' for box flaps -> real, no win.
  Waiting: 4 arc, 3 reg, 4 regbase(+2), 2 bagdiag (all claimed). Gate flat only after regbase controls. Inbox: nothing new.
- (2026-11-15T04:14:19Z) ARC WIN: 3da8c7 g13 (box_01 dust_b_hinge) strict PASS with arc tk 3409abc1 (fleet base failed same node 'no clear path to a tip push pose').
  arc others: sunglasses 16a5a5 g8/g14 'no palm-clear push pose or width pinch' (real), GX011176 g0 'joint stopped at 0' (push engages, no motion), 7af68b g0 real.
  queued: arc regression l2c_regarc_*_3409ab (10, reg10.txt) + extra arc l2c_arc_{c9d98c_g22,595c1f_g1,690f84_g5}_3409ab.
  regbase 8f13a9 (340c8a) FAILED again 'toolkit not in inputs/l2c' though it is now there (copy race) -> regbase2 still pending.
  next: regarc all pass/same as base -> upload arc to scratch/l2dev/l2c/hinge_arc_skip/ + REQUEST GATE mech_prims 045e4aff base 2852c47f.
  flat gate still waits for regbase controls (71e703, c051e1, ce73a4, 8f13a9) + 3 reg (ce7cac, d6b7f1, fd1cba).
- (2026-11-15T04:31:58Z) regbase ce73a4 g1 (340c8a) also FAILS (grasp backing_card 'no parallel-jaw slice') -> flat not to blame there. Still pending: regbase 71e703/c051e1 (queued),
  regbase2 8f13a9 (claimed), reg ce7cac/fd1cba (requeued), d6b7f1 (claimed), all 10 regarc (queued). Pool ~678 queued.
  arc 595c1f g0, 690f84 g8/g14: fail 'primitive slide ...: no prismatic joint carries' = graph used mech.slide on a REVOLUTE joint.
  Census: 66 groups fail that way (6 mine = the sunglasses/7af68b/GX011176 approach groups, 48 articulated family).
  NEW ov_jdisp: gap_connector.slide -> if body has no prismatic but a revolute joint, call self.hinge (same joint coordinate, rad).
  jdisp.diff, gap_connector 776046fa base fd38c9ae, tk 85176bea; 10 jobs l2c_jd_* (6 mine + 4 articulated). NOTE posted for l2op.
  Next: jd results; if wins -> merge with ov_flat (both gap_connector) for the gate + regression.
- (2026-11-15T04:49:07Z) jd (85176b) 595c1f g0 + 690f84 g11: dispatch works (slide->hinge runs) but hinge fails 'no clear path to a tip/vert push pose' = the arc bug -> needs arc fix too.
  MERGED overlay ov_merge = gap_connector flat+jdisp (27f40517 base fd38c9ae, diff ~/rss/l2dev/l2c/merge_gc.diff) + mech_prims arc (045e4aff base 2852c47f); tk ec77a186.
  jobs l2c_mrg_{690f84_g11,0de508_g10,c9d98c_g13}_ec77a1 (prio 4): jd+arc test + re-check flat win + arc win on merged tk. This merged tk = the gate candidate.
  reg flat (00236b): pass ba7f32 g7, e62645 g0, 19a2cd g2, fd1cba g4; fail-also-on-base 71e703 g0 (path), ce73a4 g1; ce7cac g1 start_refused (scene; arc tk same);
  pending d6b7f1 g13 + base controls c051e1 g1, 8f13a9 g2 (regbase2). regarc: 19a2cd pass, 71e703/c051e1/ce7cac same as flat run; 6 claimed.
  Live LATEST still 340c8a78. All l2c jd/reg/arc jobs are claimed (none queued).
  next: mrg + remaining reg/regarc/jd -> regression 10 strict on ec77a186 (reuse reg10.txt) -> one REQUEST GATE for 2 files.
- regression on merged tk queued: l2c_regm_*_ec77a1 (10, reg10.txt)
- (2026-11-15T05:10Z) LATEST moved to b1022806 (changes doab_eval/level1/level2 only; gap_connector fd38c9ae + mech_prims 2852c47f unchanged -> no rebase needed).
  mrg 0de508 g10 (ec77a1) strict PASS (RESULT.md prints 'strict None' = display bug; json pass_strict True). regm 71e703 g0/c051e1 g1 = same fail as base.
  Gate package staged ~/rss/l2dev/l2c/stage/merge (2 py + 2 diffs + MD5.txt). Waiting: 8 regm, mrg 690f84 g11/c9d98c g13, regbase c051e1/8f13a9.
  bg watcher (until >=11 regm/mrg outputs). Then: table -> upload scratch/l2dev/l2c/merge_flat_arc_jdisp/ -> REQUEST GATE.
  wall sub-cluster = only pencil bench (held, goal-pose lane).
- (2026-11-15T05:57:04Z) GATE REQUESTED merged (gc 27f40517, mp 045e4aff) -> scratch/l2dev/l2c/merge_flat_arc_jdisp/. Pending: regm d6b7f1 g13, regbase c051e1 g1, regbase d6b7f1 g13 (queued, 340c8a).
  Next session: check those 3; if base passes d6b7f1 but merged fails -> NOTE retract. Then next cluster (remaining: neighbours/container no-grasp; bag/seat/button parked).
- (2026-11-15T05:59:58Z) bagdiag read: bag lip pose inside scene YAM arm (right_arm links) for bec580 + 45336; 3a7b1e lip inside upper_bin (static).
  DECISION posted (YAM arm retract in L2 scene setup, owner l2op). NOTE to l2d (gap_connector bag change f64ebe40, merge). regbase2 8f13a9 fails on base too.
  Waiting: gate merge_flat_arc_jdisp; regbase c051e1 g1, regm/regbase d6b7f1 g13; YAM decision. Remaining clusters are scene-specific (see OUT).
- (2026-11-15T06:10:15Z) Inbox 06:05Z handled (YAM -> l2op; gates forwarded; NOTE posted re l2op hex mech_prims 75d00dab, not found in scratch). WAITING posted.
  Still pending: regbase c051e1 g1, regm/regbase d6b7f1 g13 (no outputs yet). On restart: check those; if base passes d6b7f1 but merged fails -> retract gate.
  If l2op mech_prims gates first -> rebase arc.diff onto it and re-run 3da8c7 g13 + 690f84 g11.
- (2026-11-15T06:12:08Z) regm + regarc d6b7f1 g13 both fail (timeout/budget) at t1 doab_eval goal pose + t2 slipped, before any l2c code -> likely base. regbase d6b7f1/c051e1 (340c8a) CLAIMED (running). Note posted in OUT.
  On restart: gsutil cat jobpool/out/l2c/l2c_regbase_{d6b7f1_g13,c051e1_g1}_340c8a/RESULT.md ; if base passes d6b7f1 -> retract gate. Inbox: nothing new since 06:05Z.
- (2026-11-15T06:27:41Z) regbase c051e1 g1 fails on base too (posted). Only regbase d6b7f1 g13 pending (claimed). LATEST b1022806. Inbox: nothing new since 06:05Z.
  On restart: gsutil cat jobpool/out/l2c/l2c_regbase_d6b7f1_g13_340c8a/RESULT.md ; base pass -> retract gate, else nothing.
- (2026-11-15T06:43Z) regbase d6b7f1 g13 (340c8a) still no output. LATEST b1022806 (unchanged). Inbox: nothing new since 06:05Z. Session ended (waiting only).
  On restart: gsutil cat jobpool/out/l2c/l2c_regbase_d6b7f1_g13_340c8a/RESULT.md ; base pass -> retract gate, else nothing.
- (2026-11-15T06:59:08Z) regbase d6b7f1 g13 (340c8a) still claimed, no output. LATEST b1022806. Inbox: nothing new since 06:05Z. Session ended (waiting only). Same restart step as above.
- (2026-11-15T07:14:49Z) regbase d6b7f1 g13 (340c8a) re-claimed 06:41Z, still running, no output. LATEST b1022806. Inbox: nothing new since 06:05Z. Session ended (waiting only). Same restart step.
- (2026-11-15T07:30:22Z) regbase d6b7f1 g13 (340c8a) still claimed, no output. LATEST b1022806. Inbox: nothing new since 06:05Z. Session ended (waiting only). Same restart step.
- (2026-11-15T07:45:41Z) regbase d6b7f1 g13 (340c8a) still no output. LATEST b1022806. Inbox: nothing new since 06:05Z. Session ended (waiting only). Same restart step.
- (2026-11-15T08:01:03Z) regbase d6b7f1 g13 fails on base too (timeout) -> all reg controls done, gate stands, posted in OUT. LATEST b1022806. Inbox: nothing new since 06:05Z.
  Nothing pending of mine except gate + YAM (l2op). On restart: check inbox / gate outcome / LATEST change (rebase arc/gc if l2op mech_prims 75d00dab or gc moves).
- (2026-11-15T08:16:28Z) No change: LATEST b1022806, gate merge_flat_arc_jdisp pending, inbox nothing new since 06:05Z. Session ended (waiting only). Same restart step.
- (2026-11-15T08:32Z) LATEST moved to e5352938: gap_connector fd38c9ae, mech_prims 2852c47f, planner_lib 23ca8515, primitives cde58177 all unchanged -> gate merge_flat_arc_jdisp needs no rebase. Inbox: nothing new since 06:05Z. Session ended (waiting only). Same restart step.
- (2026-11-15T08:47:11Z) No change: LATEST e5352938, gate merge_flat_arc_jdisp pending, inbox nothing new since 06:05Z. Session ended (waiting only). Same restart step.
- (2026-11-15T09:02:38Z) GATE DEPLOYED: LATEST 6d163f76 has gc 27f40517 + mp 045e4aff (mine). Posted in OUT. Inbox: nothing new since 06:05Z. Nothing pending.
  Any future change must use base gc 27f40517 / mp 045e4aff. On restart: inbox; LATEST; YAM retract (l2op) -> then re-run bag groups (bec580, 45336) on live.
- (2026-11-15T09:17:58Z) No change: LATEST 6d163f76 (my gate live), inbox nothing new since 06:05Z, YAM retract not yet in LATEST. Session ended (waiting only). On restart: inbox; LATEST; if YAM retract lands -> re-run bag groups bec580/45336 on live.
- (2026-11-15T09:33Z) No change: LATEST 6d163f76 (my gate live), inbox nothing new since 06:05Z, YAM retract not yet in LATEST. Session ended (waiting only). Same restart step.
- (2026-11-15T09:48:29Z) No change: LATEST 6d163f76 (my gate live), inbox nothing new since 06:05Z, YAM retract not yet in LATEST. Session ended (waiting only). Same restart step.
- (2026-11-15T10:03:44Z) No change: LATEST 6d163f76 (my gate live), inbox nothing new since 06:05Z, YAM retract not yet in LATEST. Session ended (waiting only). Same restart step.
- (2026-11-15T10:18:52Z) No change: LATEST 6d163f76 (my gate live), inbox nothing new since 06:05Z, YAM retract not yet in LATEST. Session ended (waiting only). Same restart step.
- (2026-11-15T10:34Z) No change: LATEST 6d163f76 (my gate live), inbox nothing new since 06:05Z, YAM retract not yet in LATEST. Session ended (waiting only). Same restart step.
- (2026-11-15T10:49Z) LATEST moved to 8251d159: my gc 27f40517 + mp 045e4aff still live; planner_lib now 09ff6d75 (not mine); no YAM retract in level2.py yet. Inbox: nothing new since 06:05Z. Session ended (waiting only). Same restart step.
- (2026-11-15T11:04Z) No change: LATEST 8251d159 (my gate live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T11:20Z) No change: LATEST 8251d159 (my gate live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T11:35:28Z) No change: LATEST 8251d159 (my gate live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T11:50:42Z) No change: LATEST 8251d159 (my gate live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T12:06:00Z) No change: LATEST 8251d159 (my gate live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T12:21:25Z) LATEST moved to 817c4a77: my gc 27f40517 + mp 045e4aff still live; level2.py now 1c1af7d5 but no YAM retract code (grep right_arm/home empty). Inbox: nothing new since 06:05Z. Session ended (waiting only). Same restart step.
- (2026-11-15T12:36:41Z) No change: LATEST 817c4a77 (my gate live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T12:51:49Z) No change: LATEST 817c4a77 (my gate live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T13:07Z) LATEST moved to 11a54b8f: gc now 82cf3ed5 (= my 27f40517 + l2b _screw_seat_route, additive; my code intact), mp 045e4aff (mine), level2.py 1c1af7d5 (no YAM retract yet). Future gc changes base 82cf3ed5. Inbox: nothing new since 06:05Z. Session ended (waiting only). Same restart step.
- (2026-11-15T13:22Z) No change: LATEST 11a54b8f (my gc code + mp 045e4aff live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T13:37:49Z) No change: LATEST 11a54b8f (my gc code + mp 045e4aff live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T13:53:04Z) No change: LATEST 11a54b8f (my gc code + mp 045e4aff live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T14:08:25Z) LATEST moved to 0bf41dc1: only planner_lib changed (ee49720b, not mine); gc 82cf3ed5 + mp 045e4aff (my code) live; level2.py 1c1af7d5 (no YAM retract yet). Inbox: nothing new since 06:05Z. Session ended (waiting only). Same restart step.
- (2026-11-15T14:23:41Z) No change: LATEST 0bf41dc1 (my gc code + mp 045e4aff live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T14:38:57Z) No change: LATEST 0bf41dc1 (my gc code + mp 045e4aff live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T14:54:11Z) No change: LATEST 0bf41dc1 (my gc code + mp 045e4aff live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T15:09:29Z) No change: LATEST 0bf41dc1 (my gc code + mp 045e4aff live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T15:25:00Z) LATEST moved to 1fc29ddd: gc d678cae5 + mp 48a94a73 = my code intact + others' additive plug/screw code; level2.py 1c1af7d5 (no YAM retract yet). Future gc/mp changes base d678cae5/48a94a73. Inbox: nothing new since 06:05Z. Session ended (waiting only). Same restart step.
- (2026-11-15T15:40:15Z) No change: LATEST 1fc29ddd (my gc/mp code live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T15:56Z) LATEST moved to 329fa824: gc d678cae5 + mp 48a94a73 + level2.py 1c1af7d5 unchanged (my code live, no YAM retract yet). Inbox: nothing new since 06:05Z. Session ended (waiting only). Same restart step.
- (2026-11-15T16:10:56Z) No change: LATEST 329fa824 (my gc/mp code live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T16:26Z) No change: LATEST 329fa824 (my gc/mp code live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T16:41Z) No change: LATEST 329fa824 (my gc/mp code live), inbox nothing new since 06:05Z, YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T16:59:35Z) Inbox 16:52Z (l4k no gap_src) handled: 0 of 162 l2c results ran on l4k -> nothing to re-post (posted in OUT). LATEST ac623a67: gc d678cae5/mp 48a94a73/level2 1c1af7d5 unchanged, no YAM retract. Session ended (waiting only). Same restart step.
- (2026-11-15T17:00:30Z) No change: LATEST ac623a67 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T17:15:39Z) No change: LATEST ac623a67 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T17:30:55Z) No change: LATEST ac623a67 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T17:46Z) No change: LATEST ac623a67 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T18:01Z) No change: LATEST ac623a67 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T18:17Z) LATEST moved to b703a763: gc d678cae5/mp 48a94a73/level2 1c1af7d5 unchanged (my code live, no YAM retract yet). Inbox: nothing new since 16:52Z (handled). Session ended (waiting only). Same restart step.
- (2026-11-15T18:32Z) No change: LATEST b703a763 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T18:47Z) No change: LATEST b703a763 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T19:02Z) No change: LATEST b703a763 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T19:17:52Z) No change: LATEST b703a763 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T19:33:21Z) LATEST moved to 0aa4a2c3: gc d678cae5/mp 48a94a73 unchanged (my code live); level2.py now 11678400 = gripper park fix, no YAM retract. Inbox: nothing new since 16:52Z (handled). Session ended (waiting only). Same restart step.
- (2026-11-15T19:48:37Z) No change: LATEST 0aa4a2c3 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T20:03:52Z) No change: LATEST 0aa4a2c3 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T20:19:06Z) No change: LATEST 0aa4a2c3 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T20:34:29Z) LATEST moved to 1d0a6365: gc d678cae5/mp 48a94a73/level2 11678400/planner_lib ee49720b unchanged (my code live, no YAM retract yet). Inbox: nothing new since 16:52Z (handled). Session ended (waiting only). Same restart step.
- (2026-11-15T20:49Z) No change: LATEST 1d0a6365 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T21:04:53Z) No change: LATEST 1d0a6365 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T21:20:22Z) LATEST moved to 6e34c373: gc d678cae5/mp 48a94a73/level2 11678400 unchanged (my code live, no YAM retract yet); planner_lib now 3ee30fe8 (not mine). Inbox: nothing new since 16:52Z (handled). Session ended (waiting only). Same restart step.
- (2026-11-15T21:35Z) LATEST moved to 26665839: gc 965dc5c4 + mp 62e11ffd (my flat/jdisp/arc code intact; others' additions), level2 56585f70 (no YAM retract yet), primitives f62ec852. Future gc/mp changes base 965dc5c4/62e11ffd. Inbox: nothing new since 16:52Z (handled). Session ended (waiting only). Same restart step.
- (2026-11-15T21:51Z) No change: LATEST 26665839 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T22:06:16Z) No change: LATEST 26665839 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T22:21Z) No change: LATEST 26665839 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T22:36:41Z) No change: LATEST 26665839 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T22:52:02Z) No change: LATEST 26665839 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T23:07Z) LATEST moved to ab8a7130: gc 965dc5c4/mp 62e11ffd/level2 56585f70/primitives f62ec852 unchanged (my code live, no YAM retract yet); planner_lib 3ee30fe8. Inbox: nothing new since 16:52Z (handled). Session ended (waiting only). Same restart step.
- (2026-11-15T23:22:40Z) No change: LATEST ab8a7130 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T23:37:57Z) No change: LATEST ab8a7130 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-15T23:53:06Z) No change: LATEST ab8a7130 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
- (2026-11-16T00:08Z) No change: LATEST ab8a7130 (my gc/mp code live), inbox nothing new since 16:52Z (handled), YAM retract not yet seen. Session ended (waiting only). Same restart step.
