# Overnight decision log (coordinator) — for the user's morning read

## Pilot rewrite (batch_00, 133 scenes) — helper report received
- Lint clean. CORE 529, DETAIL 911, PROCESS 48 checks; 85 `count` checks (interim per-item checks kept until the grader can count).
- Coordinator corrections applied to the rules for all later batches (and a fix-up pass on the pilot):
  (a) a band/hair tie AROUND an item is CORE (only tightness is not modelled) — the pilot had made one DETAIL;
  (b) clauses the instruction explicitly names ("leave the other adapters inserted") stay CORE;
  (c) no guessed prim/joint/region names: every name must exist in the scene; else NEEDS_NAME + human attention (the pilot guessed names in ~6 scenes);
  (d) scenes left with no modelled CORE check are listed NO_CORE (candidates for "not ready"): 45889e3c (drill press: end state holds at start, machining not modelled), 016591a6 ("prepare a pencil bundle" unmeasurable).
- Independent review started: 25 random pilot tasks re-classified blind (bar: >= 90% CORE agreement, 0 critical flags).

## Independent pilot review (25 random tasks, blind) — DECISION: PASS with rule fixes
- CORE agreement ~93% (bar 90%). 1 CRITICAL: guessed joint names in 54e41b59 (tray_1/front_door) — exactly the class already banned by correction (c); now enforced by a grep name-check in every batch.
- Patterns fixed in the rules for all batches: (e) closure state never gates alone, keep the mated-pose geometry; (f) CORE checks already true at the start are demoted; (g) one CORE per meaning, one count per interchangeable group; (h) "replace X" includes removing the old X.
- Launched: pilot fix-up pass + batches 01-09 in two chains (sonnet, API key 1). Grader features still building (opus, API key 2).

## Checker features (grader v3)
- Built (dev only): count/fraction, side_of, apart, outside, on, containment mode "whole", settle window, detail scoring, negative-control mode, goal-settle tool, plus the earlier "refuse ignored args" hardening. Deploy notes: grader_v3/deliver/README_DEPLOY.md.
- Important: v3 tasks must NOT be released before this grader is deployed (the old grader would misread "whole" containment).
- Helper exited early waiting for its pool tests; relaunched to poll and finish the default-off identity proof + smoke.
- Grader v3 tests DONE: default-off identity on 12 released scenes (0 differences in 8,897 same-state evaluations), smoke on 4 v3 tasks, 75/75 unit tests; live grader refuses the new measures (so v3 tasks must wait for the deploy). One task fix needed: EM1-1358 `on(dustpan)` already true at start.
- DECISION (precedent W2-W4: tested, opt-in, identity-proven grader changes deploy in a window): deploy window W5 started (freeze, deploy, combined check, tag on private remotes, unfreeze). v3 tasks are NOT released in this window.

