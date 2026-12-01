# Evaluator state -- evaluator 2 (successor of a61367a9b91a95434), updated 2026-11-14 ~08:00Z
Owner row in scratchpad/deploy/OWNERS.md: "evaluator 2 ... deploys as --owner evaluator2". Files owned:
isaac_doab/doab_eval.py, level1.py, twin_info.py, measure_start.py (all GATED: deploy needs deploy/tests/<md5>.json).
Previous long-form state: STATE_evaluator.md.bak_0800 (same dir).

## LIVE (shared_deploy status) -- Release O, deployed 2026-11-14 06:02Z on 10 VMs
doab_eval 3ba10266, twin_info dd087855, level1 9df9422c, measure_start 85838bd0 (gate report tests/3ba10266.json, 113 cases)
rss-fix-l4m was UNREACHABLE: still Release N there (doab_eval 7bc4ab57, twin_info 8b7a634c). When it is back: deploy
twin_info FIRST (--base 8b7a634c) then doab_eval (--base 7bc4ab57) -- O's doab_eval refuses bag pockets with an old twin_info.
Release O = bag_pocket "film on both sides" along the bag's LAYER axis: twin_info layer_axes / layer_axes_detail from the
entity's own surface() (paired top/bottom grid nodes): stock -> +z (unchanged), remapped (uniform, >20 deg off z, e.g.
2dc16d71 standing collection_bag +y) -> that axis, non_uniform (folded/L pouches) and no_pairs (custom meshes) -> +z as
before, flagged in the check's box string; unreadable entity -> Unmeasurable. Film SUPPORT keeps spec +z. Old twin_info
caches are topped up by pass 1 (no VERSION bump, pose maps kept). Sources: evr3/relO/.

## IN FLIGHT -- Release Q combined gate on rss-fix-l4i (started 07:51Z, ~75 min)
l4i: ~/rss/isaac_doab/regress/relQ_gate.sh -> compare_relQ.log (ends with "GATE_DONE rc=N"); results/<md5>.json.
Toolkit ~/rss/isaac_doab_relQ:
- doab_eval 9aaf819a (evr3/relQ/) = O + (a) fixer 7c's convexHull film-in-item test (Release P content: hull colliders tested as
  their hull, boxes identical) + (b) bag-pocket detail for deformable items (det.centroid{pocketed,film_counts,xyz},
  share_in_film_box; values identical; for 61ffc4dc) + (c) KILLPG FIX _reap_group_on_exit: SIGTERM/HUP/INT or exit of
  the caller SIGKILLs the pose-map build's process group (019fe12e: 7b's 25-min timeout left the build orphaned).
- level1 a7e271c4 (evr3/relO_crease/) = live 9df9422c + fixer 7b's CREASE hook (crease_runtime.apply_before_attach after
  apply_goal, before attach; result["creased"]) + my change: ImportError while a stage has rss:crease:yieldAngle>0 ->
  RuntimeError (never run marked sheets elastic).
- level2/mech_runtime 10991b7b (fixer 1zb a8ad70a3162e5dbd5; v2 screw rethread + 7b tape stick peel_law + every _Screw measure
  in the host frame + diag keys). 1zb deploys it, not me.
- twin_info dd087855, measure_start 85838bd0 (live).
New suite cases (123 total; backups cases.json.bak_preQ / run_suite.py.bak_preQ, earlier bak_preP / bak_preO):
unit_reapgroup; crease_7543_open110 / crease_7543_sub10 (cases/crease_7543: 1zb exporter-e967b220 bundle 9a60f628 + 7b goals;
run_case.py; field vs_written.cardboard_box.aligned_err_p95_m -- creased 0.028 m vs elastic 0.184 m; creased_n 1 / 0);
rt_jolt_1ddaa_{none,tray,frame_push,frame_twist,screw_below,screw_above} (cases/jolt_1ddaa, bundle e2b2b80d, jolt_test.py,
10 N / 1 N.m; never record 30 N goldens); unit_hullfilm (8 lines); unit_layeraxis; sack_layers_2dc16d71 (rings checks 0-3
volatile). FEATURES: layer_axis, hull_film, reap_group; RT_FEATURES rt_host_frame ("weld_dp_mm"); LEVEL1 crease.
Release P (doab_eval 944f7f3b) gate FAILED only on unit_film_enclosure = harness (stub lacked _collider_convex; stub fixed,
identical ENCTEST on O and P). P never deployed; superseded by Q. Quarantined, not gating: grain_tmpl_EM1-0956.

