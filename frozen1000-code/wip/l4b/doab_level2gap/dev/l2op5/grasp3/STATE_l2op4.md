# Level 2 operator #4 (L2g, successor of L2f a3bbc50138a205d77; deploys as --owner l2op4) state, 2026-11-14 ~05:15Z
Previous: grasp3/STATE_l2op3.md. Work dir: scratchpad/l2op4/ (fleet/ = pulled fleet copies, l2c/ = level2.py work,
ut/ = L2Sem unit tests, pinch/ = fea70 thin-grip patch, tasks/ = moved-check task copies). OWNERS.md Level 2 row = L2g.

## Fleet now
- level2.py bb1f303d (05:25Z) on 10 VMs = 576a231e (L2Sem, 02:18Z) + crease hook for fixer 7b (crease_runtime.apply_before_attach
  before attach_stage; ImportError -> no-op until 7b deploys crease_runtime). l4m was UNREACHABLE: still 576a231e -> redeploy
  (base 576a231e) when it is back. Source l2op4/l2c/level2.py.
- level2gap (deployed ~04:00Z, l4,b,d,e,f,i,j; g/h/k/m have older copies, no gap work): batch_gap 94d2e1e6
  (= cap fix: Backfill counts EVERY level2.py/parkfix Isaac run + dev claims; HOLD file ~/rss/doab_level2gap/HOLD
  or LEVEL2GAP_HOLD blocks new starts; + moved-K gating), run_gap 2050b47e (moved groups + task re-sync guard; resyncs
  ONLY from gs://.../level2gap/released_tasks.tsv or released_task/<sid>/ NAS mirror; to_gcp fallback is record-only),
  gap_connector 39c88aeb (moved-run verify.check), scene_facts 471196aa, author 0a5e5aa1, NEW moved_groups.py 5cc640f0,
  plan_moved.py 7d3c4c5f. Staged sources: l2op4/ops/staged (+ rebase/batch_gap.py), diff l2op4/ops/l2op4_moved_groups.diff.
  Workers on l4/l4b/l4d/l4e restarted on 94d2e1e6 (rw.sh by PID).
- mech_prims d8057606 + gap_connector fd38c9ae (05:10Z, fence_scoop/carry_held; 1zb told, h2 re-synced). Unchanged: mech_runtime b6e9b150 (1z's successor owns it: scratchpad/fx1z/STATE_1z.md; v2 c8f0aad7 held).
- released_tasks.tsv (guard table): EM1-0796 -> fixes_staged/caryx__EM1-0796/staged_twin/task.json (9ec7f137, authoritative per 6b).
- Moved groups: K = n_L1 + j (moved_groups.py order). NOT queued yet: EM1-0770 template graph fails on the lid grasp
  (flat wooden_lid, 474/489 grasps hit the tabletop) -> needs an authored graph using edge_pinch / slide_to_edge first,
  then `plan_moved.py OUT.tsv caryx__EM1-0770 caryx__EM1-0796` (needs _plan_cache) and insert lines into queue.tsv
  (generation-matched). Coordinator wants these two first.
- l4i: user approved Level 2 there (cap 2, paused for gates). My launch was DENIED twice by the permission classifier
  (not worked around); the COORDINATOR launches the worker (LEVEL2GAP_ABS_CAP=2, log ~/rss/doab_level2gap/
  fleet_run_rss-fix-l4i.log) after Release O's gate. Gate rule in OWNERS.md: gate owner touches ~/rss/doab_level2gap/HOLD
  on l4i before a gate. Count l4i results in tallies (tally reads all done/, so automatic). Do not relaunch it yourself.
- doab_eval Release M 9187b244 (evaluator): unknown_args/HISTORY_ARGS/compare/HoldTracker/Scene.mech still exist (checked).
- Gap workers (l2op3 rw.sh) on l4, l4b, l4d, l4e untouched. Articulated requeue STARTED (3da8c7b7 g11/g14/g23/g29 claimed ~02:15Z).
- CAPS helper: every dev Isaac run must first `bash ~/rss/doab_level2gap/dev/l2g_capwait.sh` (on l4d, l4e; copy to l4/l4b
  if needed): 3 ops/32-core, 2/16-core, 2 while level1/dq/dqq runs, load1 < 1.2x cores. (My 2 L2Sem noop tests on l4d
  ~02:05-02:15Z ran as a 3rd op while Level 1 was running, and fea70 run4 stacked with a gap op ~02:41Z: breaches,
  reported; root cause fixed in batch_gap 94d2e1e6.) capwait is flock+claim based and honours dev/.l2g_cap/HOLD.

## L2Sem (priority 1) -- LIVE in level2.py 576a231e
Moved checks (task level2_checks_*; entries with "check" or "checks" list -> predicate "name[i]" + predicate_base) whose
keys doab_eval doesn't read are scored by class L2Sem (stepped every physics step from Sim.step):
- observer: twin evaluation.py DeviceObserver fed joint positions (a, joint/support_joint of the moved checks) every step;
  entry i of the key list = measurements()[i] AND checks()[i]. (GX011187)
- maxhist: history maximum_since_reset alone -> running max of the base measure (0.05 s tick).
- mechcount: mechanism_state + min_breaks/min_snaps: transitions break.from->to / trigger from->to counted each step (Video_8256).
- timescope: time_scope any_past_interval (latched) / any_past_interval_after_open (latched after all any_past_interval of the
  key list latched = open) / terminal (final hold window); require_open_then_place (eligible after open & place latched);
  history ever_held (latched); after: X (terminal window eligible only after the latched check naming X latched) (EM1-0796, EM1-0770).
- start guards: latched checks ignore the initial run of passing samples; observer/maxhist values met before the routine
  starts (sim t after settle) -> pass None "start_trivial"; one start-trivial observer row voids passes of its siblings.
- anything else: pass None + unscored_keys + why. Unit tests: l2op4/ut/t.py (python3 t.py <l2op4 dir>).
- Isaac noop tests (l4d dev/l2g out2_*): EM1-0770 4/4 False; Video_8256 False (0/0); GX011187 2 False + 2 start_trivial.
- BLOCKERS: GX011187 Isaac export has no button return spring (twin: mujoco dof_passive_stiffness 600 N/m) -> buttons sag
  "pressed" at t~0.08 s; told 1z (usd_export owner). EM1-0796 surface_offset_b in moved copies: fixer 6b FIXED it in
  gs://rss-frozen1000-sync/fixes_staged/caryx__EM1-0796 (use that staged task.json; release agent holds 0770/0796).
- EM1-0796 re-test with staged task (out3_e0796): 6/6 scored, all False in noop (correct). EM1-0770 4/4 False.

## Screw audit (coordinator) -- DONE
- 25 passes with screw ops PROVISIONAL (21 strict, 4 relaxed): gs://rss-frozen1000-sync/level2gap/audit/screw_provisional_20261114.tsv.
  Report strict as 101 + 21 provisional. tally: l4b ~/rss/doab_level2gap/dev/l2op3/tally_l2g.py (--screw-list out.tsv),
  local l2op4/tally.py; also prints level2_checks totals (shown_strict/failed/unscored; 0 rows so far).
- Watcher l4b PID 64081 (screw_requeue.py, log screw_requeue.log): when ~/rss/isaac_doab/level2/mech_runtime.py != b6e9b150
  it backs up done/<id> -> backup/screw_b6/, inserts the 25 jobs in queue.tsv after the articulated block
  (generation-matched), then removes their done/ and claims/ entries.

## Helpers (subagents, stage+test only; L2g deploys)
- ops groups + task.json re-sync (priority 2/3): DONE + deployed (see above).
- v2 fingertip twist (1z ask): helper ac42e59af93c09ed2, l4e ~/rss/fixes/f1r/l2g_twist; instrumented 019fd5fb g2 run waits on
  capwait (l4e cap 2 held by 1z's thr_v2 + L1). Offline: direction is RIGHT (loosen = +axis, all thr632 twins). Evidence from
  v2 logs: the PHONE yaws ~48 deg and moves ~5 cm during screw_01's twist, all 8 welds crack, screw_01 ends at axial 0.15 mm
  (needs 1.8). Leads: 10 N press driving the head down through the soft gear, or pads dragging the part. Tell 1zb
  (a8ad70a3162e5dbd5, mech_runtime/library owner now) before any mech_prims/connector deploy.
- EM1-0114 g9 fence-scoop: helper DONE. pass_strict in run 2 BUT via fallback end pinch (no tip-up: max 4 deg; fence pad
  slides up the 1.8 mm face). Staged: scratchpad/fscoop/ mech_prims d94246e0 (base dev efdae8dc), gap_connector c8f02c2d
  (base gc_merged c7c7e6ae; adds grasp.fence_scoop + place.carry_held with sweep-checked back-off), g9_fs.json subgraph,
  diffs *.diff. Video l4d dev/fscoop/run2_take.mp4. DEPLOYED ~05:10Z; graph merged into gs graphs/caryx__EM1-0114/workflow.json (g9_try1 -> g9_fs, failed -> g9_try2; backup
  backup/graphs_l2g/caryx__EM1-0114.workflow.pre_fscoop.json; meta.g9_note_l2g records the end pinch); g9 REQUEUED (old done
  in backup/fscoop_prev_done/). Watch its result. COORDINATOR APPROVED (op notes must say: pinched across its length after the drag, NOT tipped up; cluster case untested).
  Ported onto fleet: l2op4/port/mp_new.py d8057606 (c7f687dc + world_aabb/_support_under/_pts_box + fence_scoop block),
  gc_new.py fd38c9ae (39c88aeb + fence_scoop/carry_held + TOOLS line). 1zb told. Validation: l4d dev/fscoop/runport.sh ->
  logs/port.out (PORTDONE). If pass_strict: deploy mech_prims (base c7f687dc) and gap_connector (base 39c88aeb), tell 1zb
  done; author/merge the g9 subgraph (scratchpad/fscoop/g9_fs.json) into graphs/caryx__EM1-0114 and requeue g9. Cluster start (fragment_02 touching) untested.

## 019fea70 g1 (priority 5)
- ROOT CAUSE: edge_pinch's candidates pass clearance (diag k=2..5 fully clear) but P.grip rejects contact width < 1.5 mm and
  Gripper.holding() needs > 4 mm; membrane th = 1 mm -> every grip read as "nothing" -> "no room for the lower pad".
- Fix staged: l2op4/pinch/patch_pinch.py (applies to connector edge_pinch: thin grip, min contact width max(0.4 mm, 0.5*th),
  held = width & lift, rejection reasons counted). code3 + patch = gc_fea_thin.py 5e12dcfe -> l4d dev/fea70/code4.
- code4 run (g1h.log): still fails: edge_pinch rejected {clear 76, sweep 0, travel 0, grip 8} -> on all 8 clear
  candidates the jaws close to ~0 on the drooping 1 mm membrane (pads push it away or pass through the deformable).
  run5 (code5 = connector diag 5a5a2f81: per attempt DIAG line with membrane points between the pads open vs closed,
  wc, width) chained on l4d (chain5.sh -> g1i.log; GAPNODE + "[edge_pinch] DIAG" lines in the twin's level2gap_run*.log).
  Next: if points leave the jaw box on closing -> slower close / lower force / pre-press the sheet; if they stay ->
  deformable-vs-pad contact (pass-through) -> ask film agent / 1z successor about the soft_contact patch.
  If it ever passes strict: apply patch_pinch.py to fleet connector 1a58b7af
  (+ mech_prims d5456995 slide lineage), regression, tell 1z, deploy, then 1z can ACCEPT t0156.

## Open (from before)
- Pencils d40ab1d1 g2 dense pack; gc_merged c7c7e6ae validation (see STATE_l2op3).

## Counts (05:13Z, tally_l2g.py): done 896, pass_strict 130 = 109 + 21 screw-provisional, relaxed 164; level2_checks rows 0 so far.
- Articulated requeue (rq_ids.txt) 10/10 done, 0 strict: 9 physics, 1 guard (raw_6006659a86c0 g1) -> look at the physics
  failures (3da8c7b7 g11..g35, GX011061 g2, d40ab1d1 g23, 019fe629 t0090 g0).
- GX011216 g5/g19/g20 = "graph": group numbering changed (24 groups now vs 27 authored) -> scene needs re-authoring (not a
  regression of the 04:00Z deploys; task_sync in_sync).

## fea70 latest (05:10Z)
- run5 diag: membrane IS between the pads (2 sheet points stay in the jaw box after closing; jaws stop at 0.4-0.6 mm), but
  the no-creep stop detection fires late on the soft sheet and reads wc ~0 -> rejected as "nothing".
- code6 = connector 3f5e998b (pinch/gc_fea_thin2.py): soft-pinch acceptance (jaws held apart >= max(0.3 mm, 0.3*th) with sheet
  points between pads -> hold by close force; held = width >= that and lift dz > 0.5*lift). Chained on l4d: chain6.sh ->
  run6.sh -> g1j.log (after run5's G1DONE in g1i.log; capwait). If pass_strict: build the fleet version = current fleet
  connector fd38c9ae + _pinch_pts deformable path + thin grip + soft pinch (diff gc_fea_thin2.py vs l2op3/gc_fea.py, and
  gc_fea.py vs l2op3/fleet/gap_connector.py), mech_prims slide lineage d5456995 vs fleet d8057606 (slide_to_edge windowed
  probe: diff l2op3/ep/mech_prims.d5456995.py vs l2op3/fleet/mech_prims.py), validate, tell 1zb, deploy; 1z-successor can
  then ACCEPT t0156.

## v2 fingertip twist -- helper DONE (nothing deployed)
- 019fd5fb g2: the closed pads sit on the phone's rim wall (3 mm from screw_01's axis, top 0.2 mm below the head); the head
  gets <= 0.25 N while the phone gets ~10 N. The crack is a rocking artifact; the 48 deg phone yaw is pad drag. NOT a sign error.
- Staged screw_twist fix (tilted pad plane chosen to clear the rim, per-4-step head-turn feedback, press adaptation,
  needs_tool exit): l4e ~/rss/fixes/f1r/l2g_twist/mech_prims.fix_d8057606.diff (base fleet d8057606 -> 90a24824). Not validated
  in order: the next test is an in-order run with the 16 N threaded cap. Expect needs_tool on g2 unless the export changes.
- Blockers: exporter (1zb) -- 019fd5fb screw heads are slotless 2.3 mm hulls and the screwdriver collider is its bbox, so g2
  can't pass honestly; runtime -- the v2 gear lets a 10-25 N press push a threaded screw 0.4-1.7 mm down; 1ddaa welds crack
  with nothing touching them (b6 and v2). 1ddaa g0's v2 failure is tray_off slipping, not the twist.
- 1ddaa hex-drive (allen_key) design spec: in the helper's report (relayed to coordinator); not built.
- 1zb reply: (1) screw drive geometry -> library fix (recess hulls + driver bit colliders), queued after tape/crease/film-mapping
  deploys, L2h on 1ddaa first; (3) 1ddaa spontaneous cracks = pre-split screw exports (film agent re-exporting 188
  screw/clamp scenes) + world-frame weld measures (mech_runtime candidate 15ccd5f0 in test -> evaluator 2 gate);
  (2) axial press through the gear = backlog. When 15ccd5f0 deploys, the screw_requeue watcher (l4b PID 64081) fires.

## STOPPED (coordinator, ~06:00Z): Level 2 now owned by L2h (a896b67e2af444aa2). L2g starts nothing new.
- Still running from L2g: ONLY the l4b screw-requeue watcher, PID 64081 (wrapper 64070), log
  ~/rss/doab_level2gap/dev/l2op3/screw_requeue.log. Intentionally left running: it fires when mech_runtime leaves b6e9b150
  (1zb candidate 15ccd5f0) and requeues the 25 provisional screw passes. L2h owns it now; kill by PID 64081 if not wanted.
- l4d dev/fea70: my chain5/chain6 are finished. run6 (code6 soft pinch) ended "grasp: closed on nothing" on a later node.
  A later run7.sh/graph7 run using code6 (PID 1774158, NOT started by L2g -- probably L2h) shows the soft pinch engaging
  ("[edge_pinch] SOFT-PINCH k 3, pts_between 2"), but g1_slide.check failed: membrane height 0.0118 < 0.025. Next step: why
  the lift doesn't raise the sheet (the pinch slips on lift, or the width collapses to 0 under the close force -> hold by
  position at the soft width instead of by force).
- The unhold watcher on l4d finished (HOLD removed 03:58Z). All other L2g dev runs are finished.