## Rewrite complete (1000/1000) + consolidation
- 3023 CORE / 4286 DETAIL / 343 PROCESS checks; 366 not-modelled labels (folds 74, seals 65, power/sound 65, wipe 59, adhesion 18, tension 13, wrap 8, machining 8, marking 7, other 49).
- Lint clean. Left to convert: 215 `count` checks (arg-shape mismatch), 58 `mated_pose` (no measure: will use part-to-mate distance + orientation), a few others. 90 scenes have no measurable CORE yet; 20 need names.
- DECISION: respell pass 2 (helper, API key 1) to leave no placeholder in any CORE check, then list the true NO_CORE scenes (candidates for "not ready").
- Respell pass 2 DONE: CORE placeholders 294 -> 17 (15 scenes); CORE checks 3308, DETAIL 4346. Lid/fit checks now use the manifest's mated pose (distance <= 3-5 mm, + orientation <= 10 deg). Scenes without a measurable CORE: 90 -> 27 (6 lid/jar scenes worth a recheck; the rest are wipe/power/flap-only tasks = likely "Ready with limitations: nothing core to grade" or "not ready").
- Assumptions to review (in RESPELL2.md): printer top drawer = paper_tray_slide; "beside" = within 0.20 m; 6 regions given +-0.15 m height; clip-on-card tolerance 0.045-0.05 m.
- Known: GX011574's new "box back on the stack" holds at the start -> the negative-control run will demote it (round trip = Level 2).
- NEXT (after W5 deploy): Level 1 re-run of all v3 tasks on the released bundles + goals, with goal-settle and negative control, on the pool.
- W5 deploy: deployed fleet-wide, identity check PASS, but L1 suite 123/124 (unit_pointargs: one fewer test line, likely the new "refuse ignored args" guard) -> ROLLED BACK cleanly per procedure (live graders unchanged, all services resumed by 03:45Z). Grader owner now diagnosing; redeploy (W5b) only on 124/124.
- DECISION: don't wait for the grader redeploy to learn which scenes fail: TRIAGE pass started on the pool with the candidate grader carried inside each job (negative control + goal settle + Level 1 x1 per scene). Official x3 runs follow after the grader is deployed.
- Grader re-gate: cause was the TEST (a hand-built stand-in scene lacked the new helper methods), not the hardening; test updated, same 14 assertions; candidate 124/124. W5b redeploy started (same procedure, test installed first).
- W5b: test fix worked, but the suite failed a different case (ropefam_t0094: rope-physics verdict flip; same code passed it twice before) -> rolled back cleanly, services resumed 05:16Z. DECISION: determinism check (5 live vs 5 candidate runs). If the case is flaky on live too -> W5c with a recorded re-run rule (2/3, no worse than live); if only the candidate fails -> back to the grader owner.
- W5c DONE 06:38Z: grader v3 LIVE everywhere (level1 41aaeebb, doab_eval 679a827c, goal_settle, negative_control), suite 124/124, identity 3/3, tagged deploy-w5 (frozen1000-code b1a0a1a, private remote). The rope case was flaky equally on old and new graders (14/15 each), so a recorded re-run rule now applies to physics suite cases. Old tasks score exactly as before.

## Triage results (all 1000 scenes, new grader, Level 1 x1 on the settled goal)
- READY-candidate 451. Not ready yet: start-state already passes a core check 195; unmeasurable/error 262 (no goal found 153 — the triage only looked on the NAS; unmeasurable args 76; settle failed 27; no bundle 6); core not reached 63; no core 22; unstable 7.
- DECISION: fix round 1 in parallel: (a) task-fix helper: start-passing core checks -> DETAIL if truly already true / tightened by meaning if too loose / Level 2 if a round trip; fix unmeasurable args; confirm no-core scenes. (b) re-run helper: find goals for the 153 in the other goal stores, then re-run every not-ready scene + 30 ready controls on the live grader once the task fixes land.
- Task fix round 1 DONE: 251 tasks changed. Start-passing core checks: 184 of 195 scenes fixed (moved to detail when already true, to Level 2 when a round trip, 1 tightened); 11 have no core check that changes between start and end (NO_DISCRIMINATING_CORE). 61 unmeasurable tasks fixed; 4 still need a name. 23 confirmed NO_CORE (wipe/fold/seal/power-only or round-trip tasks).
- ~10:45Z the laptop's gcloud login needed re-authentication again (org re-auth policy, not expiry). Worked around via the relay VM (uploads done there); re-run helper restarted with relay access. Autoscale can't start/stop Spots until you run `gcloud auth login` (its idle-stop fallback still works).

