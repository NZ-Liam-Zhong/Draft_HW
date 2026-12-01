# In-sim packing tool (bag insertion -> packed goals): DEV, STOPPED

Status (2026-11-30): **P1 stopped** (FAIL at its 1.5 h cap); P2/P3 not started; nothing posted to the pool, nothing uploaded,
no goal under `rewrite_v3/goals/` touched. User-approved 2026-11-29 21:56Z (owner pack, rss-fix-l4e, 33 bag scenes).

**Finding (film resolution):** small parts fail because the exporter's film mesh is coarse relative to them (e5d9d ziplock: 10 mm
node spacing, parts 1.1-1.8 spacings wide, so film nodes press into parts or parts pass through), not because a material value is off.
Large parts (c06c78 wallets, 7-8 spacings wide) held through insert/close/carry/release in run p1m (settle + L1 control not run).
Details and the measurement table: `PACK.md`, per-run rows `PACK.tsv`, log `pack_progress.md`.

- `dev/`: driver code (pack.py, pack_routine.py = l2op bag_routine v2.9 extended, pack_spec/pins, pack_job/queue.sh, film_res.py
  = the resolution measurement, md5-pinned level2_6776e333 overlay, robust*/v3task/mact_source copies, sids lists).
  `publish.sh` would publish to `gs://.../jobpool/inputs/pack/` (never run for P2).
