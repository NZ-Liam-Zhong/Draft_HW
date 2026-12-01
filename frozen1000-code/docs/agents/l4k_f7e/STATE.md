# f7e STATE (l4k session 2, 2026-11-14 ~10:00Z). Full history: ~/rss/fixes/f7e/STATE_7e.md
session2: inbox 09:02Z (helper bundle) HANDLED: gs://rss-frozen1000-sync/scratch/f7e/helper/ (JOBS.md + mpm/ 6 scenes),
  REQUEST HELPER l4f posted 09:45Z; results expected gs://.../scratch/f7e/helper_out/mpm_out.tgz. Job 2 (fric 15-scene) to add.
  Brief said (b) soft-soft; inbox 08:48 (newer, after my 08:42 finding) says (1) support only -> following (1).
  BASES MOVED: live usd_export e967b220 (crease), live mech_runtime ~/rss/isaac_doab/level2/mech_runtime.py 10991b7b.
  Rebased: band proto usd_export c1de380f (bak .bak_963b097b); fric dev usd_export 8db27698, dev mech_runtime 23f65f56
  (.base = 10991b7b). Band dual-lane DIFFs on 019fe154/019fea1c/019fec67/019ff5d7 were the stale base (crease attrs) ->
  re-appended to byte_list.txt.
  MPM: old lane 3319768 KILLED; GX011574 live orphan PID 3395532 finishing, then gx_finish.sh (fixes/f7e/gx_finish.out) runs fix.
  fric: fric_probe.py --mech MANIFEST --mech-dir DIR [--gramp T:DEG,..] (exporter sticks via MechanismRuntime).
  Export 898 dev -> fric/exp898/dev (4 support sticks, 352 rows). Results fric/t_mech (pile, sum.py) and fric/t_one
  (single packet, own-weight plan via t_one/mk.py + soft_friction plan(bodies=...), sum1.py).
  FIXES in dev: mech_runtime _FrictionStick static-support pose w/o scale (was: packets launched) -> b91b0e55;
  N_i follows gravity direction (gravity_dir_built in descriptor; soft_friction eb1e0b86) -> mech_runtime dbdd2447.
  RESULTS: pile bottom layer 0.2 mm (live 34 mm) at 0 deg, 0.3 mm at 15 deg (live 28). Single packet: holds 15/33 deg,
  BUT ALSO HOLDS AT 40 deg (> 36.6 friction angle): bond load reading k*stretch = 0.014 N vs true 0.91 N -> PhysX
  VtxXform effective stiffness >> authored -> bonds over-hold (weld risk). Calibration run t_one/cal.sh (gravity ramp
  0->35 deg after bonding) -> t_one/cal.json. Also open: N fixed from as-built stack (over-holds after upper bodies leave).
  BAND: dual lane DONE: only 8b05e381 (120 joints) + 019fea1c (23) change, 8 lines/joint, 26 others byte-identical.
  Helper Job 3 (band L1, 2 scenes) uploaded; Job 1 rerun requested 10:42Z (bundle bugs fixed).
  s1s staged twin (failing test, 30.04 mm end-card slide) is on l4j only -> need coordinator to fetch.
inbox: 08:48Z coordinator item HANDLED: user approved option (1) (soft-on-rigid-support friction), sequenced:
  GX011574 -> band -> 15-scene compare of support friction -> REQUEST deploy (mech_runtime gated + exporter) + user summary
  -> then option (2) packet-on-packet research. (3) rejected. Env for Isaac runs: OMNI_KIT_ACCEPT_EULA=YES.
## 1 GX011574 MPM compare -- all 12 on l4k (l4j lane unreachable; its 6 twins re-pulled from
   gs://rss-frozen1000-sync/to_gcp/doability/<sid>/twin, appended to ~/rss/fixes/f7e/mpm_lane_k.txt)
- OLD lane 3234042 killed (OOM loop). NEW lane PID 3319768: mcmp_retry.sh mpm_pending.txt (7 pending, GX011574 first,
  retries OOM 12x/3 min), progress ~/rss/fixes/f7e/mcmp_retry.out. Table: python3 ~/rss/fixes/f7e/tools/mcmp_table.py ~/rss/fixes/f7e/mcmp
- 019fe71c failed (missing twin/run dir) -> mkdir'd and re-appended. GX011574 live failed 08:40 (GPU OOM, shared GPU ~20/23 GB)
  -> re-appended at the end of the list. If it OOMs again: rerun when GPU is free (lane skips scenes with json). GX011123/GX020815: no MPM bodies built (unaffected).
