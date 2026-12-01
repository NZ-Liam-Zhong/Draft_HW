# openaoe__raw_019fe5d1-c366-4b87-aa55-d5da26ff3aaf_seg_3__t0101: fixer4e, 2026-11-13 (measurement fixes; scene geometry unchanged)

Task (task.json): "Remove the black plastic retainer and metal bracket from the open drive, set them on the bench, and unplug the white ribbon cable from the green board." final_state includes "The white ribbon board end is clear of its connector".

## Defect (L1 agent, CHECK DEFECT)
Check 3, distance(ribbon_cable.board_end, device_chassis connector point) >= 0.025 m, was unmeasurable for two reasons.

**1. The export lacks the particle set.**
- The twin defines board_end in scene.py (rss.sheet particle_sets: points with y > ymax - 1 mm), but the exported manifest has no particle_sets.
- Fix: staged/isaac/manifest.json gets particle_sets {"ribbon_cable": {"board_end": [66, 67, 68]}}, the format doab_eval reads (as in the fb51a9f7 exporter extension).
- These indices are the twin's own rule applied to the exported sim mesh (/root/Deformables/ribbon_cable, 69 points = the 3x23 sheet grid, split_k 1). They are the last grid row.

**2. The connector-point key was misspelled.**
- Once measurable, the check read 0.090 m at start, so it already held there (holds_at_start false).
- doab_eval reads a body-frame landmark as point_b. The check spelled it b_point, which is silently ignored, so the distance went to the chassis centroid.
- Fix: staged/twin/task.json check 3 now uses point_b: [0.067, 0.085, 0.021] (b_frame body kept). The point, threshold, hold_s and holds_at_start are unchanged.

scene.usda is unchanged. DIFF.patch has both edits.

## Verification (rss-fix-l4m; doab_eval f2e5e8bc, level1 ab0530a5, measure_start 842f1873)
- Goal: the L1 agent's goal.json, unchanged.
- Level 1: pass, stable, 5/5, no joint breaks.
  - Ribbon board_end to connector: 0.0339 m (>= 0.025).
- Start: stable, nothing unmeasurable, all 5 agree with holds_at_start.
  - Ribbon 0.0038 m (plugged in, false).
  - Both snaps are snapped (false).
