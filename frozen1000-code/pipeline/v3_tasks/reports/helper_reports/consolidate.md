The v3 task rewrite is consolidated and uploaded to scratch. About 233 scenes still have at least one CORE or DETAIL check I couldn't respell.

I ran nothing against the robot, GCP or git. The one-line `ls -r` count of `task.json` files in the bucket was still running when I stopped, so the count is unconfirmed.

**Totals (1000 scenes):** 3023 CORE, 4286 DETAIL, 343 PROCESS checks. There are 366 not-modelled labels:

| Kind | Labels |
|---|---|
| fold/flap/roll/tuck | 74 |
| seal/zip | 65 |
| power/charging/sound state | 65 |
| wipe/clean | 59 |
| other | 49 |
| adhesion/peel | 18 |
| tension/band/string | 13 |
| wrap | 8 |
| machining/weighing/inspect | 8 |
| marking/stamping | 7 |

**Lint:** all 1000 sids have an output. The 95 egoinfinity outputs sit under bare-hash folders in `out/`, and `v3/` uses the full sid. JSON was valid everywhere, every check has a measure, and no CORE check uses a history measure. The name check is a substring match against the scene's `twin/task.json`, `twin/scene.py` and `isaac/manifest.json`, so it confirms the name appears, not that it is a real prim. It found 6 unknown names in `v3/`:
- **Fixed by hand:** 3. The fixed files were not re-linted.
- **False positives:** 2. They are keyword args in EM1-0334's PROCESS checks.
- **For you to check:** 1. `eval_3__GX011574_5ebbae78be99` has an `on` check with a prim path I couldn't find in its scene files.

**Respell:** `respell_v3.py` only accepts one arg shape for `count`, and the batches wrote about 40. I wrote `rewrite/tools/respell_all.py` to convert the clear-cut shapes first, then call it. It dropped the `interim*` side fields from the checks it respelled; the originals are still in `out/`. Left as NEEDS_MEASURE in CORE or DETAIL:
- `count` 215
- `mated_pose` 58 (no v3 measure exists)
- `closed`, `outside` and `apart`, 3 each
- `threaded`, `flipped` and `beside`, 2 each
- 6 others, 1 each

PROCESS checks were not touched by `respell_v3.py`.

**EM1-1358:** the CORE `on(dustpan, marble_table)` moved to DETAIL under rule (f). I hand-respelled its count as `tissue_`, 3 items, containment in `dustpan_inside` ≥ 0.8.

**Lists:**
- NO_CORE or no measurable CORE after respelling: 90 scenes. 23 of them have zero CORE checks, and 67 have only unrespelled ones.
- NEEDS_NAME: 20 scenes.
- Scenes with a leftover CORE NEEDS_MEASURE: 231.
- Human-attention items from the batch reports are included verbatim, per batch. The reports use truncated ids, so I did not map them to full sids.

**Paths** (under `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/`):
- `CONSOLIDATED.md`
- `v3_index.tsv`
- `v3/<sid>/task.json`
- `respell_report.json`
- `lint_out.json`
- `lint_v3.json`
- `tools/`

**Upload:** the scene folders are at `gs://rss-frozen1000-sync/scratch/rewrite_v3/v3/<sid>/`, with `v3_index.tsv` and `CONSOLIDATED.md` one level up. The bucket listing showed 1000 scene folders before I re-uploaded the 4 patched files.
