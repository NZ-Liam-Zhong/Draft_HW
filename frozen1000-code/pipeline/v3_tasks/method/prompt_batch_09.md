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

BATCH NAME: batch_09
Also run the name check described in rule (c) for every scene before finishing.
SIDS:
openaoe__raw_019ff440-22b1-4e56-91d1-a9afb8d8f89a_seg_4
openaoe__raw_019ff462-5b18-44a7-ba58-b642d3aa231a_seg_1__t0022
openaoe__raw_019ff476-acf6-402f-be0a-3d4adcba7b43_seg_1__t0061
openaoe__raw_019ff48a-933f-4e40-aacc-3449083f6931_seg_1__t0000
openaoe__raw_019ff4ae-9a09-464a-9b39-569f64a49f52_seg_1__t0030
openaoe__raw_019ff4cb-41b9-4546-ae9a-e380d2602444_seg_2
openaoe__raw_019ff4e1-f694-41ed-9798-e37370e9c935_seg_3__t0000
openaoe__raw_019ff4e1-f694-41ed-9798-e37370e9c935_seg_3__t0120
openaoe__raw_019ff4f3-3ca1-419e-a433-dbdf025d2e18_seg_1__t0000
openaoe__raw_019ff50b-fa65-48d9-8583-3f6d2d705baf_seg_4__t0196
openaoe__raw_019ff50b-fa65-48d9-8583-3f6d2d705baf_seg_4__t0276
openaoe__raw_019ff51b-af4e-4b04-941a-c09ca3cc4752_seg_6__t0128
openaoe__raw_019ff52d-46b5-44a8-ae51-e6084f8070f4_seg_4
openaoe__raw_019ff576-d46e-433b-b21e-4129a14f999f_seg_3__t0127
openaoe__raw_019ff582-3b33-41cf-a554-8af1e6d74009_seg_1__t0000
openaoe__raw_019ff582-3b33-41cf-a554-8af1e6d74009_seg_3__t0118
openaoe__raw_019ff582-3b33-41cf-a554-8af1e6d74009_seg_3__t0215
openaoe__raw_019ff583-d327-4fc5-aaa4-5627319424d1_seg_1__t0249
openaoe__raw_019ff587-6976-441c-84f0-a190ddad8ae4_seg_1__t0000
openaoe__raw_019ff587-6976-441c-84f0-a190ddad8ae4_seg_2__t0175
openaoe__raw_019ff587-6976-441c-84f0-a190ddad8ae4_seg_3__t0000
openaoe__raw_019ff587-6976-441c-84f0-a190ddad8ae4_seg_3__t0265
openaoe__raw_019ff59c-0782-4627-b86f-5cbe50fdab4e_seg_1__t0000
openaoe__raw_019ff59e-953c-4dcc-83ee-732f60b95f2d_seg_1__t0160
openaoe__raw_019ff5a1-05e7-448f-bd47-4dc597359f7c_seg_1__t0089
openaoe__raw_019ff5a4-80c0-484d-8e5f-338e67f6ba2d_seg_1__t0000
openaoe__raw_019ff5a6-2903-4308-a2b3-eae2e289cdf8_seg_4__t0275
openaoe__raw_019ff5a6-2903-4308-a2b3-eae2e289cdf8_seg_6__t0000
openaoe__raw_019ff5b7-8420-4dd4-81e6-c162f4455224_seg_2
openaoe__raw_019ff5d0-068f-40cb-bc07-091d1ef5735c_seg_2__t0000
openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2
openaoe__raw_019ff5e2-831c-44ef-a2a6-ad20c283f816_seg_2
openaoe__raw_019ff5e9-ff56-4360-96a5-670c544f2f42_seg_1__t0000
openaoe__raw_019ff5ec-0542-4327-9bd2-c12835055d28_seg_3__t0000
openaoe__raw_019ff5ed-79c0-4be5-8a95-b6e80abbd0d4_seg_4__t0168
openaoe__raw_019ff613-9d53-4dc8-b245-030af80a9554_seg_3__t0000
openaoe__raw_019ff613-9d53-4dc8-b245-030af80a9554_seg_3__t0116
openaoe__raw_019ff614-6208-4d98-a3a9-e067718fd1a3_seg_7
openaoe__raw_019ff620-1941-46ad-a533-2cf2c41b0bf4_seg_1__t0261
openaoe__raw_019ff647-5b6e-4bdc-9ca0-6ffe6d883d31_seg_2__t0157
openaoe__raw_019ff64a-fec0-434a-84de-6115d0a978f9_seg_1__t0000
openaoe__raw_019ff656-5aed-41a2-b4d4-014d600d8f57_seg_2
openaoe__raw_019ff662-516f-4a6e-be6d-ddc354a4af3f_seg_2
openaoe__raw_019ff66d-0d4a-4e39-90c9-c35f7f8bf5f4_seg_1__t0214
openaoe__raw_019ff92a-1f97-468a-9847-5339f366f884_seg_1__t0133
openaoe__raw_019ffb05-efde-4423-83b2-4f0d5cf39cb2_seg_1__t0000
openaoe__raw_019ffdd5-92ec-46aa-9205-9e3f86f5b2d4_seg_4
openaoe__raw_139350_seg_19__t0094
openaoe__raw_150570_seg_3__t0055
openaoe__raw_162251_seg_81
openaoe__raw_162253_seg_23
openaoe__raw_165054_seg_11
openaoe__raw_165056_seg_3
raw_7543ceeac700
reka__0b49f28c-00a8-49e3-96a8-28704adacf1a__t0060
reka__10fd8fae-53f8-4ada-ab7f-bb1d9519d328__t0003
reka__1b4829c7-7652-42fd-b929-6e70ccf6f41a__t0635
reka__1b858b3d-01d8-446b-a60e-2ba1b49c895c__t0037
reka__1ce31a2a-85d6-4ca0-8eb4-2e692678cb13__t0180
reka__1daa36d2-da5a-4cb7-b9e3-8ed25f3a21e7__t0140
reka__2b058cea-d63d-45c2-9c55-8e8495a462a3__t0017
reka__3e9e20dd-a053-4cd4-bef6-4650f7122d44
reka__40e69391-6795-4a70-a3e3-3055bec9d400__t0785
reka__46e2faf5-c805-41a2-8c62-e6e5fb993684__t0009
reka__4cd5d709-8ad8-411a-a138-48bb895e083b__t0267
reka__518f8e5f-67ac-406b-ae48-221379233d6f__t0555
reka__629b69c2-e80f-4a54-b5f3-bf68a4bf8be3__t0037
reka__71471c9a-f8aa-42ec-a247-4f3a2dae7c5b__t0037
reka__76c672b0-412d-4b36-ab5e-28b985c542ea__t0370
reka__7bf0b61c-6f51-4a91-83d2-0fb1009492f9__t0019
reka__87721617-f096-41f3-8f18-6fb3bb3f5327__t0106
reka__9dd3de94-2d15-4dc2-ba45-a9d9c7f65d9b__t1086
reka__b29e3f7c-1857-4dd2-9e95-737fb7096744__t0072
reka__b6d67e92-e97e-48f2-8602-e8949b122cf5__t0150
reka__bc821fc8-1261-49d9-96e1-80eed38d7433__t0015
reka__cc1abf16-dd8d-4631-ad86-673756ada234__t0182
reka__ced3eaa9-be76-42a7-b450-455d3a208a23__t0176
reka__efa05883-4d34-4381-bc44-31906a61f8bc__t0048
reka__f47e1c26-eb96-4d92-a86e-b9c897a6b40f__t0605
simreal__2_cube_ego
simreal__banana_plate_ego
simreal__wipe_beam_ego
