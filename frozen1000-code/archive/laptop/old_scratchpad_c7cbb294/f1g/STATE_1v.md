fixer1v state, 2026-11-14 ~00:20Z (successor: read this, then STATE_1t.md). Work files: scratchpad/f1v/ (claim1v.py, NOTES.md, cfg1v/,
  f1v_pen*.py film-in-case replica, sheet_test.py packet-surface test, under.py, patch_*.py, FIX_GX011141.md).
CLAIMS: 28 rows fixer1t -> fixer1v (flock, 0664). Re-claim: edit me/old in f1v/claim1v.py.
CONTACTS: fixer1u aed8f4eedd9df83f4 (bag rows); film agent ae01b5308bd9551b6 told fixer1v is its pouch contact. Its last report:
  019fd5ca re-export re-running on l4f (first try had sleeves visual-only; hook fixed); film_reexport/fixer1n/<sid> scene.usda a369526d = FAILED try, don't use.
  019ff5e2 twin_w86 fallback chain running on l4f; it will send md5 + pe_bag rest flatness/angles + size -> then pack TW=twin_w86 (l4h fixes1g/<sid>/twin_w86), L1, stage.
PACKER: deployed isaac_pack_new.py b9116092 UNCHANGED (no swap: 1t4 failed). Test-only on l4h fixes1g: isaac_pack_f1vdbg.py (b9116092 + F1V_DUMP item/bag points at gate),
  ~/rss/isaac_doab_f1v (Release K copy, level1.py dumps end film + /Robots/ link poses when F1V_DUMP set). /tmp/f1v_*.py analysis scripts on l4h.
EVALUATOR: live doab_eval 55662132, level1 471fbd16 (Release K).

STAGED + ACCEPTED this session (1): GX011141 (twin_l2: flap-seal distance -> Level 2 per user ruling; ref goal; standalone L1 4/4 on ead36c7f; stage1v.sh; status row).
  Total by 1t+1v: 019fdbd0, GX011141.

HARVEST (11 results, 1 pass): 61ffc4dc x1 FAIL gate F, hair_tie_card containment 0 x2. 019ff0a1 z1 FAIL gate F, unstable (checks pass). 81aae g1 FAIL gate F, unstable,
  charms 0. 019fe1f5 c3 gate F / L1 PASS. 6dd5c6df i1 tent -0.83, f2 (relax 0) tent -0.19 (need 2.20, mailer_07). 26552dad t1 FAIL gate F, unstable, rubber_band_022 0.69.
  c06c7816 u1 tent -1.81 (need 2.20, mailer_02). 5c4a r4 (1t4, cfg1t_r) roll stretches edge 1.37x; r4n (1t4, cfg1t_r3n) tent 2.55<2.88; r3n (b911) tent 2.55<2.88.
  GX011141 L1 PASS -> staged.

RULING 3, 019fe1f5 -> HOLD FOR RELEASE L (bbox FP). Packets are single-layer SURFACE deformable sheets (22 pts / 36 tris, 0.35 mm thick); they bend to 7.8-19.5 mm
  z-extent. Repack v1d dumped live packets+film at gate (gate 9/1/3; c3 had 8/4/1). Against the live triangles: packet_03 nearest film 2.78 mm (pure bbox FP);
  packet_01/02 nearest 0.18-0.23 mm, all one side = rest-offset contact (0.1+0.1 mm), not through. L1 passes. Not yet marked in the queue CSV.

RULING 2, hinged cases in bags -> SCENE, not evaluator. Evaluator is right: rigid-in-bag containment tests the base link's collider-box centre (box+pocket),
  film_supports_item, and _film_inside_item = per-collider OBBs posed live per link (lid on its own body) + 6-ray hollow test in the base frame.
  Offline replica with dumped live poses reproduces L1 exactly (f36866f8 i1: 9/9/8). Pack gate 0 because film is 0-1 mm outside; L1 releases the cases.
  f36866f8 cause: packer h0 = flat start film ~0.7755; case held at 0.7765 while the film sank ~6 mm onto the stock_bag below (top .7688, bin floor .764);
  L1 release -> cases dropped 2-6 mm, tilted 22.7/9.0/19.4 deg; top film ends INSIDE the shell at the HINGE side (x 15-21 mm, z 11-15 mm, under lid cap;
  hinge at x +22.5 mm, z 8.5; walls ~2 mm cubes) = real film tunnelling.
  v1 (cfg1v: bags z .0105 -> .005, recorded layout tweak; deployed packer, twin_l2, goal_noseal): gate PASS; L1 case_2/3 PASS, tilt 4.8/4.0/15.2 deg;
  case_1 still 8 film pts at the hinge side (lid +x wall); bag_3 slides 14-30 mm after settle -> unstable. NEXT: case_1 hinge-side top film (more tent clear on
  the hinge side, or rotate cases so the hinge faces the bag mouth/seam?), bag_3 slide (check what it slides on; maybe z .005 slightly into the stock bag).
  c03acad4 n1 (gate T, L1 only case_1 13 pts): debug dump exists at fixes1g/<sid>/v1dbg (end film + poses; robots are /root/Robots/Asset*, f1v_pen_end2.py
  hardcodes Object/Object_2/Object_3 -> adapt). Item shift there is -2.9 mm (not the f36866f8 gap). bec580c8 (i2 gate 1 pt case_1, unstable),
  8c34603b (c1 gate plastic_box_3 3 pts) not diagnosed.

RULING 1, standing pouches: b9f27076 region top is NOT the problem (region z top 0.91 world = 0.16 above surface; pouches stand to 0.866; bin rim ~0.830
  = left_bin wall 64 mm). At pack, 100% of points are inside. In L1 they topple over the near bin wall (pouches at y .082-.115, wall inner face y .072): identical
  0.7116 for all three = same fold over the wall. Needs the stable leaning goal (relax/settle readback) per the source. 39fc7ea2 / 26552dad / 81aae not looked at.
RULING 4, 5c4a: both 1t4 pilots fail before L1 (r4 stretch 1.37x rest at roll; r4n tent 2.55<2.88). The roll never got to L1, so the unroll question is still open.
  No swap. Next: r4n clearance (layout/tent) or a roll radius that keeps edge stretch <= limit.
RULING 5 not started: c1bce19b (v3 -3.16), 6dd5c6df (f2 -0.19), 019fe1eb (-0.42), plus c06c7816 u1 (-1.81).
QUEUES on l4h: all old queues (qS qT qU qX qZ qT1 qT5 qT6) DONE. Nothing of mine running. l4h load ~7.
