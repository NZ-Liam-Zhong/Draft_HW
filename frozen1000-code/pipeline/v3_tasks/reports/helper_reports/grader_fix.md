# Grader v3 re-gate after the W5 rollback: 124/124

The candidate passed the full suite (124/124) with one test file updated. The grader code is unchanged, so there are no new md5s. That differs from what you expected, so the gate records went to the same two paths W5 used.

**Cause:** the psbug hardening did not refuse any input. The fix b81f739f added two helper methods to `Scene` (`_distance_refuse` and `_axes_norm`), and `_value` calls them through `self.`. The last check in `test_pointargs.py` passes a hand-built stand-in scene called `S3`, which doesn't have those methods. With 679a827c that call crashes with an AttributeError after the 13th line, so only 13 lines print. The input itself (`a, b, b_point, b_frame=body`) has no offset or reduction args, so there was nothing for the hardening to refuse.

**Decision: (a), the code is right and the test needs updating.** Nothing in the hardening was relaxed:
- **Change:** `class S3(de.Scene)` plus an empty `__init__`, so the stand-in picks up the real helper methods. The test still has the same 14 assertions, and `cases.json` is unchanged (`n_min` stays 14).
- **Test file:** `regress/unit/test_pointargs.py` goes from 530d5b15 to 258d62c9.
- **Checks:**
  - 14/14 on the live aae64bd7.
  - 14/14 on the candidate 679a827c.
  - `b_point` with `b_offset` is still refused ("distance args ['b_offset'] are not read with point_a/point_b").
- **I did not edit the live suite.** The new file, the diff and a rationale are in `grader_v3/deliver/suite_update/`. The deploy window needs to install `test_pointargs.py` 258d62c9 into `~/rss/isaac_doab/regress/unit/`, and into `regress_T/unit/`, which has the same old file. This must happen **before** the post-deploy check, or `unit_pointargs` fails again.

**Suite result:** I ran it on rss-fix-l4i in a separate copy, `~/gv3_cand/`. That copy holds the live top-level toolkit files with the candidate files on top (679a827c, 41aaeebb, eb25b6e1, 899a827a) and a copy of the suite with only the test swapped. Same `run_suite` d81df285, cases f36bf3b1, `--jobs 2`: **SUITE PASS 679a827c n_cases=124 failed=[]**, 1667 s. Nothing live was touched, and I did not create the `HOLD` flag that W5 used. I didn't re-run the 12-scene identity because doab_eval didn't change; the earlier 12/12 and the W5 3/3 still apply.

**md5s:** no new ones.

| file | md5 |
|---|---|
| doab_eval | 679a827c |
| level1 | 41aaeebb |
| goal_settle | eb25b6e1 |
| negative_control | 899a827a |
| test_pointargs.py | 530d5b15 → 258d62c9 (only change) |

**Deliverables:**
- **Gate records:** I rewrote `gs://rss-frozen1000-sync/deploy/tests/679a827c.json` and `41aaeebb.json` with pass=true. They keep the W5 history and state the test-install condition in their notes. I read both back to check them. The previous pass=false versions are saved in `deliver/suite_update/gate_w5_before/` if you want to restore them.
- **deliver/:**
  - `MD5SUMS` now lists the old and new test files, and the checksums verify.
  - `README_DEPLOY.md` has a new "Re-gate after the W5 rollback" section with the suite result.
  - `suite_update/` holds the new test, the diff, `RATIONALE.md`, the full suite log and the new gate records.
- **Left on l4i:** `~/gv3_cand/`, about 1.9 GB. It is safe to delete.

**Remaining gap:** no suite test covers the offset refusal on this point-arg path. A 15th test line would cover it, but the live grader would fail it, so it would need a feature gate.
