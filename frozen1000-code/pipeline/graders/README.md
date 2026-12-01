# Graders (live, verified 2026-11-29)

The live grader files are committed in `isaac_doab/` (deploy-w5 b1a0a1a, deploy-w6 874b4af). md5 (first 8) of the committed copies,
identical to the fleet (rss-fix-l4d, l4i checked 2026-11-29):

| File | md5 | Window |
|---|---|---|
| `isaac_doab/level1.py` | 41aaeebb | W5c (grader v3) |
| `isaac_doab/doab_eval.py` | 679a827c | W5c (grader v3) |
| `isaac_doab/goal_settle.py` | eb25b6e1 | W5c (new) |
| `isaac_doab/negative_control.py` | 899a827a | W5c (new) |
| `isaac_doab/level2/level2.py` | 5d4c0e66 | W6 (start-state deform_ref fix) |
| `isaac_doab/regress/unit/test_pointargs.py`, `regress_T/unit/test_pointargs.py` | 258d62c9 | W5b suite update |

Suite: `isaac_doab/regress/` and `regress_T/` hold `run_suite.py`, `cases.json`, `unit/`, `deps/`, gate scripts (from l4i).
The case data (`cases/`, ~1.9 GB of USD bundles), `results/` and `twin_cache/` stay on l4i `~/rss/isaac_doab/regress*/`.
SUITE RULE: a failing case is re-run 3x; it must pass >= 2/3 and not fail more often than live.

`grader_v3_deliver/`: the v3 delivery record: diffs from the previous live versions, IDENTITY.md (3/3 identical verdicts on non-v3 tasks),
SMOKE.md + smoke tasks, unit tests, MD5SUMS, README_DEPLOY.md, suite update (test_pointargs 530d5b15 -> 258d62c9, gate records).
