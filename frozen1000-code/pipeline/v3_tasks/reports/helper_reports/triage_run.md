**v3 triage: 451 of 1000 scenes are READY-candidates; 262 are not measurable.** 153 of those 262 failed only because no released goal could be found, and 14 of the 153 were still re-running when I stopped.

All runs used the grader v3 candidate toolkit with a Level 1 ×1 on the settled goal. Everything ran as pool jobs (owner `v3t`, prefix 4_), and the robot and 10.0.0.253 were never touched.

| Result | Scenes |
|---|---|
| READY-candidate | 451 |
| FAIL: neg-control hit (a core check already passes at start) | 195 |
| FAIL: core not reached | 63 |
| FAIL: no core (v3 task has 0 core checks) | 22 |
| FAIL: physics unstable | 7 |
| FAIL: unmeasurable/error | 262 |

The 262 unmeasurable/error scenes break down as:
- **No released goal (153):** these scenes have no `level1/doability/goal.json` on the NAS and none staged.
- **Unmeasurable core check (76):** for example `side_of` with "b is required", args refused by a measure, `NEEDS_MEASURE:*`, or a count prefix that matches no twin body.
- **Goal-settle failed (27):** no Level 1 ran for these.
- **No bundle anywhere (6):** `898c69ae…`, four `eval_1__*`, `eval (removed from NAS)__0ebed0ea…` and `raw_7543ceeac700`.

The most common failing core checks across all non-READY scenes were `count` (86), `containment` (25), `distance` (20), `joint_position` (14) and `side_of` (12).

- **Open job:** g01 is still claimed on the pool. It reruns the 14 scenes that have a goal only in `fixes_staged`. When it finishes, re-run `collect.py` and the TSV and MD update.
- **md5 check:** a scene whose md5 isn't in the release table runs anyway and is marked unverified in its row.
- **Second pass:** batch jobs went in at 10 scenes each, with up to about 40 in flight. I then reran about 266 scenes after fixing two job-script bugs: the goal missing from the staged copy, and a too-broad file exclusion that dropped `twin/ref`.
- **Cleanup:** b004, b034 and b093 stayed claimed for a long time and never produced output. I collected without waiting for them. The batch-pass jobs b009 and b074 also failed on the pool (their output step errored). Their scenes were covered by the second pass or are in the counts as errors. One g00 post disappeared from the queue, so I reposted it as g01.

Files are in `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/`:
- `rewrite/TRIAGE.tsv`
- `rewrite/TRIAGE.md`
- `triage/` (scripts, job files, `collect.py`)

Pool outputs are at `gs://rss-frozen1000-sync/jobpool/out/v3t/<jobid>/`.
