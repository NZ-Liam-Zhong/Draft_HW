# Frozen-1000 pipeline overview (snapshot 2026-11-30)

One page: how a scene goes from a real clip to a released, labelled benchmark scene, where the data lives,
and how each step is run. Code for each step is in this repo; data stays in the bucket and on the NAS.

```
 real clip (NAS)                                          gs://rss-frozen1000-sync = "B"
   |  1. scene creation (RoboSimStudio twin, scene.py)    NAS /mnt/nas/Finished_Scenes/...
   v
 twin folder --2. export--> Isaac bundle (scene.usda + manifest + gates)
   |                  (rss_isaac_export; film/soft re-exports via the publish kit)
   v
 3. Level 1 on the v3 task (goal settle -> L1 checks -> negative control -> robustness)
   v
 4. combined Level 2 job (floating-gripper doability per CORE outcome + robustness; reach/placement)
   v
 5. labels (LABELS_v3.tsv)  -->  6. release to the NAS (release loop, integrity + server-side verify)
```

## 1. Scene creation (RoboSimStudio twins)
- Code: RoboSimStudio + our mechanisms/materials layer, private repo `runtime-si/robosimstudio-runtime`
  (branch `ours/live`, tag `pipeline-20261129`; includes `robosimstudio_materials/` with `mpm/`, rods, cloth, tape, ...).
  Live copy on every fleet VM: `~/rss/robosimstudio` (verified identical to the tag on l4b/d/e/f/i/j + pool s1, 2026-11-29).
- Twins: one folder per scene with `scene.py` (+ assets, REPORT.md). Released twins sit inside each NAS scene folder (`twin/`).
- MPM grain scenes (6, see `v3_tasks/reports/MPM_INVENTORY.md`) are made in MPM on purpose and must be simulated with Newton;
  label "Newton (MPM) required, pending validation". Their Isaac L1/L2 results are set aside.

## 2. Export kit (twin -> Isaac USD)
- `rss_real2sim_pipeline/rss_isaac_export/` (usd_export, crease, soft_gap/inset, validate, roundtrip, isaac_check, grain_check).
  Run: see `rss_real2sim_pipeline/README.md` (`python -m rss_isaac_export <twin> --out <bundle>`, then roundtrip + isaac_check).
- Film/soft re-exports go through the KIT path only: `film_reexport/kit/` (publish_fix.sh, LATEST = filmtk_e2a158e8),
  copy in `B/film_reexport/kit/`. `KIT_DRY=1` first. Film-pipe working copy: `film_reexport/pipe/` (l4j).
- Exporter files are GATED shared files: deploy with `coordinator_tools/shared_deploy.py` (lock, base md5, .bak, gate record in `B/deploy/tests/`).

## 3. Level 1 on the v3 task
- Task spec: v3 rubric (`v3_tasks/rubric/RUBRIC_v2.md`): CORE = strict, truthful named outcome (gating); DETAIL = scored;
  PROCESS = Level 2 (trajectory). Not-modelled phenomena are listed in `v3_tasks/method/PROMPT_common.md`.
- Tasks: `v3_tasks/tasks/<sid>/task.json` (1000 + 2 renamed copies; source of truth `B/scratch/rewrite_v3/v3/`, re-pulled 2026-11-30),
  index `v3_index.tsv`, goal sources `goal_map_v3.tsv`. Repaired goals: `B/scratch/rewrite_v3/goals/<sid>/` (JSON in `v3_tasks/goals/`,
  npy listed in `v3_tasks/goals/NPY_MANIFEST.tsv`).
- Fix round 4 (2026-11-29, `v3_tasks/fix4/`): fix4a (diagnosis + task edits) + fix4b (goal repair); L1 824 PASS / 100 FAIL ->
  857 PASS / 68 EXCLUDED / 12 PENDING. User-approved task simplifications (CORE -> DETAIL / changed task) and proposed paper text:
  `v3_tasks/fix4/SIMPLIFY_LIST.md`.
- Graders (live, deploy-w5/w6): `isaac_doab/level1.py` 41aaeebb, `doab_eval.py` 679a827c, `goal_settle.py` eb25b6e1,
  `negative_control.py` 899a827a; suite `isaac_doab/regress{,_T}/` (unit/test_pointargs.py 258d62c9). See `graders/README.md`.
- Level 1 evidence (user, 2026-11-28): the v3 robustness run (untouched control passes and >= 80% of 10 nudge/shake trials hold)
  replaces the old "L1 x3" repeat rule.
- Re-scores: `l1rs/` (orch.py + shim.py on the laptop; `inject.tsv` = `sid<TAB>reason`).
- Bulk runs / triage / re-runs: pool jobs, tooling in `triage/`.

