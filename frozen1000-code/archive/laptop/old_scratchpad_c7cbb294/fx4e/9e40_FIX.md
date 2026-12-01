# egoinfinity__9e408b4b790e449d9c2e715863d33a95: fixer4e, 2026-11-13 (check addressing only; scene unchanged)

Task (task.json): "Pick the open cartons from the left stack, fold and tuck both ends closed, and place each assembled carton in the pile on the right." final_state: box_1..box_10 erected, dust flaps folded, end flaps and tucks closed; all ten in right_pile.

## Defect (L1 agent, CHECK DEFECT)
The 8 joint_position checks on box_1 (end_a_fold, end_a_tuck, dust_a_left/right_fold, end_b_fold, end_b_tuck, dust_b_left/right_fold) were unmeasurable: "joint name ambiguous (Carton ... Carton_12)".
- Cause: in the export, the side_right body of box_1 and its sleeve_right/sleeve_seam joints sit in /root/Objects, so parts_of(box_1) spans /root.
- The short joint name then matched all 12 cartons.

## Change (staged/twin/task.json; DIFF.patch)
- Those 8 checks now name the joint by its full prim path, /root/Robots/Carton/<joint>. doab_eval joint_prim accepts full prim paths.
- box_1 = /root/Robots/Carton: mechanisms box_1_tuck_a/b join /root/Robots/Carton/bottom and tab_a/tab_b. The L1 goal sets these same joints for box_1.
- The measure, thresholds, hold_s and holds_at_start are unchanged. Nothing is dropped or weakened; only the addressing changed.
- scene.usda is unchanged.

## Verification (rss-fix-l4m; doab_eval f2e5e8bc, level1 ab0530a5, measure_start 842f1873)
- Goal: the L1 agent's goal.json, unchanged.
- Level 1: pass, stable, 137/137, no joint breaks.
- Start: stable, all 137 measurable, all agree with holds_at_start (all false at start).
