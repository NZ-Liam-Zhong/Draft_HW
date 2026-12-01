# eval_1__9eb78310ca064d6c88d4f3e7d67cc07a: fixer4g, 2026-11-13 (CHECK DEFECT from the 20:47Z L1 rerun)

Task: sweep the tissue into the dustpan and put the broom on the countertop (pick up the hand broom from the dustpan, sweep, put it on the countertop).

## Defect 1: the tissue checks measured the render mesh
Inside(crumpled_tissue, dustpan) and OnTop(crumpled_tissue, countertop) had args.a = /World/asset_0000/authored/base_link/softbody_mesh, the RENDER mesh.
The evaluator read its authored xform origin (rigid_origin), which physics never moves, so a real rollout could never make Inside true.
Fix: args.a -> /World/asset_0000/authored/base_link (the deformable body, measured as deformable_points). doab_info deformable_subjects is updated the same way.

## Defect 2: the OnTop(hand_broom, countertop) lower bound (minor tweak, recorded)
The lower bound 0.9245 (world z of the origin) came from the authored pose, which has the broom lying ON THE DUSTPAN.
The L1 agent's probe dropped the broom alone on the counter from 5 orientations. Every one came to rest flat with the origin at 0.9102-0.9123, the lowest point on the counter top at 0.900.
Change: containment z_range lower 0.042 -> 0.0255 (frame origin 0.8825, so world 0.908), and height >= 0.9245 -> 0.908.
The upper bound 0.173, the xy box and the hold are unchanged.

## Verification (l4m, evaluator doab_eval f2e5e8bc)
- goal_used.json = the L1 agent's goal (tissue in the pan; broom at its settled flat rest on the counter).
- Level 1: 7/7 pass, stable. Tissue Inside 0.932 (deformable_points), OnTop tissue 1.0, broom height 0.9102.
- measure_start: agrees with holds_at_start, stable.
