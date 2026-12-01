fixer1ae state, 2026-11-14 ~01:05Z (successor: read this, then f1ab/STATE_1ab.md). Laptop: scratchpad/f1ae/ (claim1ae.py, src/ = source frames of the 3 pouch scenes).
MACHINE: rss-fix-l4f.asia-southeast1-c.domino-514406, ~/rss/fixes1x. Queue runner q1ae.sh LIST (= q1ab.sh; lines: SID RUN CFG|- [PACKER|-] [GOAL] [TWIN]); one list per qAE<n>.txt/.out.
  Packer deployed isaac_pack_new.py cd9a565b (unchanged by me). All bundles checked == gs://.../film_reexport/out/<sid>/isaac md5.
CLAIMS: all 11 fixer1ab rows -> fixer1ae (flock, 0664). Film agent ae01b5308bd9551b6 told I'm its pouch contact.
RESULTS / IN FLIGHT
 6dd5c6df: twin change done = twin305 (mailer_01..07 size 0.29->0.305, cells kept so task vertex indices are valid; CHANGE_1ae.md).
   Uploaded gs://.../film_reexport/fixer1ae/<sid>/twin/. Film agent re-exporting on l4g (flat rest, full VERIFY -> out/<sid>, prev in out_prev).
   NEXT: when ACCEPTED md5 arrives: sync out/<sid>/isaac to acc_bundle, twin=twin305 (copy is in <sid>/twin305), pack + fold_after_pack (cfg from x5b: clear_m .005 + fold) , L1, stage.
 5c4a7756: user decision 2026-11-14 applied: twin_l2 = twin_roll with the 2 roll distance checks moved unchanged to level2_checks_fixer2[rolled_closed] + native_coverage_fixer2.
   u1 (4x3 centred grid) bag_1 exploded (bag_1 overlaps bag_2 mouth end; bag_2 items under it). u2 (bag_1 lowered) NaN. u3 = fixer1q bag poses + 3x4 closed-end grid (f1ae/cfg_u3.json) running.
 26552dad: no upright check in the task; source t062.96/t032 shows bags lying shingled -> goal f1ae/goal_flat.json (both bags flat in white bin). f2 (3x2x2 grid): GATE T, L1 checks T, stable,
   but deformable_goal_ok F (film pts inside rubber_band_003: 2, 006: 1). f3 = drape_s 6 + clear_m .003 running.
 39fc7ea2: source shows pouches in a dense row leaning on each other/stock. Goal f1ae/goal_lean7.json (each target tilted 7 deg, top 5 mm off the standing stock pouch beside it), run l7 (qAE4).
 b9f27076: source: pouches lean shingled on the bin wall + a dense pile of packets. Wall-lean goal (f1ae/goal_wall.json) only 65.5% inside the region (y<=.388): the 64 mm bin wall is
   lower than the 112 mm pouch, so a pouch leaning on it overhangs. The twin's stock bags lie flat (stated twin simplification). -> DECISION to coordinator. Not run.
 019ff5e2: binding item = red_device (95x39x16.5 mm; lanyard beside it across the bag -> 48 mm block in 64.6 mm interior). lt1 = lanyard on top of device (f1ae/cfg_lt.json) running.
 019fe1eb: g1 = grid 2x1x2 (files stacked, sachet beside along u) running.
 c06c7816 (Release M) / 61ffc4dc (Release L): waiting for the evaluator's announcements. 019fd5ca: waiting for film agent ACCEPTED real-film export.

UPDATE ~01:30Z (all runs finished; nothing running of mine on l4f)
 26552dad f3 (drape_s 6, clear_m .003, cfg f1ae/cfg_flat3.json): gate T, L1 checks T, stable, deformable_goal_ok F: 1 film pt in rubber_band_012 (f2: 3 pts). Drift max 4.2 mm.
   NEXT: one more step (e.g. clear_m .004 or drape_s 8), then standalone L1 (l1_acc_sp.sh) + stage if clean.
 39fc7ea2 l7 (lean on stock 7 deg): gate T, L1 F: pouches slump/fall (upright .22-.83, drift 3-9 cm, 20/100 tie checks fail). The soft target film
   (FILM 1 MPa, 1 mm) buckles; the twin's own stock pouches (same product in the source: printed laminate, hang slot) use STOCK_FILM 10 MPa
   + an authored bottom bearing patch "to stand on their own". -> PROPOSAL to coordinator (material change, not applied).
 5c4a7756 u3 (cfg_u3): finite, gate F: all 20 clasp containments 0 with film_supports_item False, bag normals tilted 1.7-1.9 deg
   (bag_1 lies over bag_2's mouth end) -> likely the c06c7816 false-negative family; re-gate when Release M is live. u1/u2 = NaN (film overlap).
 019ff5e2 lt1 (lanyard on top of device, cfg_lt.json): TENT FIXED, gate T, L1 only fails distance(adhesive_label, red_device) 47.5 mm > 15 mm.
   lt2 (+ fixer1n precedent extra_items label): gate F, L1 lanyard containment .67 and label distance 46.7 mm. NEXT: place the label centred on
   the device back (cfg poses / goal deformable points) on top of lt1's layout; check gate detail of lt2 first.
 019fe1eb g1 (cfg_g1: files stacked, sachet beside): gate F: 4 film pts in cotton_sachet (n1: 7) -- thin soft sachet; probably the Release L
   film-inside-surface family (cf. 61ffc4dc) -> re-gate when L is live; blue_file (top of stack) containment 0 in gate + L1: unexplained, look next.
 NEW ROWS (claimed_by fixer1ae by fixer1af): 019ff5d7 ("no goal state settled with all six checks", STALE re-score pending), GX011422
   ("clear bag cannot hold the black device"), GX011112 (PARKED: tape snaps wait on fixer1z's exporter total-load fix). Not started.
 fixer1af will send the md5 of a fixed packer (release_settle no longer resets other deformables); coordinate before relying on release_settle.
 PACKER SWAP (fixer1af, after handback): announced l4f fixes1x isaac_pack_new.py -> 73a3fc43 (backup .bak_cd9a565b); at ~01:45Z l4f STILL cd9a565b, and a q1ae.sh qAG1.txt queue (not started by fixer1ae) was packing 26552dad -- check md5 before relying on either. Only changes behaviour with cfg release_settle
   (other deformables re-attached live; new key release_settle.other_deformables live|start). Regression with keys unset: goals identical <=0.04 mm. None of my cfgs use release_settle.
 RELEASE M LIVE (evaluator a61367a9b91a95434, after handback): all 11 VMs: doab_eval 9187b244, level1 242f62f7, twin_info 8b7a634c, measure_start 1423756b.
   c06c7816: y6c goal + bundle 07fbb805 -> all 8 wallets pass (film-plane fallback) -> run standalone L1 (l1_acc_sp.sh) on 07fbb805, then stage.
   61ffc4dc: film-inside test now uses the item's real mesh (open sheet encloses nothing) -> re-gate now, then L1 + stage.
   Also re-gate under M: 5c4a7756 u3 (tilted-bag support false negative?) and 019fe1eb g1 (film pts in the thin soft sachet).
   Both c06c7816 and 61ffc4dc are also queued with the evaluator's re-score service.
