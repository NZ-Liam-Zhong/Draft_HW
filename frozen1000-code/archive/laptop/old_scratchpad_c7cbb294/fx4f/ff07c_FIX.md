# openaoe__raw_019ff07c-07ae-4300-b79f-0f9f7b5c4207_seg_1__t0248: fixer4f, 2026-11-13 (start change by user decision; checks unchanged)

Task (task.json): "Press the loose keycaps into their matching keyboard switches, seat the right Shift stabilizer wire with the silver tool, and return the tool to the table." Checks: n/comma/period keycap snaps and the shift stabilizer snap == snapped; second/period cap and wire at their sockets; silver tool within 0.16 m of green_box.

## Defect (L1 agent, SCENE DEFECT)
- Two keyboard collision rails, base/N_well_rail0 and N_well_rail1, existed only at the N key. They were a stand-in for the fingers that hold the N cap above its switch in the clip; the start cap rested on them.
- At the mated pose of n_keycap_snap, the cap skirt overlapped each rail by 0.65-0.75 mm. Depenetration broke the snap (10 N), so n_keycap_snap == snapped could not hold.

## User decision 2026-11-13: cap starts beside the keyboard (the fingers holding it in the clip can't be modelled)
Option 1 of the question raised by fixer4e.

## Changes
Scene (staged/isaac/scene.usda, staged/isaac/manifest.json):
- Removed /root/Robots/Asset/base/N_well_rail0 and N_well_rail1. No other prim, manifest entry or twin file uses them.
- /root/Objects/cap (first_keycap) start pose: from (-0.05975, -0.026, 0.76700) on the rails to (-0.255, -0.020, 0.7501), upright (identity orientation), on the table left of the keyboard.
  - The keyboard spans world x -0.2225..0.224, so the gap is 23 mm.
  - The data cable starts at y > 0.085 and the loose pile is behind the keyboard, so nothing else is near.
  - manifest body_poses_xyz_xyzw for /root/Objects/cap updated to match.

Twin (staged/twin):
- assets/keyboard.usda: the same two rail cubes removed.
- scene.py: first_keycap is placed with loose(..., (-.255,-.020), 0), resting on the table at TABLE_Z+.0001 like the other loose caps. The comment records the user decision.
- task.json initial_state: the N-cap sentence now says the cap rests on the table beside the keyboard (user decision).
- The checks, the snaps (incl. release_pos_tol) and every other pose are unchanged.

Not a scene change: staged/twin/ref/camera.json was copied from the original twin (gs://rss-frozen1000-sync/to_gcp/doability/<sid>/twin/ref/; scene.py md5 identical) because scene.py reads it. It is excluded from DIFF.patch.

## Goal
goal_used.json = the L1 agent's goal, unchanged: all four snaps snapped, silver_tool at (0.30, 0.04, 0.7501).

## Verification (rss-fix-l4m; doab_eval f2e5e8bc, level1 ab0530a5, measure_start 842f1873)
- Level 1: pass, stable, finite, no joint breaks, no body moved > 20 mm. 8/8 checks pass.
  - n_keycap_snap now holds snapped.
  - Distances: comma 0.40 mm, period 0.40 mm, wire 0, tool-box 0.101 m.
- Start (measure_start): stable, no unmeasurable checks. All 8 checks read false/separate, which agrees with holds_at_start=false on every check. The N cap is on the table at start.
