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

BATCH NAME: batch_08
Also run the name check described in rule (c) for every scene before finishing.
SIDS:
openaoe__raw_019feb40-b05d-4994-8319-5c61b94b0951_seg_4__t0246
openaoe__raw_019feb41-7f9d-48b6-896a-2daf4def8f6d_seg_1__t0024
openaoe__raw_019feb62-3c99-4f77-93b6-f7fca11758fb_seg_1__t0223
openaoe__raw_019feb7b-3206-4b83-9ebc-d8a9a78ecc54_seg_1__t0000
openaoe__raw_019feb89-d520-45e1-a719-91aa7f107c80_seg_2
openaoe__raw_019feb95-354e-4a98-94d3-a0ebcebf02b2_seg_1__t0000
openaoe__raw_019feb95-354e-4a98-94d3-a0ebcebf02b2_seg_1__t0275
openaoe__raw_019feba0-a2e2-445b-8fc2-64652d3e741d_seg_1__t0000
openaoe__raw_019febd1-c748-4592-a018-c79834459015_seg_1__t0120
openaoe__raw_019febdc-61ec-4ecf-9277-411b8da4f26b_seg_1__t0066
openaoe__raw_019febea-0bcf-4eaf-843b-cf4ce3d08b1a_seg_3__t0249
openaoe__raw_019febea-0bcf-4eaf-843b-cf4ce3d08b1a_seg_4__t0161
openaoe__raw_019febea-0bcf-4eaf-843b-cf4ce3d08b1a_seg_4__t0257
openaoe__raw_019febf0-86f9-4d80-b128-f85fb846a77f_seg_1__t0000
openaoe__raw_019febfe-f703-479e-bfac-636bb03011bd_seg_1__t0040
openaoe__raw_019fec35-74bc-4c9a-a1f0-0b5bb20bc7af_seg_1__t0026
openaoe__raw_019fec67-113d-4fab-a7fd-7bd767947f38_seg_2
openaoe__raw_019fedf9-3bfd-436c-a37e-dfb817c56514_seg_1__t0138
openaoe__raw_019fee26-b847-4419-93aa-bc1a5e030cc4_seg_1__t0138
openaoe__raw_019fee4a-12f2-4d29-a750-6c82ce01452b_seg_3__t0102
openaoe__raw_019fee96-0201-49b8-93d4-b7bcfc501094_seg_1__t0000
openaoe__raw_019feeb8-5ac4-4bd5-bd56-128096b1d31c_seg_4
openaoe__raw_019feeb8-bb5f-461d-9e37-d5142da6923a_seg_1__t0235
openaoe__raw_019feec3-201a-4ef7-b6fb-f8192b6dc651_seg_1__t0126
openaoe__raw_019feec8-cc33-4464-8b42-cce3a980aa43_seg_1__t0000
openaoe__raw_019feecb-6b0c-4c30-9fa2-79940c3558a4_seg_1__t0040
openaoe__raw_019fef06-267f-4b2f-a6c4-c2a39ea4997a_seg_3__t0187
openaoe__raw_019fef0d-bedf-4907-b40c-414fa80a15c6_seg_3__t0098
openaoe__raw_019fef18-e4f2-4598-8360-333686684785_seg_2__t0000
openaoe__raw_019fef5a-63a8-4406-bf7d-ed678536cfdc_seg_2
openaoe__raw_019fef8b-aa74-467d-82a3-f8ef4564cda9_seg_1__t0000
openaoe__raw_019fefaf-fce5-4be5-991c-0d494d8c75c7_seg_1__t0218
openaoe__raw_019fefc5-5dda-404d-a20b-67d8aa09641b_seg_1__t0216
openaoe__raw_019fefc8-a6cb-4a80-bd3f-ff6db0578248_seg_4__t0275
openaoe__raw_019fefd2-3fb6-4d1e-a173-cd4b9bd8b9d9_seg_4
openaoe__raw_019feff3-e9ad-4595-8062-cb480d4f91c5_seg_2__t0000
openaoe__raw_019feff3-e9ad-4595-8062-cb480d4f91c5_seg_2__t0027
openaoe__raw_019feff3-e9ad-4595-8062-cb480d4f91c5_seg_2__t0048
openaoe__raw_019feff9-20e7-48d6-ab75-6932fa6c0992_seg_3
openaoe__raw_019ff012-a21b-4040-a6d5-ac498a14563e_seg_4__t0130
openaoe__raw_019ff01d-f0a2-4533-8377-d5cc0f798894_seg_1__t0261
openaoe__raw_019ff022-d2b1-4690-a723-9651104fdd56_seg_1__t0000
openaoe__raw_019ff02d-de17-4be1-9cdf-b7dc0eaf14af_seg_2__t0134
openaoe__raw_019ff049-c47d-4921-b552-d593157a360b_seg_2__t0095
openaoe__raw_019ff06c-4fc7-4a25-8e81-12642089026c_seg_3__t0000
openaoe__raw_019ff06f-5c70-4715-b42f-20f31d4dfb4a_seg_2__t0029
openaoe__raw_019ff06f-5c70-4715-b42f-20f31d4dfb4a_seg_2__t0160
openaoe__raw_019ff06f-5c70-4715-b42f-20f31d4dfb4a_seg_3__t0000
openaoe__raw_019ff06f-5c70-4715-b42f-20f31d4dfb4a_seg_3__t0221
openaoe__raw_019ff073-32ae-426d-81d2-a732752327e3_seg_1__t0052
openaoe__raw_019ff07c-07ae-4300-b79f-0f9f7b5c4207_seg_1__t0248
openaoe__raw_019ff09e-785b-4c15-865a-55333ba0b662_seg_3__t0075
openaoe__raw_019ff0a1-0191-4960-8e8d-29381038835a_seg_1__t0065
openaoe__raw_019ff0a1-d518-4f14-9aea-ec79f79e41c9_seg_1__t0193
openaoe__raw_019ff0a1-d518-4f14-9aea-ec79f79e41c9_seg_1__t0257
openaoe__raw_019ff119-ec93-4b6c-8241-97a0d5e4b8e7_seg_1
openaoe__raw_019ff122-b314-4e54-9e71-e3818f6659e0_seg_1__t0000
openaoe__raw_019ff123-c45d-44a9-96bd-2ad714aad6eb_seg_3__t0163
openaoe__raw_019ff185-3656-4f8a-984e-3c1a16f347f4_seg_1__t0000
openaoe__raw_019ff185-3656-4f8a-984e-3c1a16f347f4_seg_1__t0077
openaoe__raw_019ff200-9d7a-46e8-a561-9bfdc9c5be62_seg_2__t0000
openaoe__raw_019ff200-9d7a-46e8-a561-9bfdc9c5be62_seg_3__t0000
openaoe__raw_019ff200-9d7a-46e8-a561-9bfdc9c5be62_seg_5__t0125
openaoe__raw_019ff24d-ea1e-4aa2-a9cb-39ed3cbd01eb_seg_18
openaoe__raw_019ff39f-d699-4ded-93ef-5abe8925c213_seg_1
openaoe__raw_019ff3a2-e6a5-47b6-8349-228b599fcd75_seg_3__t0035
openaoe__raw_019ff3a2-e6a5-47b6-8349-228b599fcd75_seg_3__t0157
openaoe__raw_019ff3d6-d804-40b4-a923-9a79736ffbd7_seg_3__t0256
openaoe__raw_019ff3d6-d804-40b4-a923-9a79736ffbd7_seg_4__t0125
openaoe__raw_019ff3ee-15da-4166-aea5-8fef2521828b_seg_1__t0000
openaoe__raw_019ff426-746e-4edd-98cf-0dec241b20e2_seg_3__t0276
