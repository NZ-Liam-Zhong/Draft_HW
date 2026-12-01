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

BATCH NAME: batch_04
Also run the name check described in rule (c) for every scene before finishing.
SIDS:
egoinfinity__Video_bb15a8926986
egoinfinity__Video_bb38f9559636
egoinfinity__Video_bf036a05b465
egoinfinity__Video_c1b3487b4439
egoinfinity__Video_c5e968096780
egoinfinity__Video_c795c9fdb7f2
egoinfinity__Video_c83dd270fb28
egoinfinity__Video_c90edfac4866
egoinfinity__Video_cc3164fc8ec2
egoinfinity__Video_d2919ee29613
egoinfinity__Video_d2a9bf69354a
egoinfinity__Video_d410871d7d6b
egoinfinity__Video_d4a010880b48
egoinfinity__Video_d64d8e6b8aa6
egoinfinity__Video_d72a5ea6d4d9
egoinfinity__Video_d76ec4df9960
egoinfinity__Video_de5fb0a992b7
egoinfinity__Video_df8655086bac
egoinfinity__Video_e32e6641f94e
egoinfinity__Video_e9676a18c09e
egoinfinity__Video_ea8a915eea9f
egoinfinity__Video_ec17967d6780
egoinfinity__Video_ed2a305838d7
egoinfinity__Video_f0cf6e1afc2a
egoinfinity__Video_f5ba7223ceb2
egoinfinity__Video_f6fe3701c544
egoinfinity__Video_f72a09b484d8
egoinfinity__Video_f8a56768d6de
egoinfinity__Video_fe08e4541625
egoinfinity__Video_pitchshift_7ffde585c14e
eval_1__0620b475aaf7430fa3159cd207313e77
eval_1__08de7af01bc34bdaa46cb6bc0b5fe7b4
eval_1__09b9eb3424e9498bba5d30a2be2f90e2
eval_1__0a8734b471044db199b502995367ee52
eval_1__0e4b68eb71d54302b98ad51141db9f58
eval_1__0e6f96dd0cba47b4bb619578ae4fc415
eval_1__112768bda8b341c286ca377317c917bd
eval_1__1187734f056046b2812aa8fd7b07605b
eval_1__12eb6859c4a04478acec85e5a03f1647
eval_1__1a860e423b1a451ebe1a63d7fa4a5c82
eval_1__1ab6268319cc4718a8037514ffedf60d
eval_1__2ae0bd3f338344c886540242f1262e2b
eval_1__2afd06177fc64ee7b792518dd5b8224c
eval_1__2be2fffca06c4f78b12184d53a3c65a3
eval_1__2cf59fccb11c4214a9247467f60704d1
eval_1__2e524d1bbaef479e9990d1701884bfc7
eval_1__2f6bbec50b67482db2359d5f116343f5
eval_1__33e21635d9774ef1bb1f512fe7dfc947
eval_1__3af29163bbf645a4a962fa09775ed8e6
eval_1__4032bc5fa4f14f8b8cb96e4deb0f9801
eval_1__414cfd7756bb42478a269b0a17402aa1
eval_1__4638b554a98d447786f9e44b00ccb09b
eval_1__488fd3c1bdf048faa2c7e9c8957fc6f7
eval_1__4fa83479343b41f5938cd88a74d41c23
eval_1__50d144c59d934d09ab1df68e10f601b4
eval_1__535f7809e01f43448f6ff90ecf687f8a
eval_1__568fcaea7541465e97eda800fa8e8967
eval_1__56b5eda4b2a940fa80f0f59e87f2de0c
eval_1__5756b9474ae143af9ab30a5b55a8d61d
eval_1__61236527e2144abb8a795db340f63de2
eval_1__6222d7f1d70a4625a535435059f25a65
eval_1__6a56e9ab28b14b029c57a17ddff77969
eval_1__6be4e5b1519f41d989da09593740c336
eval_1__6c1469c611c741659f7e08095b07cc5b
eval_1__6dc3280bd1e74eb99efaa67e5c96e0c0
eval_1__74fe261d173f4c3ba723090dad57a539
eval_1__7514e0c57496471990e1e710a030e20c
eval_1__7a27c4321cc5422f9dbbcb629c97dceb
eval_1__7b2a89199d3a45ef816765bb3b37e63d
eval_1__7ef6ee907b5d436ca9f98a8e27ea339d
eval_1__842483a2751448829f6538342f8ae238
eval_1__85ef5a7dc3f34f38a1b0b93fe6f44d7b
eval_1__8686c06e095f4c538500aa9e933d195c
eval_1__8752272df3db47fc9b4b738500f72b23
eval_1__89871d57bd354d3d9b49e240e5799bf4
eval_1__89ab691d73424bc8b8e69c85ae974187
eval_1__913adc0e20f2494eacb88f1d03613b00
eval_1__93721b0e12f84290b436cc8a55f2c06a
eval_1__95971454ace44cd981e880267e2986cc
eval_1__989f4202e90c4d1999a8fb484f200cbb
eval_1__9a922be829c44e118f47d015544dad5a
eval_1__9abab3209e0242c291a7b5999744d88c
eval_1__9e7e56f915c7454bae307c7f55c4489a
eval_1__9eb78310ca064d6c88d4f3e7d67cc07a
eval_1__a176627b349448d986a061aa612e60ba
eval_1__a4d1df05148f4714928050899004f8b7
eval_1__a751cc7a83f6469eab0708bd99310ebc
eval_1__a76bc407851141188e385dbdc098d108
eval_1__ae1ba99185eb49d1a0503b9f2d95299c
eval_1__b646bcb9783e46a495a89cfa5e4ceeb3
eval_1__b786b02b7140455399d4c08c0adf72cb
eval_1__bc88601b9d214c30af69c9da6462cf73
eval_1__c35b01e8d80b444fa1a8d42e91d0de18
eval_1__c5a56d60b76b446bb2d54b5832b5f32d
eval_1__c65d2c082b594aaeb6931447547ec51b
eval_1__c70c044e4d7d48be8b4b8ddd6f9359bb
eval_1__c780c43dde614942adbf2a3473188fe6
eval_1__d01470107841404ab87e48bd3b2cd847
eval_1__d04481a67f2f4cf795ae8cfc29d9c445
eval_1__d0e009cf4eaa43a0b5920861b1a01757
eval_1__d0f2729536564397b44cf4f5f9d7b982
eval_1__d315eaa1973c4f00874677c74f77555f
eval_1__d675bfcb7a2042f4a53ad81120774a4b
eval_1__d7a1059019d84201b88324c72c0efb75
eval_1__da5f82daa1314fbaa437d8ad4eb8fbbd
eval_1__dcc7a2f51f444be6a6b4ea2982f89d4a
eval_1__e77b8baf86e146188f6bf05daa75271f
eval_1__f9e01332792d4791b3bd15b6daae2a26
eval_1__fe0a8759127e49c2adb759b6f993f1cf
eval_1__fe0df598f7cb497e98ee12a084b6902a
eval_1__ffde443b8de04300bf4b066aa5d5a547
eval_1__GX011449_cdd66942f7a2
eval_1__GX011579_402110b7df75
eval_2__0d3b710aee3549fdbae12dd42991c409
eval_2__10a1be087d2441d3a8942b44cafa9fe0
