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

BATCH NAME: batch_00_fix (FIX-UP of the pilot)
Re-apply the PILOT CORRECTIONS (a-d) and REVIEW CORRECTIONS (e-h) to every existing out/<sid>/task.json of the sids below (edit in place; write out/batch_00_fix_changes.tsv). Name check: for EVERY name in each rewritten task, grep the scene's released task.json / twin/scene.py / isaac/manifest.json; replace any not found with NEEDS_NAME:<what>. Known: egoinfinity__54e41b59 tray_1/front_door are not joints (lower_tray_N_slide exist).
SIDS:
898c69aef4b543dd83b519b8462f6d53
caryx__EM1-0114
caryx__EM1-0306
caryx__EM1-0307
caryx__EM1-0310
caryx__EM1-0316
caryx__EM1-0334
caryx__EM1-0340
caryx__EM1-0357
caryx__EM1-0366
caryx__EM1-0369
caryx__EM1-0378
caryx__EM1-0379
caryx__EM1-0385
caryx__EM1-0405
caryx__EM1-0409
caryx__EM1-0525
caryx__EM1-0528
caryx__EM1-0535
caryx__EM1-0554
caryx__EM1-0572
caryx__EM1-0573
caryx__EM1-0584
caryx__EM1-0586
caryx__EM1-0590
caryx__EM1-0603
caryx__EM1-0616
caryx__EM1-0629
caryx__EM1-0637
caryx__EM1-0697
caryx__EM1-0699
caryx__EM1-0713
caryx__EM1-0721
caryx__EM1-0725
caryx__EM1-0728
caryx__EM1-0729
caryx__EM1-0730
caryx__EM1-0731
caryx__EM1-0745
caryx__EM1-0746
caryx__EM1-0750
caryx__EM1-0770
caryx__EM1-0778
caryx__EM1-0785
caryx__EM1-0796
caryx__EM1-1065
caryx__EM1-1076
caryx__EM1-1129
caryx__EM1-1300
caryx__EM1-1310
caryx__EM1-1338
caryx__EM1-1343
caryx__EM1-1358
caryx__EM1-1361
caryx__EM1-1362
caryx__EM1-1368
caryx__EM1-1444
caryx__EM1-1451
egoinfinity__00be8c5b61e74e00a2a598187f1d63e3
egoinfinity__016591a673394a8686fe53fa85a6a4c1
egoinfinity__01a8c42dec46485ebcf424e7726480b7
egoinfinity__02b365f205514d1583185e1714642c80
egoinfinity__04e8f42b17a84c1db7a5d2df6c342c88
egoinfinity__063f1648ccfb4da4b8e02acc91acf566
egoinfinity__073134bf98d1483895a99d1296c5954d
egoinfinity__07720ed1360a4010bab1ce9783ae6c6d
egoinfinity__08dbb2f20681410fbbb36beb44f3ab73
egoinfinity__0953fb97671041ea9812240ea6561265
egoinfinity__0ead91b2452b423b95dbc2f85821c0ea
egoinfinity__10eff463105b4aed9e8d82a434d3f434
egoinfinity__11ce18cdb8a4490cb3422dc2f4a5d7b9
egoinfinity__14be285883214deb90247d3cda36956c
egoinfinity__16a5a5c9-9ca8-48b0-b596-b709df7b04e1_9def210fcdb1
egoinfinity__1728162195264631806c146fca9ceee8
egoinfinity__17877abcdd6843d4aa06c895cf259a96
egoinfinity__1873b5fd929d47f2923727e2fd7c3625
egoinfinity__1b940a0fa16342f79b60d1a5be3b0eb8
egoinfinity__1f91e5be910744479d166cf9953f9c47
egoinfinity__2243fac5e9504ab19699adf036ee6e56
egoinfinity__22c56e99e9e9406ca40b588d922a6b9c
egoinfinity__2401e39859114669bfbbf23ba8108c09
egoinfinity__244cb680bdfa4c8da5d3a9067b59e89a
egoinfinity__24ec29537fa04f3092565d811d53be79
egoinfinity__26552dadae204151bb50031b1eb9405b
egoinfinity__26d5f0149cbb4564b69b189133dd4c96
egoinfinity__2761a340-5c58-40e1-998e-85c2aef2833d_24ce0cda4977
egoinfinity__2995586ea7d4433388afed79d43503d5
egoinfinity__2cfa0172868f43e2835c8770ec261d40
egoinfinity__2dc16d710a1942b8bec0a8cfe82b0f5f
egoinfinity__2e22c742133f4828a66e53838d0c9179
egoinfinity__2e8e853780104f949263083691d4459a
egoinfinity__2f9dfa7f797c4b9693235500961307e6
egoinfinity__3060c8e8b7e44dc6b67e2492b7174e2f
egoinfinity__31c2d44e8e734d34a73e0800b14708ac
egoinfinity__32d4b50a61564c508ecc22004b384c0d
egoinfinity__347354e9644a4dc1b9c3da23c5a4ba88
egoinfinity__34ab3bdeb21341e38fe941d9c06f63ce
egoinfinity__36c262a51c5c4457a00484b3f96603c2
egoinfinity__37182b3256a845aea7b082788839f18b
egoinfinity__37473b916b03427b9f9b0a033a731312
egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8
egoinfinity__3cf90ff98f704793b93d4211ebeebdcd
egoinfinity__3d41b9b461644bd4a038e086870be6b6
egoinfinity__3da8c7b7b1f149b1946de8d18a06c743
egoinfinity__3f3b9721fe6c44d2a71d1e187b245839
egoinfinity__3f607527-f64c-46ec-af85-b69dfd187159_cf865666c6d8
egoinfinity__3f8b795cb9d047a893644be68baf79bf
egoinfinity__4149c70a8d6241c389b6f7c71afb8395
egoinfinity__43357b45a17247a4b7aea968a19a5eb5
egoinfinity__44184bd053974eb582747ef921af6919
egoinfinity__4480dd179ed943eab6b118be3d108615
egoinfinity__449cf5695ec648e19bddc96c6adde6a2
egoinfinity__45336997c21544ceaf8070f1ef0ef7ad
egoinfinity__45867f5cecf14286a1bf9a792aa0dfd8
egoinfinity__45889e3c4f184b02a632ef3b4188d586
egoinfinity__4784379b0221485c8bc43f6dcdff2ad4
egoinfinity__49c4b4d9fe5b45af9881a3410a472c3b
egoinfinity__4e47fa9435c54cbdb66cd28727d4756c
egoinfinity__53b751715d4b4c0ab747ca39d3aa6a8e
egoinfinity__54e41b59843d4b4f93b686b77d4dede2
egoinfinity__567d9b2b161f49e48045dd2fa3d33870
egoinfinity__57a673dd220f45978ad60ca713ffd2d5
egoinfinity__58962f95c32e4f31bd705747fd524d90
egoinfinity__589c5fa640d54518bff80c505c4dea10
egoinfinity__58def5603a9f454c91299e9d4ed88642
egoinfinity__59e417b6107c438dba0a1ec0ae81d9ed
egoinfinity__5a891873c7f44c42a4d945b92bdd2f1a
egoinfinity__5c4a7756929b483c8b1c59e1b05bf7ad
egoinfinity__5e357485108a4f2c96443237a5c5b6a0
egoinfinity__5f8a2edaa1fa4bdf8e5e349e0734f7cb
egoinfinity__6172fe0c84e74e568923188f3e4b5546
egoinfinity__61bf74b6dc4243efbb294e09c580ce5f
egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e
