fixer1o state, 2026-11-13 ~23:20Z (successor: read this, then STATE_1m.md for background)
- Claims: 5 queue rows -> fixer1o (scratchpad/f1o/claim1o.py, flock, 0664): 2dc16d71, 36c262a5, 91ab9c25, GX011136, GX011138.
  (7ea35b0d, the a1 list, 705bcec1, 019fe1e1, 0ebed0ea are not queue rows.)
- l4g ~/rss/fixes1c stage_pack/ref/twin.sh: agent field = fixer1o (backups *.bak_1o).
- Contacts told: film agent ae01b5308bd9551b6 (fixer1o is the contact for 2dc16d71, 91ab9c25, 705bcec1),
  K agent a61367a9b91a95434 (7ea35b0d), fixer1n a7af9624d1f298916 (packer protocol).
- Deployed packer (both l4g fixes1c and l4h fixes1g): isaac_pack_new.py md5 3ce23105. fixer1n's isaac_pack_1n4.py (99c81933)
  is NOT swapped yet. fixer1n swaps it after its reg1n.sh and sends the md5. It agreed: whoever is ready first swaps (backup), then the other rebases.
- l4g evaluator: doab_eval f2e5e8bc, level1 ab0530a5 (Release K NOT deployed yet).
- l4h load was 53 (>40) at 22:35Z, so I ran no jobs there.

RULING 1, GX011138: DOES NOT FIT (report to coordinator; nothing changed)
  Source scratchpad/f1o/GX011138/ (clip.mp4, sheet.jpg, c2/c30/c34/c37.jpg, q.jpg, q2.jpg). Scale from the 300 mm mailer at t=2 s: 1.45 px/mm.
  Zip bag 225 px = ~155 mm wide (twin .16). Flat-folded band at t=2 s: 205 px = ~141 mm (twin OBB 144x12.5). So the twin bag already
  has the measured size. In the clip (t=16-26 s) the person ROLLS the band before bagging it (t=28-38 s). In the bag it is a roll/fold about
  2/3 of the bag width (~100 mm). The flat 141 mm slab does not fit the real 155 mm bag with 3 mm clearance either.
  Options for the coordinator: (a) a packer mode that rolls/folds the band item (new goal construction, like GX011136); (b) a twin task
  change: the band starts rolled (task/scene change, no precedent); (c) Level 2.

