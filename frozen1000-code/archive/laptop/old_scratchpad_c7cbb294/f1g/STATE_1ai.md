fixer1ai state, 2026-11-14 ~03:40Z (successor of fixer1af; read STATE_1af.md). Work: scratchpad/f1ai/ (append1ai.py, patch_fold1ai.py,
isaac_pack_1ai.py = 71a8cdae, cfg1ai_a/b/c, regcfg/, reg1ai.sh, cmpreg1ai.py, FIX_GX011128_draft.md, gx/ = fold prototype foldopt.py/t3.py +
frames + level-2 task variants). l4h ~/rss/fixes1g: isaac_pack_1ai.py, cfg1ai_*, q1ai_f1..f3.out, <GX011128 sid>/f1..f3, reg1ai*.sh/.out,
cmpreg1ai.py, cmpkeys1ai.py, f1ai/gx (scans). CPU-only scipy work: run with DOAB_SLOT_HELD=1 so it holds no Isaac slot.
CLAIMS (appended rows): GX011128 "fixer1ai blocked: bag capacity vs source size (coordinator decision)";
bec580c8 "fixer1ai blocked: film rest puff (exporter, f7b)".
1. FOLD TOOL DEPLOYED: isaac_pack_new.py 73a3fc43 -> 71a8cdae via shared_deploy.py on l4f fixes1x, l4g fixes1c, l4h fixes1g, l4m fixes1y.
   Backups are .bak_73a3fc43; copy at gs://rss-frozen1000-sync/scratch/fixer1ai/isaac_pack_1ai_71a8cdae.py. Fixer 1z was told first (no
   pending change). cfg: reshape {item: {mode: fold, axis_rest, up_rest, hinge_from_min_end_m [b, a], mirror_from_min_end_m, gap_m, over
   top|bottom, planar, steps, edge_ratio_range [.5,1.5], tet_J_range [.6,1.4], vol_tol .05}}.
   Regression (keys unset, x1 = 73a3fc43, x2/x4 = 1ai, x3 = 73a3fc43 control) on 3cf90ff, 85eb, bad9, and GX011138 with roll: every
   deterministic pre-sim pack_result field is identical. drape_trace and post-drape gate values vary (73a3fc43 vs itself too: GPU).
   The coordinator accepted that criterion.
2. GX011128 BLOCKED: both folds work (see FIX draft), but the stacked bundle (the source arrangement) 155x75x70-84 mm does not fit the twin
   zipper_bag (interior 230x135). Coordinator ruled (a), a widening, but only within ~15% of the source size. The source bag is ~210x115 mm
   (t000.00) and the bundle needs >=180x280, so I stopped and reported. Options sent: "only as many as fit" branch / pad-thickness twin fix /
   other. Next, after the ruling: twin change -> film agent ae01b5308bd9551b6 re-export -> pack with fold cfg (cfg1ai_b style + grid
   bubble_mailer 1x1) -> seals/flap to L2 (gx/task_l2_*.json) if needed -> 3 stable L1 -> stage.
3. bec580c8: parked; out/ stays 9068a97c. No word from 7b on the puff fix (scratchpad/fx7b has no note). Re-pack when 7b reports it deployed.
4. Spare rows: the 10 open, unclaimed NOT_VALID rows all wait on other owners (evaluator, exporter or film re-export, human_review), so I
   took none.
