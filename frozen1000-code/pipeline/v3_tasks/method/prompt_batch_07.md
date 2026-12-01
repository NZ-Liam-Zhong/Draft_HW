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

BATCH NAME: batch_07
Also run the name check described in rule (c) for every scene before finishing.
SIDS:
openaoe__raw_019fe0df-be8a-411a-8aa7-429f12ce5295_seg_2__t0080
openaoe__raw_019fe10f-3701-4b8e-9164-23bcf73d80d3_seg_2
openaoe__raw_019fe12e-2bd4-44aa-a927-bd1cd995f4f2_seg_3__t0000
openaoe__raw_019fe130-c77b-4567-8909-afb4235f445c_seg_1__t0000
openaoe__raw_019fe154-bbc5-46de-b651-eecdc5d42a56_seg_1__t0000
openaoe__raw_019fe154-bbc5-46de-b651-eecdc5d42a56_seg_1__t0163
openaoe__raw_019fe15a-6822-4e9c-91f4-b33cc80d9502_seg_2
openaoe__raw_019fe16c-3198-4636-9252-fb969e692a2f_seg_1__t0000
openaoe__raw_019fe16c-3198-4636-9252-fb969e692a2f_seg_1__t0128
openaoe__raw_019fe16c-3198-4636-9252-fb969e692a2f_seg_1__t0239
openaoe__raw_019fe16f-fc31-4c5b-9166-e8293142b818_seg_1__t0063
openaoe__raw_019fe1e1-dfd2-432c-a17a-8f0ce8e25bf0_seg_1__t0131
openaoe__raw_019fe1e9-aad3-4537-bf14-c07a4de83ce6_seg_3__t0239
openaoe__raw_019fe1eb-aad4-4acd-8507-d0d1cceace02_seg_1__t0076
openaoe__raw_019fe1f5-9ff8-4437-81b2-3a3592e656a1_seg_1__t0152
openaoe__raw_019fe40d-6abf-470f-9157-3fa092d7f5a7_seg_1__t0020
openaoe__raw_019fe473-d6cf-476e-9a4b-219e7cf5eae3_seg_1__t0000
openaoe__raw_019fe477-8f08-41a0-a34e-6ecc721606b1_seg_2__t0068
openaoe__raw_019fe4c6-f981-43d0-bc25-d8c393b22ac6_seg_2__t0126
openaoe__raw_019fe4c8-432c-42ce-a45e-5b41939c87fa_seg_1__t0056
openaoe__raw_019fe4c9-9165-4f13-8e46-8452a71e9304_seg_2
openaoe__raw_019fe4da-4e0a-4200-992d-dc9ae8596b58_seg_1__t0000
openaoe__raw_019fe58c-abbb-4d06-b7e2-cf0022b520be_seg_1__t0173
openaoe__raw_019fe5b7-c6c8-4c55-8432-31958e37b003_seg_3__t0251
openaoe__raw_019fe5d1-c366-4b87-aa55-d5da26ff3aaf_seg_3__t0101
openaoe__raw_019fe5d1-c366-4b87-aa55-d5da26ff3aaf_seg_5__t0135
openaoe__raw_019fe5e8-fa54-454d-ba74-57a2abc9416e_seg_1__t0043
openaoe__raw_019fe5ee-1d67-4042-b261-b7e95e602fbf_seg_1__t0000
openaoe__raw_019fe623-d943-46fb-a7d9-03f844250c54_seg_1__t0058
openaoe__raw_019fe629-d25d-47b9-8360-29b9b658bca0_seg_3__t0090
openaoe__raw_019fe62f-5fbe-47e0-ab05-fd5d2c6e9757_seg_3__t0211
openaoe__raw_019fe630-6b8f-4f50-85ba-1cefebc29c6e_seg_6
openaoe__raw_019fe632-3398-43bd-8ac4-cd3281a175ca_seg_1__t0265
openaoe__raw_019fe636-c201-4815-95a5-f7261ebc3822_seg_1__t0000
openaoe__raw_019fe645-d16f-4ac2-94c4-f642d8ce82c2_seg_3
openaoe__raw_019fe646-8f20-4b37-b52b-7835375a7e69_seg_1__t0103
openaoe__raw_019fe684-846b-4ff7-ace7-09cf1a566df8_seg_1__t0000
openaoe__raw_019fe6a7-d7c9-4d76-9a4d-8c17f5c954e5_seg_4
openaoe__raw_019fe6ae-32d1-43a2-b501-890a50c042d8_seg_1__t0000
openaoe__raw_019fe6be-88bb-48d2-a311-6e4a7cf398e1_seg_2__t0063
openaoe__raw_019fe6d1-267d-4924-98f7-cf9ceabd5d42_seg_1__t0038
openaoe__raw_019fe6f9-d193-4ccc-bbfc-f7e9b0e94c17_seg_1__t0142
openaoe__raw_019fe71c-3f9c-401f-9d1d-a0f5d75daec6_seg_2__t0270
openaoe__raw_019fe71c-3f9c-401f-9d1d-a0f5d75daec6_seg_3__t0000
openaoe__raw_019fe71c-3f9c-401f-9d1d-a0f5d75daec6_seg_4__t0180
openaoe__raw_019fe71c-d6fc-4148-98ae-1f582975c3eb_seg_1__t0021
openaoe__raw_019fe71c-d6fc-4148-98ae-1f582975c3eb_seg_1__t0248
openaoe__raw_019fe7c2-8bf2-4bdc-b94a-a6715e167dee_seg_3__t0126
openaoe__raw_019fe9a6-5e36-490f-b0b1-2eea81a1b272_seg_1__t0208
openaoe__raw_019fe9bc-1671-4df9-a886-3c6ac98f3bf5_seg_3
openaoe__raw_019fe9be-e888-441d-9d6e-f2a27ec3f194_seg_1__t0143
openaoe__raw_019fe9be-e888-441d-9d6e-f2a27ec3f194_seg_1__t0212
openaoe__raw_019fe9be-e888-441d-9d6e-f2a27ec3f194_seg_2__t0022
openaoe__raw_019fe9be-e888-441d-9d6e-f2a27ec3f194_seg_2__t0054
openaoe__raw_019fe9be-e888-441d-9d6e-f2a27ec3f194_seg_2__t0155
openaoe__raw_019fea0b-93d7-4d59-9171-d177b67c5ade_seg_4__t0185
openaoe__raw_019fea0b-93d7-4d59-9171-d177b67c5ade_seg_4__t0223
openaoe__raw_019fea0f-16ba-4658-a3ae-fef1ceec8ad4_seg_1__t0000
openaoe__raw_019fea16-aed6-4300-87e0-17273eb21e90_seg_2__t0123
openaoe__raw_019fea1c-16b7-4ad1-b3ca-f66d73b84b2f_seg_1__t0123
openaoe__raw_019fea39-f27b-4e57-a965-642e08f564b6_seg_1
openaoe__raw_019fea63-a9c1-4026-9760-d1accc9d462d_seg_1__t0128
openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156
openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0227
openaoe__raw_019fea90-3da7-4172-8ff6-2c97623cf894_seg_5
openaoe__raw_019fead8-fe07-4064-a249-b0464fe382aa_seg_1
openaoe__raw_019feaef-465f-42ff-8b1b-371448bbfca0_seg_6
openaoe__raw_019feaf4-bd3d-4019-94d4-2227bee837df_seg_1__t0150
openaoe__raw_019feaf6-1605-4e95-830a-799ed571099d_seg_2
openaoe__raw_019feb3d-8219-429e-81c3-dfb7c8174803_seg_2__t0023
openaoe__raw_019feb3f-1626-4896-9178-b37c1aae753a_seg_1__t0036
openaoe__raw_019feb40-b05d-4994-8319-5c61b94b0951_seg_1__t0189
