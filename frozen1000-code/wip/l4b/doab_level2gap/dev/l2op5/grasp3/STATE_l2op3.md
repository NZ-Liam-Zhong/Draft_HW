# Level 2 operator #3 (agent a3bbc501, successor of abbcda84c5377e4b5; deploys as --owner l2op3) state, 2026-11-14 ~02:05Z
Previous: grasp3/STATE_l2op2.md. Work dir: scratchpad/l2op3/ (fleet/ = pulled fleet copies, ep/ = mech_prims lineage,
l2c/ = level2.py moved-checks work). OWNERS.md Level 2 row names a3bbc501.

## Fleet now (gap workers on l4, l4b, l4d, l4e only; l4f/l4j/l4i reserved, never restart there)
- level2.py 0afc4ab0 (all 11 VMs) = 7e9efb06 + level2_checks_* scoring (below).
- level2gap: batch_gap 57197536, run_gap d4e84c01, gap_connector 1a58b7af, mech_prims c7f687dc (l4,b,d,e,f,i,j; g/h/m older, no gap work).
- shared_deploy SHARED now includes level2gap/{gap_connector,mech_prims,run_gap,batch_gap}.py (backup .bak_l2op3).
- batch_gap 57197536 Backfill caps (coordinator): absolute gap cap 3 on 32-core / 2 on 16-core (LEVEL2GAP_ABS_CAP),
  no start while load1 > 1.2x cores, cap 2 while level1.py/dq/dqq run (LEVEL2GAP_CAP_WITH_L1); one graphs listing
  per scan instead of a gcloud cat per job. Restart a worker: scp l2op3/rw.sh to VM:~/rss/doab_level2gap/dev/l2op3_rw.sh,
  `ssh VM "bash ~/rss/doab_level2gap/dev/l2op3_rw.sh <old worker PID> >/dev/null 2>&1 </dev/null"` (checks the PID's cmdline).
- NEVER run parallel gcloud cats: the l4d "gcloud swarm" was my 24-thread tally. tally.py (single `gcloud storage cat
  done/*`) lives on l4b ~/rss/doab_level2gap/dev/l2op3: `python3 tally.py rq_ids.txt rq_region.txt`.

## Counts (02:00Z): 122 strict / 867 done (baseline 113/823), relaxed 155.
- Region requeue 19/23 done, 6 strict (7af68b32 g3,g6,g8,g9,g10,g12). Articulated requeue (10) queued at lines 24-33,
  unclaimed: if not started by ~03:00Z tell coordinator (they'll free a slot).
- From now on also report level2_checks totals (shown_strict / failed / unscored) across done/ results (add to tally.py:
  each done json has "level2_checks" rows with shown_strict, pass, unscored_keys).

## level2_checks_* (coordinator: moved clauses MUST be scored) -- level2.py 0afc4ab0 + run_gap d4e84c01 LIVE
- level2.py reads task["level2_checks_*"] entries {predicate, clause, check}; result.level2_checks rows + summary.
  Plain/held checks: HoldTracker over judge window. History minimum_over_episode/minimum_while_near: measured every 0.1 s
  all run (SimObj.l2_hist). Anything doab_eval doesn't read (unknown_args, HISTORY_ARGS, min_breaks/min_snaps, other history
  modes) -> pass None + unscored_keys (never assumed passed). run_gap: res.level2_checks with shown_strict (pass & valid_strict & finite).
- Tested l4b dev/l2c (019fd53f t0201 staged twin + 2 injected entries, noop routine): held_lifted FAIL 0.755 (correct), evkey
  unscored, histmin PASS; L1 checks unchanged.
- OPEN (coordinator 2026-11-14, in priority order):
  1. Semantics for unscored keys, most-used first: require_event(s), after, time_scope, require_open_then_place,
     min_breaks/min_snaps, history maximum_since_reset. GX011187 + Video_8256: run the twin's evaluation.py DeviceObserver
     per frame (twin dir/evaluation.py: DeviceObserver.update/checks; Video_8256 m.breaks/m.snaps/presses).
  2. (b) each moved predicate gets its own authored gap op group in plan.tsv (now groups come only from L1 strict_groups).
  3. (c) gap twins must use the released (NAS) task.json: re-sync any gap twin whose task.json differs before it runs.
- Moved so far: Video_8256 [cover_opened_and_resnapped], GX011187 [board_opened_and_propped, timer_set, timer_started,
  closed_after_events], 019fd53f t0201 [held_lifted], fb51a9f7 [flap_folded] (fixer6, in progress), 019ff122 [held_inserted]
  (fixer1q), 019ffb05 (fixer1i). Fixer 6b (a7e34e100003c6a3b) is moving EM1-0770, EM1-0796, Video_206a. GX011127 parked (exporter).
  Schema: fx6/STATE_6.md, f1q/mkl2held.py.

## 019fea70 g1 (fixer 1z waits to ACCEPT t0156) -- NOT solved, nothing deployed for it
- code2 (mech_prims b24b6673) failed budget: slide went 0.35 m to x+ at ~1 mm/s.
- mech_prims d5456995 (l2op3/ep/mech_prims.d5456995.py): windowed free-edge probe + 2.5 cm drags far from edge -> slide fast,
  picks y- edge (free only for x > 0.53; robot_mount blocks x < 0.53). Then edge_pinch: "no edge pinch with room for the
  lower pad" (42, then 84 poses with connector fb278bba = 9a492907 + 7 edge fractions; l2op3/gc_fea.py); grasp.select
  closes on nothing at (0.635,-0.403,0.746).
- Diag running l4d dev/fea70/diag3.sh -> dpinch_c.log (DPDONE line; DIAGPINCH cand / altcand lines say which box hits what).
  Start AABB lo [0.2485,-0.22] hi [0.6695,-0.099]. Use it to see whether the overhang strip droops/where pads collide.
- If it passes strict: stage4/code <- mech_prims + connector, stage4/reg.sh, deploy (bases: mech_prims c7f687dc,
  connector 1a58b7af), run_g0.sh, tell fixer 1z (aa8a0168c24cefe1f) BEFORE deploy (they rebuild shadow HOME h2).

## Grasp
- edge_push EM1-0114 g9: stall test was not the cause; fragment_01 tiny -> overhang 6-8 mm < pad. ep/mech_prims.py efdae8dc
  (= d5456995 + edge_push stroke-covers-gap + window stall test + ov cap 0.4L) NOT deployed. Coordinator APPROVED
  replacement "fence-scoop" (one pad stands as a fence beside the fragment, other fingertip presses its top and slides it
  into the fence so it tips onto its edge, then close on the raised edge). Not implemented yet.
- Pencils d40ab1d1 g2: ext_patches 03df2dec low-fingertip patch good; dense pack needs neighbour clearing or axial push-out.
- gc_merged.py c7c7e6ae (= 9a492907 + grasp fallback + edge_push wrapper) not deployed; needs a fixed validation op set.

## Rules reminders: contact only, strict passes the measure, Level 2 lowest slot priority, kill by PID only (own paths),
no new VMs, no commits, deploy only via shared_deploy, coordinate mech_runtime with fixer 1z (its runs: l4e ~/rss/fixes/f1r/*).
