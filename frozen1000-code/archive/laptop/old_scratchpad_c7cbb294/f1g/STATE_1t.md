fixer1t state, 2026-11-13 ~23:40Z (successor: read this, then STATE_1q.md, STATE_1n.md). Work files: scratchpad/f1t/ (claim1t.py, src/ packer
  copies, patch_roll1t.py, cfg1t/ cfg1t_r/ cfg1t_r3n/, qT1-qT6.sh, reg1t*.sh, fix/*.FIX.md, data/sets5c.json, data/roll_checks5c.json).
CLAIMS: 28 rows fixer1q -> fixer1t (flock, 0664). Re-claim with claim1t.py (edit me/old names).
CONTACTS: parallel bag fixer = fixer1u aed8f4eedd9df83f4 (bag rows 2dc16d71, 705bcec1, 91ab9c25, GX011136, GX011138, 7ea35b0d). Film agent
  ae01b5308bd9551b6 (pouch rows): 019ff5e2 twin_w86 flat-rest export FAILED its VERIFY (tray bags sink 13-15 mm); it is running a fallback chain on l4f
  (fold rule auto -> flat uncap=near -> fold uncap=off). I accepted the fold rule if pe_bag restShapePoints stay flat; it will message the md5,
  pe_bag rest angles and size -> then pack TW=twin_w86 (l4h fixes1g/<sid>/twin_w86), L1, stage. 019fd5ca real-film re-export still pending.
PACKER: DEPLOYED isaac_pack_new.py = b9116092 (1t3) on l4g fixes1c + l4h fixes1g; backup isaac_pack_new.py.bak_1t = 289bb5ef (1p). fixer1u told.
  b9116092 = 1p 289bb5ef + fold_after_pack + wind + rider extent + grid closed_end_margin_m + fold_after_pack mode mouth_roll.
  Regression (reg1t3.out, file 511dff37; later edits only inside _mouth_roll): 3cf90ff/85eb/bad9 gate+L1 pass, draped pts within .25/.04/.10 mm
  of 99c81933 (1p: .20/.03/.13), poses identical.
  TEST packer isaac_pack_1t4.py 19ce3c16 (l4h only) = b9116092 + mouth_roll finds the filled part from the items' positions (the lifted top
  film stays up 5-8 mm right to the mouth, so layer separation overshot). If r4/r4n works: swap 1t4 in (backup .bak_1t4, mouth_roll-only change,
  keys unset identical; note that in the msg to fixer1u with md5).
5c4a7756 (coordinator: roll APPROVED as goal tooling; flat is NOT a fallback; rolled closure must be a MEASURED check):
  twin_roll = twin + 2 distance checks (mouth lip 46 open-boundary verts vs band rest U in [0,.03], centroid_distance <= .045 m; unrolled ~.11 m).
  Ship as a staged_twin task.json change. cfg1t_r: grid 2x5 at the closed end, bags end to end, bag_1 turned 180 deg (quat xyzw 0,0,1,0).
  r2 bag_1 drape non-finite; r3 (rest fix) finite but fill detection overshot. cfg1t_r3n: no turn, bag_1 mouth over bag_2's closed end.
  RUNNING qT5 (r3n, 1t3) then qT6 (r4 = cfg1t_r, r4n = cfg1t_r3n, packer 1t4). Check: fold_after_pack.<bag> turns/outer_radius/
  edge_ratio_max_roll, lip_drop_after_settle (does the roll unroll? there is no crease mechanism and rest bend is flat), gate, L1 incl. roll checks.
  If the roll unrolls in L1 -> coordinator (needs a crease/rest-angle decision).
STAGED + ACCEPTED (1): 019fdbd0 (wind w2; standalone L1 4/4 on bundle c7f9694f; status row appended).
HARVEST RESULTS (pilot counts: 14 harvested, 1 pass):
  c1bce19b v3 FAIL tent -3.16 mm (lifted, stretch 1.53; worse than v2): the brackets' 9.6 mm + layout still fail -> try grid/flat brackets on a
    different side, or coordinator (capacity: 80x120 bag).
  6dd5c6df f1 FAIL lifted tent -0.83 mm; f2 (relax_iters 0) queued in qT1 (behind v3, w2 done).
  019fdbd0 w1 FAIL -> w2 PASS -> staged.
  bec580c8 i1 FAIL 2.92 vs 3.00 mm; i2 (clear 3.5 mm) gate FAIL + L1 unstable (checks pass).
  f36866f8 i1: gate pass, L1 containment(case_N, bag_N) 0.0 for all 3; c03acad4 h1 (clear 4.5 mm): gate 7-11 pts in cases, L1 unstable,
    cases 0.0 -> the hinged-case-in-bag family (8c34603b, c03acad4, f36866f8, bec580c8) fails the same way: L1 reads case containment 0 -> needs a
    diagnosis of how containment measures an articulated case vs film (successor or coordinator).
  019fe1f5 c2: L1 PASS, gate FAIL (film pts 8/4/1 in packet_01-03). The packets are SOFT surface deformables (2.5 mm). Candidate for the evaluator
    release hold (bbox vs surface), but not yet proven non-penetrating: dump the packets' draped points and test against their surface before holding.
  019fe1eb j1 FAIL blue_pouch tent -0.42 mm (stacked on soft sachet).
  b9f27076 t1 / 39fc7ea2 g1 (standing): gate pass, L1 FAIL: upright 0.26-0.67 + bin containment 0.52-0.71 (identical 0.7116 for all 3 b9f2
    bags) -> standing pouches topple / stand taller than the region top -> coordinator.
  5c4a7756 t1 plain FAIL (superseded by roll). 019ff0a1 l2ref L1 FAIL; z1 (twin_l2 pack) still queued in qZ. 61ffc4dc x1 running in qX.
OLD QUEUES still running on l4h (load-gated < 30, slow): qS (81aae g1, 019fe1f5 c3, 6dd5c6df i1 left), qT (26552dad t1), qU (GX011141 L1,
  c06c7816 u1), qX (61ffc4dc x1), qZ (5c4a7756 z1 flat = obsolete, 019ff0a1 z1). Kill by PID only (never pkill -f).
GX011112: waiting on the exporter (fixer1r ae5435e94efc10fa4).
