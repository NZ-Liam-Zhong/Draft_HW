# Tool use (screwdriver step) for Level 2: DEV, NOT DEPLOYED

Status (2026-11-30): **P1 PASS** (positive + negative test on 019fe646, see `tool_progress.md`);
**P2 smoke running** (6 pool jobs `4_tool_tool_smk1_*`, code uploaded to `gs://rss-frozen1000-sync/jobpool/inputs/l2op/carry2_tool/`);
**engaged-tool runtime rule in progress** ('engaged tool' rule in `level2/mech_runtime.py`, stacked on the snapfix candidate ef427c43,
5 tests; afterwards carry2_tool switches to pure tool rotation). Owner: tool agent on rss-fix-l4d; scope 105 scenes. User-approved 2026-11-29 21:56Z.

- `carry2_tool/`: dev code (= carry2j + `tool_hook.py` + `fgrip.py --tool` + `tool_job.sh`/`tool_queue.sh`); `MD5SUMS` lists the uploaded set.
  `level2_cca4582e...py` / `gripper_1fb4fd72...py` = md5-pinned overlays.
- `tool_progress.md`: timestamped progress log (P1 iterations p1a-p1q, P2, coordinator additions).
- Left out: per-scene manifests/sums/task copies (`mans/`, `sums/`, `tasks/`), run evidence, `regress_suite.tgz`, `ndobj.tsv`; they stay in the coordinator scratchpad / bucket.

Note: `carry2_tool/tool_hook.py` (af13b562) and `fgrip.py` (ab12e044) here are the local dev
working copies (copied 2026-11-30 snapshot time while the tool agent is still editing them for the engaged-tool rule) and are newer than `MD5SUMS` / the P2 smoke upload
(tool_hook 4b4a3e0c, fgrip 883505e2). The uploaded P2 set is in `../../level2/carry2_tool/`.
