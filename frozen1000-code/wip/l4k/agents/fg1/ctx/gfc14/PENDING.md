# fc14daef __tri3: NOT ACCEPTED (pending goal + evaluator), staged as input for the goal owner
- staged_twin/task.json 2d8d2a76 (src 08c96050): 20 of 30 checks respelled, meaning unchanged:
  * "mailer i in bin": a_component i -> particle_set "mailer_0i"
  * fold i: a_set "mailer_0i/top/lip_tip_row", b_set "mailer_0i/top/fold_landing_row", reduction centroid_distance
  * 10 "craft_i in mailers pocket i" checks UNCHANGED (need containment b_set on bag containers; routed to tri1 by coordinator 12:25Z)
- Needs the film export with per-pocket sets (verify_test bundle, scene.usda dc981a16).
- Measurability: pool job tri3_ms_6a1a0f (live level1 91b54a6f, doab_eval 3bd43550): all 20 measure; start stable, holds_at_start=false agrees.
- No goal passes yet (prior goal moves the whole shell). Per-pocket goal -> fg1 (coordinator 12:25Z). Then: craft checks respelled with b_set,
  L1 pass on the kit bundle, ACCEPTED, and publish via kit v3 with BASE = this dir.
