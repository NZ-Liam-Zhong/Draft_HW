fixer1p state, 2026-11-13 (successor: read this, then STATE_1o.md for background)
- Claims: 5 queue rows -> fixer1p (scratchpad/f1p/claim1p.py): 2dc16d71, 36c262a5 (done), 91ab9c25, GX011136, GX011138.
- l4g fixes1c stage_*.sh agent field = fixer1p (backups *.bak_1p).
- Contacts: film agent ae01b5308bd9551b6, K agent/evaluator a61367a9b91a95434, pouch fixer = fixer1t (replaced 1q, which replaced 1n;
  1t will message). 1q's branches still owe regression: isaac_pack_1q.py fold_after_pack 5ec58afc, 1q2 wind 31feae12. Whoever swaps first tells the other.
- Deployed packer: isaac_pack_new.py 99c81933 (fixer1n 1n4) on l4g fixes1c + l4h fixes1g. fixer1q has isaac_pack_1q.py (5ec58afc,
  l4h, cfg fold_after_pack) in test. Protocol: whoever's regression is done first swaps (backup) + sends md5; the other rebases.
  Note sent to 1q: 99c81933 drapes soft non-bag items but does NOT write their draped points into the goal (only bags).

DONE
- 2243fac5: film agent ACCEPTED fixer1b's bundle as-is (65358d92). Standalone L1 of m1 goal 51/51 stable. Staged
  (STAGE_INTO_EXISTING=1 stage_pack.sh m1 accept; a1/ subdir left) -> fixes_staged/<sid> VERIFY PASS + ACCEPTED. Status row appended.

GX011138 ROLL MODE (ruling 1): isaac_pack_1p.py on l4g fixes1c (built from 99c81933 by scratchpad/f1p/patch_reshape.py then
  patch_nested.py; md5 289bb5ef). Both cfg-gated:
  - cfg reshape {item: {mode: roll, grid: [rows, cols], pitch_m, r0_m}}: the band (119x11 strip grid, CLOSED loop 570 mm x 80 mm)
    is flattened to a double layer and rolled (Archimedean, layer gap 2.5 mm, turn pitch 5 mm, r0 6 mm): 3.0 turns, D 47 mm,
    edge ratio max 1.000 (no stretch), min 0.85 (folds), turn gap 2.49 mm. Draped free; its draped points go into goal deformable_points.
  - cfg nested_profile {outer_bag: {cell_m}}: a nested bag is tented as 10 mm cells (not one bounding box); relax floor per cell
    (+cm + one film edge), top film = top layer; clearance check per cell.
  - cfg1p/GX011138.json = grid (fixer1l) + reshape + nested_profile bubble_mailer + drape_s 3.
  Runs: p1 zip_bag OK (3.5 mm), mailer -1.06 (box model) -> p2 1.58 mm -> p3 (floor +1 edge) see r1p.out.
  p3 RESULT: all 3 containment checks pass (card 1.0, band 0.995, zip_bag in mailer 1.0), same-session L1 PASS (stable,
    deformable_goal_ok), drape settled. Gate FALSE only on film_points_inside_items (band|zip 86, band|mailer 43, zip|mailer 211):
    doab_eval._film_inside_item boxes a DEFORMABLE item as ONE AABB of its whole mesh (_collider_obbs), so film in the round
    roll's box corners / mailer film on the zip bag's flat seams counts as "inside".
  COORDINATOR RULING (option a): measurement bug; the evaluator will test against the deformable's real surface in the release
    after K. HOLD GX011138 staging; re-gate p3's setup on the new evaluator. Do NOT relax the gate.
  REGRESSION DONE (clean): 1p without the new keys on 3cf90ff (vs reg1n), 85eb, bad9 (vs fresh 99c81933 regN): gate+L1 pass, tents
  identical (clearance, stretch), draped points <= 0.2 mm apart (GPU noise). NOT swapped (GX011138 held); told fixer1q (it may swap
  1q first; rebase 1p with f1p/patch_reshape.py + patch_nested.py).
  NEXT: once gate+L1 pass on the new evaluator: regression of 1p (no cfg keys) on 85eb, bad9 (cfg), 3cf90ff vs 99c81933; swap per protocol; standalone L1; stage.

