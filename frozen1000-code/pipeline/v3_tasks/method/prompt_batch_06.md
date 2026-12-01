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

BATCH NAME: batch_06
Also run the name check described in rule (c) for every scene before finishing.
SIDS:
openaoe__raw_019fd540-518d-481e-8e98-8b69ceb4f2d6_seg_1__t0211
openaoe__raw_019fd540-518d-481e-8e98-8b69ceb4f2d6_seg_1__t0261
openaoe__raw_019fd55c-05f0-4447-9d8f-6bd5c9a4c041_seg_2__t0000
openaoe__raw_019fd599-07a4-4944-8603-ed3ca8c640af_seg_1__t0021
openaoe__raw_019fd599-07a4-4944-8603-ed3ca8c640af_seg_3__t0076
openaoe__raw_019fd5b1-d047-4cb1-8ab7-539b5f27d7f9_seg_2__t0265
openaoe__raw_019fd5b1-d047-4cb1-8ab7-539b5f27d7f9_seg_3__t0171
openaoe__raw_019fd5ca-ad84-4aca-9e7f-9a88ceb0d69c_seg_2
openaoe__raw_019fd5ca-ec8b-437d-9325-0973e1db48fc_seg_1__t0110
openaoe__raw_019fd5f2-0c31-4068-af68-4c0b299ff192_seg_1__t0249
openaoe__raw_019fd5fb-cffa-4e2e-a481-a229fc4acaaf_seg_1__t0083
openaoe__raw_019fd608-9b20-4cec-8d24-fb8eb8ff32f7_seg_1__t0000
openaoe__raw_019fd615-b90f-4830-847f-5ef3fd976a7c_seg_1__t0192
openaoe__raw_019fd643-290f-4c19-9c71-f4a3b9123e03_seg_3__t0000
openaoe__raw_019fd648-7114-4b7c-acfb-eb68d9aa99e0_seg_2__t0070
openaoe__raw_019fd64b-94bc-4632-ab41-8e89089c5e5d_seg_5
openaoe__raw_019fd64b-b663-4fe7-9518-b27f7112fb46_seg_3__t0172
openaoe__raw_019fd64d-bc79-4452-84d7-66d93bf6d379_seg_4
openaoe__raw_019fd66d-a926-4201-84a7-89495df0466b_seg_1__t0248
openaoe__raw_019fd698-bdf7-4fcd-85e1-df3fc2f4b7bf_seg_1__t0000
openaoe__raw_019fd698-bdf7-4fcd-85e1-df3fc2f4b7bf_seg_3__t0139
openaoe__raw_019fd698-bdf7-4fcd-85e1-df3fc2f4b7bf_seg_3__t0275
openaoe__raw_019fd6be-f4e2-43f6-a215-82a189196bc9_seg_1__t0000
openaoe__raw_019fd6c0-66ed-4c1c-814d-d8cfac6b172c_seg_1__t0249
openaoe__raw_019fd6ca-b967-4b49-90c8-bbd4fea57eb0_seg_1__t0023
openaoe__raw_019fd6d4-779d-4347-8ec0-410a9b04e99a_seg_1__t0000
openaoe__raw_019fd6d4-779d-4347-8ec0-410a9b04e99a_seg_1__t0118
openaoe__raw_019fd74e-dbed-4cbf-aeae-bcd07b9e5289_seg_2__t0000
openaoe__raw_019fd754-7b1e-4095-8904-234dfba0150c_seg_2
openaoe__raw_019fd771-5bae-414a-9a53-2ee3bcf0e3b1_seg_3__t0257
openaoe__raw_019fd7bc-da9c-4297-90b7-633625326660_seg_9
openaoe__raw_019fd7c0-c647-42f6-bc8c-c9d4fe96fc6c_seg_12__t0198
openaoe__raw_019fd7c9-e492-4587-9ce8-6a26a6950494_seg_1__t0139
openaoe__raw_019fd7e5-a153-4587-a750-a9101473ce15_seg_1__t0227
openaoe__raw_019fd7e6-3e68-43ec-a5e7-494272a03591_seg_3__t0088
openaoe__raw_019fd9b5-c183-4da9-849d-b200dca44619_seg_2
openaoe__raw_019fd9ec-2e3d-472f-bfa3-9a774c34e41e_seg_1__t0026
openaoe__raw_019fd9ec-2e3d-472f-bfa3-9a774c34e41e_seg_1__t0052
openaoe__raw_019fd9ec-2e3d-472f-bfa3-9a774c34e41e_seg_1__t0073
openaoe__raw_019fd9ec-2e3d-472f-bfa3-9a774c34e41e_seg_2__t0000
openaoe__raw_019fd9ec-2e3d-472f-bfa3-9a774c34e41e_seg_2__t0232
openaoe__raw_019fda26-718f-4642-81ec-5efa0131bc18_seg_1__t0270
openaoe__raw_019fda41-f89e-4750-ba87-3a523551ade6_seg_1__t0109
openaoe__raw_019fda41-f89e-4750-ba87-3a523551ade6_seg_1__t0135
openaoe__raw_019fda41-f89e-4750-ba87-3a523551ade6_seg_1__t0278
openaoe__raw_019fda41-f89e-4750-ba87-3a523551ade6_seg_4__t0032
openaoe__raw_019fda41-f89e-4750-ba87-3a523551ade6_seg_4__t0171
openaoe__raw_019fda8f-db67-4093-b825-4af772824dcf_seg_1__t0046
openaoe__raw_019fdb5a-4ad1-41d5-a65a-c90d0cf7ba58_seg_1__t0000
openaoe__raw_019fdb94-c07b-4d0d-95c1-930688799a8a_seg_1__t0088
openaoe__raw_019fdba4-391b-42fd-8862-c0e5290eee93_seg_1__t0171
openaoe__raw_019fdbba-ccb3-4abe-8fe6-b8a168d926c0_seg_7
openaoe__raw_019fdbbf-62a1-47a6-8889-36e4b3a95cfd_seg_4
openaoe__raw_019fdbd0-1052-4d41-b956-89b9d005d93a_seg_1__t0000
openaoe__raw_019fdc16-18c6-42e1-b9b0-2b91bb0e6a1a_seg_1__t0000
openaoe__raw_019fdc42-9e64-44d2-94c2-927a536abbdf_seg_1__t0149
openaoe__raw_019fdc6e-73cb-4c38-b4fc-b0f2359e049f_seg_2
openaoe__raw_019fdcba-6624-46b2-8787-b1fc96c6949d_seg_2
openaoe__raw_019fdeed-dc57-4d19-94d7-5a58184cfac5_seg_1__t0070
openaoe__raw_019fdf12-c823-4c65-bef3-487c2e60811d_seg_1__t0000
openaoe__raw_019fdf18-c638-4225-8ccd-6bad76892316_seg_1__t0000
openaoe__raw_019fdf1a-7631-4a12-8a86-2d08eb5f760b_seg_2
openaoe__raw_019fdf1e-90aa-41c4-9583-5d83ac4de027_seg_7
openaoe__raw_019fdf3a-798c-43cd-af9f-b24beb165c48_seg_4
openaoe__raw_019fdf5e-d7aa-4c20-aa0b-25eb43eeff4c_seg_5__t0248
openaoe__raw_019fdf5e-d7aa-4c20-aa0b-25eb43eeff4c_seg_7__t0139
openaoe__raw_019fe023-ab29-4666-95a6-1bf377c0252a_seg_6
openaoe__raw_019fe02f-ceee-4973-88cf-f0630d3d54bd_seg_1__t0091
openaoe__raw_019fe035-fbe5-43ca-9258-77f2d421f63e_seg_2
openaoe__raw_019fe069-e470-4eec-b33a-12078a90599b_seg_1__t0000
openaoe__raw_019fe069-e470-4eec-b33a-12078a90599b_seg_2__t0101
openaoe__raw_019fe07a-0056-4e19-9f87-2d690a283421_seg_4
