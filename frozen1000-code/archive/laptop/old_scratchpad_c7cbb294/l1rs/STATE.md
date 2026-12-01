# L1 RE-SCORE SERVICE: state for the next agent (2026-11-13 ~20:00 EST / 01:00Z)

## Running process (leave it running)
- ONE nohup process on the laptop (coordinator decision): `python3 orch.py`, PID 202010, cwd scratchpad/l1rs/.
  - The laptop does I/O only: ssh launches, one stat plus one tail of RELEASE_LOG.tsv per ~12 min, tar staging (at most 3 at once), and Desktop CSV writes.
  - Stop it with `touch scratchpad/l1rs/STOP`. It exits at the next loop top (within 5 min, or after a staging pass finishes). Then restart:
    `cd scratchpad/l1rs && rm -f STOP && setsid nohup nice -n 10 python3 orch.py >> orch.out 2>&1 < /dev/null &`.
  - Wait for the exit with `while [ -e /proc/PID ]` (pgrep -f self-matches) and kill by PID only.
- State: l1rs/orch_state.json (want/run/retried/ledger/off/lines/seq/counts). Log: l1rs/shim.log. heartbeat: l1rs/heartbeat (counts).
  Outbox audit: l1rs/outbox.jsonl. Flips: l1rs/flips.tsv.
- Retired: l1rs/svc.py on rss-fix-l4d (stopped; VMs cannot ssh each other) and shim.py's loop (killed). orch.py imports both for functions.

## What it does
- Release log: byte offset in orch_state (off/lines). It started at line 626 (byte 863150).
  - New rows: last row per scene wins; staged (tar NAS -> rss-fix-l4d:~/l1rs_stage -> gcloud rsync to to_gcp/doability/SID); kind rss/eval and scene md5 are recorded.
  - Not re-run (approved): RULE_NOTE, NOTE_DROP, VERIFIED_NOOP, SUPERSEDE*, "(rule)" rows, and a VERIFY.json scene_usda_md5 that matches the released isaac/scene.usda with L1_after (logged "carried").
- Targeted requests: append `sid<TAB>reason` to l1rs/inject.tsv. They are picked up within 5 min and get priority (TARGETED sorts first), and the carried check is skipped.
- Launch order: l4e (cap 5 L1 / 8 all dq), l4d (5/8), l4b (2/4), l4 (2/4). Coordinator: bulk on l4e/l4d, and the 16-core l4/l4b stay at max 2.
  - eval packages go only to l4e/l4d (pt_el1job --package-task); rss goes through dqq.py --level level1, 30 min.
  - Never use l4f/l4j/l4h/l4m/l4i/l4k.
- Result rules (svc.py): a result counts only if result.json started after launch AND a level1_result.json was written after launch.
  - Otherwise there is one retry (60 min budget), then an INFRA FAIL row (never NOT SHOWN). GOAL INVALID is parsed first.
- On a result: row to ~/Desktop/doability_l1_rerun_20261113_results.csv, then feeder3.refresh_mirror, then feeder3.update_sheets.
  update_sheets runs status_rows.py (exec of recon/build.py, read-only) and queue_rule.apply (append-only, keeps claims, 0664).