ON Q PASS (in this order):
1. rm ~/rss/doab_level2gap/HOLD on l4i (the L2 HOLD -- set by me; L2g may run <=2 gap ops when it is absent).
2. L2h deploys mech_prims 90a24824; then 1zb deploys mech_runtime 10991b7b (--base b6e9b150) and usd_export e967b220.
3. I deploy doab_eval 9aaf819a (--base 3ba10266) and level1 a7e271c4 (--base 9df9422c) via
   cd scratchpad/deploy && python3 shared_deploy.py deploy --file isaac_doab/<f> --src <relQ|relO_crease file> --base <md5> --owner evaluator2
4. Inject (scratchpad/l1rs/inject.tsv, under flock inject.tsv.lock; FROZEN1000_PATHS names): 0ebed0ea (hull) + any 7c names,
   61ffc4dc (pocket detail), GX011116 + raw_7543ceeac700 once their crease exports are NAS-released.
5. Notify 7c acc7180e2814719e6, 7b a1f0170406004f9d7, 1zb a8ad70a3162e5dbd5, coordinator.
ON Q FAIL: split with run_suite.py --only <ids> on toolkits relO (+level1 / +level2 variants) to find the owner; send
runtime failures to 1zb with case, old and new values. Never re-record goldens without the owner's written reason.

## NEXT -- Release R (level1 only): VOLBIND (fixer 7d, VM agent on l4k ~/rss/agents/f7d/, OUT.md REQUEST 08:35Z;
## evidence gs://rss-frozen1000-sync/scratch/f7d/; 7d cannot receive messages -- reply via the coordinator)
- level1 38e81019 (evr3/relR/level1.py) = a7e271c4 (crease) + 7d's level1_volbind.diff a5d62cb4 (volume_bind_pose: bind pose =
  rest for every volume TetMesh before attach + in apply_deformable_points; hunk 4 placed by hand after the crease block)
  + my refusal: a volume body SKIPPED (other point mesh under it) whose start extent differs from rest (|s-1|>1e-3) ->
  RuntimeError (PhysX would silently rescale rest + mass).
- Suite case volbind_beam (cases/volbind/volbind_case.py = 7d's repro_min beam, fixed variants bound by the TOOLKIT's
  level1.volume_bind_pose): trial on R: nobind 0.5 / 0.8, bound 0.9999 / 1.0, idempotent, skip flagged. Registered
  (124 cases, LEVEL1 feature volbind, bak_preR). GX011128 goal case NOT added (7d's base/dev fail the same checks; only
  `stable` differs, which compare() does not check).
- Toolkit l4i ~/rss/isaac_doab_relR (= relQ files + level1 38e81019). Gate AFTER Q passes and deploys; then deploy level1
  --base a7e271c4 together with 1zb's exporter volbind half (usd_export c0e190c0 diff -> c2b903c0; must be merged with
  fixer 7e's _volume_deformable edit). Also needed (other lanes): level2.py (L2g) and rss_isaac_export/isaac_check.py (1zb)
  call volume_bind_pose before attach for OLD bundles. Re-export list: 7d census/rescaled13.txt (release pipe).

## INCOMING
- 019ff5d7 (fixer 1an, via 1zb): level1 apply_goal must re-seat a goal-"stuck" stick bond (localPositionsSrc1 from the
  goal-pose contact). Agreed in principle; waiting for 1zb's tape export params (bonded particle indices/body?).
- 1zb tape stick_test results (raw_3696cdb0f993, 019fd9b5_seg_2, 019ff5e2_seg_2) -> add as rt cases.

## PROCESS (unchanged)
- Gate on rss-fix-l4i only: BEFORE a gate `touch ~/rss/doab_level2gap/HOLD`, wait until no level2gap/run_gap.py runs and
  the GPU is clear; --jobs 3; remove HOLD after. Fetch l4i cases.json before editing (record runs rewrite it).
- run_suite.py --upload uploads tests/<md5>.json for every toolkit file ONLY on a pass.
- VMs: ssh -o BatchMode=yes <vm>.<zone>.domino-514406 (see deploy/AUTH_WORKAROUND.md); bucket ops only via a VM.
- Re-scores only on NAS-released versions via inject.tsv (`sid<TAB>reason[<TAB>env:K=V ...;minutes:N]`).
  Queue order (coordinator): TARGETED first, then RELEASE_LOG order; screw re-exports arrive as release rows -- never inject them.
