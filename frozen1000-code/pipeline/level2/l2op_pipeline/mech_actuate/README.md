# tools/mech_actuate.py (L2 layer 1 + Level 1 export check) -- RELEASE CANDIDATE for the all-scene run, l2op @ l4b
Status 2026-11-17 14:5xZ: validated by the evaluator (caveats 1-4 of 14:36Z addressed: released source, 3 repeats +
MARGINAL, collector separated by toolkit, per-mechanism budget). Not work in progress any more; the sections below
are the change history. Quick use:
  python3 mech_actuate.py <sid> --work DIR [--only a,b] [--repeats 3] [--mech-wall 1200] [--mech-sim 240]
  bash mact_queue.sh -p 4 $(cat allscene/mact_all_args_R3.txt)        # pool, pinned LATEST toolkit
  python3 mact_collect.py [--toolkit <md5 prefix>] --out table.tsv   # rows per toolkit, never merged
  bash tests/test_static.sh                                          # offline tests
- mech_actuate.py: driver. `mech_actuate.py <sid> --work DIR [--states start,goal] [--only n1,n2]`.
  Fetches the published bundle, runs level2.py once per state (start = bundle start; goal = Level 1 goal.json as
  --start-state) with mech_actuate_routine.py, writes out/mech_actuate.json + out/verdicts.txt
  (sid, mechanism, type, state, verdict, reverses, why).
- mech_actuate_routine.py: level2.py routine. Per mechanism, direct-wrench column: holds under gravity and 0.5x break,
  opens with a ramp to 2x the twin break force/torque, holds free, re-closes (PD pose servo, 2 cm pre-pose), holds
  re-formed. Verdicts WORKS / NO_CHANGE / DOESNT_HOLD / BREAKS / NOT_ACTUATABLE. Holds log the parts' offset from
  their mated pose and the runtime's events. Hold loads ramp in 0.5 s, stay at full value for 2 s, then 0.5 s
  unloaded (a joint that lets go at the end of the hold is charged to the hold, not to the next pull).
  At-load check: every mechanism's state is read before any test and compared with the state it was loaded in
  (manifest initial_state, or the --start-state file's 'mechanisms'); a mismatch = DOESNT_HOLD ('loaded X, already
  Y before any load'), the test result is kept as verdict_test.
- mact_job.sh / mact_queue.sh: pool job (Runner: bash) + queue script (pinned l2 toolkit).
- runtime_switch/: mech_runtime 970b66b1 = live 25d55477 + switch controller (gated separately; merged with f7c's
  clamp as scratch/l2op/pipeline/mech_runtime_clamp_switch/ bb413d1f).
- tests/test_static.sh: no-Isaac checks. Sim tests = pool jobs on the validation scenes.

## Batch runner (03:2xZ, session 230)
- Queue a scene list on the pool: `bash mact_queue.sh -p 4 $(cat sids.txt)` (one job per scene, pinned LATEST toolkit; `sid:mech1,mech2` limits mechanisms).
- Collect: `python3 mact_collect.py [--suffix _<routine md5[:6]>] [--sids sids.txt] --out table.tsv`
  newest DONE result per scene -> one row per mechanism: verdict_start, verdict_goal, combined (+ note), jobid; prints counts by verdict and type, and lists scenes with no result.
- Combined verdict: any BREAKS -> BREAKS; any DOESNT_HOLD -> DOESNT_HOLD; any WORKS -> WORKS (NO_CHANGE in the other state noted 'blocked in <state>', e.g. part order); any NO_CHANGE -> NO_CHANGE; else NOT_ACTUATABLE.
- Tests: tests/test_static.sh (compile + verdict set), tests/test_collect.py (combine rules).

Close failures (built-open mechanism, NO_CHANGE) carry a `why`: "servo did not move it out (...)" (after one firmer try at max(10x break, 15 N)) when the
pose servo could not take the part to the 2 cm pre-pose, and/or "starts open only X mm off mated (close tol,
re-arm): runtime never arms it" when a unit built open sits inside the runtime close tolerance without ever
having been release_pos_tol apart (mech_runtime _Unit starts armed=False). Seen on GX011128 + d69e0064 seals.

Multi-unit open (session 241, routine c3f8e528): a seal with several points reads 'open' in the runtime as soon as ONE
unit breaks; the joined rest then pulls the broken strip back in (d69e0064 goal seal_03: 1 of 3 broke, re-formed in
0.04 s -> false DOESNT_HOLD). The open phase now keeps pulling (same 2x ramp) until every unit has let go; the
phase logs first_unit_at_n and units_left.

