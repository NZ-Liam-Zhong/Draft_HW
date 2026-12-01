I reviewed all 25 sampled scenes and wrote `rewrite/REVIEW_pilot.md`. Mean CORE agreement with my own classification is about 93%, with 1 CRITICAL flag.

**CRITICAL flag:** `egoinfinity__54e41b59` uses `NEEDS_MEASURE:joint_closed` with joints `tray_1` and `front_door`, but `tray_1` is not in task.json, scene.py or manifest.json. The scene text only says "passive tray/doors" and the tray joints appear as `lower_tray_N_slide`. These two names should be `NEEDS_NAME`. I also found `front_door` in the scene files, but not as a joint, so I could not confirm it either. Otherwise no modelled main outcome is missing from CORE and no not-modelled effect gates.

I could not confirm that `encircles` (used in `egoinfinity__3cf90ff9`) appears in the released task.json vocabulary. Also, only part of the scene files were checked. I read all 25 task.json files, but I grepped names in the scene files for only a handful of scenes.

**Top 3 disagreement patterns:**
1. **Closure by state alone, or settle checks that hold at start.**
   - Examples: `caryx__EM1-0745` gates only `lid_screw==seated`, and the lid lid-to-mouth distance was demoted to DETAIL. Several CORE checks (17877, 11ce, 58def) have `holds_at_start:true`.
   - Fix: keep the mated-pose distance as CORE alongside any closure state. Demote any CORE check that holds at start unless it qualifies a failing change-check on the same object.
2. **Invented names under NEEDS_MEASURE (the critical case above).**
   - Fix: grep every name in task.json, scene.py and manifest.json. Write `NEEDS_NAME:<what>` and list the scene for human attention if it is not found.
3. **Named-per-item checks and duplicate CORE for one meaning.**
   - Examples: `egoinfinity__24ec2953` names each tag; `egoinfinity__17877abc` gates the stack with both a zone and a height check; `caryx__EM1-0310` keeps a lowest_point height check next to the dish distance.
   - Fix: use one CORE count per interchangeable group and one CORE per meaning, and move the extras to DETAIL.

Two smaller disagreements: 54e41b59 demotes old-toner removal to DETAIL, though "replace" arguably gates it, and 11ce gates mug-empty, which the instruction does not name.

Everything else was read-only.
