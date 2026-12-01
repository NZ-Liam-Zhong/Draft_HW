**batch_06 is done: 72 scenes rewritten to rubric v3. The name check flagged one name, and 1 scene has no modelled core check.** Nothing ran on the robot, no simulation, no NAS writes, and no git actions. The NAS `task.json` files were read only.

**Counts across 72 scenes:**
- 167 CORE checks, 147 DETAIL checks and 9 PROCESS checks.
- Interchangeable-item groups (screws, pins, clips, pens and so on) now have one `NEEDS_MEASURE:count` check as CORE. Their old per-item checks are kept under a `count_interim_checks` key, which is my addition to the schema.
- Where a snap or seat check was CORE, I added mated-pose geometry computed from `manifest.json`: origin distance ≤ the mated offset plus 10 mm.
- Where a geometry check already existed, the snap state moved to DETAIL.

**Lint:** All 72 files are valid JSON, every check has a measure, and no CORE check is a history or count-over-episode check. The only failure is #20 (see below).

**Name check (rule c):** A name counts as present if it appears as a substring in `objects`, `scene.py` or `manifest.json`, so it is loose.
- `receiving_tray` is missing from #26 (`019fd6d4-…_seg_1__t0118`). I wrote it as `NEEDS_NAME:receiving_tray`.
- #11 has no screw mechanism or name for the bottom fasteners. It carries `NEEDS_NAME:white_phone bottom fastener loose-joint`.

**Top NEEDS_MEASURE uses** (CORE checks):
1. `count`: 26
2. `on`: 10
3. `side_of`: 3
4. `threaded`: 2
5. `outside`: 1

**NO_CORE:** #20 (`019fd698-…_seg_3__t0139`). The instruction is only to peel the film, which is not modelled.

**Needs human attention:**
- #11: the "loosen fasteners" outcome has no mechanism or name in the scene (see name check).
- #17 (`019fd64d-…_seg_4`): which object is "the black inner frame" is unclear. I used `phone_housing` on `work_box`, and the old `rear_cover` check went to DETAIL.
- #50 (`019fdba4-…`): the laptop `lid_hinge` starts at q=−1.765. I assumed larger q means open and set the check to ≥ −1.0. The sign is unverified.
- #59 (`019fdf12-…`): I assumed the tool case is closed at `lid_hinge` ≤ 0.1 rad. The sign is unverified.
- #48 (`019fdb5a-…`): I added `upright laptop ≤ −0.9` for "bottom-up". This assumes the laptop's z axis points up when it is top-up.
- #71 (`019fe07a-…`): the instruction says "the desk", but the scene has `desk_left` and `desk_right`. I used `desk_left`.
- #18: I changed the internal screw check from `== threaded` to `== loose`, since the instruction says to loosen it.
- #1, #2, #46, #54: these depend on `count` or `side_of`, which don't exist yet, so they can't gate until those measures are built.
- #59, #60: the new thresholds I added (case-closed angle for #59, 0.05 m bit-to-case for #60) are guesses and need checking.

**Not modelled** (labels written to `not_modelled`): wipe or clean (#3, 13, 17, 36, 48, 49, 54, 71), pouch seal (#57), folding carton flaps (#31), peeling film or backing (#5, 20, 35), adhesion (#5), loop or wrap tightness (#5, 6), thread torque (#2).

**Outputs:**
- Per-scene files: `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/out/<sid>/task.json`
- Summary table: `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/out/batch_06_changes.tsv`
- Generator and specs: `/tmp/b6/gen.py`. It appends to the tsv, so delete the tsv before re-running.