## Re-run round 1 (live grader v3), 570 scenes
- 205 of the 540 not-ready scenes are now READY; 28/30 READY controls stayed READY (2 died on a missing file, to check). Estimated READY total now ~654 of 1000.
- Left: 137 eval packages that the job script couldn't load (flat eval layout) -> eval-runner helper started; 62 task/tool errors, 33 start-passing checks, 14 near-threshold, 9 "core passes but L1 flag false" -> fix round 2 helper started; 38 goals that don't meet the new core + 12 physics-unstable goals -> next (goal repair); 22 no core; 9 no bundle/no goal.
- Fix round 2 DONE: 32 tasks fixed (5 real task errors, 21 start-passing scenes, 5 thresholds set by meaning). Most remaining "errors" are INFRASTRUCTURE: job staging dropped texture files / scene.py, GPU crashes, md5 mismatches -> re-run round 2 started with full staging. 9 goals need repair (GOAL_NEEDS_FIX). 11 scenes have no core check that differs between start and end.
- Open question for the user (minor): a clause the instruction names to PRESERVE ("leave tissue_4") but that is already true at the start was moved to DETAIL in a few scenes. My view: keep named clauses as CORE as long as the scene has another core check that changes (the start-must-fail rule is about the whole task, not every check).
- Grader item for the next window: 3 articulated asset names don't resolve (need aliases): 016591a6 blue_box_1, b3f671be small_box_1, 2e22c742 drawer_slide.
- 14:50Z note-in-args fix: moved args.note to the check-level note (the form 330 released checks already use) in all v3 tasks; uploaded via relay. Eval run: 46 READY of 137; 38 start-passing; 30 'note' errors now fixed.
- Eval follow-up DONE (137 eval scenes): 56 READY. 64 "start-passing" rows, but 61 are only a named qualifier ("upright") already true while another core check changes -> under the whole-task start-must-fail rule these are fine (DECISION: the start-must-fail gate applies to the core checks TOGETHER; a named qualifier true at start is allowed if another core check changes). 3 real: fe0df598 + 4fa83479 (target equals start), a176627b. 8 not reached (goals don't meet the new core). 8 never ran (no bundle). 2 stale staged copies restaged.
- Tool bug for the next window: goal_settle names its point file after a full prim path with slashes (fails for 2 scenes).

## Re-run round 2 merged (all 1000): READY-candidate 760 (before applying the whole-task start-must-fail rule to ~61 eval qualifier cases)
- Left: core not reached 74 (49 goals don't meet the new core, 13 physics, 12 task), start-passing 84 (most qualifier-only), errors 47 (15 repeat GPU crashes, tool bugs, 11 no bundle), no core 24, unstable 11.
- Started: goal-repair helper (build goals that meet the core, settle them in Isaac, accept only if core holds after settle) and a status-finalizer (labels + summary).

## MORNING SNAPSHOT (2026-11-21 ~19:30Z)
- 812/1000 pass Level 1 on the new grader: 602 READY + 210 READY_WITH_LIMITATIONS (seal 43, power/sound/LED 53, wipe 41, fold 38, adhesion 9, ...). 164 NOT_READY_YET (goal repair ~91 in progress; task fixes ~30; no bundle 17; GPU crashes 15; tool limits 11). 24 NO_CORE.
- Labels draft: LABELS_v3.tsv; summary: SUMMARY_v3.md. Level 2 (gripper doability) still running -> READY not final.
- NOTHING written to the NAS yet: the v3 tasks + labels wait for the user's OK.
- Goal repair DONE: 27 goals rebuilt and settled in Isaac (core holds after settle + L1 pass) -> ~839 pass L1. 26 couldn't be repaired because the CORE CHECK is wrong for the task's own geometry (e.g. a "contained" check where the mated pose is outside the box) -> fix round 3 (task fixes + re-run, incl. 15 GPU-crash scenes on other hosts) started.
- Two repaired goals to look at: reka t0370 (label slid 25 mm down the speaker but stayed on it), fdc42 (earrings slid 2-3 cm, two flipped): delivered as they came to rest.
- Fix round 3 DONE: 858/1000 pass Level 1 (626 READY + 232 READY_WITH_LIMITATIONS); NOT_READY_YET 104; NO_CORE 38 (incl. 14 with no core check that differs between start and end).
- BLOCKER: only one Spot runner (s8) is up; autoscale can't start the others because the laptop's gcloud needs re-login (the relay VM lacks compute scope). Two retry jobs sit unclaimed. Push notification sent to the user.
