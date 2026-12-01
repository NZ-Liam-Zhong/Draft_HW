You are a task-rewrite helper for the frozen-1000 robotics benchmark (Isaac Sim twins of real manipulation clips). USER-APPROVED (2026-11-21): simplify every task to its CORE manipulation and grade outcomes by meaning, not by exact video replication.

READ FIRST (read-only): /tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rubric/RUBRIC_v2.md and TRIAL50.md (+ trial50.tsv as worked examples).
RUBRIC v3 = v2 plus these USER decisions (they override v2 where they differ):
- CORE = the main manipulation outcomes the instruction names: object picked & placed in a region/on a surface, put INTO a container (bag, box, tray, bin), stacked/supported, inserted/plugged/seated, rigid articulations opened/closed (lids, drawers, hinges, snaps, screws), items counted into containers.
- NOT MODELLED (never gates, never fails the scene; write a label): bag/pouch seals and zips; folding/creasing of paper, cardboard, film, cloth (erect a box, tuck or fold flaps, roll a bag, fold a strap); wrapping; wiping/cleaning effect; stamping/ink; gluing/adhesion/sticking effect. For these keep only the physical part: e.g. "put item in bag, place bag on shelf" (seal not modelled); "pack items into box" (flap fold not modelled); glue -> the part sits in its target position (bond not modelled); wipe/stamp -> tool put back/item placed at L1, the tool-on-surface contact is a PROCESS (Level 2) check.
- ALSO NOT MODELLED (same rule: keep the physical placement/insertion as CORE, label the effect): knot tying / rope wrapping tightness; elastic band tension ("tight"); tape application and peeling stickers/labels (the taped/labelled item's placement stays CORE); velcro/magnetic attachment effect; tearing, cutting, crumpling paper/film; garment/cloth folding shape and zippers on clothes; liquids and pouring liquid; inflation/air; writing/drawing/marking; electrical or powered effects (device turns on, screen/light state, charging: a plug fully inserted stays CORE, power state is not modelled; button presses are PROCESS); heating/cooling; sound.
- PILOT CORRECTIONS (coordinator, 2026-11-21): (a) a band/hair tie/rubber band AROUND an item is CORE (encircles); only its tension/tightness is not modelled. (b) A clause the instruction explicitly names ("leave the other adapters inserted", "keep X closed") is CORE even if it is preservation; unnamed preservation stays DETAIL. (c) NEVER guess prim/joint/region names: every name you write must exist in the released task.json, twin/scene.py or isaac/manifest.json of that scene (grep to confirm); if the needed name/region doesn't exist, write "NEEDS_NAME:<what>" and list the scene under human attention. (d) A scene left with no modelled CORE check is listed as NO_CORE (it may be "not ready").
- REVIEW CORRECTIONS (coordinator, after the independent pilot review): (e) a closure STATE (seated/snapped/closed) never gates alone: keep the mated-pose geometry (e.g. lid-to-mouth distance) as CORE with it; (f) a CORE check marked holds_at_start (already true at the start) is demoted to DETAIL unless it qualifies a CORE change-check on the same object; (g) exactly ONE CORE check per meaning (zone vs height vs distance for the same placement -> keep the best, others DETAIL) and ONE count per interchangeable group (never per-item names as CORE); (h) "replace X" means the old X removed is CORE too; don't add CORE checks for things the instruction doesn't name.
- Snug-container soft packing (bag into a tight carton) -> "in the carton region", not tight containment.
- DETAIL (scored, never gates): exact slots, video distances/poses, tight orientation (>25 deg tolerance is CORE only when orientation is the task), neatness/alignment/spacing, preservation of untouched objects.
- PROCESS (Level 2): counts/order/was pressed/turned/held, held-in-hand clauses, tool-contact actions.
- Tolerances by meaning (one table): upright <= 25 deg; soft body in region = centroid inside + >= 0.8 of vertices; rigid in container = whole object inside (use the existing containment measure; note where only the origin is tested); "on X" = supported, >= 50% footprint overlap; revolute closures within ~5-10 deg of closed; "next to/beside" = within ~one object width; pour/scatter tasks = >= 90% of items.
- Interchangeable items: count, don't name (if the grader can't count yet, mark NEEDS_MEASURE:count and keep a permutation-tolerant interim).
- Every outcome named in the instruction that is modelled must have a CORE check; never drop a modelled main outcome.

