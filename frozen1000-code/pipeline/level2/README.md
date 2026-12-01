# Level 2 / doability job code (latest, snapshot 2026-11-30)

Rule (user, 2026-11-29 17:50Z): **Level 2 = task objects only** (objects named by a CORE check other than
`no_object_off_surface`; that check is scored at the end only and never creates plan steps). See `objchk/README.md` s1434/s1436.

- `objchk/`: copy of `gs://rss-frozen1000-sync/jobpool/inputs/l2op/objchk/` (what pool jobs download), refreshed 2026-11-30.
  README.md there is the full design record (reach v1-v3, robustness v1.x, placement, fgrip v2-v8, combined v3 job s1346-s1364,
  task-objects-only s1436). New since 11-29: `fgre_job.sh`/`fgre_queue.sh` (fgrip re-run), `level2_6776e333...py` overlay,
  `level2_b0iter_on_cca4582e.diff`; updated combo_job, rgoal_job/queue, fgrip.py, v3task.py.
  Note: the bucket's MD5SUMS is stale for a few files (combo_queue, fgrip_queue, robust_queue, MD5SUMS itself; pilot20.txt listed but
  absent); files here are exactly what the bucket holds.
  - Combined job: `combo_job.sh` / `combo_queue.sh` -> `fgrip_job.sh` + `robust_job.sh`. Robust-only re-run: `rgoal_job.sh`.
  - Reach: reach.py + reach_job.sh/reach_queue.sh. Placement: place.py + place_job.sh. Scene/goal source: mact_source.py.
  - `level2_<md5>.py` = md5-pinned level2 overlays carried by jobs; `*_on_<md5>.diff` = each overlay's diff vs its base.
- `carry2/`, `carry2j/`: carry test v2 (path feasibility for NOT_DOABLE objects; verdicts DOABLE_GRASP / DOABLE_PATH / NOT_DOABLE),
  copies of `jobpool/inputs/l2op/carry2/` and `carry2j/` (carry2j = joint-held routing variant; carry_job.sh differs only in its input
  prefix). Design record: `carry2/README.md`. Bucket MD5SUMS predate the latest fgrip/carry_hook (now fgrip d9981de7, carry_hook f8934eb3).
- `carry2_tool/`: copy of `jobpool/inputs/l2op/carry2_tool/` = the screwdriver tool-use P2 smoke upload (DEV, not a production track;
  see `../dev_tools/tool_use/`).
- `l2op_pipeline/`: from `gs://rss-frozen1000-sync/scratch/l2op/pipeline/`, latest versions only: bag_test, carry (v1), carry2
  (+ 22:05Z joint-held promotion), carry2_jointheld, nudgerel_diag (nudge-release drop diagnosis; the `.live_9bfd52f4` copy of the live
  routine is left in the bucket), fgrip_v11 (v10: README + MD5SUMS only), mech_actuate (results/ and allscene arg lists left in the
  bucket), mech_actuate_triage, mech_actuate_v4 (old routines/ left in the bucket), mech_runtime_clamp_switch (README + MD5SUMS + diff),
  `status/` (status.py / status2.py / infl.py = the STATUS.tsv generator; reads l2op's /tmp work lists on the VM).
  `objchk_reach/` there is a mirror of objchk and is not duplicated.
- Status snapshot: `../status/STATUS_20261130.tsv` (copy of `scratch/l2op/STATUS.tsv`, 1000 rows: L1, robust, precision, fgrip,
  carry2, scene_label, open_issue, owner_next_step).
- Results: `gs://rss-frozen1000-sync/scratch/l2op/combined_v3/<sid>/`, raw `gs://rss-frozen1000-sync/jobpool/out/l2op/`.
