All 133 scenes in batch_00 are rewritten to v3. I ran no simulation and sent nothing to the robot, the NAS or any VM. Lint is clean: the JSON is valid, every check has a measure, and no CORE check carries a history argument.

**Counts across the 133 scenes**
- CORE: 529 checks. The 85 `NEEDS_MEASURE:count` checks sit among them, and 132 of the 133 scenes have at least one CORE check.
- DETAIL: 911 checks.
- PROCESS: 48 checks.
- Speed and hands-clear checks were dropped, because they are covered by the generic settle rule.
- Labelled as not modelled: zip and bag seals, bag-roll closure, carton and tuck flap folds, wipe, rubber-band binding, and drill bore machining.
- 76 scenes use at least one `NEEDS_MEASURE` check.

**Top `NEEDS_MEASURE` uses**
1. `count`: 85
2. `wipe_contact`: 6 (PROCESS)
3. `joint_closed`: 6 (tray and door closures that the task.json files lack)
4. `on`: 4 (dustpan on table)
5. `ever_state`: 3 (PROCESS)
6. `sequence`: 3 (PROCESS)
7. `one_at_a_time`: 2 (PROCESS)
8. `apart`: 1
9. `lid_placed_on_table`: 1 (PROCESS)
10. `snag_freed`: 1 (PROCESS)

Wherever I used `count`, the original per-item checks are kept under `interim_core_v2` as a stand-in until the grader can count.

**Scenes needing human attention**
- `egoinfinity__45889e3c…` (drill press): the end-state checks already hold at the start, and the machining isn't modelled. It has no CORE check, only PROCESS ones.
- `egoinfinity__016591a6…`: "prepare a red pencil bundle" can't be measured, so it has no CORE check.
- `egoinfinity__10eff463…`: there is no region for "set the old cartridge on the ledge".
- `egoinfinity__2e22c742…`, `__54e41b59…`, `__59e417b6…`: no closure checks for the tray and front door, so I added two `joint_closed` entries each as `NEEDS_MEASURE` with guessed joint names.
- `caryx__EM1-1065` and `caryx__EM1-1076`: "cable still connected" has no measure.
- `caryx__EM1-1129`: I moved the "leave the other adapters inserted" clause to DETAIL per v3. Under v2 it would have stayed CORE, so you may want to overrule me.
- `egoinfinity__34735…` (hangtags): I treated the rubber-band binding as wrapping, so its `encircles` check is DETAIL. `3cf90ff9` and `61ffc4dc` have a hair tie around a card, which I treated as physical and added as a CORE `encircles` check.
- The 3 printer scenes and a few others contain guessed names or regions, marked "to confirm" in their notes. `caryx__EM1-0357` and `-0366` (camera lens-up) use `upright` with an assumed local +z axis.
- I set "upright" to ≥0.9 (about 25°) wherever the instruction names it. The existing grader semantics for soft pouches and bags may not measure that.

**Output paths**
- Task files: `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/out/<sid>/task.json`. The first `sid` in the batch maps to `egoinfinity__898c69…` on the NAS.
- Per-scene summary: `out/batch_00_changes.tsv`.
- Builder and per-scene specs: `/tmp/rw0/build.py` and `/tmp/rw0/specs/`.