RULING 1, 705bcec1: FITS -> capacity fix requested
  Source scratchpad/f1o/705bcec1/ (a1.jpg t=1 s sleeved stack, a7.jpg t=7.5 s card entering a sleeve): sleeve ~1.4-1.5 card widths
  (card 80 mm) -> ~112-120 mm. Twin sleeves were .102.
  twin_w112 (l4g fixes1c/<sid>/twin_w112, scene.py md5 2008a590 -> 2ff63014; sleeve size (.14,.102)->(.14,.112), cells (20,14)->(20,16),
  1 comment line + 1 task notes sentence; script scratchpad/f1o/mk705.py) -> uploaded to film_reexport/fixer1o/<sid>/twin + REQUEST.md.
  The film agent is exporting it on l4j (flat rest; the old ACCEPTED export used fold rest; flat is correct per the user's bag rule).
  It writes out/<sid>/; the old export moves to out_prev/.
  NEXT when it lands: pack (cfg as before; run8 was the best), L1, standalone L1 (l1_acc.sh), then stage with a twin+goal
  (stage_twin.sh twin_w112 ...; check that no fixes_staged/<sid> exists: none at 23:00Z). FIX.md must record the geometry fix + measurement.

RULING 2, GX011136 wrap mode: NOT BUILT YET (design notes)
  Goal (ref_doab/goal.json): foot_roller pose (-0.152,-0.28,0.789); lid_hinge 1.52, flaps -/+1.6 (carton CLOSED); bag_seal closed.
  Checks: seal closed; containment roller in bag >=.95; roller in carton >=.95; bag in carton >=.9 (fraction of bag points); joints.
  Carton (twin/assets/carton.usda): an end-loading sleeve, inner x -0.123..+0.125 (248 mm), y +-0.047, z +-0.045 (local);
  the top panel is FIXED; the lid + 2 flaps are hinged at the +x end. Roller = stacked Cylinders (barrel_i r 21-28 mm) + others (OBB 219x71x71).
  Bag 310x170 (lip .02), interior ~290x150. Twin cfg file: none yet (l4h fixes1g/cfg/).
  Plan: cfg {"wrap": {"plastic_bag": {...}}} gated mode in a packer copy (isaac_pack_1o.py base = deployed).
  - Cross-section: the bag as a tube around the roller axis with a perimeter-preserving rounded square (2*(vhi-vlo) ~300 mm ->
    ~84x84 with r~21 mm). It fits the 94x90 inner section, and the film is >= ~11 mm from the barrel OBB corners (check against
    the real _collider_obbs, incl. whatever makes the 71 mm OBB).
  - Length: roller centred; per end ~35 mm of tube + seam/lip beyond the roller ends, but only ~14.5 mm to each end wall.
    The ends must fold: an inward cuff (tube end tucked into the tube, offset ~3.5 mm inward) or end flaps folded flat over the roller
    end. A flat 150-170 mm seam does NOT fit the 94 mm carton width, so it must be folded/cuffed.
  - Lid/flaps: the goal closes them. Either hold the carton open during the drape and close it after, or start the film inside and close.
  - The seal must close (seal strips move with the lips via L1.apply_deformable_points). A seal that won't close -> Level 2.
  - The gate is unchanged. Regression on 2 passing scenes (85eb pack6, bad9 run4 = lifted; plus a keep_length one, e.g. 3cf90ff run1).

GATED PACKER TWEAKS (isaac_pack_1m.py 4da7f740, copied to l4g fixes1c/isaac_pack_1o.py): regression running (q1o.sh, log q1o.out)
  on 85eb86699 (vs pack6) and bad9780a (vs run4, cfg clear_m .005). RESULT: both still pass (gate + L1). 85eb: identical clearance/stretch;
  bad9: top clearance 4.75 -> 4.52 mm, stretch 3.156 -> 3.154. So the regression is clean, but the tweak makes no scene newly pass
  (GX011138 0.80 -> 1.08 mm, still a capacity problem; e0c9 unchanged), so it is NOT swapped in. Rebase it onto fixer1n's 1n4 when needed.
  Note: keep_out (lifted) is NOT cfg-gated; align "obb" is. Do not swap it in before the regression matches and fixer1n is told.

A1 BATCH (l4g fixes1c/m1_1m.out, packer 3ce23105): 1 pass / 6
  - 2243fac5: PASS (gate true, L1 pass). NOT staged: no accepted film bundle. Its bundle is film_reexport/fixer1b/<sid>/isaac
    (scene.usda 65358d92, built from the custom twin fixes/<sid>/staged on l4h; no ACCEPTED marker, no out/<sid>). l1_acc.sh failed
    (no out/<sid>). fixes_staged/<sid>/ holds only an old a1/ subdir (goal_a1, pack_sim_result; no VERIFY/ACCEPTED).
    -> Coordinator: which bundle counts as accepted for 2243 (fixer1b's flat export of the staged twin)? Then standalone L1 + stage.
  - 0953fb97: ring_03 (bag_2 centre ring) containment 0: vertex_fraction 0.52 (pocket rule) while the gate passes post-drape.
    drape 5.0 s (cfg1o/, run o1) was WORSE: zip_seal_4 open + ring_03 + ring_06. Not a drape-length issue; diagnose the pocket around the
    centre ring (top film over ring_03 at L1 time). Keep cfg/ drape 3.0.
  - e0c9e555: gate false: 80 film points "inside" backing_card in plastic_bag_1 (evaluator _film_inside_item: inside a collider OR in a
    hollow enclosed along 6 rays, i.e. under the card's bridge between card_end1/2). Same-session L1 passes (m1). The 1o packer (o1) does not
    fix it (same 80; L1 then fails bobby_pin_02). Next: find which film points (top/bottom) are in the card's hollow; likely top film
    sagging under the bridge, or bottom film inside the card hull (card height 0.2 mm, lifted mode, start all-film distance 0.97 mm).
  - 77a9ce61: seals open (seal_initial, seal_1, seal_2) + source_band_00 containment 0.58 + more -> seals -> Level 2 per rule; band containment to diagnose.
  - 019fe16c t0000: green pens not in packing_sleeve (containment 0) -> diagnose.
  - d678405: unstable; plastic_box_1/2 not in bags; box_latch_3 separate -> diagnose.
  - 019fe1e1, 0ebed0ea: start state first (applicators drift 19/14 mm; ring_3 21 mm, unstable). Not started.

WAITING
- 7ea35b0d: Release K (doab_eval 55662132) not deployed (l4g f2e5e8bc). Then as in STATE_1m.
- 2dc16d71 (twin_d95, l4e) and 91ab9c25 (twin_w85, l4i): film agent still exporting. Then as in STATE_1m.
- 36c262a5: done.