- Deploy ledger: polled each ~12 min via BVM l4e.
  - doab_eval/level1/measure_start/twin_info: the evaluator (a61367a9b91a95434) re-scores. It lists in-flight IDs in scratchpad/evr3/inflight_K_rescore.txt.
  - robosimstudio/* or export*: the fixer (ae5435e94efc10fa4, now a successor) writes re-exported IDs to scratchpad/fx1r/reexported_scenes.txt. Those become release rows anyway, so they are re-scored automatically.

## Done so far
- 22 build.py "full re-run via coordinator" backlog IDs plus all new release rows since line 626 were queued (mostly FILM).
- Coordinator targets:
  - eval_2__c1bce19b (NAS twin 31f788e9 / isaac b41ec3c9): launched 00:26Z on l4d (rs_002). If VALID, both of its queue rows resolve (coordinator OK'd).
  - 9b0e9e45 (f718fe78), 63eb4b3d (1b39e6bd) and Video_1317d1b38976 (c91d5a20): injected 00:54Z.
- Counts at 00:49Z: rescored 6, infra 0, carried 0, flips 0.

## Reporting
- Every ~2 h, report ONLY counts (rescored, to_valid, to_not_valid) and problems. Read them from l1rs/heartbeat and `grep PROBLEM l1rs/shim.log`.
- Never run recon/build.py --write. No git. Bucket ops only through a VM.

## Known weakness / next improvement
- releases() stages synchronously inside the main loop. During a big FILM burst (20+ rows in one pass, 15-200 s each, 3 at a
  a time), collection and launches pause until staging ends (seen 19:54-20:02 EST). Fix: run releases() in a background thread
  that enqueues under a lock, and keep collect/feed on the 5-min cadence. Not done yet; the service still works, just slower in bursts.
- One "result" log line per landing goes to shim.log. Problems are prefixed PROBLEM (grep them).

## Update 2026-11-13 ~21:00 EST (orch PID now 376911; backup of previous code: orch.py.bak_env)
- Per-row env for targeted runs: inject.tsv optional column 3 `env:K=V K=V;minutes:N`. The job is launched as `setsid nohup env K=V ... dqq.py`
  (dq.py base_env copies os.environ to the agent, so level1.py/measure_start inherit it). A retry keeps the env with minutes >= 60.
  In use: 58962f95 and GX011574 with DOAB_NO_WARM=1 DOAB_POSE_MAP_TIMEOUT_S=2400 DOAB_POSE_MAP_RETRY_TIMEOUT_S=2400; minutes 100.
  The 977511c0 env re-run was dropped (the evaluator asked; it is already GOAL VALID). Fixer 6b writes its own raw_df2bca5499d8 row.
- Path map: the Desktop frozen1000_paths.csv lags REPOINT/REBUILD. When a release scene is missing there, the service reads the canonical
  NAS /mnt/nas/Finished_Scenes/Usable_Scenes_1278/FROZEN1000_PATHS.csv, then falls back to a core-ID match. REPOINT rows now map and re-run.
  83e3e570 (REPOINT 20:14 EST, missed at 20:21) was re-injected and queued at 20:53. Coordinator: report its verdict ONLY if it changes from VALID.
- Counts 01:42Z: rescored 34, to_valid 7, to_not_valid 0, infra 0.

## Priority decision (coordinator via evaluator, ~02:15Z 2026-11-14)
- 50 Release M inject rows (evaluator, appended ~02:00Z) run FIRST (TARGETED priority, no change); RELEASE_LOG rows resume after.
- CHECKPOINT 04:15Z: if any Release M inject rows are still queued/running, tell the evaluator (a61367a9b91a95434); the coordinator
  will decide on interleaving. Check: rows of inject.tsv from line 10 on vs results CSV / orch_state want+run.

## Update ~04:45Z 2026-11-14 (orch PID 889249; backup orch.py.bak_prio)
- Someone (coordinator) lowered l4e/l4d caps to 3 L1 / 6 all (orch.py.bak_cap5 = before). Kept.
- prio_release.txt: owner-flagged scene IDs get TARGETED priority when their RELEASE row lands (never before release).
  Fixer 1z (aa8a0168c24cefe1f) screw exporter deploy 03:47Z: 187 re-exports in scratchpad/fx1r/reexported_scenes.txt; 8 in prio_release.txt.
  Joint-limit clamp and button-spring batches follow; the fixer appends prio IDs itself.
- Release M (50 inject rows) at 03:50Z: 25 done, 9 running, 18 queued; evaluator told it won't finish by 04:15Z (ETA ~05:30-06:00Z).
  Two M rows had stale names; re-injected as egoinfinity__898c69ae... and eval_2__c1bce19b... .
  egoinfinity__898c69ae was ALREADY scored under M (env run, SCENE DEFECT 04:05Z). My re-inject launched a duplicate without the
  long pose-map env; it may end NOT SHOWN/INFRA FAIL. The SCENE DEFECT from the env run is the real M result.
- Counts 04:41Z: rescored 118, to_valid 28, to_not_valid 3, infra 0. want 105, run 10.