- 3 rice scenes: same live/fix (+120 steps sink slightly smaller with fix).
- test (l4j results in STATE_7e): live FAIL excess 10.34 mm, fix PASS 0.62. Copy of test in ~/rss/fixes/f7e/tray/.
- NEXT: when LISTDONE: table -> OUT result + REQUEST deploy (upload laptop_fx7e/mpm_proxy_rewind.diff + lib/eng/mpm.py to
  gs://rss-frozen1000-sync/scratch/f7e/), user summary.
## 2 898 friction stick (approved b) -- prototype in ~/rss/fixes/f7e/fric/
- soft_friction.py (export planner: rows, N_i, mu, attachments, rss:row* attrs, descriptors), fric_runtime.py (_FrictionStick),
  fric_probe.py (scene probe; --stick, --gtilt, --stick-off-at), plan_only.py (offline planner).
- Findings: PhysX tet coords p=V0u+V1v+V2w+V3(1-u-v-w); VtxTet stiffness IGNORED (rigid); VtxXform compliant; runtime edits work.
- soft-rigid works (pile bottom layer 0 mm vs 40); soft-soft via elastic-force estimate: tilt pass, pile noisy (fails <2mm/s).
- DECISION asked in OUT 08:42Z: (1) ship soft-rigid only [recommended] / (2) research soft-soft / (3) weld (no).
- DEV COPIES ready for option (1) (not tested through exporter/runtime yet):
  ~/rss/fixes/f7e/fric/dev/rss_isaac_export/ (usd_export 232c23e4 = live b55b3531 + _soft_friction hook, env
  RSS_SOFT_FRICTION=support|all|0; soft_friction.py new), ~/rss/fixes/f7e/fric/dev/mech_runtime.py a1f15450
  (= live b6e9b150 + _FrictionStick + dispatch on params.mode). Planner copy must be re-synced if soft_friction.py changes.
- TODO after decision: test through exporter+runtime (15 deg two-stack: live slides, dev holds), 15-scene compare
  (list in STATE_7e sec 2), REQUEST gate for mech_runtime + deploy.
## 3 band pre-strain -- byte check RUNNING
- proto pkg ~/rss/fixes/f7e/band/bandproto/rss_isaac_export (live + usd_export 963b097b).
- twin scan (900 twins, scene/props/deformables .py) in ~/rss/fixes/f7e/band/scan; closed-rod scenes (=prestrain
  candidates) band/closed.txt (18); band-named band/bandnamed.txt (36); 4 open rods with explicit stress_free.
- byte lane (KILLED: separate builds are nondeterministic -> spurious diffs, e.g. 1873b5fd different capsule picks): band/byte_lane.sh band/byte_list.txt (28: 18 closed + 4 stress_free + 3 band-named-open + 3 rods),
  --settle 0 old vs new, output band/byte_lane.out lines '<sid> old=rc new=rc usda=IDENTICAL|DIFF n prestrained_joints=N', BYTEDONE.
- REPLACED by dual lane PID 3327587: band/dual_lane.sh byte_list.txt -> band/dual_lane.out (one build, live/new/live
  export via band/dual_export.py; old2==old proves repeatability). 1873b5fd: new==old byte-identical.
- NEXT: scenes with DIFF must be band (prestrained_joints>0) only; then for those: old vs new export with settle + L1
  (goal from gs://rss-frozen1000-sync/from_gcp/doability_level1/<sid>/doability/goal.json), like band_s1s.sh/fixv.py
  (copy in laptop_fx7e/band). Non-band DIFF = bug in proto (stress_free open rods!).
## session2 10:45Z update
- FRIC: mech_runtime dev ffa2850c+debug flag (RSS_FRIC_DEBUG_NOSLIP, DEV ONLY, remove before deploy): support rows now
  "elastic_pool" (elastic+weight, pooled, settle-window reference, as-built gravity load). Reading 32x too high + 3 N
  offset (t_one/cal_dbg.json); VtxXform stiffness IGNORED by PhysX (cal vs cal_k2). OUT 10:45Z DECISION (A) calibrate
  FEM / (B) park. WAIT coordinator. Backups: mech_runtime.py.bak_* in fric/dev.
- MPM: helper done (helper_out/mpm, merged table: python3 tools/mcmp_table.py mcmp_all). 08dbb2f2 striped_box 19.6->0.06.
  Non-MPM scenes d69e00 (110->15 mm) and 019fe71c (116->9.5) differ -> repeatability run mrep/run.sh PID 3507579
  (mrep/<sid>/live2,live3.json; REPDONE). GX011574: live.json done, fix running (gx_finish.sh).
- BAND: waiting helper Job 3 -> gs://.../helper_out/band_out.tgz.
- 11:15Z GX011574 DONE: result + REQUEST deploy (gs://.../scratch/f7e/deploy_mpm/, diff 003d236a, mpm.py 9382deb7) + user
  summary in OUT. Tray test rerun on l4k: live FAIL 10.34, fix PASS 0.69 (tray/test_*.out). Repeats in mrep/.
- inbox 09:52Z HANDLED (append jobs to helper JOBS.md, no new REQUEST HELPER needed).
- 11:20Z SESSION END. WAITING ON: (1) helper Job 3 band_out.tgz (gs://.../scratch/f7e/helper_out/), (2) l4j upload of s1s
  twin + band results to gs://.../scratch/f7e/from_l4j/ (requested), (3) coordinator decision 898 (A calibrate / B park).
  NEXT session: band -> unpack band_out.tgz, compare old/new L1 (fixv summary); s1s test old/new (if files arrive: run
  band_s1s-like on l4k or helper); then REQUEST deploy band usd_export c1de380f (diff vs e967b220) + user summary.
  898 if (A): FEM calibration probe of one packet (known load vs elastic reading); dev mech_runtime has DEV-ONLY
  RSS_FRIC_DEBUG_NOSLIP flag to remove before any deploy. No jobs of mine running on l4k.
## session3 (l4k, started 10:52Z by `date -u`; NB session2 OUT/STATE stamps 11:15/11:20Z were ahead of the clock)
- Checked: no new inbox items (latest 09:52Z); helper_out has only mpm_out*.tgz (no band_out.tgz); from_l4j/ empty;
  no coordinator answer to OUT 10:45Z (898 A/B). No jobs of mine running. Nothing actionable -> ended session, same WAITING list.
## session4 (l4k, 11:08Z by `date -u`)
- Checked: no new inbox (latest 09:52Z); helper_out has no band_out.tgz yet (Job 3 runs after Job 1 rerun); from_l4j/ empty;
  no coordinator answer to OUT 10:45Z (898 A/B). l4k load now ~1 but 09:02Z "no new heavy jobs on l4k" still stands;
  did not duplicate helper Job 3. No jobs of mine running. Ended session, same WAITING list as session2.
## session5 (l4k, 11:23Z)
- No new inbox (latest 09:52Z); no answer on 898 A/B; from_l4j/ still empty.
- helper band_out.tgz ARRIVED -> ~/rss/fixes/f7e/helper_out/band_dl/f7eh/ (usd excluded except the 2 staged scene.usda of 8b05).
  019fea1c: old/new both L1 37/37 PASS, motion identical (pull_cord 1.0 mm).
  8b05e381: old/new both L1 2/8 (same 6 failing containment values to 6 digits; elastic_band mechanism unmeasurable both),
  new export has the 120 band transZ drives (prestrain applied). BUT worst motion after settle: old 4.4 mm (loose_half cords),
  new 17.6 mm (black_bundle_cord_3) -> repeatability check started on l4k: ~/rss/fixes/f7e/band/l1rep/band/rep.sh
  (8b05 old,new,old2,new2; work dir band/l1rep/band/work/f7eh; progress band/l1rep/rep.out, ends REPDONE). PID 3637210 (first try failed on fixv path; fixed: sid relative to ~/rss/fixes, restarted 11:30Z).
- NEXT: if new2 also ~17 mm cord motion and old2 ~4 mm -> investigate (band squeezing cords) before deploy request;
  if noise -> REQUEST deploy band usd_export c1de380f + user summary.
## session6 (l4k, 11:41Z)
- No new inbox (latest 09:52Z); no answer on 898 A/B; from_l4j/ still empty.
- band rep.sh PID 3637210 running: 8b05 'old' done (rc=0) after ~17 min; new/old2/new2 pending (~50 min more).
  Ended session (only waiting). NEXT: when REPDONE in band/l1rep/rep.out, compare cord motion old/new/old2/new2 (fixv), then
  REQUEST deploy band usd_export c1de380f + user summary, or investigate if new consistently ~17 mm.
## session7 (l4k, 11:57Z)
- No new inbox (latest 09:52Z); no answer on 898 A/B; from_l4j/ still empty.
- band rep.sh PID 3637210: old, new done (rc=0); old2/new2 pending (~35 min). Ended session (only waiting). NEXT same as session6.
## session8 (l4k, 12:12Z)
- No new inbox (latest 09:52Z); no answer on 898 A/B; from_l4j/ still empty.
- band rep DONE: 8b05 old/new/old2/new2 all L1 2/8, worst cord 4.4 mm, 0 breaks; new has 480 transZ lines (prestrain applied).
  Helper's 17.6 mm = noise. Deploy files on gs://.../scratch/f7e/deploy_band/ (diff 438adbf7 vs live e967b220, usd_export c1de380f;
  local copy band/deploy_band/). OUT 12:27Z: band deploy request HELD for the s1s failing test (l4j) -> asked (a) l4j upload / (b) I build test.
- No jobs of mine running. WAITING ON: from_l4j/ upload or coordinator choice (band), 898 A/B decision.
  NEXT: if s1s files arrive -> check new removes the 30 mm end-card slide -> REQUEST deploy band + user summary.
## session9 (l4k, 12:26Z)
- No new inbox (latest 09:52Z); no answer on 898 A/B or band s1s (a)/(b); from_l4j/ still empty. No jobs of mine running.
  NB OUT 12:27Z stamp (session8) was ahead of the clock. Ended session, same WAITING list as session8.
## session10 (l4k, 12:41Z)
- No new inbox (latest 09:52Z); no answer on 898 A/B or band s1s (a)/(b); from_l4j/ still empty. No jobs of mine running.
  Ended session, same WAITING list as session8.
## session11 (l4k, 12:56Z)
- No new inbox (latest 09:52Z); no answer on 898 A/B or band s1s (a)/(b); from_l4j/ still empty. No jobs of mine running.
  Ended session, same WAITING list as session8.
## session12 (l4k, 13:12Z)
- No new inbox (latest 09:52Z); no answer on 898 A/B or band s1s (a)/(b); from_l4j/ still empty. No jobs of mine running.
  Ended session, same WAITING list as session8.
## session13 (l4k, 18:52Z, restarted by coordinator; inbox 18:52Z HANDLED: continue band; 898 wait for user A/B, don't start A)
- from_l4j/ still empty -> took option (b): built equivalent band test twin on l4k: ~/rss/fixes/f7e/band/bt/twin
  (16 rigid cards leaning 68 deg, same ElasticLoopSpec band rest_scale .82 as 8b05). Run: band/bt/run_bt.sh PID 332672
  (old=live e967b220 vs new=c1de380f, fixv run after --reexport -> band/bt/cmp/{old,new}/after/start, BTDONE in run_bt.out).
- NEXT: old end card (card_15) must move (fail), new hold -> REQUEST deploy band + user summary.
- 19:05Z flat bt test: old/new both no motion (band lock traps cards geometrically) -> not discriminating. Incline twin
  (bt/scene_incline.py): cards fell off in the robosimstudio build itself -> invalid. NOW: flat twin + Isaac gravity
  tilt ramp toward -y (bt/tools/tilt_probe.py; 1 s settle, 10 deg/s to 60) -> bt/run_tilt.sh PID 337949 -> run_tilt.out
  (RESULT lines, TILTDONE), cmp/{old,new}/tilt.json: card_slip_deg per card, band_slip_on_table_deg.
- 19:20Z RESULT band test (bt/): flat upright twin (twin/scene.py, angle 90; lean68 + incline variants kept as bt/scene_*.py).
  Prototype tension OK (mean target 0.385 mm, ~0.55 N), but balanced end-card pull (tilt_probe --pull card_15 --pull2 card_00)
  separates at 0.03 N old AND new: live _rod_threaded filters 28 band-card pairs (wrap chords cut corners). Probe --unfilter:
  old 0.10 N, new 0.19 N. 8b05 bands nearly slack as built (mean target 11 um). Lean-68 rigid stack flattened in build.
  OUT 19:20Z DECISION: (a) also fix _rod_threaded (wrap vs thread: rod nodes outside hull) [rec] / (b) deploy alone / (c) park.
  NO band deploy request. No jobs running. WAITING: coordinator band a/b/c; user 898 A/B.
  If (a): edit bandproto usd_export _rod_threaded (~line 2776), test bt (run_tilt.sh TAG= TILTARGS="--pull card_15 --pull2 card_00
  --frate 0.2 --fmax 3.0"; need new > old clearly), then byte/dual lane on byte_list + scenes with rod_threaded_pairs_filtered>0.
## session14 (l4k, 19:18Z) inbox 19:07Z (898 (A) approved w/ conditions) + 19:16Z (8b05 elastic_band) HANDLED
- OUT 19:25Z: 8b05 elastic_band not covered by pre-strain (twin has no mechanism; needs exporter 'band' descriptor + doab_eval
  band measure = twin measurements.band_state: encircle all leaves & strain>=0.003). Band a/b/c decision (OUT 19:20Z) pending.
- 898 (A): elastic reading uncalibratable (15-48x, nonlinear: PhysX FEM strains != forces). NEW load mode "momentum":
  Newton on the pair's column F = sum share_j M_j (a_j - g); N current (cond 3), bodies leaving column drop (rests_on check).
  dev soft_friction.py (bak eb1e0b86) adds params load=momentum, column[{body,share,rests_on}]; dev mech_runtime 64e6b3a6
  (bak 4080eb65) _col_init/_col_step + mom branch. Test t_mom/ (single packet, mk.py): run.sh PID 363927 -> run.out MOMDONE
  (ramp 0-45 deg, g15, g40, g40_off). NEXT: check ramp N/F_t vs m g cos/sin (bar 20%), 15 holds, 40 slides; then pile
  (re-export 898 dev w/ new planner -> t_mech-like) incl. column_off.
- 19:40Z fix: mom normal sign (n = support outward) -> dev mech_runtime 331f0aca. t_mom/run.sh restarted PID 365566.
  Pile: t_mpile/ (manifest from t_mpile/mk.py = all packets, kinds rigid, momentum columns) run.sh PID 367231 waits MOMDONE
  -> g0/g15/g42 -> MPILEDONE. Compare with t_mech (elastic) via sum.py-like.
- BAND (a) PREP (decision pending): bandproto usd_export 57610ae5 (bak .bak_c1de380f) adds _rod_wraps (chord nodes outside
  ONE hull on adjacent faces -> keep collision; counts rod_wrap_corner_pairs_kept). Test bt: VS=wrap run_tilt2.sh PID 366121
  -> run_wrap.out, cmp/wrap/tilt_pull.json (need separate_N >> old 0.03).
- 19:28Z OUT: 898 (A) bar MET with momentum reading (single 1%; pile rest 0.5 mm, 0.5 mm/s; 42 deg releases). Level 1 runs
  no mech_runtime -> dev evaluator ~/rss/fixes/f7e/fric/doab_dev (doab_eval Scene._friction_step from on_step, FIX_MECH_DIR;
  level1 result["friction_sticks"]). Live usd_export now c3dacc18 (+7d bind-pose hunk): rebased fric dev 20fda4fd, band proto
  19212bb7 (pre-bind backups *.pre_bind). Band (a) wrap test failed (12 node_inside, 16 opposite) -> needs real-mesh test.
- 15-scene compare: bundle ~/rss/fixes/f7e/fric/c15job (dev/, doab_dev/, fixv.py, run_c15.sh LIST, c15_table.py WORK).
  l4k lane list_a.txt (8 scenes, 898 first; old,new pass then old2) started 19:33Z -> c15job/list_a.out, C15DONE.
  Helper Job 2 = list_b.txt (7) posted in JOBS.md + OUT REQUEST HELPER 19:36Z -> helper_out/fric_out.tgz.
  NEXT: table (python3 c15job/c15_table.py c15job/work [+helper work]) -> flips at L1 -> OUT result; then REQUEST deploy:
  dev mech_runtime (gated; remove _DEBUG_NOSLIP first) + usd_export/soft_friction + doab_eval/level1 friction hook (evaluator owner).
- 19:40Z lane list_a running (run_c15.sh PID 382072; first export 898 old in progress). Session ended: only waiting on lanes
  (l4k list_a ~6-8 h; helper list_b) and coordinator band a/b/c. Next session: check list_a.out / helper_out/fric_out.tgz,
  table, then 898 result + REQUEST deploy (prep clean deploy copy: drop _DEBUG_NOSLIP, default load=momentum).
## session15 (l4k, 19:40Z) inbox 19:22Z x2 HANDLED (job pool + self-staging; band (a) APPROVED, then 8b05 descriptor, md for tri1)
- band (a): rule = keep pair if all hull-overlapping samples lie in the body's REAL solid (_solid_contains: box test /
  mesh winding number; torus hole->filtered OK, unit test band/wtest/t.py). bandproto usd_export 742397ae (bak
  .bak_19212bb7_wrapv1; _rod_wraps removed). Test: VS=solid run_tilt2.sh PID 410633 -> bt/run_solid.out, cmp/solid/tilt_pull.json
  (old 0.03 N, need clearly more). 28-scene dual lane: dual_lane2.sh PID 411222 -> band/dual_lane2.out (DUAL tuples now
  [tag,prestrained,threaded_filtered,solid_kept]), DUAL2DONE. Then Isaac L1 old/new on changed scenes (pool if >4).
- 19:50Z bandproto usd_export 4dcd8780 (bak .bak_742397ae) = solid-overlap rule + _band_descriptor (closed pre-strained
  loops -> manifest mechanism type "band", measured only: params.nodes [seg_path, local xyz] in loop order, natural_length_m,
  bound thresholds 0.999/0.003). bt solid export: rod_solid_overlap_pairs_kept 28, threaded_filtered 0; tilt probe running.
  dual lane RESTARTED (file changed mid-run): dual_lane2.sh byte_list2.txt (8b05 first) PID 415041 -> dual_lane2.out.
  Next: verify 8b05 descriptor in dual2/<8b05>/new/manifest.json; write gs://.../scratch/f7e/band_descriptor.md.
- 19:55Z bandproto usd_export b7e99100 (bak .bak_4dcd8780): band descriptor for EVERY closed rod (8b05 elastic_band is a
  plain unstrained band -> had none). Lane restarted with FROZEN copy dualpkg2/ (dual_export2.py -> dualpkg2): PID 420087.
  bt solid (742397ae) RESULT: pull_slip 0.14, separate 0.12 N (old 0.04 wrap-run / 0.03). Rerun old+final pull: PID 420165
  -> bt/run_final.out, cmp/final/tilt_pull.json. Pool job template band/pool_band/run_band.sh (list TBD from dual2 DIFFs).
  band_descriptor.md drafted in band/ (upload to gs://.../scratch/f7e/band_descriptor.md after 8b05 dual2 verify).
- 898 list_b MOVED to job pool: jobpool/queue/5_f7e_fric_b.md (inputs/f7e/fric_b/f7e_fric_b.tgz fff517a2) -> results
  jobpool/out/f7e/fric_b/{RESULT.md,fric_out.tgz}. Helper JOBS.md marked "do NOT run Job 2". l4k list_a still running (PID 382072).
- 19:55Z band_descriptor.md uploaded (e57bd27c), OUT posted. 8b05 dual2: 6 descriptors OK.
- 19:58Z bt FINAL (b7e99100) vs old, end-card pull: old separate 0.030 N / slip 0.040 (28 pairs filtered); final 0.080 / 0.090
  (0 filtered, 28 kept); solid run 0.12/0.14 -> new 2.7-4x old (card weight 0.032 N). TEST PASSES.
- deploy prep 898: fric/deploy_fric/mech_runtime.py ab298968 (= dev 331f0aca minus _DEBUG_NOSLIP).
- 20:00Z NB: descriptor also on closed tag CORD loops (1873b5fd: tag_*_cord) -> kept (measured only); L1 old/new must cover every scene whose export changes (pool job after DUAL2DONE).
- 20:09Z SESSION END (only waiting). RUNNING: dual_lane2 PID 420087 (3/28 done, ~2.5 h) -> band/dual_lane2.out DUAL2DONE;
  list_a PID 382072 (898 old run 1 still going) -> fric/c15job/list_a.out C15DONE; pool job 5_f7e_fric_b (unclaimed at post).
  NEXT: (band) when DUAL2DONE: list scenes with new_vs_old != IDENTICAL (and old2 IDENTICAL) -> band/pool_band/band_list.txt;
  copy bandproto usd_export b7e99100 to pool_band/usd_export.py; D in run_band.sh = install dir; post jobpool
  queue/4_f7e_band_l1.md (inputs/f7e/band_l1/*.tgz) -> out/f7e/band_l1/. Then table old/new L1 per scene -> REQUEST DEPLOY
  (usd_export b7e99100 vs live c3dacc18 diff; user summary; re-export list = changed scenes) + self-stage fixed scenes
  in fixes_staged/ (ACCEPTED + VERIFY.json with base_twin_scene_sha256 + L1 evidence; copy an existing entry).
  (898) when list_a C15DONE + pool fric_b RESULT: c15_table -> L1 flips -> OUT + REQUEST deploy (deploy_fric/mech_runtime
  ab298968 gated; dev usd_export+soft_friction; doab_eval friction hook to evaluator owner).
## session16 (l4k, 20:18Z) no new inbox (latest 19:40Z, handled in s15)
- 898: withdrew pool job 5_f7e_fric_b (unclaimed); posted 14 one-scene pool jobs queue/5_f7e_fric_<8char>.md (list_b 7 +
  list_a minus 898), tgz fff517a2 (verified = c15job files). Results gs://.../jobpool/out/f7e/fric_<id>/{RESULT.md,fric_out.tgz}
  (contains work/<sid>/...; unpack to c15job/pool/<id>/ and run c15_table.py on each work/ dir or merged).
  l4k lane PID 382072 now only does 898 (touched {old,new,old2}.done for the 7 other list_a scenes).
- band: new band/dual2_class.py [dual2] -> IDENTICAL / DESCRIPTOR_ONLY / PHYSICS per scene. So far 8b05 PHYSICS,
  1873b5fd + 2e8e8537 DESCRIPTOR_ONLY, 2cfa0172 IDENTICAL. Plan: L1 old/new pool job for the PHYSICS scenes (plus one DESCRIPTOR_ONLY
  as a sanity check); descriptor-only scenes are covered by the "only mechanism string lines differ" proof.
- RUNNING: dual_lane2 PID 420087 (DUAL2DONE), list_a PID 382072 (898 only, C15DONE). OUT 20:25Z posted.
  NEXT same as session15 NEXT, plus the pool fric_<id> results.
- band pool template pool_band/run_band.sh updated: work in ~/rss/fixes/f7e_pool_band (fixv relative paths), header b7e99100,
  list = $1 (default band_list.txt) so it can be split into one-scene jobs; still need: cp bandproto usd_export (b7e99100) to pool_band/usd_export.py at posting time.
- 20:30Z session end (only waiting on lanes).
## session17 (l4k, 20:36Z) no new inbox (latest 19:40Z)
- dual_lane2 10/34 done. PHYSICS: 8b05, 347354e9, 8752272d, d0f27295; DESCRIPTOR_ONLY: 1873b5fd 2e8e8537 8e3d47c6 a90c182f c2674e69.
- Posted pool jobs queue/4_f7e_band_<8char>.md for those 4 + 1873b5fd (tgz inputs/f7e/band_l1/f7e_band_l1.tgz 552f7024: run_band.sh
  (JOBID env -> out/f7e/band_<id>/band_out.tgz, tars only listed sids), fixv.py, usd_export b7e99100). Post more for new PHYSICS scenes
  (python3 band/dual2_class.py band/dual2) with the same template (/tmp/f7e_band_*.md lost -> copy from gs queue/claimed/done).
- band deploy prep: band/deploy_band2/ (usd_export b7e99100, diff 87c0f56a vs c3dacc18).
- 898 deploy prep: fric/deploy_fric/ (mech_runtime ab298968 + diff vs live 10991b7b, usd_export 20fda4fd + diff, soft_friction 6ee4a221,
  doab_eval d0cb31b4 / level1 0700164a + diffs vs live 9aaf819a / 38e81019). soft_friction docstring lines 7-8 still say
  "as-built normal load" (runtime uses momentum) -> fix wording in the deploy copy only when requesting.
- fric pool jobs 5_f7e_fric_* (14) still unclaimed at 20:40Z. l4k 898 old run at L1.
- OUT posted. Session end (only waiting).
## session18 (l4k, 20:39Z) inbox 20:39Z HANDLED (comparisons via pool by default; only dev/debug local)
- l4k load 39/32 (mostly others); my jobs still running: dual_lane2 PID 420087 (11/34), 898 lane PID 382072 (old run at L1).
  Not starting anything new locally. 19 f7e pool jobs still unclaimed (pool busy with film/l2op jobs).
- deploy_fric/soft_friction.py docstring fixed (momentum load, support-only scope, _FrictionStick): md5 62f6df02 (docstring only).
  Regenerate exporter_soft_friction_new.diff at request time.
- WAITING header already posted 20:39Z. Session end. NEXT same as session15/17 NEXT.
## session19 (l4k, 20:41Z) inbox 20:40Z HANDLED (pool path rule)
- Pool-safe copies: fric/poolpkg (fixv.py FX=env FIX_FX, run_c15.sh FIX_FX=$D, W=work) -> fric/f7e_fric_v2.tgz a03ca13b
  -> jobpool/inputs/f7e/fric_v2/; band/poolpkg (run_band.sh work in $D/f7eh) -> band/f7e_band_l1_v2.tgz 4be64292 -> inputs/f7e/band_l1_v2/.
  19 queue files overwritten (same names). Result paths unchanged: out/f7e/fric_<id>/fric_out.tgz (work/<sid>/...), out/f7e/band_<id>/band_out.tgz (f7eh/<sid>/...).
- c15job/ and pool_band/ unchanged (local lane PID 382072 still uses c15job). dual2 PHYSICS still only the 4 posted (13/34 done).
- RUNNING: dual_lane2 420087, 898 lane 382072. NEXT same as session15/17 NEXT; new band PHYSICS scenes -> post with band_l1_v2 template (/tmp/f7e_q/4_f7e_band_8b05e381.md or gs queue/done copy).
## session20 (l4k, 20:58Z) no new inbox (latest 20:40Z)
- 898 local old run rc=124 (timeout 5400 hit at L1, export 68 min). Killed lane 382072 (own PIDs), run_c15.sh timeout now ${TMO:-14400};
  restarted 898 only: list_898.txt PID 513646 -> c15job/list_898.out (old,new,old2; C15DONE). Pool fric pkg still 5400 -> repost rc=124 ones.
- band pool 1873b5fd result: old/new L1 PASS identical (band/pool_res/1873b5fd). Claimed: band_347354e9, band_8752272d.
- 347354e9 is already in fixes_staged (someone's fix) -> note at deploy time.
- fixes_staged format: ACCEPTED, DIFF.patch, FIX.md, VERIFY.json (scene, L1_after, reexport_after, level1...), goal_used.json, results/, staged_isaac/, staged_twin/.
- RUNNING: dual_lane2 420087 (12/34), 898 lane 513646. NEXT same as session15/17 NEXT.
## session21 (l4k, 21:16Z) no new inbox (latest 20:40Z)
- band pool results unpacked band/pool_res/{347354e9,d0f27295}: L1 old/new both PASS (21/21, 30/30), worst motion after settle
  347354e9 0/0, d0f27295 0.12 mm -> 1.6 mm (rubber_band_1 segs; band now tensioned), 0 breaks. 8b05 + 8752272d claimed (running).
- dual_lane2 PID 420087 13/34 (PHYSICS still 4). 898 lane PID 513646 (list_898.out empty yet). 14 fric pool jobs unclaimed.
- NEXT same as session15/17 NEXT.
## session22 (l4k, 21:33Z) no new inbox (latest 20:40Z)
- band pool results 8752272d (L1 289/289 old=new) + 8b05e381 (2/8 old=new) unpacked in band/pool_res/. FOUND: new exports
  isaac_check_ok=false on ALL (347354e9, 8752272d, d0f27295, bt final): band descriptor bodies = all capsules, isaac_check
  mech_rel does `(pa,qa),(pb,qb) = tf` -> ValueError. FIX bandproto usd_export 0ae92e8a (bak .bak_b7e99100): bodies =
  [first, last capsule], params.segments = all. Local test: bt VS=fix2 run_tilt2.sh PID 530861 -> bt/run_fix2.out,
  bt/cmp/fix2/after/isaac_check.log (must be ok, pull result ~0.08 N like final).
- poolpkg3/ (usd_export 0ae92e8a, run_band.sh VARS env: VARS=new skips old (live unchanged c3dacc18)) -> post v3 jobs new-only
  for the PHYSICS scenes + 1873b5fd after fix2 passes. band_descriptor.md must be updated (bodies pair + segments).
- 21:41Z fix2 bt PASS: isaac_check runs, mechanisms_ok true (rigid_ok false old+new, twin artefact); pull separate 0.070 / slip 0.090 N (old 0.03/0.04).
  Posted queue/4_f7e_band3_{8b05e381,347354e9,8752272d,d0f27295,1873b5fd}.md (inputs/f7e/band_l1_v3/f7e_band_l1_v3.tgz 9d64ecb8, VARS=new)
  -> out/f7e/band3_<id>/band_out.tgz (f7eh/<sid>/new.*). band_descriptor.md uploaded 31f0f4b0. OUT posted.
  NEXT: band3 results -> isaac_check_ok true + L1 = old -> with DUAL2DONE (new PHYSICS scenes -> band3 jobs) -> REQUEST DEPLOY
  usd_export 0ae92e8a (regen diff vs live c3dacc18 into deploy_band3/) + user summary + re-export list + self-stage.
  RUNNING: dual_lane2 420087, 898 lane 513646 (c15job/list_898.out). fric pool jobs 14 unclaimed (pool queue 130).
- deploy_band3/ prepared: usd_export 0ae92e8a + diff vs c3dacc18
## session23 (l4k, 21:42Z) no new inbox (latest 20:40Z)
- dual_lane2 PID 420087 13/34 (new since s21: GX011518, raw_81aae, raw_88898 all DESCRIPTOR_ONLY; PHYSICS still 4). 898 lane PID 513646
  (list_898.out empty). band3_* (5) and fric_* (14) pool jobs all still in queue/ unclaimed. Nothing actionable -> session end.
  NEXT same as session22 NEXT.
## session24 (l4k, 21:44Z) inbox 21:44Z HANDLED (bash runner format)
- 19 queue files reposted bash-runnable: wrapper ~/rss/fixes/f7e/pooljob/f7ejob.sh (014e9579) -> inputs/f7e/f7ejob.sh; queue copies pooljob/q/,
  sid map pooljob/map.txt. fric pkg v3 = fric/poolpkg3 (TMO default 10800) -> inputs/f7e/fric_v3/f7e_fric_v3.tgz ec9aeb4e. band3 tgz unchanged 9d64ecb8.
  Results: out/f7e/<jobid>/{RESULT.md,job.log,run.out,fric_out.tgz|band_out.tgz}.
- RUNNING: dual_lane2 PID 420087 (13/34), 898 lane PID 513646 (list_898.out). NEXT same as session22 NEXT.
## session25 (l4k, 22:04Z) no new inbox (latest 21:44Z)
- band3 results unpacked band/pool_res3/{1873b5fd,347354e9,8752272d,d0f27295}: isaac_check_ok true, L1 = old (11/11,21/21,289/289,30/30).
  8b05 band3 claimed (running). dual2 local classification (dual2_class.py is SLOW, ~10 min): PHYSICS 8b05,347354e9,8752272d,d0f27295,019fea1c.
- Moved remaining 12 dual scenes to pool: band/poolpkg_dual (run_dual.sh, diff-based classify) -> inputs/f7e/dual_v1/f7e_dual_v1.tgz cde8bc91;
  f7ejob.sh 7231d837 (kind dual; bak pooljob/f7ejob.sh.bak_014e9579); queue 4_f7e_dual_<id>.md (ids in pooljob/map.txt);
  touched band/dual2/<sid>.done so local lane 420087 skips them (it only finishes 019fec67, then DUAL2DONE).
  Results out/f7e/dual_<id>/{RESULT.md (line '<sid> rc= ... new_vs_old=CLASS old2_vs_old=..'), dual_out.tgz}.
- Posted band3_019fea1c (PHYSICS, 23 prestrained joints) -> out/f7e/band3_019fea1c/.
- 898 lane PID 513646: old run at L1 (since ~21:00). fric_* 14 pool jobs claimed.
- NEXT: dual_* results -> any new PHYSICS -> band3 job; all band3 isaac_check ok + L1=old -> REQUEST DEPLOY band usd_export 0ae92e8a
  (deploy_band3/, diff vs live c3dacc18; re-check live md5 first) + user summary + re-export list (PHYSICS + DESCRIPTOR_ONLY scenes) + self-stage.
  898: fric_* results + local 898 -> c15_table -> L1 flips -> OUT + REQUEST deploy (deploy_fric/).
- 22:20Z session end (only waiting). Band user summary draft: band/deploy_band3/USER_SUMMARY_draft.md
## session26 (l4k, 22:24Z) no new inbox (latest 21:44Z)
- band: all 28 rod scenes classified (dual pool 12 + local DUAL2DONE): PHYSICS 5 (8b05,347354e9,8752272d,d0f27295,019fea1c),
  DESCRIPTOR_ONLY 16, IDENTICAL 7. band3 all 5 PHYSICS: isaac_check ok, L1 = old (8b05 2/8 same values, 019fea1c 37/37).
- LIVE usd_export moved to cb476c1d (22:23Z, cloth self-contact). 3-way merge clean -> band/deploy_band4/usd_export.py 77febf09
  (+ diff vs live, reexport_list.txt 21). Sanity: bt VS=r4 run_tilt4.sh PID 580349 (bandproto4 = live pkg + merged) -> bt/run_r4.out.
- fric pool: 019fdc16, b0483a1c, GX011123 done: no L1 flips, sticks active (GX011123 14 stuck). 11 running. Local 898 PID 513646 (old at L1).
- 22:45Z r4 PASS (separate 0.13 N, slip 0.23; isaac_check same as fix2/old). REQUEST DEPLOY band posted (gs://.../scratch/f7e/deploy_band4/).
  Band DONE pending deploy. Remaining: 898 (11 fric pool jobs + local 898 PID 513646) -> c15_table -> OUT + REQUEST deploy (deploy_fric/;
  rebase usd_export 20fda4fd onto live cb476c1d first!).
- 898 deploy prep rebased onto current live: fric/deploy_fric/rebase_cb476c1d/{usd_export.py 6cccc762 (live cb476c1d + 35-line hook),
  level1.py (live a4b32b18 + 2-line friction_sticks hook; drop "f7e DEV" comment at request)}. mech_runtime live still 10991b7b,
  doab_eval live still 9aaf819a. If band deploy lands first, rebase usd_export again (diff3 vs fx7d/gx1415/pipe_base c3dacc18).
- 22:50Z session end. RUNNING: local 898 PID 513646 (c15job/list_898.out), 11 fric_* pool jobs (out/f7e/fric_<id>/).
  NEXT: unpack each fric result into c15job/pool/<id>, link into pool/merged/work, python3 c15_table.py pool/merged/work (+ work/ for 898)
  -> OUT 898 result (L1 flips per scene) + REQUEST deploy (mech_runtime gated ab298968, usd_export+soft_friction 62f6df02, doab_eval+level1 hook).
## session27 (l4k, 22:33Z) no new inbox (latest 21:44Z)
- 898 local lane PID 513646: old rc=0 22:29Z, new running. fric pool: still only 3 results (019fdc16,b0483a1c,GX011123); rest claimed.
  Nothing actionable; WAITING header 22:50Z already posted. Session end. NEXT same as session26 NEXT.
## session28 (l4k, 22:48Z) no new inbox (latest 21:44Z)
- fric pool: +4 results (019fe630, 019febea, 7ea35b0d, c57ac700) unpacked to c15job/pool/<id>, linked into pool/merged/work.
  7 results so far: 6 no L1 change. 019febea FLIPS L1: old PASS, new fail (stable=false: keyboard_housing 0.50 m, upper_tray 0.65 m,
  controller_lead 0.6 m). 46 sticks on DYNAMIC supports (keyboard_housing, upper_tray), tiny domes (N ~4e-5 N/row); 703 rows
  slip at t=0.208, rest at 0.5. Suspect: dynamic-support VtxXform frame (scale?) or runtime edits on a dynamic body.
- DEBUG run (local dev): fric/dbg019/run.sh PID 590671 (new-only export + L1, doab_dbg = doab_dev + F7E_TRACE pose/alive trace
  -> dbg019/trace_new.jsonl, keeps USD in dbg019/w/<sid>/new/staged/isaac). DBGDONE in dbg019/run.out.
- 7 fric pool jobs still claimed/running (019fe5b7 58962f95 61bf74b6 84d6a129 GX011068 GX014850 b0d62d1d). Local 898 PID 513646 (new running).
- 23:10Z 019febea ROOT CAUSE: Level 1 apply_goal teleports work_dome_* to goal seats BEFORE PhysX attaches; work_dome_4's as-built
  bonds on upper_tray stayed -> rigid tether dragged tray+housing (trace dbg019/trace_new.jsonl: housing 1.1 m at t=0.4 s with
  552 bonds alive). FIX: mech_runtime.friction_release_moved(stage, mechs) (USD only): bonded rows whose vertex is > pos_tol from
  its anchor are released (rowBonded false + omniphysics arrays); re-bond only by runtime rules. Hook in level1 after goal/crease,
  before volume_bind_pose/attach (result["friction_released_at_start"]). Unit test fric/tests/test_release_moved.py
  (old runtime: no rule -> fails; new: 4/4 PASS). 019febea L1 with fix (dbg019/l1fix): PASS, stable, released 12 rows
  (work_dome_4), housing/tray 0 mm, 540 bonds held throughout.
- LIVE MOVED: usd_export 77febf09 (= my band deploy_band4 -> band deploy landed), doab_eval 6cb7a08e, level1 a4b32b18 (unchanged md5),
  mech_runtime 10991b7b. Rebased deploy copies: fric/deploy_fric/rebase_77febf09/ {usd_export b1edc0db (+35), doab_eval 9f5d593d (+20),
  level1 61e3ecd4 (+8), mech_runtime 5bfc687c (dev 3657b9e5 minus _DEBUG_NOSLIP)}; soft_friction deploy_fric 62f6df02.
- POSTED 15 v4 pool jobs queue/5_f7e_fric4_<id>.md (pooljob/q4, list pooljob/fric4_list.txt incl 898), pkg fric/poolpkg4 ->
  inputs/f7e/fric_v4/f7e_fric_v4.tgz dad1fa7a, f7ejob.sh efa90364 (kind fric4). Results out/f7e/fric4_<id>/fric_out.tgz.
  run_c15 v4 STOPs unless live md5s match. v3 results (8 scenes) superseded (stale live base + no release rule); 7 v3 jobs still
  claimed (may STOP on new live). Killed local 898 lane 513646 (own PIDs; stale code).
  NEXT: unpack fric4 results -> c15job/pool4/<id> -> c15_table (each work dir) -> L1 flips -> OUT + REQUEST deploy
  (rebase_77febf09 files + soft_friction; mech_runtime gated; level1/doab_eval hooks to evaluator owner; regen diffs vs live).
- 23:20Z live usd_export moved AGAIN -> ec82a535 (joint friction effort change); v4 jobs STOPped on guard (fric4_019fdc16 FAILED STOP).
  Re-merged (clean, +35): deploy_fric/rebase_ec82a535/ {usd_export baab1c88, doab_eval 9f5d593d, level1 61e3ecd4, mech_runtime 5bfc687c}.
  poolpkg5 -> inputs/f7e/fric_v5/f7e_fric_v5.tgz b677fe0d (guard ec82a535/6cb7a08e/a4b32b18/10991b7b); f7ejob.sh df073365 (kind fric5).
  Withdrew 8 queued v4 files; posted 15 queue/5_f7e_fric5_<id>.md (pooljob/q5). 23:30Z all 15 unclaimed (pool queue 126).
  If live moves again: 3-way merge (base = previous live copy; band/deploy_band4/usd_export.py = 77febf09, rebase_77febf09 = ours), repost.
  NEXT: fric5 results out/f7e/fric5_<id>/fric_out.tgz -> c15job/pool5/<id> -> c15_table -> OUT flips + REQUEST deploy (rebase_ec82a535 + soft_friction 62f6df02).
  No jobs of mine running on l4k.
## session29 (l4k, 23:30Z) inbox 23:20Z x2 HANDLED (toolkit pinning)
- fric/poolpkg6 = poolpkg5 + base/rss_isaac_export (live ec82a535 pkg copy) + base_doab (live isaac_doab copy incl level2, mech_runtime 10991b7b);
  run_c15.sh: no ck guard, old arm FIX_PYPATH=base FIX_DOAB=base_doab FIX_MECH_DIR=base_doab/level2; logs PINNED/LIVE md5 lines.
  tgz inputs/f7e/fric_v6/f7e_fric_v6.tgz 5ec0c7a2; f7ejob.sh c7a67da5 (kind fric6; bak .bak_df073365). Withdrew 15 fric5 queue files, posted 15 queue/5_f7e_fric6_<id>.md (pooljob/q6).
  Covers coordinator 22:52Z stale-old-arm audit (all arms rerun). OUT 23:40Z posted.
- NEXT: fric6 results out/f7e/fric6_<id>/fric_out.tgz -> c15job/pool6/<id> -> c15_table.py -> OUT L1 flips per scene + REQUEST deploy
  (deploy_fric/rebase_ec82a535 + soft_friction 62f6df02; mech_runtime gated; re-check live md5s & rebase if moved). No jobs of mine running on l4k.
## session30 (l4k, 23:46Z) no new inbox (latest 23:20Z)
- fric6: 15 queue files still unclaimed, no results in out/f7e/fric6_*. No jobs of mine running. WAITING header (23:41Z) already posted.
  Session end. NEXT same as session29 NEXT.
## session31 (l4k, 00:02Z 11-15) no new inbox (latest 23:20Z)
- fric6: 13 claimed (running), 2 queued (61bf74b6, GX014850); no results yet in out/f7e/fric6_*. Live md5s unchanged
  (usd_export ec82a535, doab_eval 6cb7a08e, level1 a4b32b18, mech_runtime 10991b7b) -> deploy_fric/rebase_ec82a535 still valid.
  No jobs of mine on l4k. WAITING header (23:41Z) already posted. Session end. NEXT same as session29 NEXT.
## session32 (l4k, 00:02Z) inbox 00:02Z HANDLED (priority bands): my queued jobs are 5_f7e_fric6_* = 15-scene comparison -> band 5 already correct, no rename.
- A stale v3 job 5_f7e_fric_b0d62d1d reappeared in queue and was claimed 00:02:45Z (superseded by fric6_b0d62d1d). f7ejob.sh now 3226c099
  (bak pooljob/f7ejob.sh.bak_c7a67da5): kinds fric/fric4/fric5 -> FAILED "SUPERSEDED" without running (future requeues). Asked coordinator to cancel the running one.
- fric6: 14 claimed, 1 queued (61bf74b6); no results yet. No jobs of mine on l4k. NEXT same as session29 NEXT.
## session33 (l4k, 00:19Z) no new inbox (latest 00:02Z, handled s32)
- fric6: no results yet in out/f7e/fric6_*; 61bf74b6 still queued, rest claimed. No jobs of mine on l4k. WAITING header (23:41Z) already posted.
  Session end. NEXT same as session29 NEXT.
## session34 (l4k, 00:34Z) no new inbox (latest 00:02Z)
- fric6 results 3/15 unpacked c15job/pool6/{019fdc16,GX011123,b0483a1c} (PINNED md5s OK): all no L1 flip (2/2, 7/7, 8/8 old=new=old2).
  GX011123 14 sticks all stuck; 019fdc16 1 stick stuck; b0483a1c 2 sticks (snack_bag on shopping_basket) end 'slipping' 0/308 bonded
  (check at report time: basket carried/moved? not a failure, L1 same). 12 fric6 still claimed/queued. No jobs of mine on l4k.
  NEXT same as session29 NEXT (unpack rest into pool6/<id>, c15_table each).
## session35 (l4k, 00:34Z) inbox 00:34Z HANDLED (one export per fix via publish_fix.sh once film kit announced; kit not on gs yet).
  Applies only to twin-changing fixes I stage: band had nothing to self-stage (OUT l.219); 898 stays outside Usable. Use publish_fix.sh for any future staged twin fix.
- fric6: still 3/15 results; 12 claimed. No jobs of mine on l4k. Session end. NEXT same as session29 NEXT.
## session36 (l4k, 00:50Z) inbox 00:50Z HANDLED (share load readout with f7c)
- gs://.../scratch/f7e/load_readout/ (load_readout.md 263ea9bd + mech_runtime 5bfc687c + t_mom ramp + elastic cal). No f7c NOTE on gs; OUT NOTE posted.
- fric6 +3 unpacked pool6/{019fe5b7 (6/12 all arms),019fe630 5/5,019febea 6/6 PASS w/ release rule}: 6/15 done, no flips. 9 still claimed/queued.
  No jobs of mine on l4k. NEXT same as session29 NEXT.
## session37 (l4k, 00:52Z) no new inbox (latest 00:50Z, handled s36)
- fric6: still 6/15 results (no new since s36); 9 claimed. No jobs of mine on l4k. Session end. NEXT same as session29 NEXT.
## session38 (l4k, 01:07Z) no new inbox (latest 00:50Z)
- fric6 +1 unpacked pool6/GX014850: PASS 11/11 old=new=old2, no flip (PINNED md5s OK). 7/15 done, no flips. 8 still claimed/queued.
  No jobs of mine on l4k. Session end. NEXT same as session29 NEXT.
## session39 (l4k, 01:22Z) no new inbox (latest 00:50Z)
- fric6 +2 unpacked pool6/{7ea35b0d (fail 15/23 all arms; 8 sticks, foam_01 on desk ends slipping 0/72), c57ac700 PASS 29/29}: 9/15 done, no flips
  (PINNED md5s OK). Remaining claimed: 58962f95 61bf74b6 84d6a129 898c69ae GX011068 b0d62d1d. Stale v3 locks fric_58962f95/fric_GX011068 still claimed
  (f7ejob.sh fails them as SUPERSEDED). No jobs of mine on l4k. Session end. NEXT same as session29 NEXT.
## session40 (l4k, 01:37Z) no new inbox (latest 00:50Z)
- fric6: still 9/15 (6 claimed since ~00:01Z). Read f7c loadcal (scratch/f7c/loadcal; strain readout 0.08-5x off) -> OUT NOTE 01:40Z
  suggesting momentum readout. No jobs of mine on l4k. NEXT same as session29 NEXT.
## session41 (l4k, 01:53Z) no new inbox (latest 00:50Z)
- fric6: still 9/15 results; 6 claimed since ~00:01Z (58962f95 61bf74b6 84d6a129 898c69ae GX011068 b0d62d1d). No jobs of mine on l4k.
  Session end. NEXT same as session29 NEXT.
## session42 (l4k, 02:09Z) no new inbox (latest 00:50Z)
- fric6: still 9/15 results; 6 claimed since ~00:01Z (58962f95 61bf74b6 84d6a129 898c69ae GX011068 b0d62d1d; 3 arms x TMO 10800 -> may take hours).
  No jobs of mine on l4k. Session end. NEXT same as session29 NEXT.
## session43 (l4k, 02:24Z) no new inbox (latest 00:50Z)
- fric6 +1 unpacked pool6/61bf74b6: PASS 15/15 old=new=old2, 0 sticks planned (no flip; PINNED md5s OK, live usd_export still ec82a535 per LIVE line).
  10/15 done, no flips. Remaining claimed: 58962f95 84d6a129 898c69ae GX011068 b0d62d1d. No jobs of mine on l4k. NEXT same as session29 NEXT.
## session44 (l4k, 02:39Z) no new inbox (latest 00:50Z)
- fric6: still 10/15 results; 5 claimed (58962f95 84d6a129 898c69ae GX011068 b0d62d1d). No jobs of mine on l4k. Session end. NEXT same as session29 NEXT.
## session45 (l4k, 02:55Z) no new inbox (latest 00:50Z)
- fric6: still 10/15 results; 5 claimed (58962f95 84d6a129 898c69ae GX011068 b0d62d1d). No jobs of mine on l4k. Session end. NEXT same as session29 NEXT.
## session46 (l4k, 03:10Z) no new inbox (latest 00:50Z)
- fric6: still 10/15 results; 5 claimed since ~00:01Z (58962f95 84d6a129 898c69ae GX011068 b0d62d1d). No jobs of mine on l4k. Session end. NEXT same as session29 NEXT.
## session47 (l4k, 03:25Z) no new inbox (latest 00:50Z)
- fric6_b0d62d1d result: old2 L1 fail 9/21 (band containment), but old + new arms have NO measure_start/level1 output: fixv per-step
  timeout 1500 s hit on slow runner rss-pool-s5 (old: start + l1 each ~25 min then killed; rc=0 because fixv ignores step timeouts).
  -> fric/poolpkg7 (= v6 + FIXV_STEP_TMO env, default 4800 in run_c15.sh; VARS env selects arms) -> inputs/f7e/fric_v7/f7e_fric_v7.tgz 24a905f2;
  f7ejob.sh e70d3f96 (kind fric7; bak pooljob/f7ejob.sh.bak_3226c099). Posted queue/5_f7e_fric7_b0d62d1d.md (VARS="old new"; old2 kept from fric6).
- Remaining fric6 claimed: 58962f95 84d6a129 898c69ae GX011068 -> when they land CHECK each arm has level1_result.json; arms that hit the
  1500 s timeout -> repost as fric7 (q7 template, VARS=<missing arms>). No jobs of mine on l4k.
  NEXT same as session29 NEXT (b0d62d1d: merge fric7 old/new with fric6 old2).
## session48 (l4k, 03:42Z) no new inbox (latest 00:50Z)
- fric6: still 11/15 results; claimed: 58962f95 84d6a129 898c69ae GX011068; fric7_b0d62d1d claimed (running). No jobs of mine on l4k.
  Session end. NEXT same as session47 NEXT.
## session49 (l4k, 03:57Z) no new inbox (latest 00:50Z)
- fric6: still 11/15 results. 84d6a129 back in queue/ (requeued, runner lost?); claimed: 58962f95 898c69ae GX011068; fric7_b0d62d1d claimed.
  No jobs of mine on l4k. Session end. NEXT same as session47 NEXT.
## session50 (l4k, 04:12Z) no new inbox (latest 00:50Z)
- fric6: still 11/15 results; claimed: 58962f95 84d6a129 898c69ae GX011068; fric7_b0d62d1d claimed. No jobs of mine on l4k.
  Session end. NEXT same as session47 NEXT.
## session51 (l4k, 04:27Z) no new inbox (latest 00:50Z)
- fric6: still 11/15 results. Requeued (back in queue/, runners lost?): 58962f95, 898c69ae, fric7_b0d62d1d; claimed: 84d6a129, GX011068.
  No jobs of mine on l4k. Session end. NEXT same as session47 NEXT.
## session52 (l4k, 04:43Z) no new inbox (latest 00:50Z)
- fric6: still 11/15 results. Queued: 58962f95, 898c69ae, fric7_b0d62d1d; claimed: 84d6a129, GX011068. OUT 04:28Z already reports requeues.
  No jobs of mine on l4k. Session end. NEXT same as session47 NEXT.
## session53 (l4k, 04:58Z) no new inbox (latest 00:50Z)
- fric6: still 11/15 results. Queued: 58962f95, 898c69ae, fric7_b0d62d1d; claimed: 84d6a129, GX011068. No jobs of mine on l4k.
  Session end. NEXT same as session47 NEXT.
## session54 (l4k, 05:14Z) no new inbox (latest 00:50Z)
- fric6: still 11/15 results. Queued: 58962f95, 898c69ae, fric7_b0d62d1d; claimed: 84d6a129, GX011068. No jobs of mine on l4k.
  Session end. NEXT same as session47 NEXT.
## session55 (l4k, 05:29Z) no new inbox (latest 00:50Z)
- fric6: still 11/15 results. Queued: 58962f95, 898c69ae, fric7_b0d62d1d; claimed: 84d6a129, GX011068. No jobs of mine on l4k.
  Session end. NEXT same as session47 NEXT.
## session56 (l4k, 05:33Z) inbox 05:33Z HANDLED (fixes_staged DIFF.patch must be unified diff twin/<f> -> staged_twin/<f>; kit publish sets
  base_fixes_staged_dir): I have no fixes_staged entries (band nothing to stage, 898 outside Usable) -> no action; apply to any future staging.
- fric6: still 11/15 results. Queued: 58962f95, 898c69ae, fric7_b0d62d1d; claimed: 84d6a129, GX011068. No jobs of mine on l4k.
  Session end. NEXT same as session47 NEXT.
## session57 (l4k, 05:49Z) no new inbox (latest 05:33Z, handled s56)
- fric6: still 11/15. Queued since ~04:18Z: 58962f95, 898c69ae, fric7_b0d62d1d; claimed: 84d6a129, GX011068 (since 02:47Z). Pool busy (388 other claims).
  OUT WAITING header 05:50Z posted. No jobs of mine on l4k. NEXT same as session47 NEXT.
## session58 (l4k, 06:04Z) no new inbox (latest 05:33Z)
- fric6 +1 unpacked c15job/pool6/84d6a129: fail 1/3 all arms (old=new=old2, no flip; PINNED OK); worst motion old 53 mm (finished_case_*) -> new 2.9 mm;
  20 sticks, 4 tiny inner_shell rows slipping. 12/15 done, no flips. Left: 58962f95, 898c69ae, fric7_b0d62d1d (queued), GX011068 (claimed).
- LIVE MOVED (local l4k): usd_export b91c4766 (05:19Z; runner l4f saw aac3cf2e), doab_eval 3bd43550, level1 91b54a6f, mech_runtime 10991b7b.
  Rebased (diff3 -m, clean, +35/+20/+8): fric/deploy_fric/rebase_b91c4766/ {usd_export cc4f3bd4, doab_eval 82827ead, level1 ca1a5743, mech_runtime 5bfc687c}.
  Pool jobs use pinned toolkit -> no repost needed. NEXT same as session47 NEXT, deploy from rebase_b91c4766 (re-check live md5 at request).
## session59 (l4k, 06:20Z) no new inbox (latest 05:33Z)
- fric6: still 12/15. Queued: 58962f95, 898c69ae, fric7_b0d62d1d; claimed: GX011068. No jobs of mine on l4k. WAITING header 05:50Z already posted.
  Session end. NEXT same as session58 NEXT.
## session60 (l4k, 06:35Z) no new inbox (latest 05:33Z)
- fric6: still 12/15. Queued: 58962f95, 898c69ae, fric7_b0d62d1d; claimed: GX011068. No jobs of mine on l4k. WAITING header 05:50Z already posted.
  Session end. NEXT same as session58 NEXT.
## session61 (l4k, 06:50Z) no new inbox (latest 05:33Z)
- fric6: still 12/15. Queued: 58962f95, 898c69ae, fric7_b0d62d1d; claimed: GX011068. No jobs of mine on l4k. WAITING header 05:50Z already posted.
  Session end. NEXT same as session58 NEXT.
## session62 (l4k, 07:06Z) no new inbox (latest 05:33Z)
- fric6: still 12/15. Now all claimed (running): 58962f95, 898c69ae, GX011068, fric7_b0d62d1d. No jobs of mine on l4k. WAITING header 05:50Z already posted.
  Session end. NEXT same as session58 NEXT.
## session63 (l4k, 07:21Z) no new inbox (latest 05:33Z)
- fric6: still 12/15. Claimed (running): 58962f95, 898c69ae, GX011068, fric7_b0d62d1d. No jobs of mine on l4k. WAITING header 05:50Z already posted.
  Session end. NEXT same as session58 NEXT.
## session64 (l4k, 07:36Z) no new inbox (latest 05:33Z)
- fric6_GX011068 landed but INCOMPLETE: new export timed out (runner.isaac_export cap 2400 s; old2 export took 2307 s), old+old2 start/L1
  killed by v6 1500 s step cap -> no L1 in any arm (unpacked c15job/pool6/GX011068). Built fric/poolpkg8 (= v7 + fixv run_pre raises
  export timeout to FIXV_EXPORT_TMO default 7200) -> inputs/f7e/fric_v8/f7e_fric_v8.tgz 88252858; f7ejob.sh ae15f56d (kind fric8;
  bak pooljob/f7ejob.sh.bak_e70d3f96_check). Posted queue/5_f7e_fric8_GX011068.md (pooljob/q8, VARS="old new old2", Timeout 900).
- Still claimed: fric6_58962f95, fric6_898c69ae, fric7_b0d62d1d (v7 still has the 2400 s export cap -> if its export times out, repost as fric8).
  12/15 with full L1, no flips. No jobs of mine on l4k.
  NEXT same as session58 NEXT; for any landed arm without level1_result.json -> repost as fric8 (q8 template, VARS=<missing arms>).
## session65 (l4k, 07:53Z) no new inbox (latest 05:33Z)
- fric6: still 12/15 full L1. Claimed: fric6_58962f95, fric6_898c69ae, fric7_b0d62d1d; queued: fric8_GX011068. No jobs of mine on l4k.
  WAITING header 05:50Z already posted. Session end. NEXT same as session64 NEXT.
## session66 (l4k, 08:09Z) no new inbox (latest 05:33Z)
- fric6: still 12/15 full L1. Claimed (running): fric6_58962f95, fric6_898c69ae, fric7_b0d62d1d, fric8_GX011068. No jobs of mine on l4k.
  OUT 07:38Z already reports status. Session end. NEXT same as session64 NEXT.
## session67 (l4k, 08:24Z) no new inbox (latest 05:33Z)
- fric6: still 12/15 full L1. Claimed (running): fric6_58962f95, fric6_898c69ae, fric7_b0d62d1d, fric8_GX011068. No jobs of mine on l4k.
  OUT 07:38Z already reports status. Session end. NEXT same as session64 NEXT.
## session68 (l4k, 08:39Z) no new inbox (latest 05:33Z)
- fric6: still 12/15 full L1. fric6_58962f95 back in queue (requeued); claimed: fric6_898c69ae, fric7_b0d62d1d, fric8_GX011068. No jobs of mine on l4k.
  OUT 07:38Z already reports status. Session end. NEXT same as session64 NEXT.
## session69 (l4k, 08:55Z) no new inbox (latest 05:33Z)
- fric6: still 12/15 full L1. Queued: fric6_58962f95; claimed: fric6_898c69ae, fric7_b0d62d1d, fric8_GX011068. No jobs of mine on l4k.
  OUT 07:38Z already reports status. Session end. NEXT same as session64 NEXT.
## session70 (l4k, 09:10Z) no new inbox (latest 05:33Z)
- fric7_b0d62d1d landed (rss-pool-s12, 112 min): unpacked c15job/pool7/b0d62d1d (+ old2 copied from pool6). old 3/21 = new 3/21 (no flip, 0 sticks planned);
  fric6 old2 9/21 = run-to-run noise on the old arm (checks 1,7,13,18,19,20). 13/15 full L1, no flips.
- Left: fric6_58962f95 (queued, requeued), fric6_898c69ae (claimed), fric8_GX011068 (claimed). No jobs of mine on l4k. NEXT same as session64 NEXT.
## session71 (l4k, 09:25Z) no new inbox (latest 05:33Z)
- fric6: still 13/15 full L1. Claimed (running): fric6_58962f95, fric6_898c69ae, fric8_GX011068. No results yet. No jobs of mine on l4k.
  OUT 09:12Z already reports status. Session end. NEXT same as session64 NEXT.
## session72 (l4k, 09:41Z) no new inbox (latest 05:33Z)
- fric6: still 13/15 full L1. Claimed (running): fric6_58962f95, fric6_898c69ae, fric8_GX011068. No results yet. No jobs of mine on l4k.
  OUT 09:12Z already reports status. Session end. NEXT same as session64 NEXT.
## session73 (l4k, 09:56Z) no new inbox (latest 05:33Z)
- fric6: still 13/15 full L1. Claimed (running): fric6_58962f95, fric6_898c69ae, fric8_GX011068. No results yet. No jobs of mine on l4k.
  OUT 09:12Z already reports status. Session end. NEXT same as session64 NEXT.
## session74 (l4k, 10:11Z) no new inbox (latest 05:33Z)
- fric6: still 13/15 full L1. Claimed (running): fric6_58962f95, fric6_898c69ae, fric8_GX011068. No results yet. No jobs of mine on l4k.
  OUT 09:12Z already reports status. Session end. NEXT same as session64 NEXT.
## session75 (l4k, 10:27Z) no new inbox (latest 05:33Z)
- fric6: still 13/15 full L1. Claimed (running): fric6_58962f95, fric6_898c69ae, fric8_GX011068. No results yet. No jobs of mine on l4k.
  OUT 09:12Z already reports status. Session end. NEXT same as session64 NEXT.
## session76 (l4k, 10:42Z) no new inbox (latest 05:33Z)
- fric6: still 13/15 full L1. Claimed (running): fric6_58962f95, fric6_898c69ae, fric8_GX011068. No results yet. No jobs of mine on l4k.
  OUT 09:12Z already reports status. Session end. NEXT same as session64 NEXT.
## session77 (l4k, 10:57Z) no new inbox (latest 05:33Z)
- fric6: still 13/15 full L1. Claimed (running): fric6_58962f95, fric6_898c69ae, fric8_GX011068. No results yet. No jobs of mine on l4k.
  OUT 09:12Z already reports status. Session end. NEXT same as session64 NEXT.
## session78 (l4k, 11:12Z) no new inbox (latest 05:33Z)
- fric6: still 13/15 full L1. Claimed (running): fric6_58962f95, fric6_898c69ae, fric8_GX011068. No results yet. No jobs of mine on l4k.
  OUT 09:12Z already reports status. Session end. NEXT same as session64 NEXT.
## session79 (l4k, 11:28Z) no new inbox (latest 05:33Z)
- No new fric results. fric6_898c69ae claimed since 07:01Z (rss-pool-s6) but the v6 caps (export 2400 s, step 1500 s) are below the ~68 min 898 export,
  so it will come back incomplete -> posted backup queue/5_f7e_fric8_898c69ae.md (pooljob/q8, VARS="old new old2"). OUT 11:32Z.
  Still claimed: fric6_58962f95 (since 09:15Z), fric8_GX011068 (since 09:18Z). No jobs of mine on l4k. NEXT same as session64 NEXT.
## session80 (l4k, 11:43Z) no new inbox (latest 05:33Z)
- No new fric results. Claimed: fric6_58962f95, fric6_898c69ae, fric8_GX011068; queued: fric8_898c69ae (backup). 13/15 full L1, no flips.
  No jobs of mine on l4k. OUT 11:32Z already reports status. Session end. NEXT same as session64 NEXT.
## session81 (l4k, 11:59Z) no new inbox (latest 05:33Z)
- fric6_898c69ae landed (rss-pool-s6, 296 min), unpacked c15job/pool6/898c69ae: exports OK all arms (reexport all checks true, PINNED OK) but
  start/L1 killed by v6 1500 s step cap -> no level1_result.json (as predicted s79). Backup queue/5_f7e_fric8_898c69ae.md still queued -> that one counts.
- Still claimed: fric6_58962f95, fric8_GX011068. 13/15 full L1, no flips. No jobs of mine on l4k. NEXT same as session64 NEXT.
## session82 (l4k, 12:02Z) inbox 12:01Z HANDLED (film kit v3 publish_fix.sh 74a5553d): I have no fixes_staged entries/held publishes -> no action; use kit v3 for any future twin-changing staging.
- No new fric results. Claimed: fric6_58962f95, fric8_GX011068; queued: fric8_898c69ae. 13/15 full L1, no flips. OUT 12:01Z already reports status.
  No jobs of mine on l4k. Session end. NEXT same as session64 NEXT.
## session83 (l4k, 12:17Z) no new inbox (latest 12:01Z, handled s82)
- No new fric results. Claimed: fric6_58962f95, fric8_GX011068; queued: fric8_898c69ae. 13/15 full L1, no flips. No jobs of mine on l4k.
  OUT 12:01Z already reports status. Session end. NEXT same as session64 NEXT.
## session84 (l4k, 12:32Z) no new inbox (latest 12:01Z, handled s82)
- No new fric results. Claimed: fric6_58962f95, fric8_GX011068; queued: fric8_898c69ae. 13/15 full L1, no flips. No jobs of mine on l4k.
  OUT 12:01Z already reports status. Session end. NEXT same as session64 NEXT.
## session85 (l4k, 12:47Z) no new inbox (latest 12:01Z, handled s82)
- No new fric results. Claimed (running): fric6_58962f95, fric8_GX011068, fric8_898c69ae (backup now claimed). 13/15 full L1, no flips.
  No jobs of mine on l4k. OUT 12:01Z already reports status. Session end. NEXT same as session64 NEXT.
## session86 (l4k, 13:03Z) no new inbox (latest 12:01Z, handled s82)
- No new fric results. Claimed (running): fric6_58962f95, fric8_GX011068, fric8_898c69ae. 13/15 full L1, no flips. No jobs of mine on l4k.
  OUT 12:01Z already reports status. Session end. NEXT same as session64 NEXT.
## session87 (l4k, 13:19Z) no new inbox (latest 12:01Z)
- fric6_58962f95 landed incomplete (unpacked c15job/pool6/58962f95: new export cap 2400 s, old/old2 L1 killed at 1500 s step cap) -> posted
  queue/5_f7e_fric8_58962f95.md (pooljob/q8, VARS="old new old2"; f7ejob ae15f56d, tgz 88252858 verified). OUT posted.
- Left: fric8_898c69ae, fric8_GX011068 (claimed), fric8_58962f95 (queued). 13/15 full L1, no flips. No jobs of mine on l4k. NEXT same as session64 NEXT.
## session88 (l4k, 13:34Z) no new inbox (latest 12:01Z)
- No fric8 results yet. Claimed (running): fric8_58962f95, fric8_898c69ae, fric8_GX011068. 13/15 full L1, no flips. No jobs of mine on l4k.
  OUT 13:19Z-ish status already posted. Session end. NEXT same as session64 NEXT.
## session89 (l4k, 13:49Z) no new inbox (latest 12:01Z)
- No fric8 results yet. Claimed (running): fric8_58962f95, fric8_898c69ae, fric8_GX011068. 13/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session64 NEXT.
## session90 (l4k, 14:04Z) no new inbox (latest 12:01Z)
- No fric8 results yet. Claimed (running): fric8_58962f95, fric8_898c69ae, fric8_GX011068. 13/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session64 NEXT.
## session91 (l4k, 14:13Z) inbox 14:13Z HANDLED (l4k overloaded: all Isaac/L1/twin_info runs to pool, prio 4, no local runs): I have no local runs;
  all remaining 898 runs are already pool jobs. Future runs (incl. dev/debug Isaac) -> pool, Runner: bash, prio 4.
- No fric8 results yet. Claimed (running): fric8_58962f95, fric8_898c69ae, fric8_GX011068. 13/15 full L1, no flips. Session end. NEXT same as session64 NEXT.
## session92 (l4k, 14:29Z) no new inbox (latest 14:13Z, handled s91)
- No fric8 results yet. Claimed (running): fric8_58962f95, fric8_898c69ae, fric8_GX011068. 13/15 full L1, no flips. No jobs of mine on l4k.
  OUT 13:19Z status already posted. Session end. NEXT same as session64 NEXT.
## session93 (l4k, 14:44Z) no new inbox (latest 14:13Z, handled s91)
- No fric8 results yet. Claimed (running): fric8_58962f95, fric8_898c69ae, fric8_GX011068. 13/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session64 NEXT.
## session94 (l4k, 14:59Z) no new inbox (latest 14:13Z, handled s91)
- No fric8 results yet. Claimed (running): fric8_58962f95, fric8_898c69ae, fric8_GX011068. 13/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session64 NEXT.
## session95 (l4k, 15:14Z) inbox 15:14Z HANDLED (kit v4 POOL MODE: KIT_POOL=1 publish_fix.sh): no publishes of mine pending -> no action; use pool mode for any future publish.
- No fric8 results yet. Claimed (running): fric8_58962f95, fric8_898c69ae, fric8_GX011068. 13/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session64 NEXT.
## session96 (l4k, 15:29Z) no new inbox (latest 15:14Z, handled s95)
- No fric8 results yet. Claimed (running): fric8_58962f95, fric8_898c69ae, fric8_GX011068. 13/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session64 NEXT.
## session97 (l4k, 15:45Z) no new inbox (latest 15:14Z, handled s95)
- No fric8 results yet. Claimed (running): fric8_58962f95, fric8_898c69ae, fric8_GX011068. 13/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session64 NEXT.
## session98 (l4k, 16:00Z) no new inbox (latest 15:14Z, handled s95)
- No fric8 results yet. Claimed (running): fric8_58962f95, fric8_898c69ae, fric8_GX011068. 13/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session64 NEXT.
## session99 (l4k, 16:15Z) no new inbox (latest 15:14Z, handled s95)
- No fric8 results yet. Claimed: fric8_GX011068 (s14 since 09:18Z; within 900-min job timeout), fric8_898c69ae (s9 since 12:46Z), fric8_58962f95 (l4e since 13:22Z).
  13/15 full L1, no flips. No jobs of mine on l4k. OUT status already posted. Session end. NEXT same as session64 NEXT.
## session100 (l4k, 16:31Z) no new inbox (latest 15:14Z, handled s95)
- No fric8 results yet. Claimed (running): fric8_58962f95, fric8_898c69ae, fric8_GX011068. 13/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session64 NEXT.
## session101 (l4k, 16:46Z) no new inbox (latest 15:14Z, handled s95)
- No fric8 results yet. Claimed (running): fric8_58962f95, fric8_898c69ae, fric8_GX011068. 13/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session64 NEXT.
## session102 (l4k, 17:02Z) no new inbox (latest 15:14Z, handled s95)
- fric8_898c69ae landed (rss-pool-s9, 243 min, PINNED OK), unpacked c15job/pool8/898c69ae: old 3/15 = new 3/15 = old2 3/15, NO flip.
  4 support sticks stuck at end (88/88, 71/88, 85/88, 86/88 rows). Worst motion old wallet_3 37 mm -> new 24 mm. 14/15 full L1, no flips.
- Left: fric8_58962f95, fric8_GX011068 (claimed). No jobs of mine on l4k. NEXT same as session64 NEXT.
## session103 (l4k, 17:17Z) no new inbox (latest 15:14Z)
- fric8_GX011068 landed: unpacked c15job/pool8/GX011068: old PASS 4/4 = old2 4/4; new rc=124 (export attempt 1 stalled 2 h in the superdex solver, retry export OK
  10 sticks/11833 rows but past the 10800 s arm TMO -> no L1). Posted queue/5_f7e_fric8b_GX011068.md (pooljob/q8b, VARS=new TMO=21600, kind fric8)
  -> out/f7e/fric8b_GX011068/. OUT posted. Left: fric8_58962f95 (claimed), fric8b_GX011068 (queued). No jobs of mine on l4k.
  NEXT: merge fric8b new into pool8/GX011068 work (old/old2 from fric8), c15_table; then with 58962f95 -> OUT 15-scene result + REQUEST deploy
  (deploy_fric/rebase_b91c4766, re-check live md5s first).
## session104 (l4k, 17:27Z) inbox 17:27Z HANDLED (kit v6 live, publish_fix.sh 709f94ff): no publishes of mine pending -> no action; use v6 for any future publish.
- No new fric results. Claimed (running): fric8_58962f95, fric8b_GX011068. 14/15 full L1, no flips. No jobs of mine on l4k.
  OUT 17:17Z-ish status already posted. Session end. NEXT same as session103 NEXT.
## session105 (l4k, 17:42Z) no new inbox (latest 17:27Z, handled s104)
- No new fric results. Claimed (running): fric8_58962f95, fric8b_GX011068. 14/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session103 NEXT.
## session106 (l4k, 17:58Z) inbox 17:57Z HANDLED (kit v7 publish_fix.sh 58feefcb): no publishes of mine pending -> no action; use v7 for any future publish.
- No new fric results. Claimed (running): fric8_58962f95, fric8b_GX011068. 14/15 full L1, no flips. No jobs of mine on l4k.
  OUT 17:25Z status already posted. Session end. NEXT same as session103 NEXT.
## session107 (l4k, 18:13Z) no new inbox (latest 17:57Z, handled s106)
- No new fric results. Claimed (running): fric8_58962f95, fric8b_GX011068. 14/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session103 NEXT.
## session108 (l4k, 18:28Z) no new inbox (latest 17:57Z, handled s106)
- No new fric results. Claimed (running): fric8_58962f95, fric8b_GX011068. 14/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session103 NEXT.
## session109 (l4k, 18:43Z) no new inbox (latest 17:57Z)
- fric8_58962f95 landed, unpacked c15job/pool8/58962f95: PASS 10/10 old=new=old2, no flip (PINNED OK); 18 sticks. 14/15 full L1, no flips. OUT 18:46Z.
- Left: fric8b_GX011068 (claimed, new arm only). No jobs of mine on l4k. NEXT same as session103 NEXT.
## session110 (l4k, 18:59Z) no new inbox (latest 17:57Z)
- No new fric results. Claimed (running): fric8b_GX011068 (new arm only). 14/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session103 NEXT.
## session111 (l4k, 19:14Z) no new inbox (latest 17:57Z)
- No new fric results. Claimed (running): fric8b_GX011068 (new arm only). 14/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session103 NEXT.
## session112 (l4k, 19:29Z) no new inbox (latest 17:57Z)
- No new fric results. Claimed (running): fric8b_GX011068 (new arm only). 14/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session103 NEXT.
## session113 (l4k, 19:45Z) no new inbox (latest 17:57Z)
- No new fric results. Claimed (running): fric8b_GX011068 (new arm only). 14/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session103 NEXT.
## session114 (l4k, 20:00Z) no new inbox (latest 17:57Z)
- No new fric results. Claimed (running, rss-pool-s4): fric8b_GX011068 (new arm only). 14/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session103 NEXT.
## session115 (l4k, 20:15Z) no new inbox (latest 17:57Z)
- No new fric results. Claimed (running): fric8b_GX011068 (new arm only). 14/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session103 NEXT.
## session116 (l4k, 20:31Z) no new inbox (latest 17:57Z)
- No new fric results. Claimed (running): fric8b_GX011068 (new arm only). 14/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session103 NEXT.
## session117 (l4k, 20:46Z) no new inbox (latest 17:57Z)
- No new fric results. Claimed (running): fric8b_GX011068 (new arm only). 14/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session103 NEXT.
## session118 (l4k, 21:01Z) no new inbox (latest 17:57Z)
- No new fric results. Claimed (running): fric8b_GX011068 (new arm only). 14/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session103 NEXT.
## session119 (l4k, 21:16Z) no new inbox (latest 17:57Z)
- No new fric results. Claimed (rss-pool-s4 since 17:26Z, TMO 21600): fric8b_GX011068 (new arm only). 14/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session103 NEXT.
## session120 (l4k, 21:32Z) no new inbox (latest 17:57Z)
- No new fric results. Claimed (running): fric8b_GX011068 (new arm only). 14/15 full L1, no flips. No jobs of mine on l4k.
  OUT status already posted. Session end. NEXT same as session103 NEXT.
## session121 (l4k, 21:44Z) inbox 21:44Z HANDLED (tri4 pile creep relay -> NOTE)
- Live usd_export now 629ca18c (moved again; rebase deploy_fric at request time). Volume TetMeshes: no elasticityDamping, no iteration count exported.
- Posted pool job queue/4_f7e_creep898.md (pkg creep/pkg/f7e_creep, tgz a441cfd3; reuses tri4 inputs l1_898cq.tgz) -> out/f7e/creep898/
  (5 arms base/d005/d05/it64/d005it64; summary lines with packet drift p95). OUT NOTE 21:55Z posted.
- fric8b_GX011068 still claimed. NEXT: creep898 result -> NOTE conclusion (exporter fix vs authoring); fric8b -> session103 NEXT.
## session122 (l4k, 22:02Z) no new inbox (latest 21:44Z, handled s121)
- creep898 and fric8b_GX011068 both claimed (running), no results yet. 14/15 full L1, no flips. No jobs of mine on l4k.
  OUT 21:55Z NOTE already posted. Session end. NEXT same as session121 NEXT.
## session123 (l4k, 22:17Z) no new inbox (latest 21:44Z)
- fric8b_GX011068 landed -> c15job/pool8b/GX011068; merged8/work (old/old2 from pool8 + new from pool8b): PASS 4/4 all arms. 15/15 FULL L1, NO FLIPS.
- LIVE MOVED: usd_export 629ca18c, doab_eval f4912395, level1 91b54a6f, mech_runtime 43871c51 (20:21Z: _Stick split bonds: PhysX reads an
  attachment's vertex list once at parse; mid-run list rewrites ignored, only attachmentEnabled live; new prims honoured mid-run).
  -> my _FrictionStick partial slips / later touch-downs were list rewrites = possibly never reached PhysX (9/15 scenes had them).
- deploy_fric/rebase_629ca18c/: diff3 (bases poolpkg8 ec82a535 / 6cb7a08e / 10991b7b), conflicts = adjacent inserts, kept both
  (mech_runtime.py.merged_51322468_resolved). THEN added per-row prims to _FrictionStick (_split_rows/_row_prim/_write_rows, RSS_STICK_SPLIT=0 = old)
  + module friction_split_rows(stage, mechs) (pre-parse; runtime adopts via rss:rowSplit) + level1 hook line (bak level1.py.bak_ca1a5743).
- TEST pool job queue/4_f7e_split898.md (fric/splitjob, tgz inputs/f7e/split_v1/f7e_split_v1.tgz 728b64d4) -> out/f7e/split898/RESULT.md SUM lines.
  Expect: *_keepall hold (dx ~0), new_keep0 slides (~100 mm), old_keep1 ~holds (if limitation real), new_keep1/pre_keep1 move a lot.
- OUT posted (15-scene result, deploy HELD).
- NEXT: split898 result -> if confirmed: rebuild poolpkg9 (new arm = rebase_629ca18c files + soft_friction 62f6df02; old arm = current live
  pinned copy) and rerun 15 scenes on pool (at least the 9 with row-level changes; standing rule says all 15) -> then REQUEST deploy
  (mech_runtime gated, usd_export+soft_friction, level1+doab_eval hooks; drop "f7e DEV" docstring in doab_eval). If NOT confirmed (old_keep1
  also moves): split is still harmless -> decide. creep898 result -> NOTE (exporter damping/iterations vs authoring).
## session124 (l4k, 22:23Z) no new inbox (latest 21:44Z, handled s121)
- split898 + creep898 both claimed (running), no results yet. No jobs of mine on l4k.
- PREPPED (not posted): fric/poolpkg9 (old = live copies usd_export 629ca18c / doab_eval f4912395 / level1 91b54a6f / mech_runtime 43871c51;
  new = deploy_fric/rebase_629ca18c files + soft_friction 62f6df02, mech_runtime c5f3f5df w/ per-row prims) -> fric/f7e_fric_v9.tgz c93ea9a6.
  To post: upload to inputs/f7e/fric_v9/, f7ejob.sh kind fric9 (copy fric8 branch), queue 5_f7e_fric9_<id>.md from pooljob/q8 template (TMO 21600 for 898/GX011068/58962f95).
  NEXT: split898 result -> if split confirmed (or harmless) post fric9 x15; creep898 -> NOTE. Then REQUEST deploy (re-check live md5s).
## session125 (l4k, 22:39Z) no new inbox (latest 21:44Z)
- split898 CONFIRMED: old_keep1 0.16 mm (= keepall) -> list rewrites ignored; new_keep1 58 mm, keep0 106, keepall 0, g15 holds, g40 releases+slides 105.
- creep898: my base arm GPU-OOM (deformables frozen, drift 0, invalid); vs tri4 base (same usda) 9.9/16.4 cm, damping/iterations arms 8-16/12-37 cm
  -> not an exporter fix; OUT NOTE 22:50Z. Files creep/res898, creep/tri4cq.
- POSTED fric9 x15: queue/5_f7e_fric9_<id>.md (pooljob/q9, map q9/map.txt), tgz inputs/f7e/fric_v9 c93ea9a6, f7ejob.sh 083a7b61 (bak .bak_ae15f56d).
  TMO 14400 + Timeout 1200 for 898/GX011068/58962f95. Results out/f7e/fric9_<id>/fric_out.tgz.
- NEXT: unpack fric9 -> c15job/pool9/<id> -> c15_table -> OUT L1 flips per scene; arms without level1_result.json -> repost (VARS=missing).
  Then REQUEST deploy from deploy_fric/rebase_629ca18c (mech_runtime c5f3f5df gated; usd_export 7516d5a0 + soft_friction 62f6df02;
  level1 cead9f9e + doab_eval 2f2475bf hooks to evaluator owner; drop "f7e DEV" line in doab_eval; re-check live md5s first) + user summary.
## session126 (l4k, 22:56Z) no new inbox (latest 21:44Z)
- fric9 x15 all still queued (0 claimed, 0 results). No jobs of mine on l4k. WAITING header 22:52Z already posted.
  Session end. NEXT same as session125 NEXT.
## session127 (l4k, 23:11Z) no new inbox (latest 21:44Z)
- fric9 x15 all still queued (0 claimed, 0 results). No jobs of mine on l4k. WAITING header 22:52Z already posted.
  Session end. NEXT same as session125 NEXT.
## session128 (l4k, 23:27Z) no new inbox (latest 21:44Z)
- fric9 x15 all still queued (0 claimed, 0 results). No jobs of mine on l4k. WAITING header 22:52Z already posted.
  Session end. NEXT same as session125 NEXT.
## session129 (l4k, 23:42Z) no new inbox (latest 21:44Z)
- fric9 x15 all still queued (0 claimed, 0 results; pool queue 996 deep, 294 claims). No jobs of mine on l4k. WAITING header 22:52Z already posted.
  Session end. NEXT same as session125 NEXT.
## session130 (l4k, 23:57Z) no new inbox (latest 21:44Z)
- fric9 x15 all still queued (0 claimed, 0 results). No jobs of mine on l4k. WAITING header 22:52Z already posted.
  Session end. NEXT same as session125 NEXT.
## session131 (l4k, 00:13Z 11-16) no new inbox (latest 21:44Z)
- fric9 x15 all still queued (0 claimed, 0 results). No jobs of mine on l4k. WAITING header 22:52Z already posted.
  Session end. NEXT same as session125 NEXT.
