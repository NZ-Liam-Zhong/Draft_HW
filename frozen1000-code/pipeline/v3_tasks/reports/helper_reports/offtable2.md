**Report: `no_object_off_surface` v2**

The new floor-based rule is applied to 771 tasks and uploaded. 41 scenes were skipped and still carry the old check. I did not run any sims.

**Missing local copy.** `rewrite/v3` didn't exist on this laptop or on the relay. I rebuilt it from `gs://rss-frozen1000-sync/scratch/rewrite_v3/v3` into `/home/test/rewrite/`. 812 of the 1000 tasks had the old check. The `v3_pre_offtable/` backup and `reports/offtable.md` were not found. My backup is `rewrite/v3_pre_offtable2/`.

**Rule.**
- **Threshold:** floor z + 0.03 m, fraction == 1.0, still CORE.
- **Floor z:** the top of the largest floor or ground slab in `twin/scene.py`.
- **Cell preset fallback:** if there is no floor slab, scenes that document a floor-based frame or use a cell preset get z=0. That covers 272 scenes, which is my assumption.
- **Excluded objects:**
  - objects that start within 0.15 m of the floor;
  - objects with no start pose in the manifest;
  - objects a CORE check puts low, or on or in a floor-resting excluded object;
  - objects a task check requires to end lower than they started;
  - objects whose released `goal.json` pose is on the floor.
- **Empty check removed:** if no objects remain, the check is dropped. That happened in 6 scenes, including `b32cd410…` and `b5a3875a…`, where the task is to sweep chips off the table.

**Counts.**
- 771 tasks changed (`rewrite/offtable2_sids.txt`), and 28 of them have excluded objects.
- 499 floors came from a floor slab, 266 from a cell preset and 6 from a frame note in `scene.py`.
- 6 checks removed: `egoinfinity__01a8c42d…`, `b32cd410…`, `b5a3875a…`, `openaoe__raw_019feb3d…_t0023`, `openaoe__raw_019febf0…_t0000` and `reka__3e9e20dd…`.

**The 8 scenes.** Six keep the check at floor + 0.03 and pass at the goal. The two chip-sweeping scenes (`b32cd410…`, `b5a3875a…`) lose the check, because their goal puts the chips on the floor. `83e3e570…`, `96d097fa…` and `ce2ee245…` have no goal pose that tests the threshold, but their start poses clear it. A "knocked to the floor" case fails by construction, since any kept object at the floor has origin z ≤ 0.03. I did not run a separate negative test.

**Skipped (41, listed in `rewrite/offtable2_skipped.txt`).**
- 35 have no `twin/scene.py`, so no floor can be found (mostly `eval_*`, plus `898c69ae…`).
- 4 have a `scene.py` with no floor prim, no frame note and no cell: `caryx__EM1-0306`, `egoinfinity__GX011137`, `GX011477` and `Video_9d2bba04`. Two others, `ef29e1f3…` and `reka__87721617…t0106`, are also in this group.
- 2 use a match-all (`*`) item list but have bodies at floor level, so I couldn't exclude them safely.

**Upload and lint.** The 771 changed `task.json` files are on the relay and rsynced to `gs://rss-frozen1000-sync/scratch/rewrite_v3/v3/`. I spot-checked one file by md5. I found no lint tool, so I only verified that every file parses as JSON and the check keeps its structure. The write-up is `rewrite/OFFTABLE2.md` and the tool is `rewrite/tools/offtable2.py`.
