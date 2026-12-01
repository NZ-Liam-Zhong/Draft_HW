# v3 task rewrite ("simplify to core", 2026-11-20/21, updated to 2026-11-30)

- `rubric/`: RUBRIC_v2.md (CORE strict + truthful / DETAIL scored / PROCESS = Level 2), TRIAL50.md + trial50.tsv (random-50 trial), RUBRIC.md (v1), EXAMPLES.md.
- `method/`: the prompts the rewrite helpers ran with (method record). `PROMPT_common.md` = shared rules incl. the not-modelled list;
  `prompt_batch_*.md` = the 10 rewrite batches; `PROMPT_fix*/goalfix/respell2/offtable*/mpm/review/rerun*/grader*.md` = later rounds.
- `tools/`: rewrite_tools (spec, build, index, lint, consol, respell_all), tools5/tools9/b04/work (batch builders + linters),
  rubric_tools, `offtable2.py` (generic "nothing fell off the work surface" CORE check, floor + 3 cm), `deliver/respell_v3.py`.
- `reports/`: CONSOLIDATED, RESPELL2, FIX1, FIX2, GOALFIX, SUMMARY_v3, REVIEW(+pilot), MPM_INVENTORY, RERUN1/2, EVAL2, EVALRUN, TRIAGE,
  STATUS_v3.tsv; `helper_reports/` = each helper's own report.
- `tasks/<sid>/task.json`: the v3 tasks, re-pulled 2026-11-30 from `gs://rss-frozen1000-sync/scratch/rewrite_v3/v3/` (source of truth;
  includes the offtable v2 check and the fix round 4 edits + 2026-11-29 simplifications). 1002 dirs = the 1000 sids plus 2 correctly named
  copies of misnamed dirs (`eval_1__898c69ae...`, `eval_4__raw_7543ceeac700`; the old names are still in the bucket). One sid contains
  spaces: `eval (removed from NAS)__0ebed0ea...`.
- `goals/<sid>/`: repaired goals' small JSON (fix4b); npy files listed in `goals/NPY_MANIFEST.tsv` with gs paths.
- `fix4/`: fix round 4 (prompts, FIX4/FIX4b reports + tables, edit log, scripts) and `SIMPLIFY_LIST.md` (task simplifications). See `fix4/README.md`.
- `v3_index.tsv` (gs copy, counts of core/detail/process per task), `goal_map_v3.tsv` (goal source + md5 per sid, gs copy),
  `LABELS_v3.tsv` (latest staged labels, 2026-11-21 20:51Z + FIX3).

STATUS: v3 tasks and labels are staged only; nothing written to the NAS without the user's final OK.
FIX3 report: `reports/helper_reports/fix3.md` (no separate FIX3.md exists).
