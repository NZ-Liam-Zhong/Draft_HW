# Repaired goals (fix4b goal repair, 2026-11-29): small JSON only

Copy of the JSON files under `gs://rss-frozen1000-sync/scratch/rewrite_v3/goals/<sid>/` (43 scenes, pulled 2026-11-30):
`goal.json` (43), `goal_presettle.json`, `SETTLE_REPORT.json` / `SETTLE_SUMMARY.json` / `goal_settle_report.json` (settle records),
`FIX4B_NOTE.json` (fix4b's note where present). The point-cloud `*_goal_points.npy` files (142) stay in the bucket; `NPY_MANIFEST.tsv`
lists each one with size, md5 and gs path.
