fixer1ab state, 2026-11-14 ~00:45Z (successor: read this, then f1x/STATE_1x.md). Packer on l4f fixes1x is now cd9a565b (deployed). Laptop files: scratchpad/f1ab/ (claim1ab.py, ref6/ = 6dd5c6df source frames).
MACHINE: rss-fix-l4f.asia-southeast1-c.domino-514406, ~/rss/fixes1x. Level 2 has drained (load ~5-20). My queue runner: q1ab.sh LIST (lines: SID RUN CFG|- [PACKER|-] [GOAL] [TWIN]).
  l1_acc_sp.sh SID RUN SRC [TWIN] = standalone L1 on a bucket bundle. stage_twin_1ab.sh = stage_twin.sh with agent fixer1ab (it skips symlinked level1 dirs: rsync level1 by hand).
  doab_dbg/ = debug copy of Release K doab_eval (DBG fields in the bag support detail). Never use it for verdicts.
PACKER: SWAPPED by fixer1w: isaac_pack_new.py = cd9a565b (b9116092 + release_settle + 1x fold_after_pack flat-rest fix) on l4g/l4h, and on l4f fixes1x (backup .bak_1w).
  Regression (keys unset): my A/B on 85eb8669 + 3cf90ff9 (reg/): goal poses identical, film <=0.1 mm, gate identical, L1 T. Rulings 3 done.
CLAIMS: fixer1x rows -> fixer1ab (flock 0664); c1bce19b (both rows) released (claimed_by empty). 61ffc4dc failure_detail now ends with "HELD FOR RELEASE L".
EVALUATOR (a61367a9b91a95434): Release L (film-inside surface test, 61ffc4dc) mid-gate on l4i; it will send the md5. Release M (doab_eval 7feff196, staged) fixes the c06c7816
  false negative (bag-normal support test re-tested on the plane of the bottom film under the item). Its run on y6c: all 8 wallets 1.0, pass, stable.
RESULTS
 019ff0a1 t0193: STAGED + ACCEPTED. d4 = drape_s 4 (packer 1w4), goal_noseal, twin_l2. Gate PASS; standalone L1 on 0a73dea3 9/9 stable. Status row added; release agent told.
   rs1 (release_settle) blew the sleeve open: not usable here.
 c06c7816: wallets do NOT fall through. The L1 containment 0 was an evaluator false negative: the bag normal was tilted 2-6.5 deg, inherited from the sagging
   export-start mailer stack. -> When Release M is live: rerun standalone L1 of y6c (goal y6c/goal.json, cfg1x y6c = layout tweak z+6 mm + clear_m .003) on the bucket bundle 07fbb805, then stage (stage_pack-style).
 61ffc4dc: held for Release L; re-gate when its md5 arrives.
 6dd5c6df: NOT changed. The source shows 4 cartons fit each mailer and the flap folds closed (t005/t019/t021). Source measurement from the twin camera back-projection
   (uncalibrated; ratios only): empty mailer total length/width 1.42, carton/total length ~0.72-0.78 (twin 0.73), so carton/body ~0.86 (twin 0.82). Mapped to
   the twin's 245 mm width, that's a body of ~294 mm (+-15) vs the twin's 290. So the source does NOT support a larger mailer beyond ~1-2%, but 277.8 needs >=~300.
   The shortfall comes from the sim skin (film particle radius 4 mm, 15.5 mm item-to-seam gap), not the mailer size. Reported to the user for a decision; nothing sent to the film agent.
 b9f27076: the A-frame fails. af22 (22 deg, 8 mm top gap, deployed packer): gate F; bag_1 fell over in the drape (goal axis horizontal), L1 upright -0.10/-0.01/-0.15.
   af22rs / af25g8rs (release_settle): bags topple, upright bag_1 -0.98/-0.93, seals open. The soft 0.6 mm film pouches cannot hold each other up. 3 tries; stopped.
   Goal builder: b9f27076/af/make_goal_af.py LEAN OUT TOPGAP B3OFF (run from the scene dir). Note: the bag mouth is at rest -x (spec quat yaw 180).
 26552dad d4 (standing + drape_s 4): gate F (3 band pts), L1 unstable (film drift 15/9 mm median), rubber_band_022 .69 / 024 .875. Standing pouches sag; not solved.
 39fc7ea2 d4 (g1 cfg + drape_s 4): gate T, L1 unstable; upright pouch_1-4 .28-.44, pouch_4/5 containment .70 (standing pouches fall, as in b9f27076). Still no queue row for 39fc7ea2.
 NEW (coordinator, 00:35Z): claimed 019ff5e2 seg_2 + 019fd5ca seg_2 (were fixer1ac). Film agent told I am the contact for both.
   019ff5e2: out/ twin_w86 bundle f91ec36b synced to l4f fixes1x/<sid> (twin, twin_l2, twin_w86, ref_doab copied from l4h fixes1g). Pack on twin_w86 + goal_noseal:
     w1 (drape_s 4, default clear): tent 0.71 < 2.28 mm; w2 clear_m .005: -2.01; w3 .0075: -2.44 (more clearance = worse: the width binds). NEXT: find the binding item
     (red_device vs device_lanyard) and try a recorded layout tweak (lanyard closer to / beside the device along the bag axis), or check capacity vs the source (86 +-8 mm).
   019fd5ca: wait for the film agent's ACCEPTED re-export (not a369526d). 019fe1eb (n1 blue_file 0, gate cotton_sachet 7 pts) and 5c4a7756 (tent 2.55<2.88) not touched.
 81aae: left with Level 2.
