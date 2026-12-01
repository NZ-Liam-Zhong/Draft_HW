I added `no_object_off_surface` to 812 of the 1000 v3 tasks and uploaded them. The other 188 are skipped (list below). None of this was run in a simulator, so the check is untested in the grader itself.

**What the check is**
- It is a `count` measure with `statistic: "fraction"`, `op >= 1.0`, `hold_s: 1.0` and `holds_at_start: true`. Its sub-check is `height >= T` with `frame: "world"`, so it needs no work-surface offset.
- `T` is the lowest start z of the group's objects minus a 0.15 m margin. Start z comes from `isaac/manifest.json` body poses, or `doab_info.json` or `native_inventory` for the `eval_*` scenes.
- It is added as the last entry in `success.checks`, with `name`, `note` ("generic (user 2026-11-28)…") and `tier: CORE`. Nothing else in the tasks changed.
- Cables on the floor are excluded. Things on lower shelves or racks are kept, and `T` follows the lowest one.
- `T` is below every start z by construction, so the check holds at start.
- Groups use an explicit `items` list, except twin scenes with more than 80 bodies and no excluded items, which use `match: "*"`.

**Counts**
- Added: 812.
- Skipped: 188.
- Lint: 812 checked, 0 bad, run against the dev `doab_eval` (679a827c). It confirmed valid JSON, arg guards accept `count`/`height` args, sub-check keys and ops are valid, and no other check or key changed against the backup.
- Upload: the 812 tasks went to `gs://rss-frozen1000-sync/scratch/rewrite_v3/v3/` via the relay VM. The bucket lists 1000 task dirs, and one task read back from GCS has the check.

**Risks**
- The Level 1 name-map guard on item names is unverified. The twin names come from manifest prim names, because scene.py builds names with f-strings.
- If a task makes a policy drop an object into a container below `T`, such as a low box, the check would fail at the goal. I didn't try to detect that case.

**Scenes where the surface couldn't be determined (188, not modified)**
- 67: floor-level scene, median start z under 0.35 m.
- 27: min start z puts `T` under 0.10 m, so a fall is indistinguishable from the floor.
- 63: `eval_*` native packages where `native_inventory` is empty and there are no start poses without parsing the USD.
- 13: no manifest, `doab_info` or `measured_evidence`.
- 12: no movable things in the manifest.
- 4: no object start poses in `doab_info`.
- 2: scene dir not on the NAS (`eval (removed from NAS)`, `raw_7543ceeac700`).
- By prefix: eval_1 61, egoinfinity 53, eval_4 23, eval_3 15, eval_2 14, openaoe 12, caryx 5, reka 2, holoassist 1, plus the two missing dirs.

**Paths** (under `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/`)
- Updated tasks: `v3/<sid>/task.json`.
- Backup: `v3_pre_offtable/`.
- Scripts and lists: `tools/build.py`, `tools/lint.py`, `tools/undetermined.json` (sid → reason), `tools/changed_sids.txt`.

No robot contact, no VM or git changes, and no heavy compute. `/tmp/offt` has the working copies.
