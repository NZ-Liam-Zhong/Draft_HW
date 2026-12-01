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

BATCH NAME: batch_03
Also run the name check described in rule (c) for every scene before finishing.
SIDS:
egoinfinity__GX011493_8c8f5c3d24e4
egoinfinity__GX011507_26a25e1d2475
egoinfinity__GX011507_331773a504db
egoinfinity__GX011509_2c7910712a1d
egoinfinity__GX011513_4d69ed717893
egoinfinity__GX011514_28c8f7a4a2f1
egoinfinity__GX011514_ebad87155ecd
egoinfinity__GX011518_1d947b13970d
egoinfinity__GX011518_d9789c1899c9
egoinfinity__GX011520_9d508057fc3f
egoinfinity__GX011520_eab970b069cf
egoinfinity__GX011522_5b32d4906ab5
egoinfinity__GX011523_470273d709c7
egoinfinity__GX011526_83140aaf8abb
egoinfinity__GX011539_904425ed5352
egoinfinity__GX011566_faf9b88ebaad
egoinfinity__GX011567_857f83a8b3a9
egoinfinity__GX011587_6676c1ea21bf
egoinfinity__GX011603_c4c0e498b527
egoinfinity__GX014850_72af91923557
egoinfinity__GX015697_8fe147ec2de3
egoinfinity__GX015699_8211947d119a
egoinfinity__GX020815_e2f47be53cf4
egoinfinity__GX020817_9579b9b8607c
egoinfinity__raw_198e54086200
egoinfinity__raw_1ffd39acc0d3
egoinfinity__raw_264c2e8cc7bc
egoinfinity__raw_2cfc8bb3043a
egoinfinity__raw_2e8000cd4348
egoinfinity__raw_3696cdb0f993
egoinfinity__raw_4036c3800a98
egoinfinity__raw_471825a757fe
egoinfinity__raw_48e72efe8c0d
egoinfinity__raw_5ac3ff9a33f1
egoinfinity__raw_6006659a86c0
egoinfinity__raw_6dd48be2ef98
egoinfinity__raw_6fd0f90be95e
egoinfinity__raw_81aae0002258
egoinfinity__raw_88898040dccf
egoinfinity__raw_990fd64250aa
egoinfinity__raw_a5aacca77759
egoinfinity__raw_a743ea96231a
egoinfinity__raw_a8fdc5aba051
egoinfinity__raw_ac3c97c87c74
egoinfinity__raw_b1c4600e17c0
egoinfinity__raw_bc3a366a2867
egoinfinity__raw_d99d2ae245c9
egoinfinity__raw_deab87c6f924
egoinfinity__raw_df2bca5499d8
egoinfinity__raw_e5d9d54cffa8
egoinfinity__raw_ec7c401367d4
egoinfinity__raw_f04b0513754a
egoinfinity__Video_00ae8e400efd
egoinfinity__Video_02f8502001d5
egoinfinity__Video_0375b07b3d61
egoinfinity__Video_045c047f50ce
egoinfinity__Video_08923159b4a5
egoinfinity__Video_09d957aefeb4
egoinfinity__Video_0d4e66d11879
egoinfinity__Video_0def6b123f6c
egoinfinity__Video_0f45226c0138
egoinfinity__Video_10a092ceb61e
egoinfinity__Video_10f7f435b7d0
egoinfinity__Video_1317d1b38976
egoinfinity__Video_16889155b7e2
egoinfinity__Video_19ca7eaac0d2
egoinfinity__Video_1a0939cc74a3
egoinfinity__Video_1a85c6ebe916
egoinfinity__Video_1cc5ad484de8
egoinfinity__Video_1d279fb8728f
egoinfinity__Video_1ddaa6de304d
egoinfinity__Video_1fbc5951b2c9
egoinfinity__Video_206a839b8614
egoinfinity__Video_21f111ab931f
egoinfinity__Video_230ef1f49601
egoinfinity__Video_23e272c66dca
egoinfinity__Video_244f1081cd78
egoinfinity__Video_2850684ffccd
egoinfinity__Video_29e31944af9f
egoinfinity__Video_2ae6b9e2dcfc
egoinfinity__Video_2b1607e9a15e
egoinfinity__Video_2bcd9d92b6c9
egoinfinity__Video_2e7a69a80b34
egoinfinity__Video_2ea37f9d9b72
egoinfinity__Video_2fbea545d965
egoinfinity__Video_31dcbe1a97ee
egoinfinity__Video_32d34e799efd
egoinfinity__Video_32f54fa58984
egoinfinity__Video_35391dd61ac1
egoinfinity__Video_3c3f6195b0a0
egoinfinity__Video_3ee94d4022e2
egoinfinity__Video_458b8c415773
egoinfinity__Video_45eb04b4ad37
egoinfinity__Video_47a94777a912
egoinfinity__Video_4cf679cbb19b
egoinfinity__Video_5192991a759c
egoinfinity__Video_51e5b95167c5
egoinfinity__Video_5753252c28fb
egoinfinity__Video_5af7b8b701da
egoinfinity__Video_601d783c558e
egoinfinity__Video_61340888f4ac
egoinfinity__Video_626e54576806
egoinfinity__Video_66ed00a96264
egoinfinity__Video_671ef2195d99
egoinfinity__Video_6721f76629e8
egoinfinity__Video_696aaa776f96
egoinfinity__Video_6c04ec793c86
egoinfinity__Video_6e83cc115e8b
egoinfinity__Video_6ecb5d893dde
egoinfinity__Video_706f315fba2d
egoinfinity__Video_74b66f021ad0
egoinfinity__Video_7529dd3221fc
egoinfinity__Video_7f5dc5ae7750
egoinfinity__Video_803b6d61aa2a
egoinfinity__Video_8256a6813d4b
egoinfinity__Video_8417143fb058
egoinfinity__Video_8424706877e3
egoinfinity__Video_8bc3521c5a3f
egoinfinity__Video_8c32841a1b80
egoinfinity__Video_8e0ce819f1da
egoinfinity__Video_8f49bc4cd77a
egoinfinity__Video_91d7dab0ff26
egoinfinity__Video_96e0ff4daf70
egoinfinity__Video_98c5a4565739
egoinfinity__Video_99c4d3609493
egoinfinity__Video_99e51808db3d
egoinfinity__Video_9d2bba046225
egoinfinity__Video_9eba786d8f42
egoinfinity__Video_a0b9a4aead96
egoinfinity__Video_a43307171cc1
egoinfinity__Video_a629d7a5bd9f
egoinfinity__Video_a8609e215301
egoinfinity__Video_abcbb42d2a14
egoinfinity__Video_ac856cfee765
egoinfinity__Video_acddec63918a
egoinfinity__Video_ae4dd8ad796f
egoinfinity__Video_b0dc57a64c35
egoinfinity__Video_ba0295fc0962