WAITING / QUEUED
- 2dc16d71 (twin_d95, ACCEPTED bf2fadd0; l4h fixes1g/<sid>, cfg1p clear_m .004): q1 tent 2.69 mm (default 3 mm clearance) -> q2 (4 mm):
  case_1/2 in zip bags 1.0, but gate false: collection_bag film "inside" zip_bag_1/2 (17/34 pts) = the SAME deformable-AABB false
  positive as GX011138 (a zip bag is a deformable item of collection_bag). L1 zip_bag_i in collection_bag = 0.0 (via the same measure).
  -> HOLD for the post-K evaluator (surface test), then re-run q2 setup, standalone L1, STAGE_INTO_EXISTING=1 stage_twin.sh twin_d95.
  Tell the coordinator it is in the same class as GX011138 (not yet told).
- 705bcec1 (twin_w112, ACCEPTED 672645d0): q1 (run8 cfg, clear 4 mm) tent 2.63 mm to backing_card_2 above -> q2 (default clearance,
  relax 0, drape 2.5): gate PASS, but L1 containment card_i in sleeve_i = 0.0 (1-2 film points settle >1 mm into the cards;
  deformable_goal_ok false, drift max 3 mm). q3 RUNNING on l4g fixes1c (q705.sh -> q705.out; cfg1p/<sid>.json: default relax,
  drape 3 s, sleeve_2 raised 5 mm kept). If it passes: stage_twin.sh <sid> <sid>/twin_w112 <sid>/q3 <rundir with l1.log+level1> ...
  (stage_twin.sh wants RUNDIR/l1.log + level1/: make a dir with q3/l1_acc.log as l1.log and level1_acc as level1). No staged dir exists.
  FIX.md: geometry fix (sleeves .102 -> .112 per source a1.jpg/a7.jpg, ~1.4-1.5 card widths = 112-120 mm) + cfg tweaks.
  Staged scene.py must be byte-identical to twin_w112 (md5 2ff63014) for the film agent's stale-fix check.
- l4h: q1p*.sh there (fixes1g). Load was 43 at 23:15 -> I moved work to l4g. Never `pkill -f` with a pattern that is in your own
  ssh command line (it killed my shell twice).
- 91ab9c25: twin_w85 FAILED film VERIFY (9 charms drift up to 140 mm; bag drop capsule_base_1 between->UNDER; roundtrip MuJoCo ncon
  overflow). Film agent suspects ROUND 3 collider='components' (not the bag width); running its fallback chain on l4i. If the chain
  fails, the fixer side may need charms on convex-hull colliders (components only for concave task parts).
- 7ea35b0d: Release K is LIVE on all VMs incl. l4g (doab_eval 55662132, level1 471fbd16; K agent told fixer1u). NEXT: L1 + standalone L1, stage with "user decision 2026-11-13: open cases get a cavity".

GX011136 WRAP (ruling 3): NOT BUILT. Extra findings beyond STATE_1o's design:
- Seal = 3 rigid strip PAIRS across the mouth (x~-0.03 at start): 52, 42, 42 mm long (y .124-.176, .184-.226, .234-.276), 12 mm wide,
  8 mm film gaps between pairs. The sealed mouth (152 mm) can't lie flat in the 94x90 carton section (diagonal 130). A fold that
  could fit: the pairs as a C in the end gap (52 across, 42 down, 42 back) with 90 deg folds at the 8 mm gaps; the closed pairs
  are ~5 mm thick, so they fit the 14.5 mm end gap only side by side, not stacked (Z-fold = 15 mm > 14.5).
- The isometric tube + cuffed ends + seal fold is a large geometry build; the alternative is constraint relaxation (edge lengths
  <= rest, carton-inside / roller-outside clearance, seal pairs rigid), but it has no film self-collision -> risk of crossing layers.
  A seal that won't close -> Level 2 (ruling).

A1 DIAGNOSES: not started by fixer1p (see STATE_1o list). Tip for e0c9: _film_inside_item's 6-ray hollow test for a rigid
  multi-collider item (backing_card + bridge).
