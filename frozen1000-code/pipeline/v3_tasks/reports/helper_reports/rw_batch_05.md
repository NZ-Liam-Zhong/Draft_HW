Batch 05 is done: all 102 scenes have a v3 `task.json` and a row in the TSV. Lint passed on all of them: valid JSON, a measure on every check, and no empty CORE list except the one flagged NO_CORE. The rule-(c) name check also found no unverified names. It skips `_i`/`_j` placeholder names, and the Allen key and bowl-feeder prims in two scenes were never checked, so those are the only unchecked names. I only read files and wrote locally. The robot, the NAS and git were untouched.

**Counts (all 102 scenes)**
- CORE: 193
- DETAIL: 275
- PROCESS (`level2_checks_v3`): 83
- Native pick-and-place scenes (53): one placement check each (`containment`, or `NEEDS_MEASURE:on`) plus `upright` ≤25° where the instruction says "upright". The rest of each native scene's predicates are DETAIL, and the released-and-clear check is PROCESS.
- Two sids needed resolving: `eval_4__07fba252…` is stored as `egoinfinity__07fba252…`. `eval (removed from NAS)__0ebed0ea…` is under `Restored_Frozen1000_20261111`, and I wrote it to `out/eval (removed from NAS)__0ebed0ea…`.
- Native packages have no stored measure checks, so I wrote the checks from `task_definition.json`.
- Leftover original checks default to DETAIL.

**NEEDS_MEASURE uses**
1. `on`: 87 (native "on X" and preservation checks)
2. `count`: 33 (per-item checks kept as `interim_permutation_tolerant`)
3. `mated_pose`: 2
4. `apart`: 1
5. `side_of`: 1

**Scenes needing human attention**
- **NO_CORE:** `openaoe…53a-7188…t0201` (wipe/clean not modelled; the battery-reseat check already holds at start).
- **Ambiguous instruction:**
  - `eval_4__1e6e342c…`: the instruction is "pick up camera, adjust bowl", and only the bowl stays on the tabletop gates.
  - `eval_3__GX011070…`: "adjust the destination box" is vague, so I used box-on-floor.
- **NEEDS_NAME:**
  - `eval_3__GX011574…`: `box_stack` has no bound prim.
  - `openaoe…0d89…t0123`: screw mechanism names for the three loosened screws.
  - `openaoe…5235…seg_1`: not applicable; see `…53b…t0043` for the hinge joint.
  - `openaoe…53b…t0043`: hinge joint.
  - `openaoe…53e…`: device flip axis.
  - `openaoe…ccd4ef`: face-up axis, and no check for the speaker wire connection.
- **Named outcome with no usable CORE** (the state holds at start, rule f):
  - `holoassist R150` (side cover and card reseat)
  - `holoassist R205` (panel closed)
  - `eval_4__07fba252` (mug back on table)
  - `z113` (no on-workbench check)
  - `z028` (Allen key tool not named in the checks)
- **Inferred, please verify:**
  - `eval_2__15510f07`: which devices are cylinders versus rectangular is inferred from check order.
  - `openaoe…540…` and `…53f…t0000`: flip axes are assumed.
  - `…53f…t0201`: the 0.12 m swab-beside-screwdriver threshold is my choice.
  - `eval_3__662fb483`: the inside-bowl region is only ±3.5 cm wide.
  - `eval_4__59e0c36b`: the only CORE is "towel rests on table", which may already hold at start.
- **Not checked:** I did not check start-state truth for the native "upright" checks; they qualify the placement check.

Files are in `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/out/`:
- `<sid>/task.json` (one per scene)
- `batch_05_changes.tsv` (no header row)
- `../tools5/` (generator and lint scripts)
