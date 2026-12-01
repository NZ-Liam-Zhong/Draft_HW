# unit_pointargs (W5 rollback): cause and suite update

**Cause.** The psbug hardening did not refuse anything. The fix b81f739f added two Scene staticmethods,
`_distance_refuse` and `_axes_norm`, and `_value` calls them through `self.`. test_pointargs.py's last check calls
`de.Scene._value(S3(), ...)` with a hand-built stub `S3`, which has no such methods. With 679a827c the call raises
AttributeError after the 13th line, the script dies, and only 13 POINTARGTEST lines get printed.
The input (a, b, b_point, b_frame=body) has no a_offset/b_offset/reduction, so the hardening has nothing to refuse.

**Decision.** (a): the code is right and the test needs updating. Nothing is relaxed. Same code md5s: doab_eval 679a827c
and level1 41aaeebb.

**Change.** `class S3(de.Scene)` plus a no-op `__init__`, so the stub picks up the real helpers. The 14 assertions are
the same, `cases.json` is unchanged (n_min 14) and only the test file changes: 530d5b15 -> 258d62c9
(diff here). Checks:
- live aae64bd7: 14/14
- candidate 679a827c: 14/14
- candidate with b_point + b_offset: still refused ("distance args ['b_offset'] are not read with point_a/point_b")

**Apply (deploy window).** Copy `test_pointargs.py` (258d62c9) to `~/rss/isaac_doab/regress/unit/` (and `regress_T/unit/`,
same old md5) on the suite host BEFORE the post-deploy combined check.

**Evidence.** Full suite on rss-fix-l4i in an isolated copy `~/gv3_cand/` (live toolkit top-level files + candidate files,
run_suite d81df285, cases f36bf3b1, the updated test), --jobs 2: `SUITE PASS 679a827c n_cases=124 failed=[]`, 1667 s
(`suite_l4i_124.log`). Gate records: `679a827c.json` and `41aaeebb.json` here. The W5 pass=false versions are in `gate_w5_before/`.

Known gap: S2-based "accepted" lines cannot see refusals that run after `self.landmark`, so the point-path
offset refusal has no suite test. Adding a 15th line is a follow-up; it needs a feature gate because live would fail it.
