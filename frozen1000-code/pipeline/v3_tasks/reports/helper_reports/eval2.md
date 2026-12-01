Round 2 is finished. The 137-scene table is updated, and 64 scenes still show as neg-control hits, but only 3 of those are real hits. Everything ran in dry/offline mode. I did no robot work, no NAS writes, no git and no VM changes.

**Counts for the 137 scenes**

| cause | round 1 | now |
|---|---|---|
| READY-candidate | 46 | 56 |
| neg-control hit | 38 | 64 |
| core not reached | 5 | 8 |
| no core | 0 | 1 |
| unmeasurable/error | 48 | 8 |

- **Re-run:** 44 scenes ran (jobs `e2a`–`e2e`). The other 93 rows keep their round-1 data, and `source_round` marks which is which.
- **Refused-note scenes:** the 30 now run. All 30 land as neg-control hits where only the "upright" clause passes at start.
- **Neg-control hits:**
  - 61 of the 64 are qualifier-only: the "place it upright" clause is named in the instruction and another CORE check changes, so I kept it as CORE. I made no edit for those.
  - 3 are real, with the neg conjunction passing at start: `fe0df598` (goal equals start), `4fa83479` (goal equals start) and `a176627b` (the settled goal rests the chips on the table). They need a human, since check edits can't fix them.
- **Neg-control edits:**
  - `1e6e342c`: the region was table-sized, so I tightened it to a box around the goal pose.
  - `59e0c36b`: the towel clause was already true at start, so I demoted it to DETAIL. That leaves the scene with no CORE check.
  - `2cb7f38d` and `8008014b` were stale; they now run READY.
- **Name errors:** `0620b475`, `535f7809` and `6a56e9ab` used `tissue_N`, which are deformable subjects in `doab_info.json`, not objects. They now use the real prims.
- **Count measures:**
  - `d7a10590` becomes a 12-part count in the tray plus a 12-part upright count.
  - `b786b02b` becomes a count in the bin.
  - `ae1ba991`: the hang-slot yaw has no measure, so I labelled it not modelled and added a tilt count as DETAIL.
- **md5 mismatches:**
  - `eval_1 9e7e56f9` and `eval_3 GX011070`: the staged copy is stale and the release index is correct. I restaged both from the NAS release copy.
  - `eval_2 e0e17ff3`: the staged copy matches the index; the failure was in the run's rsync, so it isn't stale.
  - For `9e7e56f9` and `GX011070`, the goals were found for an older bundle. `9e7e56f9` now fails core (its goal doesn't fit the new scene); `GX011070` is a qualifier-only hit.
- **Missing deformable_points npy** (`535f7809`, `9eb78310`): this is a tool bug, not stale data. goal_settle writes a file named after the goal's pose key, and that key is a full prim path with slashes. I ran both with a private override goal using `asset_NNNN` keys, and the tool owner needs to sanitize the filename.
- **Core not reached (8):** these are mostly goal-wrong cases; `9e7e56f9`, `ae1ba991` and `b786b02b` are new, and one PHYSICS case remains. `b786b02b`'s goal leaves `plastic_part_1` outside the bin.
- **Still unmeasurable (8):** these are the non-eval sids with no staged bundle anywhere, so they never ran.

**Paths** (under `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/`)
- `EVAL2.md`
- `EVAL2.tsv` (change log)
- `EVALRUN.tsv` (updated in place; the round-1 copy is `EVALRUN_round1.tsv`)
- `v3_pre_eval2/` (backups of the 8 edited tasks)

The 8 edited tasks are uploaded and checked byte-identical in `scratch/rewrite_v3/v3/`. The restaged scenes and goal overrides are in `scratch/v3e_restage/` on the bucket. The patched run script is `jobpool/inputs/v3e/tk2/v3e_tk2.tgz` (local copy in `/tmp/e2/tk`).