Stuck-close diag (session 245, routine 73830a7e): when a close phase cannot get a part to its 2 cm pre-pose even
after the firmer try, the close phase gains `stuck_diag`: how far the moving part and its anchor moved (mm) and
`body_facts` for both (dynamic, mass, rigid ancestors, joints / attachments naming the body). Diagnostic only;
verdicts unchanged. Reason: GX011128 seal strips moved 0.00 mm under 20 N (pre-pose gap = 20 mm + start residual).

2026-11-17 08:3xZ: routine 6c6b225d carries all freed parts of a multi-unit mechanism out at the same time (sequential
servo let the other units drop back and re-form = false DOESNT_HOLD). Collector 84693747 merges runs per
(scene, mechanism, state): the newest run that judged it wins (NOT_RUN never hides a verdict), so long scenes can be
split with mact_queue.sh sid:mech1,mech2 (jobid gets _o<hash> per subset).

## Released-scene source (session 270, 2026-11-17 13:4xZ; evaluator request 13:27Z)
gs to_gcp/doability/<sid> can lag the NAS release (8e0ce819: clamp twin released ~13:00Z, to_gcp still pre-clamp ->
screws read DOESNT_HOLD). mact_source.py (used by mech_actuate.py) now picks exactly the RELEASED scene:
1. kit release film_reexport/out/<sid>/ (LIVE + VERIFY.json) when VERIFY scene_usda_md5 == NAS release md5;
   twin = VERIFY exporter_env FR_TWIN_URL (scene.py md5 checked vs VERIFY twin_scene_py_md5), goal = VERIFY fr_l1_goal (md5 checked);
2. else to_gcp/doability/<sid> only if its isaac/scene.usda md5 == NAS release md5 (goal from from_gcp/doability_level1);
3. else REFUSED (job RESULT.md FAILED 'REFUSED: ...'): never tests a stale / unreleased copy.
NAS release md5 (Usable L1_STATUS / RELEASE_LOG is NAS-only): `--release-md5 <md5>`, or `--release-index <tsv>` /
env MACT_RELEASE_INDEX (TSV: sid <TAB> released scene.usda md5 [<TAB> utc]; last row per sid wins; '#' comments; gs or local),
default gs://rss-frozen1000-sync/scratch/coordinator/release_scene_md5.tsv (to be published from the laptop side).
`--allow-unverified`: no NAS md5 -> kit if LIVE ACCEPTED else to_gcp, recorded verified=false.
The downloaded scene.usda is re-hashed; out/source.json + mech_actuate.json "source" record kind, urls, md5s, verified, reason.
Pool: `mact_queue.sh [-r REL] sid[:mechs][@REL]` with REL = md5 | index path | U; mact_job.sh 5th arg; RESULT.md line 'source ...'.
Show the choice without downloading: `python3 mact_source.py <sid> [--release-md5 M]`.
Tests: tests/test_source.py (offline decision table), in tests/test_static.sh.

## Repeats + majority verdict (session 275, 2026-11-17 14:4xZ; evaluator request 14:35Z)
Single runs flip on marginal mechanisms (GX011209 tip_latch BREAKS/WORKS on both engines; d69e0064 seal_02 likely).
mech_actuate.py now runs every state `--repeats N` times (default 3; independent level2.py processes; repeat 1 keeps
the old paths out/ and out/goal/, repeats k>1 go to out/<state>_r<k>/, logs level2_<state>_r<k>.log).
Per mechanism and state: verdict = MAJORITY of the repeats that judged it (mact_vote.py; tie -> more severe:
BREAKS > DOESNT_HOLD > NO_CHANGE > NOT_ACTUATABLE > WORKS), plus counts and a flag.
verdicts.txt columns: sid, mechanism, type, state, verdict, reps=<'BREAKS 2/3, WORKS 1/3' [(not run k)]>, MARGINAL|stable, reverses=.., why
(why/reverses from the first repeat that gave the majority verdict). Columns 1-5 are unchanged, so old readers still work.
mact_collect.py adds reps_start, reps_goal, marginal (MARGINAL if any state disagreed; '' = old single-run result) and prints counts.
Pool: mact_queue.sh -R N (default 3) -> jobid suffix _R<N>, Timeout default 60*N+30 min; mact_job.sh 6th arg = repeats.
Cost: ~3x a single run. All-scene queue re-split for 3 repeats (job <= ~1.5 h): allscene/mact_all_args_R3.txt.
Tests: tests/test_vote.py (+ test_collect in test_static.sh).