- Kill only by PID filtered to my own paths (isaac_doab_rel*, eval2_dbg, relX_gate.sh). Report problems + milestone counts only.

## STATUS / FINDINGS (2026-11-14)
- Release M re-score (49 unique IDs; ev2/mcount.py): at 07:04Z 44 finished -- VALID 22 (17 flipped), NOT_VALID 20 (1 flip
  VALID->NOT SHOWN: GX011138, goal/seal trade-off, fixer 1aa), 2 toolkit-suspect rows (019ffb05 resolved by fixer 1i;
  61ffc4dc -> Q pocket detail), 0 infra; 5 running. 16 of the IDs re-queued as NEW release rows (not M leftovers).
- Screw re-exports (fx1r/reexported_scenes.txt, 189): started (07:04Z: 15 done, 4 running, 9 queued) -- no capacity alert.
- 77a9ce61 (fixer 1aj): verdict (b) -- bottom band links pass THROUGH the bottom film (16 film pts above within r, none
  below within 14 mm; 7.5 mm particle spacing); no evaluator change. Data l4m:~/rss/eval2_dbg/n1_links.json.
- 2dc16d71: Release O fixed the sack pocket; fixer 1ak re-seated rings, staged ACCEPTED (5/5 L1 on O).
- 00be8c5b (coordinator question): live level1 already excludes seal/stick strips from the 20 mm list; its instability
  is cases/rings + bag_3 drift + seal breaks (fixer 3d goal). No evaluator change.
- 019fe12e: not a hang -- uncached pose-map build (2400 s limit) vs 7b's 25-min timeout; orphan fixed in Q (killpg).
- Layer-axis scan of staged twins (l4e/l4d/l4b/l4: ~/rss/eval2_dbg/layer_scan.tsv): remapped bags in 2dc16d71,
  26552dad, b0d62d1d, GX011100, GX011341, 019fdc42, 019ff5d7 -- only 2dc16d71 has containment INTO such a bag.

## Older open items (from evaluator 1)
- Ring material-point pocket fallback (evr3/ring_attempt_doab_eval.py) only if a real case needs it.
- EM1-1444 / 898c69ae injected with long pose-map env; 63eb4b3d, Video_1317 handed to the re-score service.
- Rigid-fallback audit: ~/Desktop/frozen1000_rigid_fallback_audit.csv (A 62 / B 5 / C 4).

## Contacts
fixer 1zb a8ad70a3162e5dbd5 (exporter/mech_runtime owner); 7b a1f0170406004f9d7 (crease); 7c acc7180e2814719e6 (hull);
1ak a5970a00e5cd364ce; 1aj a374baa8c392df21c; 1aa a4d82cc284f7357f7; 6b a7e34e100003c6a3b; L2g aaf61680a6cfa8aa1;
re-score service orchestrator (l1rs/orch.py, laptop) PID 376911. 7d (volbind): id not yet known.
Private debug dirs (mine): ~/rss/eval2_dbg on l4m/l4f/l4e/l4d/l4b/l4; l4i ~/rss/isaac_doab_rel{O,P,Q}.

## UPDATE 08:48Z -- Release Q gate PASS (SUITE PASS 9aaf819a n_cases=123 failed=[], GATE_DONE rc=0, tests uploaded).
doab_eval 9aaf819a + level1 a7e271c4 now live on 10 VMs (l4m unreachable). Inject: 61ffc4dc appended. 0ebed0ea NOT injected
(FROZEN1000_PATHS: removed from NAS, exists=False). Crease scenes GX011116 / raw_7543ceeac700 still NEEDS FIX (not released).
Release R gate launched on l4i 08:44Z: relR_gate.sh -> compare_relR.log (relR toolkit = relQ incl. level2/ + level1 38e81019).
HOLD kept on l4i through the R gate (remove after GATE_DONE).

## UPDATE 09:38Z -- Release R gate PASS (124/124, rc=0); HOLD removed on l4i. 0ebed0ea: parked (f7c film fix), coordinator says leave.

## UPDATE 21:06Z -- carrier gate S (level1 a4b32b18 on 38e81019) PASS 124/124 rc=0 on l4i, tests uploaded; HOLD removed. Gate T (doab_eval 6cb7a08e) killed on l4i by coordinator (overload), rerun on l4m ~/gateT (started 20:23Z). Rule: gates on l4i ONE at a time. Harness gap: cases/jolt_1ddaa/jolt_test.py imports level1/doab_eval from ~/rss/isaac_doab (live), not the toolkit.

