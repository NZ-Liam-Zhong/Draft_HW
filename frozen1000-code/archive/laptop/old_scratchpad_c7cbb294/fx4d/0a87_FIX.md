# eval_1__0a8734b471044db199b502995367ee52: fixer4d, 2026-11-13 (band-rope-cable, CHECK DEFECT)

Task (task.json): "Pick six black plastic parts from the cardboard box one at a time and place four into the first
compartment and two into the second compartment of the yellow storage tray." Success: four parts placed upright in the first
compartment and two upright in the second. Final conditions: part_1-4 in the first compartment "in an upright row alongside
the two initially present parts"; part_5-6 upright in the second compartment. task.json reason: "the yellow tray is assumed to
rest on a stable surface". Nothing in the text says "on the floor".

## Why it failed before
The L1 agent (l4e) returned CHECK DEFECT, 5/10, for two reasons:
- (1) The six Inside(part_i, yellow_bin_tray) regions were all the same small world-axis box at the tray origin. That box is the middle compartment, and it cannot hold six flat discs.
- (2) OnTop(yellow_bin_tray, floor) needs the tray on the floor, but the tray rests on tray_support_stand (top z 0.440).

## Check changes (staged/doab/task_rss.json; backup task_rss.json.pre_fx4d)
- **Inside, 6 checks.** Replaced by the compartment ordinal form, following the f2g comp_ord.py / 7b2a8919 precedent:
  - The 5 compartments come from the tray's collision height map, as boxes in the tray body frame, shrunk by the part half-thickness.
  - part_1-4 use ordinal 1 and part_5-6 use ordinal 2.
  - The ordinal is counted left to right along view_right_world = +x (decision (A), final pose). The scene has no camera, so world -x is left (comp_ord default).
  - Cross-check: compartment 1 is the one holding tray_initial_part_1/2. The source evidence calls that the leftmost compartment and says four parts are added "alongside the two initially present parts".
  - Minor tweak, recorded in z_tweak_fixer4d: the z-window top for the 4 compartment-1 checks is raised from floor+8.2 cm to floor+9.6 cm (body z 0.0482 -> 0.062).
    - Why: only 3 parts (2.34 cm thick) fit standing beside the initial pair (about 8.5 cm free), so the 4th rests on the row. Its origin is at floor+8.4 cm.
    - Same kind of tweak as 9e7e. xy and the compartment-2 windows are unchanged.
  - Known limit (same as the precedent): the tray mesh is yawed 16 deg inside its body frame, so each compartment box is the axis-aligned box around the yawed compartment.
- **Upright(part_1), Upright(part_5).** These now mean standing on edge (disc thin axis = body z within 15 deg of horizontal), following the 7b2a8919/c780c43d precedent.
  - The old tilt-of-local-z >= cos 5 deg check meant lying flat. That contradicts "upright row alongside the two initially present parts", which stand on edge.
  - Body z is the thin axis by the bbox (0.072 x 0.072 x 0.0234). PCA tilted on the slotted mesh, so it was not used.
- **OnTop(yellow_bin_tray, floor).** Retargeted to tray_support_stand. Minor tweak that keeps intent: the tray rests on its stand, and the task asks only that it rest on a stable surface.
  - Both checks keep their form, shifted by the support top (stand top 0.440 vs floor top 0.0): containment band in the stand frame, and height >= 0.028 -> 0.468.
  - Old checks are kept in ontop_retarget_fixer4d.
- Every native predicate is still covered. None is dropped.

## Scene change (staged/scene.usda; backup scene.usda.pre_fx4d)
- Used colfix.py (7b2a8919 precedent; f2e tool, results/colfix.json).
- Problem: with the original colliders, the stacked/adjacent parts exploded at contact (goal_a: part_4 and part_6 were thrown out of the world). Each part had 63-81 coarse hull pieces.
- Fix: the pieces of part_1-6 and tray_initial_part_1/2 were merged into 16 convex hulls each (hull volume 41.6 -> 42.1-42.5 cm3), contactOffset 0.002, restOffset 0. The old pieces are disabled.
- Geometry and masses are unchanged.

## Goal (goal_used.json, built by fx4d/goal0a87.py + goal_c.py; tray at its authored pose on the stand)
- C1: part_1-3 stand on edge in a row behind the initial pair, 2 mm apart (part_3 yawed -4 deg to clear the angled end wall). part_4 lies flat on top of the row.
- C2: part_5 and part_6 stand on edge, aligned with the compartment, leaning 8 deg against the +v end wall and against each other. Standing alone, they tipped over (goal_b 9/10).

## Verification (rss-fix-l4m; doab_eval f2e5e8bc, level1 ab0530a5, measure_start 842f1873)
- Level 1: pass, stable, 10/10, no joint breaks. Worst motion after settle 0.06 mm.
- Start: stable and agreeing (no holds_at_start checks). Rest 5 s: stable. t=0 overlap query: passed, 0 dynamic penetrating pairs.