## 4. Combined Level 2 job
- Rule (user 2026-11-29 17:50Z): Level 2 plans **task objects only** (CORE-named objects; `no_object_off_surface` scored at the end only).
- Code: `level2/objchk/` (copy of `B/jobpool/inputs/l2op/objchk/`).
  `combo_job.sh <jid> <sid> <toolkit md5> <gripper md5> [reps] [timeout] [level2 overlay]` = `fgrip_job.sh` (floating-gripper
  doability per CORE outcome) then `robust_job.sh` (control + 8 nudges + 2 shakes). Queue with `combo_queue.sh`.
  `rgoal_job.sh` = robust-only re-run with goal fallback. Reach (`reach.py`) and robot placement (`place.py`) are separate jobs.
- Per-scene results: `B/scratch/l2op/combined_v3/<sid>/` (RESULT.md, JOB); raw job outputs `B/jobpool/out/l2op/<jobid>/`.
- Carry test v2 (path feasibility for objects fgrip cannot grasp; DOABLE_GRASP / DOABLE_PATH / NOT_DOABLE): `level2/carry2/`, `level2/carry2j/`
  (joint-held routing), jids `cry2_*`, results `B/scratch/l2op/combined_v3/<sid>/carry2/`.
- Status: one 1000-row table `B/scratch/l2op/STATUS.tsv` kept by l2op (generator `level2/l2op_pipeline/status/`); snapshot `status/STATUS_20261130.tsv`.
- Older/related L2 tracks (mech_actuate v4, fgrip v10/v11, bag test, carry v1, nudge-release diag): `level2/l2op_pipeline/` (READMEs + MD5SUMS + latest code).
- Not deployed yet: `runtime_fixes/snapfix/` (snap welds as force-capped holds, patch ef427c43; deploy only after a measured run, then
  window W7), `dev_tools/tool_use/` (screwdriver step: P1 pass, P2 smoke running, engaged-tool rule in progress),
  `dev_tools/packing/` (in-sim packing: P1 stopped; film mesh resolution vs small parts).

## 5. Labels
- `v3_tasks/LABELS_v3.tsv`: READY / READY_WITH_LIMITATIONS / NOT_READY_YET / NO_CORE (+ level2_status, cause, limitations).
  User decisions 2026-11-28/29: no-core scenes -> "Level 2 only"; unreachable -> keep scene, label recommended robot type;
  MPM grain -> "Newton (MPM) required"; generic CORE "nothing fell off the work surface" (offtable v2, floor + 3 cm);
  "precision required" recorded per core placement (never gating).
- Label/fix rounds: `triage/fx3_goalfix/update_labels.py`, `v3_tasks/reports/` (FIX1/2, GOALFIX, SUMMARY_v3, REVIEW).
- v3 tasks/labels are STAGED; no NAS write of v3 tasks/labels without the user's final OK.

## 6. Release
- NAS: `/mnt/nas/Finished_Scenes/Usable_Scenes_1278/` (paths: `FROZEN1000_PATHS.csv`), backups `Usable_Backups_1278/`.
- Code: `release/scripts/` (release_one/eval/film/goal/rebuild, assemble_inplace, repoint, rollback, safeguard,
  integrity.py, nasverify.py (O_DIRECT server-side verify after every NAS write), verify_since.py).
  Loop: `release/scripts/loopNN.sh <state dir>` runs `cycle.sh` + `extra_cycle.sh` every 45 min until its END
  (loop19 to 2026-11-30T18:00Z); `STOP` file stops it. State/procedure: laptop `~/rss_coordinator/state/STATE_release.md`.
- NAS and production changes go ONLY through the release route.

## Fleet / ops
- `coordinator_tools/`: pool_runner.sh (bash job runner; claims `B/jobpool/queue/*.md`), autoscale.sh, cost_watch.sh,
  vm_sync.sh (majority-md5 sync of shared files), shared_deploy.py, quiet_watch.sh, agentctl.sh (VM agents), POOL.md (job format).
  `coordinator_tools/helpers/helper.sh`: headless helper on an operator API key (key read from a local file at run time, never stored here).
- Job pool: `B/jobpool/{queue,claimed,done,inputs,out}/`. Priority bands and job format: `coordinator_tools/POOL.md`.
- Deploy ledger: `B/deploy/ledger/`, gate records `B/deploy/tests/<md5>.json`, locks `B/locks/`.
- Briefs: `docs/FIXER_BRIEF.md`; full history: `docs/HANDOVER_2026-11-30.md` (previous `docs/HANDOVER_2026-11-29.md`).