## UPDATE ~22:30Z -- gate T (doab_eval 6cb7a08e, tri1) full rerun on l4i: see compare_relT_full.log in regress_T. l4m crease fails = stale l4m rss_isaac_export (no crease_runtime.py). L2 candidates mech_prims 2852c47f / level2.py 1c1af7d5 verified vs bases; NO L2 regression suite exists (run_suite covers neither; not GATED in shared_deploy).

## L2 REGRESSION SUITE (built 2026-11-14 ~22:50Z) -- tools: scratchpad/evr3/l2suite/ (copy on l4i ~/rss/ev2_l2suite/)
groups.tsv = 28 groups from the level2gap/done corpus (1067 results), stratified by mech family x outcome (pickplace 8,
screw_out 6, hinge 2+1, snap 2, slide 1, bag_open_insert 2, screw_in 1, seal_press 2, press 1, run_check 1, robot_sim 1;
STRICT/RELAXED sentinels + failure families), runs <=~35 min each. build_job.sh JOB NPARTS PRIO relpath=file...
(on l4i: arms base = live isaac_doab copy, cand = base + overlays; run_gap patched to take LEVEL2GAP_L2; graphs pinned;
each group runs base, cand, base again (A/A noise) via the job pool). collect.sh JOB NPARTS -> compare.py table
(REGRESSION/REGRESSION?(noisy)/FIX/CHANGE; verdict L2SUITE PASS/FAIL/INCOMPLETE). Smoke 019febf0 g0 STRICT in 125 s, isolated.
First gate posted 22:50Z prio 7: l2s_1c1af7d5 (level2.py 1c1af7d5 volbind vs live bb1f303d), 4 parts x 21 runs.
Jolt harness fix: cases/jolt_1ddaa/jolt_test.py --doab {doab} (asserts level1/doab_eval come from the toolkit); 6/6 pass
on relT (bak_preJolt for cases.json and jolt_test.py).

## L2 gates on pool (23:0xZ): l2s_1c1af7d5 (level2.py volbind) moved to prio 5; l2s_98f622bb (planner_lib, l2op REQUEST 22:50Z, base 23ca8515, diff verified) posted prio 5. Collect: ssh l4i ~/rss/ev2_l2suite/collect.sh <JOB> 4. New L2 devs l2a-l2d send REQUEST GATE: L2 -> build_job.sh JOB 4 5 relpath=file. Census: state/L2_CENSUS.tsv (923 rows).

## 01:45Z stamp library gate (robosimstudio mechanisms.py 77b6aeb3, f7d): level1 suite PASS 124 rc=0 (isolated HOME copy; suite never imported robosimstudio.core.mechanisms -> no coverage of the change); fast tier 2528 tests, 67 failures identical to base; test_stamp_latch_cpu 5/5; ruff: new test RUF059 + format. Gate U (doab_eval 3bd43550 + level1 91b54a6f, toolkit isaac_doab_relU) running after it.