## Per-mechanism budget + collector by toolkit (session 276, 2026-11-17 14:5xZ; evaluator caveats 3+4, 14:36Z)
Budget: each mechanism gets its own budget, MACT_MECH_SIM_S (default 240 sim s) and MACT_MECH_WALL_S (default 1200
wall s), set by mech_actuate.py --mech-sim / --mech-wall. The routine checks it every physics step (run()); a
mechanism over budget is stopped with verdict NOT_RUN, timeout=true, why 'mechanism budget used: sim a/b s, wall c/d s',
and the NEXT mechanism starts (a long scene no longer loses its later mechanisms to one slow one). Each result records
wall_s + sim_s. Each level2.py run gets max-seconds 60 + N x mech_sim and max-wall 600 + N x mech_wall
(N = actuated mechanisms: snap/plug/seal/join/screw/button/switch/stick or soft attachment; others are instant
NOT_ACTUATABLE); --max-seconds/--max-wall override. Voting: timed-out repeats are not judged; counts show
'(not run k, timeout j)'; all repeats timed out -> NOT_RUN '(timeout j)' with the budget text as why.
Pool: mact_queue.sh -W mech_wall (default 1200) -> mact_job.sh 7th arg; argument sid[:only][@REL][#N] where #N =
actuated mechanisms in the job (written by allscene/build.py); job Timeout = backstop 2 x R x (10 + N x mech_wall/60)
min (without #N: :only count, else 60*R+30).
Collector: results are separated by toolkit (l2tk md5 from RESULT.md); the TSV has a first column `toolkit`, newest
result wins only WITHIN one toolkit, counts are printed per toolkit; --toolkit <md5 prefix> keeps one.
combine(): NOT_RUN in one state no longer turns into NOT_ACTUATABLE (it is ignored; all NOT_RUN -> NOT_RUN).
Tests: tests/test_collect.py (NOT_RUN combine + toolkit separation with fake gsutil), test_static.sh greps the budget hooks.

## s302 (2026-11-17 21:1xZ): twin source for older kit VERIFY.json + fetch retries
- mact_source.kit_candidate: twin url = VERIFY FR_TWIN_URL, else kit.inputs/twin, else fixes_staged/<base_fixes_staged_dir>/staged_twin,
  else to_gcp twin; recorded as twin_url_from. When VERIFY has base_twin_scene_sha256 the downloaded scene.py sha256 must match
  (to_gcp twin without that sha -> refused). Was: twin_url '/twin' -> FAILED fetch (caryx__EM1-0721 in the all-scene run).
- gcloud rsync retried 3x (Spot runners kill gsutil/gcloud: 'Terminated'); mact_job.sh fetches the 4 tool files with 3 tries.

## s325 (2026-11-18 02:5xZ): staged_twin missing -> to_gcp twin (sha256 checked)
- kit_candidate checks that fixes_staged/<base_fixes_staged_dir>/staged_twin/scene.py exists; if the fixes_staged dir was
  superseded (staged_twin moved into _superseded_*), falls back to the to_gcp twin, which must match VERIFY base_twin_scene_sha256.
  Was: FAILED fetch on holoassist__z140-aug-16-22-gladom_disassemble (to_gcp twin sha256 matches). tests/test_source.py covers both.

## Cause column (mact_cause.py)
`python3 mact_cause.py table.tsv cause.tsv [--cache DIR]` classifies every non-WORKS mechanism of a mact_collect table:
TOOL (the test cannot drive/see it: latch via button, cable plug w/o rigid pair, loose screw needs contact column,
servo pre-pose target far off, budget, tool error), SCENE (twin/physics fails: lets go under gravity at load, opens below
0.5x twin break force, threaded screw backs out in hold, seal never arms), UNSURE (part held 0 mm, snap won't open at 2x,
screw crack/seat not reached, button short travel, freed part re-snaps). Prints groups (cause, group, mechs, scenes).
Rules are evidence-based heuristics on mech_actuate.json phases + verdicts.txt 'why'; tests: tests/test_cause.py.

## s365 (2026-11-18 11:50Z): staged_twin is an OVERLAY, not a full twin
- fixes_staged/<dir>/staged_twin holds only the changed twin files (scene.py, task.json). Used alone, the twin had no assets/,
  so every run that loads twin_info (the goal-state runs) crashed: FileNotFoundError twin/assets/manifest.json (or layout.json,
  dense_layout.json, bin_colliders.json) -> goal verdicts NOT_RUN 0/3 (4 scenes on 58c28a: Video_ae4dd8, 17877a, 63eb4b, 019feff9 seg_3).
- kit_candidate now sets twin_base_url = to_gcp/doability/<sid>/twin when the twin comes from base_fixes_staged_dir; fetch rsyncs
  that first and then copies the staged files on top (cp -r, always overwrites). scene.py sha256 vs VERIFY base_twin_scene_sha256
  is still checked after the overlay. Test: tests/test_source.py (overlay asserts).
