
## Addendum, fixer6b 2026-11-14 (staging after Release L/M)
- The per-check containment option `"support": "floor_or_contents"` (user decision 2026-11-13) is implemented in the evaluator. Release K had false negatives on 4 boxes; those were fixed in Release L. It is now live in Release M (doab_eval 9187b244, level1 242f62f7). staged/doab/task_rss.json carries it on all 8 Inside checks, together with the rim z_range edit above.
- Verification on Release M (l4m, under isaac.lock; the L1 agent's goal unchanged):
  - L1 x2 PASS, stable, 8/8. Each box rests on a support body: the basket floor collider or another box.
  - Start: stable; all 8 read 0.0 (the boxes are in the blue crate). holds_at_start is not annotated, so they are unjudged; 0.0 is consistent with not done.
- scene.usda is unchanged (6a488aa4 = shipped). Changed file: doab/task_rss.json only.
