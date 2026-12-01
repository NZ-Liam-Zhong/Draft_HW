## fix4a progress
- 19:47Z DIAGNOSIS DONE: 121 rows in FIX4.tsv: 67 GOAL (to fix4b), 20 TASK (incl. 1 DECISION), 12 TOOL, 7 EXPORTER/MECHANISM, 4 CRASH, 2 PHYSICS, 1 REAL, 6 borderline passing rows with no change, 2 MISNAMED.
  22 task.json edited (37 check edits; backups in v3_pre_fix4/, log in fx4/edits.tsv) and uploaded to scratch/rewrite_v3/v3/.
  Misnamed dirs copied to eval_1__898c69ae... and eval_4__raw_7543ceeac700 (l2op to fix the STATUS rows).
- 19:48Z RE-RUN POSTED: 3 band-3 jobs 3_v3h_r01..r03 (owner v3h, per-scene rgoal jids rob_v3h_4_<sid12>, toolkit l2tk_9fe42e1d), 23 scenes: 19 TASK-changed + 4 CRASH retries (wrapper skips a crash scene if it lands on its previous host). Wrapper gs://.../jobpool/inputs/v3h/fx4_wrap.sh md5 d6dc8f55.
- 21:18Z fix4b hand-backs: 3 more task edits (58962f95 region z as 347354, 019feb95 exclude loose_packaging, c5a56 second edit pre-placed spools -> DETAIL) uploaded; evidence job 3_v3h_r05 posted. raw_343c, 019fe473, e77b -> DECISIONS.
- 22:56Z r05 (s11) still on 58962f95 after ~100 min; 019feb95 + c5a56 split to 3_v3h_r06 (first result counts).
- 23:24Z RE-RUN LANDED (except 58962f95, r05 still running). FIX4b merged; FIX4.md final. 857 PASS / 68 EXCLUDED / 12 PENDING (from 824 PASS / 100 FAIL).