## 04:4xZ L2 suite: l2s_1c1af7d5 (level2.py volbind) PASS 28 (base 7 strict/4 relaxed = cand; A/A 0 noisy). l2s_98f622bb (planner_lib) FAIL: 7af68b g4 RELAXED->grasp (rim-skin reject: all 578 grasps on part_02 collide with wheel rim_contact; deterministic, A/A same) -- superseded by 296e5ec8 (posted prio 2, l2s_296e5ec8).
## Gate U PASS 124 rc=0 (doab_eval 3bd43550, level1 91b54a6f), uploaded; HOLD off.
## 04:5xZ 296e5ec8 superseded by planner_lib 4cf66e0a (l2op; diff on 23ca8515 verified): l2s_4cf66e0a posted prio 2. 296e5ec8 parts already claimed by runners -> results ignored. level2gap/done intact (1173; 446 was a tally bug).
## 05:5xZ queued: l2s_cd7ea05e (l2b ext_patches on ed43bf21, prio 2, verified). Pending after 4cf66e0a verdict: l2d planner_lib 88288184 on 4cf66e0a (verified; build with base:level2/planner_lib.py=/tmp/ev2_cand_pl3/planner_lib.py on l4i). build_job.sh now supports base:rel=file overlays.
## 06:0xZ queued l2s_27f40517_045e4aff (l2c gap_connector 27f40517 + mech_prims 045e4aff, one package as tested; bases fd38c9ae/2852c47f verified). Second-in-line on those files: l2d gap_connector f64ebe40, l2op mech_prims 75d00dab -> rebase.
## 06:5xZ gate V (mech_runtime fe9961e8, f7c peel; base 10991b7b verified) level1 suite running on l4i (relV_gate.sh) + L2 suite l2s_fe9961e8 prio 2. Calibration (loadcal cal1-5): tape materials E 33-44 MPa read 0.72-0.96 of known load; light loads (0.05-0.24 N) 24-28% LOW -> outside the 20% bar; README quotes only 0.89-0.96.
## 07:3xZ 4cf66e0a L2 FAIL (7af68b g4 RELAXED->grasp again; NOISY b0d62d1d g0 start_refused/STRICT). Superseded by l2op 09ff6d75 (on live 23ca8515, verified) -> l2s_09ff6d75 prio 2. l2d 88288184 (on 4cf66e0a) must rebase onto live/09ff6d75.
## gate V level1 PASS 124 rc=0 (mech_runtime fe9961e8; tests/fe9961e8.json uploaded); L2 suite l2s_fe9961e8 pending; calibration issue open.
## L2 gate cd7ea05e (l2b ext_patches) PASS 28, no regressions; messaged coordinator.
## L2 gate 27f40517+045e4aff (l2c) PASS 28, no regressions; messaged coordinator.
## 09:5xZ l2b ext_patches 482c953e (on live cd7ea05e) HELD: l2op a0774041 (artic patch 5) pending; asked coordinator for one merged file (cd7ea05e + 2k + patch 5).
## l2s_482c953e posted prio 2 (l2b ext_patches on live cd7ea05e, diff verified); l2op rebases a0774041 onto it.
## L2 gate 09ff6d75 (l2op planner_lib) PASS 28, 0 deltas, 0 noisy; messaged coordinator. Merged planner (l2d+l2a on 09ff6d75) next.
## 10:5xZ posted l2s_ee49720b (merged planner 09ff6d75+l2d fb3aa35f+l2a 1c00d991, 5 parts, +12 target groups extra_ee49720b.tsv) and l2s_82cf3ed5 (l2b gap_connector screw-in route on live 27f40517). l2d connector a50c26db parked by l2d (not gate-ready) -> gated l2b alone; l2d rebases onto 82cf3ed5 (precedent: first finished fix gates, others rebase). build_job EXTRA_GROUPS added.
## L2 gate fe9961e8 (mech_runtime) PASS 28; level1 PASS earlier; calibration (light loads 24-28% low) still open -> coordinator decides.
## fe9961e8 ON HOLD (coordinator 08:58Z decision A): f7c exporter change sets solver iterations (128 @960 Hz) for tape/stick films; re-gate fe9961e8 on top of that exporter. NOTE tests/fe9961e8.json was uploaded by the level1 gate -> shared_deploy would accept it; coordinator/1zb must not deploy.
## l2a plug_in (mech_prims 9f15a280 / gap_connector 20acfc0e / author d4f408b3) verified on live bases, staged /tmp/ev2_cand_l2a on l4i; WAITS for 82cf3ed5 verdict (if PASS -> l2a rebases gap_connector onto 82cf3ed5). Note: suite uses pinned graphs, so author.py change and plug_in benefit not exercised (regression-only); add plug targets 0e4b68eb g1,g2 / 2ae0bd3f g1,g2 as extras.
## 12:xxZ L2 gate parts now bash-runnable (Runner: bash, Timeout 420, Result: self; pkg/part_run.sh uploads RESULT.md; -P 2). Re-posted queued l2s_ee49720b p2-p4 (same tgz 3eb7cfc8 + inputs/.../part_run.sh). Claimed parts untouched.
## L2 gate 482c953e (l2b ext_patches) PASS 28, 0 deltas; messaged. l2op a0774041 rebases onto it.
## L2 gate 82cf3ed5 (l2b gap_connector) PASS 28 after rerunning 019febf0 g0 (rsync collision) on l4i; messaged. l2a plug_in gap_connector must rebase onto 82cf3ed5.
## 13:xxZ plug_in v2 (l2a): gap_connector 8c0890f6 was on 27f40517 (not rebased); gating mechanical rebase d678cae5 (= live 82cf3ed5 + l2a diff, clean) + mech_prims 48a94a73 + ext_patches 59bc0f02 + author d4f408b3 as l2s_plugv2_d678cae5 (+4 controls). l2a must confirm d678cae5. Regression-only (targets need re-authored graphs).
## 13:2xZ plug_in v3 gap_connector == d678cae5 -> running l2s_plugv2_d678cae5 stands. Posted l2s_11678400_fda5ed13 (l2b level2.py+run_gap.py, +4 start_refused targets; 6f22d4/cb8698 no bucket graph). build_job: run_gap L2 patch now applied to both arms after overlays.
## 13:4xZ STAGED (wait for same-file gates): l2op ext_patches 016b824e (/tmp/ev2_cand_l2opart, on live 482c953e; applies clean on 59bc0f02) -> after plug v3 verdict. l2d planner 68c3a2ca (contains ee49720b; /tmp/ev2_cand_l2dw) + primitives f62ec852 (on cde58177) -> after ee49720b verdict, base:level2/planner_lib.py=ee49720b if not yet live.
## 14:0xZ gate W launched on l4i (relW_gate.sh): level1 suite relV (live = relV except runtime fe9961e8) + peel rig (peel12/far/tshear x film_1/2) on f7ctf05 3696 bundle exported with iteration fix (121 iters), proto runtime. Work dir ~/rss/ev2_gateW.
## 14:1xZ merged planner ee49720b PASS (40 groups, 0 reg, 3 FIX; 7af68b g4 base run missing -> base2 used); messaged. Posted l2s_68c3a2ca_f62ec852 (l2d) with base arm planner ee49720b (base: overlay; live still 09ff6d75).
## 14:4xZ plug_in v3 PASS (32 groups, 0 deltas); messaged. l2op ext_patches rebased mechanically onto 59bc0f02 -> 48d2757f, gate l2s_extp_48d2757f (base arm = plug v3 files); l2op must confirm md5.
## 15:2xZ l2d planner f2858083 (thin_bite on 68c3a2ca, verified) + primitives f62ec852 -> l2s_f2858083_f62ec852 vs live ee49720b; old l2s_68c3a2ca results ignored (all parts claimed).
## 15:4xZ gate X queued on l4i (relX_gate.sh, after relW): tri1 b_set doab_eval f4912395 (diff verified on 3bd43550). t_bset not re-run (dc981a16 bundle not found). Gate W: suite SUITE_DONE rc=0 (124), peel rig running.
## 16:0xZ SUITE HOLE FIXED: start probe (op_start.py -> live level2.py) now arm-local via arm_patch.py (op_start/l2op_common copied into arm, OP_START_DIR, LEVEL2GAP_L2, TMPDIR in job dir). l2b level2 gate first run PASS-but-invalid for start probe -> re-gate l2s_11678400_fda5ed13_v2.
## 16:1xZ retro start-state check posted prio 7: l2s_retro_volbind (base level2 bb1f303d vs cand live 1c1af7d5, fixed op_start); look at start_refused deltas -> regression => message coordinator at once (1zb revert).
## 16:2xZ gate W PASS: suite 124 rc=0; peel rig 3696 (121 it): far 65->1, peel12 65->29/32, tshear 65 held; peak alive pull 0.29-0.33 N vs break 0.331 (never above). Messaged; hold can clear. Gate X running next on l4i.
## 16:3xZ superseded l2s_68c3a2ca FAIL: 1a860e42 g0 STRICT(150 s) -> budget (3600 s timeout) on same runner; f2858083 contains it -> early warning sent to coordinator for l2d.
## 16:4xZ gate X (b_set f4912395) PASS 124 rc=0, uploaded; HOLD off; messaged. l4i free.
## 16:5xZ t_bset independent: base FAIL (b_set refused), f4912395 PASS 9/9 on dc981a16 bundle; messaged. ~/rss/ev2_bset_test on l4i.
## 17:0xZ l2b v2 re-gate INVALID: p0-p2 ran on rss-fix-l4k (no ~/rss/gap_src -> graph_check gap_core missing in both arms). Reposted p0-p2 + queued retro parts with part_run preflight (inputs/<JOB>/part_run.sh). Told coordinator l4k needs gap_src or must not take L2 jobs.
## 17:3xZ my preflight bug (loop var p clobbered part no.) failed l2b v2 p0-p2 instantly; fixed (var need), uploaded part_run.sh to inputs of l2b v2 + retro, reposted p0-p2. l4k got gap_src (coordinator).
## 17:4xZ l2op park/port staged (/tmp/ev2_cand_l2oppark on l4i): level2 566d681a (on 1c1af7d5; clean on l2b 11678400 too), gap_connector 965dc5c4 (on live d678cae5), mech_prims 62e11ffd (on live 48a94a73), graph 019fea70 t0156 workflow 7ab8117d. Queue after l2b verdict; build_job GRAPH_OVERRIDES added.
## 18:0xZ posted l2s_e6d67255_f62ec852 (l2d; e6d67255=pin2fast.py, f2858083+105 lines; primitives f62ec852) and l2s_43871c51 (f7c runtime, +019ff06f g0/g1/g3). Gate Y on l4i: level1 suite relY (live + 43871c51) + plug pull/reseat + restick rigs base vs cand (~/rss/ev2_gateY). f2858083: 3/4 parts done, 1 claimed (cannot cancel); results ignored.
## 18:2xZ superseded f2858083 gate PASS 28 (1a860e42 g0 no timeout); FYI sent.
## 18:3xZ l2s_extp_48d2757f: 27/28 same, 0 reg; EM1-0306 g0 cand lost (twin fetch failed) -> one-run pool job _r1 posted; recompare when back.
## 18:4xZ l2op ext_patches 48d2757f PASS 28 (EM1-0306 rerun same); messaged; l2op must confirm md5.
## 19:1xZ posted a1c independent checks (a1c_kl known-load base/cand; 6 fbjob A/B: ef6fe8df,019ff06f,3696,019ff5d7,2cfa0172,GX011116; pkg ev2fbpkg 7f2a7ceb). robosimstudio engines/superdex/bridge.py + engines/feedback.py NOT in shared_deploy SHARED (only scene/mechanisms, core/mechanisms, scene/entity, domains/rigid/entity). Posted l2s_stick_2ad4a6d4 (l2a stick_lay, regression-only; mech_prims CONFLICTS with l2op port 62e11ffd, gap_connector clean). f7c note: own kl 2g_k50 hand -3.87 (tilt 18 deg) despite 1% claim.
## 19:3xZ posted l2s_3ee30fe8_f62ec852 (l2d deploy candidate: bite_force_corner diff on e6d67255 verified) vs live ee49720b; e6d67255 gate continues as information.
## 19:4xZ l2s_e6d67255 PASS 28 (info; p1 on s2 identical); deploy candidate 3ee30fe8 still gating.
## 20:0xZ a1c_kl: base explodes in 2g/50g cases; cand 2g_k2000 -1.0046, 50g -1.000, rest 0; 2g_k50 cand -3.87 tilt 18 deg (matches f7c). fb jobs invalid (my pkg lacked fbprobe/fbsum; ef6fe8df URL needs /twin) -> pkg 220a3a3e, 6 reposted.
## 20:2xZ l2b level2 11678400 + run_gap fda5ed13 PASS 32 (3 FIX targets; 019fe71c g1 start_trivial); messaged. Posted l2s_park_56585f70 (l2op level2 rebased onto 11678400 = 56585f70 + gc 965dc5c4 + mp 62e11ffd; graph override fea70 7ab8117d; base arm + l2b files).
## 20:4xZ a1c fb A/B: ef6fe8df old explode/6of9 -> new 9/9 check ok; 019ff06f same 4/4; no-fed scenes differ old/new up to 27.5 mm (f7c data too) -> A/A jobs a1c_aa_2319df (GX011116), a1c_aa_d9a086 (019ff5d7) posted (stage = live copy).
## 21:0xZ a1c verdict PASS conditional (A/A: GX011116 173.6 mm, 019ff5d7 5.9 mm -> old/new diffs are noise); open: f7c census for 2g/k50 -3.87x; robosimstudio files need SHARED entry. Messaged.
## 21:1xZ gate Y: level1 PASS 124 (tests/43871c51 uploaded); restick base/cand same; plug rig used wrong args (default grip 8 mm/pull 30 mm -> no unplug) -> rerun plug2.sh with f7c args (grip 50, pull 160/8 s, reseat seat-mm 0) on l4i under HOLD.
## 21:1xZ gate Y: level1 PASS 124 (tests/43871c51 uploaded, 1zb held); restick same; plug rig rerun with f7c args running (plug2.sh). If f7c posts rebased gate2 (restick tolerance fix) before 43871c51 passes -> gate the newer one instead.
## 21:3xZ l2s_43871c51 PASS 31 (0 reg; 019ff06f g3 unplug: live guard -> cand no_engage not unplugged = plug_out pull below 2 N break). Overall verdict waits for plug2 rig.
## 21:5xZ gate Y PASS: plug2 cand break 2.011 N t=3.04, reseat t=19.78 (matches f7c); base no softjoin. 43871c51 overall PASS; messaged.
## 21:5xZ f7c gate3 mech_runtime f45e7e9e (on live 43871c51, verified): l2s_f45e7e9e (suite) + l2t_6dd48_f45e7e9e (raw_6dd48 g0 target with l2a stick_lay files in both arms + l2a graph 3f499c8d; arms base/cand/base2/cand2; run_one stagger 90 s) on pool; gate Z on l4i: level1 relZ + restick x3 per arm (live43 vs c3). build_job: SUITE_GROUPS, ARMS; run_one: start stagger lock.
## 22:0xZ l2s_stick_2ad4a6d4 (l2a stick_lay) PASS 28 regression-only; mech_prims conflicts with l2op park/port (second deployer hand-rebases). Messaged.
## 22:0xZ coordinator sequencing: l2op park/port deploys first; l2a posts stick_lay rebased on 62e11ffd/965dc5c4 -> short re-gate (shared-file groups + controls); deploy with gate3 runtime if raw_6dd48 g0 reliable.
## 22:1xZ posted l2s_9e058c7a (l2b run_gap invariant fold; +EM1-1129 g1/g2 (c5915f = job tag) + folded EM1-1129 g3, 0e4b68eb g3, 1a860e42 g6, 1f6dace3 g2). Judge: invariant_broken on EM1-1129 g1/g2 = caught disturbance.
## 22:2xZ l2d 3ee30fe8 + f62ec852 PASS 28 (deploy candidate); messaged.
## 22:3xZ l2op park/port PASS 30 regression; fea70 g1 target = graph in all arms (bundle on bucket gives 1 group vs 2 authored on l2op film_fea70) -> needs film release or re-author; messaged. Next: l2a stick_lay rebased on 62e11ffd/965dc5c4 when posted.
## 22:4xZ l2t_6dd48 target: live 1/2 strict (other finger_force guard), cand f45e7e9e 2/2 strict. Suite + gate Z pending.
## 22:5xZ posted l2s_stick2_7b7a0571 (l2a stick_lay on live park/port; verified; + 4 controls + raw_6dd48 g0 target w/ l2a graph). Deploy together with gate3 f45e7e9e if both pass.
## 23:0xZ posted l2s_8fad11ec (l2d round colliders on live 3ee30fe8, verified; +3da8c7 g6, GX011061 g0).
## 23:1xZ 019ff200 seg_5 t0125 NOT SHOWN = NOT VERIFIED name_map_degraded (pose map scene build >2400 s; pin/socket by alias); checks pass, stable. Not a bug: re-inject with long pose-map env (precedent EM1-1444). Answered coordinator.
## 23:2xZ injected 019ff200 seg_5 t0125 (DOAB_POSE_MAP_TIMEOUT_S=5400, minutes:150, cold); watching l1direct for new tag.
## 23:3xZ posted l2s_7af7be81 (l2a twist fix on live 3ee30fe8, verified; +1ddaa g0, GX011416 g1). Same file/base as l2d 8fad11ec (gating); diffs merge cleanly -> second gets mechanical rebase + short re-gate.
## 23:4xZ gate3 suite: 27/28 same, 29e3 g5 cand lost (twin fetch) -> one-run redo _r1 posted. Gate Z level1 PASS 124; restick x3 running.
## 23:5xZ gate3 L2 suite PASS 28 after redo. Waiting gate Z restick x3.
## 00:0xZ gate3 f45e7e9e PASS (L1 124, L2 28, restick live 63/61/63 vs cand 62/63/61, target cand 2/2 vs live 1/2); messaged. HOLD off.
## 23:1xZ 019ff200 re-score l1g_527 still NOT VERIFIED (2400 s): orch l1direct-goal path (L1G_SCRIPT) drops inject env/minutes -> reported to coordinator; awaiting who fixes orch.py.
## 23:2xZ orch l1direct-goal env fix + 019ff200 re-inject owned by the ops agent (coordinator); not mine.
## 00:2xZ l2s_9e058c7a PASS 34 (folded groups -> invariant marker by design; EM1-1129 g1/g2 not strict on live here -> c5915f case not reproduced). Messaged.
## 00:3xZ l2s_stick2_7b7a0571 PASS 33 (raw_6dd48 g0 cand STRICT; controls strict); deploy with gate3 f45e7e9e. Messaged.
