# FIX2 (v3 task fixes, round 2)

Changed: 32 tasks (list: FIX2_changed_sids.txt; backup of all 1000 as of before this round: rewrite/v3_pre_fix2/; log: FIX2.tsv, 57 rows). Uploaded via the relay to gs://rss-frozen1000-sync/scratch/rewrite_v3/v3/<sid>/task.json and verified byte-identical (32/32). Nothing run on the robot, no sims, no commits.
Row classes: i (already true at start -> DETAIL) 34; iii (round trip / put-back / closed joint -> PROCESS) 8; ii (tightened) 1; args 6; TASK (threshold by meaning) 8.

## 1. The 62 non-bundle unmeasurable/tool errors
Task-side fixed (5): 93f66181 (malformed side_of {side:8}, removed; region checks already encode "beside"), Video_e9676a18 (NEEDS_NAME -> inline region around new_toner_seat mated pose), openaoe 019fd608 and 019ff06f (fastener / ribbon mechanisms do not exist in the bundle -> check removed, label in not_modelled), reka 71471c9a (stamped parts = workpiece_150/151 counted in blue_bin; loaded-in-strip check -> PROCESS).
Not task problems (57), so no task edit, they need a re-run or a tool fix:
- GPU crash / eDeviceLost / carb crash: 21 (infra, re-run).
- md5/files mismatch in the pool stage (goal missing, or stale bundle md5): 15 (staging).
- grain_points copied unchanged: 5 (01a8c42d, 08dbb2f2, 11ce18cd, 14be2858, 6e9caff2). TOOL: Newton grains are not simulated by PhysX.
- twin_info failures: 7. Cause from the run logs: staged twin copy lacks files that exist on the NAS: texture PNGs missing from twin/assets (caryx EM1-1358 marble_grain.png; egoinfinity 8da2e382 green_label_crop.png; openaoe 019fe16f worktop.png; 019feff3 label.png; 150570 carton_blank.png), and the empty run/ dir (019fe71c seg_3: run/build_stack.txt). GX011317_66eb: scene.py line 122 reads task.json success checks and does `_check['args']['a']` -> KeyError on count checks; it also asserts no check holds at the start. Only scene that reads success checks. Left as is (the task is fine; the scene.py/audit should skip non-a checks).
- twin/scene.py missing from the pool stage: 4 (caryx EM1-0778, GX011341, Video_9eba786d, openaoe 019ff59e) although the files are on the NAS. Staging bug.
- raw_198e54086200: JSONDecodeError in SETTLE (a pool-staged json is empty/truncated; all NAS jsons parse).
- b80fb5cc: deformable_points PermissionError writing /root/Deformables/paper_stack_goal_points.npy (tool writes under /root).
- Articulated asset names not resolvable as `a`/joint owner (tool, alias missing; names exist in scene.py and the manifest articulations /root/Robots/Carton_N, Root_2): 016591a6 (`blue_box_1`), b3f671be (`small_box_1`), 2e22c742 (`joint drawer_slide of paper_tray`: joint is /root/Robots/Root_2/drawer_slide, resolution picks another root). Tasks left unchanged. Grader owner: add aliases for articulated asset names (twin_info `aliases`).
- Remaining NEEDS_NAME: none left in these 62 apart from the two removed/not_modelled above.

## 2. Neg-control hits (33)
Fixed: 22 scenes (19 with check demotions, 1 tightened: Video_d2919ee2 side_of >0 -> >0.25; 1 sign fix 165054). Stale: Video_8424706877e3 (the neg run used an older 6-check task; the current task has 1 discriminating count CORE; no change).
NO_DISCRIMINATING_CORE (11, every CORE passes at the start, kept unchanged): caryx__EM1-0405, egoinfinity__GX011145_1fdd67b368b4, egoinfinity__GX020815_e2f47be53cf4, egoinfinity__Video_09d957aefeb4, openaoe 019fd64d (seg_4), 019fe07a (seg_4), 019fe9be (seg_2__t0054), 019febf0 (seg_1__t0000), 019ff5b7 (seg_2), raw_165054_seg_11 (also: right_temple_hinge sign fixed to <= -1.43, folded is -1.68 at start and goal), raw_165056_seg_3.
Note: d7a6ec07 named preservation ("leaving tissue_4") was demoted to DETAIL because it is true at start (conflicts with rule b; the count check still discriminates).

## 3. The 14 "TASK" cases
Thresholds set by meaning (5 scenes, 8 checks): 2243fac5 clips per bag >=8 -> >=6; 4149c70a pad 0.9 -> 0.8; ce2ee245 bands >=29 -> >=27 (90%); GX011131 insoles 0.98 -> 0.9; 019ff0a1 card-in-bag 0.95 -> 0.8.
GOAL_NEEDS_FIX (9, instruction really means all/explicit counts, or the value is far off): caryx EM1-1300 (1 of 3 scraps), 07720ed1 (6/12 pencils), 0953fb97 (rings 0,0,1 of 3), 6489ab82 (card in bag 0.0), 8c34603b (2 of 3 cases in bags), 8cb448dc (0/12), e19dd8aa ("all ten", 9), Video_32d34e799efd (2 of 3 sheets), openaoe 019ff123 (11/23 strips).

## 4. The 9 L1_FLAG_NOT_CORE: GRADER/STAGING bug, no task fix
All 9 (e943303a, GX011117, GX011148, GX011192, Video_244f1081, openaoe 019fe629, 019feaf6, 019feec3, reka 4cd5d709): level1_result.json has checks_pass True, stable True, finite True, no unmeasurable, but pass False. The reason is name_map_error / pose_map_error: twin_info fails with FileNotFoundError for a texture in twin/assets (pencil_red.png, coaster_print_final.jpg, blue_plastic.png, mat_print.png, card_reader.png, atlas.png, material_0.png, pen_0_atlas.png, bin_label_0.png). All 9 files exist on the NAS (the pool-staged twin dropped textures). Fix: stage the images, and/or make a pose-map failure not flip `pass` when all checks pass.
