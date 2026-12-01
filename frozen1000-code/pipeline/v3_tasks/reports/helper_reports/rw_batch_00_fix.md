The fix-up is finished for all 133 scenes, but the new checks haven't been run on any scene. I edited the files in place and ran no simulations, so the lint is a light structural check only. It confirmed valid JSON, a `measure` on every check, and no history measure in CORE. Every name was grepped against each scene's `twin/task.json`, `twin/scene.py` and `isaac/manifest.json`. The first sid, `898c69…`, lives in `egoinfinity__898c69…`.

**Counts:** 417 CORE, 1051 DETAIL and 66 PROCESS checks across the 133 scenes.

**What changed:**
- **Names:** invented region names (`right_region`, `upper_lane`, `drawer_loaded_region` and similar) became inline ranges copied from the released checks. `brown_cloth` became `cleaning_cloth_1`, and `white_tissue` became `tissue`. In `54e41b59` the bad `tray_1` and `front_door` became `tray1_slide` and `front_door_hinge`. In `59e417b6` they became `tray_slide` and `door_hinge`.
- **(b)** In `EM1-1129` the two named "other adapters stay inserted" checks went back to CORE.
- **(e)** The six lid scenes (`EM1-0729`, `0730`, `0731`, `0745`, `0746`, `0750`) now carry the lid-to-mouth distance as CORE next to the snap or seat state. Scenes with only a latch or lid state got a `NEEDS_MEASURE:mated_pose` check. In `3f8b795c` the cover closure now uses the hinge angle.
- **(f)** Round-trip scenes were moved to PROCESS because their end state equals their start state. Other checks already true at the start stay CORE where the instruction names them: mug back on table, tray closed, broom put back.
- **(g)** Four caryx placement scenes (`0310`, `0366`, `0528`, `0586`) lost their duplicate height check. Per-item containment checks became one count per group, 124 of them as `NEEDS_MEASURE:count`.
- **(h)** In `54e41b59` the old toner removal is now CORE. In `2dc16d71` the case-hinge checks went to DETAIL because the instruction doesn't name them.
- **Scale power:** in `0ead91b2` the scale-on check moved to PROCESS and is labelled not modelled.
- **(a):** I did not touch the band scenes. `22c56e99`, `34735e9`, `3cf90ff9` and `61ffc4dc` already had `encircles`, which I only grepped for, so I haven't confirmed each one is a CORE check. The band instruction in `26552dad` is a bag fill, so it has none.

**Top NEEDS_MEASURE uses:** `count` 124, `mated_pose` 6, `wipe_contact` 6, `on` 4, `sequence` 3, `ever_state` 3, `one_at_a_time` 2, then `held_in_hand`, `pushed_across_plate` and `held_steady` once each.

**Needs human attention:**
- **NO_CORE (7):**
  - Six round trips: `caryx__EM1-0306`, `0334`, `0770`, `0778`, `0785` and `0796`.
  - `egoinfinity__45889e3c` (drill press). Bore machining is not modelled, so nothing is left to gate.
- **NEEDS_NAME:** `egoinfinity__2e22c742`. It has no `printer` object, only `printer_housing`. I could not tell which of `drawer_slide` or `lower_slide_N` is the first tray, or whether `door_hinge` is the front door.
- **Unmeasurable clauses:**
  - `EM1-1065` and `EM1-1076`: "cable still connected".
  - `egoinfinity__44184bd0` (tag sorting): removing the string and label from `tag_10`.
  - `mated_pose` applies to `EM1-0770`'s round trip and to `00be8c5b`, `45867f5c`, `17877abc`, `2cfa0172`, `34ab3bde` and `49c4b4d9`.
- **Check conventions:** `2dc16d71` and the printer scenes use inconsistent hinge sign conventions per scene. Please sanity-check the closed values.

Files are in `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/out/`:
- `<sid>/task.json` for each scene
- `batch_00_fix_changes.tsv`

Pre-edit copies are in `/tmp/w/bak/`.
