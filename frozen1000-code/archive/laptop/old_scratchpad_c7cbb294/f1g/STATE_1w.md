fixer1w state, 2026-11-14 ~00:40Z (successor: read this, then STATE_1v.md). Work files: scratchpad/f1w/ (claim1w.py, mark_held.py, summ.py,
  isaac_pack_1w*.py, release_block.py, 1x.patch, src/). On l4h fixes1g: summ1w.py <sid>/<run> summarises a pack (release_settle, gate, L1).
SCOPE (coordinator): hinged cases in bags (f36866f8, c03acad4, bec580c8, 8c34603b) + packer hold-height fix + 019fe1f5 (held for L).
  Pouch/tent/unstable/5c4a rows: fixer1x -> now fixer1ab (a815c34e353cb9012). a1 list: fixer1y (a75190ce5991cab33, l4m).
  Bag-specific: fixer1aa (a4d82cc284f7357f7; successor of 1u) -- building cfg-gated wrap mode for GX011136 ON TOP of cd9a565b.
VMs: l4j still running Level 2 jobs at 00:15Z (load 44; new level2.py started 00:14) -> NOT used. Used l4h fixes1g + l4g fixes1c (1 job).
PACKER: SWAPPED 00:35Z. isaac_pack_new.py = cd9a565b on l4g fixes1c + l4h fixes1g (backup .bak_1w = b9116092). md5 sent to 1aa, 1ab, 1y.
  cd9a565b = b9116092 + cfg "release_settle" {min_s,max_s} (fixer1w) + fixer1x fold_after_pack flat-rest topology (5 lines).
  release_settle (goal mode): after drape(+fold): PhysX poses -> USD, film written, held kinematic off + _a1hold_ joints disabled, reattach,
  settle until item & film speed < 5 mm/s (START rule); goal poses := settled poses (item frames, other links by body path, carried riders,
  other rigid bodies moved > 1 mm); other deformables (stock bags etc.) moved > 0.5 mm -> goal deformable_points; gate on settled state;
  unsettled at max_s -> gate F. Report: pack_result["release_settle"] (item_tilt_deg = TOTAL rotation incl. yaw).
  Regression keys unset: reg1w4 on l4g (3cf90ff/85eb/bad9 gate T L1 T; GX011138 gate F L1 T = same as b9116092 regbase_w) + 1ab A/B pass.
DONE: c03acad4 w3 (cfg1w_a: release_settle only) gate T, L1 PASS; standalone L1 18/18 stable on fe3a21b2 -> STAGED + ACCEPTED (stage1w.sh),
  status row, queue row resolved. 019fe1f5 queue detail prefixed "[HELD for Release L ...]" (claim kept fixer1w) -> re-gate when L is live.
OPEN:
 f36866f8 (twin_l2, goal_noseal): release shows the scene is unstable: cases yaw 50-140 deg and bags/seal strips slide 2-8 cm; with min 3 s
   (w6) it never settles in 6 s (items 3-5 cm/s throughout). w5 (cfg1w_b, no bag lowering, 1.5 s) gate T but L1 F (bag_3 creeps, film in cases).
   Geometry: left_bin inner x .421-.799 y .201-.485 floor .764; packed bags (y .2085-.2835) lie on stock_bag_1/3/5 (y .209-.283, top .769);
   stock_case_1/3/5 at y .288-.330 (to z .781) only 4.5 mm past the bag +y edge; bag mouths/seal strips at +x. Persistent drive suspected
   (seal-strip mechanism of twin_l2 open seal, or the tented film pulling). NEXT: find the force (trace seal strips vs cases in a settle;
   try a layout tweak moving bags/cases -y 4 mm away from the stock cases, recorded), else report.
 bec580c8 (cfg1w_a = i2 cfg + release_settle): w2 (1w2) gate T + in-session L1 PASS; w3 (1w3) gate T, in-session L1 F case_5 only, but
   STANDALONE L1 EXPLODES (bodies 20-44 cm, 23-61 film pts in cases). Settle tumbles cases 13-155 deg. All 12 stock bags show ~38 mm max disp
   (uniform -> suspicious: start not at rest, or a frame mismatch deform_ref vs live). NEXT: compare in-session vs standalone L1 start;
   check whether writing the stock bags' points is what breaks standalone (w2 without them passed in-session).
 8c34603b (cfg1w_a = c1 cfg + release_settle): settles fine (1 s, small drift) but gate F: plastic_box_3|ziplock_bag_3 14 film pts (c1 had 3
   pre-release -> tent problem, not hold height); ring_4/ring_5 in ziplock_bag_4 fail film_supports_item. Not diagnosed further.
 Pending film agent (ae01b5308bd9551b6, reports to me): 019ff5e2 seg_2 twin_w86 ACCEPTED in film_reexport/out (scene.usda f91ec36b; VERIFY PASS,
   L1 4/5 shipped 2/5). pe_bag rest shape flat but restBendAngles = restShapeDefault (154 deg at sewn edge/lip, not zero) -> NEEDS COORDINATOR
   CALL vs the "rest shape stays flat" ruling before packing TW=twin_w86. 019fd5ca re-export on l4f still pending (don't use a369526d).
 Other rows still claimed fixer1w outside my scope list: GX011112, 019fe0df, 019ffb05, ce2ee245, 019fdbd0(staged), 019feb95, 019ff122,
   019ff5d7, 019ff5e2, GX011422, fe814b8a, 019fd5ca, GX011141(staged), f36866f8, bec580c8, 8c34603b, 019fe1f5.
