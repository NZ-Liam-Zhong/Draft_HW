# fixer4h state (2026-11-14 ~00:40Z), machine rss-fix-l4m (asia-southeast1-c). Successor: read this, then ../fx4g/STATE_4g.md.

## Tools
- Scratchpad fx4h/: claim4h.py, st4h.py, resolve4h.py, reclaim4h.py.
- On l4m ~/rss/fixes/fx4h/:
  - fin4h.sh (= fin4g with agent fixer4h; needs src/ and staged/, VERIFY.json, FIX.md, DIFF.patch, goal_used.json)
  - isaac_pack_b911.py: the deployed fold packer b9116092 (copied from l4g fixes1c; has fold_after_pack).
  - isaac_pack_4h.py (e41c9475) = b911 plus two changes:
    - a richer tent-clearance error message
    - cfg "centre_items": [bags], which always centres the item block in the bag
    - NOT regression-tested and NOT deployed; for fb51 only.
- Isaac lock: ~/rss/fixes/fx4f/isaac.lock, shared with fixer1y (a75190ce5991cab33). watchJ has fired (WATCHJ_DONE 23:43Z).
- Every fixer4g row (15) was re-claimed as fixer4h. Also claimed: fb51a9f7, GX011216, 019fee26, 162253, 20747e74, raw_830e9248a4ce.

## Done
- 019fee26 and 162253: staged ACCEPTED (no edit; Release K evaluator fixes; L1 7/7 and 12/12 stable, start agrees). Release agent told.
- GX011216: the K start agrees. VERIFY PASS and ACCEPTED (old files in _superseded_1113/). Release agent told.
- raw_830e9248a4ce: the released package already contains doab/goal_fixer2.json (a2dc0c35). On K it gives L1 23/23 stable and start agrees.
  - Evidence: fixes_staged/raw_830e9248a4ce/results_releaseK/. Evaluator told. Status rescore_pending.

## Waiting
- 20747e74: the K support option gave false negatives on 4 boxes. Evaluator a61367a9 fixed this in Release L (doab_eval 8590f82a).
  - Rerun postJ's 20747 L1/start when the evaluator sends the deployed L md5:
    - l4m ~/rss/fixes/eval_2__20747e7463e2441aa249ae5845497259
    - goal staged/doab/goal_l1agent.json
  - Then build VERIFY, stage with stage_eval4g.sh, and tell release agent a9a5d1626ca41b2b5.
- 898c69ae: DIAGNOSED as a scene/export defect, not a goal problem. Status row scene_defect.
  - The soft-packet pile is not at rest in Isaac: at start, packaged_13/16/19 move at 0.05-0.07 m/s.
  - Under the stack, the +x column collapses by 30-75 mm.
  - Cause (per film agent): soft_overlap_inset with restOffset 25 um on volume tets. This is in the shared exporter, owner fixer1e.
  - fixer1e has no time left and asks the coordinator to schedule it (rebuild-and-compare rule).
  - A table or bin goal isn't allowed: the checks require pile_top z >= 0.925.

## In progress: fb51a9f7 (l4m ~/rss/fixes/egoinfinity__fb51a9f7eedf4d93a69f933dcc7d5662)
- Inputs: staged/isaac = re-export (md5 1e9d6d2b); staged/twin = ~/rss/film_reexport/src/<sid>/twin (scene.py sha 98edf8df); goal_in.json = src goal.json.
- Bags are two-layer: 819 points (top 459 with a 2-row lip, bottom 360). flap_tip = 442..458 and closed_end = 0..16.
- With the flap open, tip to closed end is 0.33 m. Folding the 25 mm lip 180 deg over the mouth gives about 0.285 m, under the 0.30 m limit.
- Run with `PK=isaac_pack_4h.py flock isaac.lock bash pack4h.sh packN`.
- pack_cfg.json:
  - fold_after_pack for bag_1..5 (tip_points 442..458, offset 3 mm, settle 1.5 s)
  - box pitch 31 mm, so boxes in a bag no longer stack on each other
  - clear_m 3.2 mm, centre_items for all bags, robust_normal true
- The original goal's box layer heights and the stack are unchanged.
- History:
  - pack1-2: the bag_2 tent was 81 mm, fixed by the pitch.
  - pack3: bag_1 at 2.12 vs 2.2 mm, fixed by clear_m.
  - pack4-5: bag_3 at 1.2-1.5 mm clear.
  - pack6 (robust_normal): bag_3 at -1.28 mm, worst box_14.
- Blocker: bag_3 (and maybe bag_4/5) has a creased rest shape. The layer split gives top 284 vs bottom 411 points and 124 seam/other, so part of the top film isn't tented over the boxes.
- Next:
  - Drop robust_normal; it made bag_3 worse.
  - Inspect which bag_3 top points sit inside box_13/14.
  - Likely fix: classify the layers by the rest mesh topology (top index set from the lip rows / twin EntityBag.top) instead of the height split. That is a packer change, so ask the coordinator before treating it as tooling.
  - Then check the fold: no stretch after the fold, tip-to-closed-end <= 0.30, gate, L1.
  - Then stage with fin4h.sh. The scene is unchanged; upload the bag npys next to goal_used.json.

## Remaining families
- Untouched: 9e408b4b, GX011063, 019fe5d1 (awaiting release), GX011131/019fda41/019ff662 (re-score pending), and the hands-off rows.
