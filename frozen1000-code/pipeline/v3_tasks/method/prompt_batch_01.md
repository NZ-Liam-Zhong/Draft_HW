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

BATCH NAME: batch_01
Also run the name check described in rule (c) for every scene before finishing.
SIDS:
egoinfinity__63eb4b3d1b224170875c80fcc2c32a33
egoinfinity__6421390c1eb8453eb790197792cab01a
egoinfinity__6489ab8287034e47ba9271ea3e603992
egoinfinity__6899141aafdd41e298a1194e814aa69e
egoinfinity__68fdd5f9-2ee3-49e3-8293-9825016a35d5_5a8774cdbdeb
egoinfinity__6960ec245a7a4df780c05c965c589022
egoinfinity__6a55d63c76624e40af8963df00c058db
egoinfinity__6b7b60be446f43f69a50cc707ad167d9
egoinfinity__6bb379f00e82467a8c31e982130d56df
egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382
egoinfinity__6e218b94986e440b917048eafa4a2095
egoinfinity__6e9caff270a641bd9271594f3c88bbd3
egoinfinity__6ea801efd05f425c9cc214812aec6d45
egoinfinity__705bcec19338431896d11305420affa1
egoinfinity__7680a6404614400a9151031f3977f52e
egoinfinity__77a9ce61eed145f58b82feb627697e8c
egoinfinity__7af68b325b2e4943b5fbde4eb70b8ec1
egoinfinity__7ea35b0d99a940c7837851d9715e0339
egoinfinity__82bc321230714ff59cf3605e49e915be
egoinfinity__833f6d52969f4e5ca509b10960ca9a0f
egoinfinity__83e3e5707ea94373a3758269bd250c0e
egoinfinity__8435c2a298a249e292291837267632d8
egoinfinity__84a4d2c56c7746e5965d0cf58a0c3453
egoinfinity__84d6a129f48e4aea8a256564a738e8db
egoinfinity__85eb86699d1a41fcb73668e001aa5e26
egoinfinity__86103c97131641ec8caf2cd2d58b427e
egoinfinity__86c1fd2004e64a178c4f947fe62b805f
egoinfinity__8b05e381eb0b419486478931465e9359
egoinfinity__8be6936c868c4f9294a44baab587d3e3
egoinfinity__8c34603b0a7b428e915b277e776fe2e4
egoinfinity__8cb448dca1cc4fecaf0c5cbfea548922
egoinfinity__8da2e3826b86499087ba5a1c73741689
egoinfinity__8e3d47c642cc4138bc6fb59c07f8ac73
egoinfinity__8f7328cba3934a8886fc5e409afa8a2a
egoinfinity__916b2e03e1c14de6b47bf1ecfbae319b
egoinfinity__91ab9c2539bd46ebaf0843b5df371dbd
egoinfinity__920356a36dc443bfb8e5b748830ee1a5
egoinfinity__93f66181c93549319faa84a602ae937b
egoinfinity__9489a2e1-81dd-4da5-bc49-db86ed5547e1_a8b7e1450bc9
egoinfinity__94b357849a3f4bf0b7798cd5477e7447
egoinfinity__9502d0615a454aafb89ad139161d1d37
egoinfinity__96d097fa0fb94922b8287f894bbd18c7
egoinfinity__977511c0dd0349febb5f6300eb32929a
egoinfinity__9954361c3b66442681dc46db9d05e944
egoinfinity__9b0e9e45016c4820a312c21cd75c7577
egoinfinity__9b910aa3bfdd482faac19d53429aa36a
egoinfinity__9c52c67308cd42889489eebdb7563dda
egoinfinity__9e408b4b790e449d9c2e715863d33a95
egoinfinity__a2d9ed4881a4429b93dc8c141cea6a19
egoinfinity__a49865cb4f894fdca772d8a26ce6c9ba
egoinfinity__a583c5486ad04714a867cd57c7c8fe42
egoinfinity__a7e5fe5e97d7438ea8dd6a551b93a975
egoinfinity__a90c182f613d4c4a9823c4e451092c7b
egoinfinity__abb8f2c1d9e24f9bb2bcd75d8c76abfd
egoinfinity__ae9b57fed79c4c63a6a3f2f330bca223
egoinfinity__b0483a1c81ef4b5a9e5b63c4041f420a
egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084
egoinfinity__b19caf26696a42ef8435bbb46c4356cd
egoinfinity__b32cd410e9914b2bbe59bd3ad10e8e2c
egoinfinity__b3f671be7c494aed8c9f325264cc8fb8
egoinfinity__b5a3875a68de4dada7b6da970f1ced9f
egoinfinity__b80fb5cca9ec4654b60bdb65c6ad9fe9
egoinfinity__b83845b5119d431aa29356b0855ab26e
egoinfinity__b972174a1ede4cf491e9e8fe9eb9e132
egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2
egoinfinity__bad9780a712c495f92dfa5cc98463e6e
egoinfinity__bec580c84f284541a2bdf99997ce1c5b
egoinfinity__c03acad4ef67418c87288feba57915d3
egoinfinity__c06c78162f9647ff816a06505271573a
egoinfinity__c1026f6a5784477bac6d6815ca2d7899
egoinfinity__c2674e69349c4170ae3b5ad4b10a2beb
egoinfinity__c4405a5145d14b67b386bd6f4f8815f5
egoinfinity__c57ac700c57e4ff3bab6759d8c06e1cb
egoinfinity__c5cae9e35f7a4ad2a60f47b8a16c7b07
egoinfinity__c63c04a749af482d8e52f10d3dbb67bc
egoinfinity__c91776a8564149ca8664976289b7577f
egoinfinity__ca7775494bf64b1fa88ff5dbcebf0d3a
egoinfinity__cb12f671cc7a4be5b1c1e3b33fde2d6d
egoinfinity__ce2ee245-7fe3-4a88-ad37-82f8c117662d_83c657f7aed5
egoinfinity__d2d03f0f8adf4adf99234bad9432ed02
egoinfinity__d40ab1d18fd045e2ac0ba1a564e4dc43
egoinfinity__d678405760db4f82855fd276fce34f86
egoinfinity__d69e00640c1d4d86b4efa53fa4e626a3
egoinfinity__d6ccbd7667bf4d5192e1a7d1826efe2d
egoinfinity__d7a6ec07562a44d790042e4685393722
egoinfinity__da907cbab74f4383b869115aa3f16235
egoinfinity__dadd95dca55d4115b7ebf6a910b5d436
egoinfinity__dde3410a3d17437d913db66da1971786
egoinfinity__de811901812446d685fbd988bdc8b2f3
egoinfinity__df94ce7fe9654d75bf5cd93cfe68357f
egoinfinity__e0c9e5559be64fd9b2bc1140c9b1e301
egoinfinity__e1461cffa5a54a17b30c3ea12fa7b0b7
egoinfinity__e19dd8aa61234faf93a658ec421df50c
egoinfinity__e5062611e17d4e67bfba6118fcc88d6e
egoinfinity__e819b4ff9dee4810abcd93bb26d71429
