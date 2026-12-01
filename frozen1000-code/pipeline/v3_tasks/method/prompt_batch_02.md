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

BATCH NAME: batch_02
Also run the name check described in rule (c) for every scene before finishing.
SIDS:
egoinfinity__e8370f06907644f08d8ab639872f359d
egoinfinity__e943303ae0214653bb389bdea862f4e5
egoinfinity__ea83fcee31924b9f9243ecc0caecd256
egoinfinity__eb65af8acfa441f2a281ef207dfb53aa
egoinfinity__ed17ffdc55d640f88e64f21f2c88d57b
egoinfinity__ef29e1f3953542eca773923d8e99b242
egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d
egoinfinity__efef5552c04d461996e75e052ca6f6c0
egoinfinity__f2f1a7c12fa5467c9aeb9792953fff6b
egoinfinity__f36866f85570478c99b916e5f4db2c24
egoinfinity__f727486c33e44bdfa092f34849122c8e
egoinfinity__f800d4558dfd452bad1938d3369523c0
egoinfinity__f8c1aa4031fa4449bdbed83368716589
egoinfinity__fb51a9f7eedf4d93a69f933dcc7d5662
egoinfinity__fc14daef3eec43aab0679e6dc4748bc4
egoinfinity__fcf71dbdd2ef4d87811873388324f9e9
egoinfinity__fe5f0e5ed62c40d9839b5d814c700572
egoinfinity__fe814b8aef0b432e88249a335e632cd9
egoinfinity__febb2c4b6db2463ba44db16ac060e20c
egoinfinity__GX010838_20ca115eab39
egoinfinity__GX011061_67f069ed545e
egoinfinity__GX011062_3357891e9a1b
egoinfinity__GX011063_16f57b0b922d
egoinfinity__GX011068_773772c0fb18
egoinfinity__GX011073_bb4667a94021
egoinfinity__GX011074_9c2bcba1cf4b
egoinfinity__GX011078_0fba097d388a
egoinfinity__GX011079_d90189a4475f
egoinfinity__GX011080_907a6c41d2ed
egoinfinity__GX011082_b6b2f4d785f9
egoinfinity__GX011083_ab9e8732125a
egoinfinity__GX011090_3bcc1c1e596d
egoinfinity__GX011091_0a2ee8fd9f1e
egoinfinity__GX011092_31e565d7641e
egoinfinity__GX011094_65bebd7c6b4f
egoinfinity__GX011100_b0db79d7b6b2
egoinfinity__GX011101_709259cc9097
egoinfinity__GX011103_e02b3d733f7c
egoinfinity__GX011105_e5c09d71fe07
egoinfinity__GX011106_0b935a23c7fc
egoinfinity__GX011107_5dfcb15d9130
egoinfinity__GX011109_561a71645277
egoinfinity__GX011110_70e964b1d916
egoinfinity__GX011111_4f61f6f5aafc
egoinfinity__GX011112_7a6367ded0f4
egoinfinity__GX011113_3e5d50894bbd
egoinfinity__GX011115_1d6b79981dec
egoinfinity__GX011116_745262965fe7
egoinfinity__GX011117_5d61ef07dc02
egoinfinity__GX011120_3e51be50c9db
egoinfinity__GX011123_a4be891c2795
egoinfinity__GX011127_cac55dfd2113
egoinfinity__GX011128_c1649ebaf7a7
egoinfinity__GX011131_c2c93454fa4f
egoinfinity__GX011133_b4e4e51e327b
egoinfinity__GX011134_7a49fcbe110c
egoinfinity__GX011136_48ba5de1c9ed
egoinfinity__GX011137_55b8d7edeba0
egoinfinity__GX011138_6080de17c2ab
egoinfinity__GX011139_a19bd67c8d4b
egoinfinity__GX011141_255317012516
egoinfinity__GX011145_1fdd67b368b4
egoinfinity__GX011148_e15d985fd5a5
egoinfinity__GX011149_f55f0b49a5f1
egoinfinity__GX011151_98f66b98c340
egoinfinity__GX011152_box_transfer
egoinfinity__GX011152_c4f01bf90d61
egoinfinity__GX011164_34ae243a564a
egoinfinity__GX011167_23c8b63b504c
egoinfinity__GX011176_b33677db29e3
egoinfinity__GX011183_614a03e9a94c
egoinfinity__GX011187_3a3f68cfc2e6
egoinfinity__GX011192_99005a4ba8e9
egoinfinity__GX011206_12d588bcebda
egoinfinity__GX011209_ac7b9a25bfd2
egoinfinity__GX011212_d29fc8bb7779
egoinfinity__GX011214_9122f3c3922c
egoinfinity__GX011216_3750233d3b71
egoinfinity__GX011217_c9e32b10c848
egoinfinity__GX011224_54350b3b177b
egoinfinity__GX011238_b45a38532176
egoinfinity__GX011239_9728c69087d9
egoinfinity__GX011250_4315b83099a4
egoinfinity__GX011275_80efd5b18d20
egoinfinity__GX011285_392c27c9b049
egoinfinity__GX011286_049df257e5b5
egoinfinity__GX011287_e1ededa35dbe
egoinfinity__GX011288_2b7b1c1efd23
egoinfinity__GX011295_24050c68d6aa
egoinfinity__GX011299_e02fca2a6eed
egoinfinity__GX011300_f0f1af9c581f
egoinfinity__GX011301_881f1c39373a
egoinfinity__GX011303_e7fae0cef481
egoinfinity__GX011308_716351e477c3
egoinfinity__GX011309_2fd551aa6434
egoinfinity__GX011317_66eb489fb0a5
egoinfinity__GX011317_69fae36b0c1f
egoinfinity__GX011319_49df6f0916f8
egoinfinity__GX011319_8c567b0a34bc
egoinfinity__GX011320_6e33d6225ac6
egoinfinity__GX011320_f1c34cdae88c
egoinfinity__GX011341_7e7fc4892e74
egoinfinity__GX011344_ad9df9166d11
egoinfinity__GX011346_c2ffe6d0cfe8
egoinfinity__GX011348_22644de8a509
egoinfinity__GX011353_7106c9e7e2cb
egoinfinity__GX011415_6e6b451c4f07
egoinfinity__GX011416_ef8252a90cd4
egoinfinity__GX011417_5238ab1466f4
egoinfinity__GX011418_8c1a94c4f948
egoinfinity__GX011421_d2b9940a8f35
egoinfinity__GX011422_31cbe13196e7
egoinfinity__GX011439_c9ca3949a2ec
egoinfinity__GX011440_ca0ba802db9d
egoinfinity__GX011452_c8d49149b991
egoinfinity__GX011453_fa6e550ca699
egoinfinity__GX011457_0be4ff013d04
egoinfinity__GX011472_3fb45dd45b33
egoinfinity__GX011477_0608310d2dd9
egoinfinity__GX011480_82f8c8ce4563