INPUT: a list of sids (below). For each sid read /mnt/nas/Finished_Scenes/Usable_Scenes_1278/<sid>/twin/task.json (READ-ONLY; eval packages may keep checks in doab/task_rss.json). Use ONLY measure names/args that already appear in released task.json files (grep the NAS twins to see the vocabulary); where a needed measure doesn't exist (count, side_of, apart, outside), write the check with "measure":"NEEDS_MEASURE:<name>" plus intended args.
OUTPUT (local only, never the NAS): /tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/out/<sid>/task.json in the same schema, with: success.checks = CORE checks only; "detail_checks": [...] (scored); "level2_checks_v3": [...] (PROCESS); "not_modelled": ["seal", ...] labels; "rubric": "v3"; keep instruction/notes/other keys unchanged. Append one line per scene to out/<batch>_changes.tsv: sid, n_core, n_detail, n_process, labels, core_outcomes_missing_or_unmodelled (if a modelled main outcome has no possible check), notes.
LINT each output (python, keep it light): valid JSON; every check has a measure; no named main outcome left without a CORE check unless it's in not_modelled; no CORE check that is a pure history/count-over-episode. Fix lint failures.
Be efficient: decide per scene in one pass; don't run simulations; keep commands short (laptop thermal limits). Final message: counts per category, top 10 NEEDS_MEASURE uses, scenes needing human attention (ambiguous instruction), and the output paths.

