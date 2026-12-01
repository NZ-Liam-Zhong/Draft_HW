# eval_2__20747e7463e2441aa249ae5845497259 -- fixer4b, 2026-11-13

## Decision
user decision 2026-11-13, option (a), for this scene only. A box counts as Inside the white basket if it is within
the basket walls, from the floor up to the rim, and rests on the floor OR on the basket contents (basket_existing_boxes
or other target boxes). Reason: 7 static existing boxes cover most of the basket floor. Only about 4 of the 8 boxes
fit on the floor (packing proof in ref/doability/DOABILITY_L1.md: 0.43 m free vs 0.63 m needed). All 8 fit inside
the basket when stacked.

## Edit (scene-local, staged/doab/task_rss.json; the original is kept as task_rss.json.orig)
- The 8 converted Inside(box_k, white_basket) containment checks: the z_range upper bound moves from the floor-only
  band (converter: surf - frame_z + rest_hi + 0.01) to the rim: rim - frame_z - flat-rest origin height. That puts a
  flat-lying box's top no higher than the 0.740 rim. The lower bound (floor) and the xy_ranges (walls, shrunk by the
  box half size) are unchanged.
  box_1 [-0.136,-0.0693]->[-0.136,0.146], box_2 ->0.1432, box_3 ->0.1438, box_4 ->0.146, box_5 ->0.135,
  box_6 ->0.1392, box_7 ->0.1459, box_8 ->0.146. Each check carries a fix_note.
- The native and global Inside rules and the converter are NOT changed.
- Support part ("resting on the floor or on the contents"): doab_eval's rigid containment tests the origin only, so it
  cannot express this. I asked the evaluator (a61367a9b91a95434) for a per-check containment option, off by default:
  "support": "floor_or_contents". Once it is deployed, add it to the 8 checks and re-verify. No release before then.

## Verification (l4m; doab_eval f2e5e8bc, level1 ab0530a5, measure_start 842f1873)
- Goal: the L1 agent's stable all-8 goal (ref/doability/goal.json = staged/doab/goal_l1agent.json), unchanged.
- Level 1: pass, stable, 8/8, nothing moved > 20 mm. Where the boxes rest: box_2 on existing box A, box_4 and box_7
  on layer-2 boxes F and G, box_5 on box E, and box_1/3/6/8 on the floor.
- Start: stable, nothing unmeasurable. All 8 checks read 0 at start (the boxes are in the blue crate; no
  holds_at_start is annotated).