BATCH NAME: batch_05
Also run the name check described in rule (c) for every scene before finishing.
SIDS:
eval_2__111686d1be8648818100fb457f15b83f
eval_2__12f340bbabe04e90a398112a90423849
eval_2__130f839be2d4432c96344356dd9454a9
eval_2__15510f072a47473988de82a990ecdfe2
eval_2__1f6dace3620f43c8ad486ff72d380197
eval_2__20747e7463e2441aa249ae5845497259
eval_2__24d38be9555540ccb5eb4449ac88f8d4
eval_2__2cb7f38dd6954921984bd50ea4d634dc
eval_2__3061a0498fd64f19a6d00a599e086d35
eval_2__38a2496463a6417691c36a88b320e63c
eval_2__3971e1dab8104ccfb7fbefb7b90213cc
eval_2__3c9d92850b7e45cab65201c30ca4d609
eval_2__3eae1740a6454c0b88efa5e5b5f83b60
eval_2__5a5ef9599ab3463ca605f7e604177115
eval_2__6c8d260c70394812ac1a0360829ac3f6
eval_2__7e9be7dd69934eb498af30937a871fab
eval_2__95277e506a3347728a7c8247ce0b273a
eval_2__a0e137f1ec4a44a9aa780f72cfd9cfe4
eval_2__a26841e9ff224cda9ab1e2148096feb0
eval_2__b554bc29f3df4626b7aecb5ce77cd8bd
eval_2__b5b2d11faf6b470a81e448ad55eeafe6
eval_2__c1bce19b025e45d79f7c6de0636285ad
eval_2__c48cbadaa1b74a0ea0e7edd9962ff32a
eval_2__d11bcea6fda24e84860cf0df4f0cb260
eval_2__d8ea214734f446f5ae58e6f4a83ba55e
eval_2__da7caaea9ecd41d78044b0f26af36daf
eval_2__e0e17ff3fc624ef5b2e386ee1d65d7b3
eval_2__GX011078_21016b50
eval_2__GX011519_24339eb3df01
eval_3__0503896c7ddf4d278929184a8d927278
eval_3__0b4fe0affb8f4a7bb13abecafc504e14
eval_3__24deb4ff429c4aeba701caa74384b066
eval_3__31d3f40a1d4f4e37be6beb4a2c0afc10
eval_3__370940e69a9d4677a5235f4c1b6284ba
eval_3__3c09373bb1a54948afefa278a240e625
eval_3__3cef4a9fbb17405b915a1849a462bb6f
eval_3__473b291252b54d2ab5af54f702d56deb
eval_3__47eeb8c3449843e4b2531017a90a9985
eval_3__4819a67484d64057b0c96feef3dfb86c
eval_3__5cf4ad716e294974927ab964bb589ccc
eval_3__616d7b1149284c128ceb10eec127b000
eval_3__662fb48387a44766bf42ca7018cf382c
eval_3__68efc7fc2e8445918da3561614076a4b
eval_3__71bab2eeef824d8699f9ace374a23e2f
eval_3__8008014b3ca644c490e7201736e1f5b8
eval_3__86fc32c28fd44d1f907e23f063835fc9
eval_3__e13b1c964b7f45508964a0978eb7102d
eval_3__GX011070_e78fc0e1
eval_3__GX011574_5ebbae78be99
eval_4__07fba252ada945b8bdc406e6baaeb4d8
eval_4__1e6e342c37f84ad78dd43d06a4c76fa0
eval_4__56453280386540de83c5764a52fc36da
eval_4__59e0c36bd6e74323b53a47de65138f4d
eval_4__89afb4de37364542a88c76861db26ec0
eval_4__8cf003fed65f4636b40aa9dde84d442e
eval_4__91d6e5c25e3d473eabb187c718c66d6c
eval_4__9278849d2dde4d52aa23a4f9182ea22e
eval_4__94953c2b91984f08b7bbb207d0f01002
eval_4__9851c38fe5924c25a2621bc65d8163f4
eval_4__a23be7aca112416095b1836c287789b2
eval_4__a5586b51c2fe41ad8962f7042e333049
eval_4__a71bc6cef1994dbdad50e0fecf4a48ac
eval_4__a863107e50d54a5a8e1f4d0930251a33
eval_4__a9d3f25194694c9297c12598a0ab6121
eval_4__b73f83e11ee34a868a18b45878cad419
eval_4__bbd1e0eb94ea4e59b30ba8752a8935b4
eval_4__c25cd64259494b4b82eede776d2de2e4
eval_4__c4e8974c48724cd9aaa983db0829c8d1
eval_4__e17f906fdb374a94a84498b7c8b6d92c
eval_4__e435986aead34191a0d732f735dc4512
eval_4__e4dad15c03a94b4dba6c69d5c7822163
eval_4__e67ead49ffff463787767051352723a4
eval_4__e73fae621cb449ff99fb1947a2283173
eval_4__fafbd0f1331b4627aaadfab836b2a12f
eval_4__raw_343c4d385157
eval_4__raw_830e9248a4ce
eval_4__raw_b8f1b53fb677
eval_4__raw_f0c1993ffae2
eval (removed from NAS)__0ebed0ea016d4819a9b14222c9d2e3db
holoassist__R150-02Sep-Graphicscard
holoassist__R205-11Nov-CircuitBreaker
holoassist__z028-june-22-22-gladom_assemble
holoassist__z095-july-11-22-marius_assemble
holoassist__z113-aug-03-22-marius_disassemble
holoassist__z140-aug-16-22-gladom_disassemble
openaoe__raw_019fd4ae-bfd0-46da-966a-19204b7884c5_seg_1__t0065
openaoe__raw_019fd4ba-5ea2-4695-b363-b5a0fc9f062a_seg_1
openaoe__raw_019fd4d8-3335-4737-93cf-1c722ffff770_seg_4
openaoe__raw_019fd4de-f012-4932-9118-43b18e95d500_seg_1__t0068
openaoe__raw_019fd4e4-0d89-4658-81b8-a3c4dfcf9672_seg_1__t0123
openaoe__raw_019fd4f6-25db-422b-85d3-6c34d2ccd4ef_seg_1
openaoe__raw_019fd4ff-99e2-45a7-91b2-14f80e6c9b96_seg_4
openaoe__raw_019fd519-9819-43e3-a723-4566049234fe_seg_1__t0000
openaoe__raw_019fd519-9819-43e3-a723-4566049234fe_seg_1__t0259
openaoe__raw_019fd53a-5235-492d-8398-cc28b812f650_seg_1
openaoe__raw_019fd53a-7188-42a5-b58d-d98a5f08594b_seg_1__t0201
openaoe__raw_019fd53b-beff-4ee2-9df7-140a01e61587_seg_5__t0000
openaoe__raw_019fd53b-beff-4ee2-9df7-140a01e61587_seg_5__t0043
openaoe__raw_019fd53e-b2d7-4ccf-8b9e-db8548486bac_seg_1
openaoe__raw_019fd53f-e168-4f2d-988e-d864ce8af2c8_seg_1__t0000
openaoe__raw_019fd53f-e168-4f2d-988e-d864ce8af2c8_seg_1__t0201
openaoe__raw_019fd540-518d-481e-8e98-8b69ceb4f2d6_seg_1__t0000
