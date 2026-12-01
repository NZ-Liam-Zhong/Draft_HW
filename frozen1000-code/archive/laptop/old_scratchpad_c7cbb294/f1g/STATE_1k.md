fixer1k state, 2026-11-13 ~22:40Z (successor: read this, then STATE_1i.md for older context)
- Claims: 30 film-bag-pouch rows fixer1i -> fixer1k (claim1k.py; queue CSV mode 664 kept).
- l4g ~/rss/fixes1c stage_pack/ref/twin.sh: the agent field and the ACCEPTED/FIX text now say fixer1k (backups *.bak_1k).
  stage_pack and stage_twin refuse an existing dir unless STAGE_INTO_EXISTING=1. stage_ref always refuses.
- Scripts piped over ssh: an apostrophe inside ssh '...' breaks quoting, so write a local file and use ssh 'bash -s' < file.
  Never pkill -f a pattern that is in your own ssh command line (it killed my session; use pgrep "[x]yz").

DONE
- 019fe0df: STAGED + ACCEPTED into the existing dir (STAGE_INTO_EXISTING=1). The closure distance check moved unchanged to
  level2_checks_fixer2[held_closed] + native_coverage_fixer2 (twin_l2/task.json). L1 uses the fold1 goal (fold1i lf):
  film check PASS 1/1, stable (0.251 m), on the ACCEPTED bundle c9fc9c5b. FIX.md replaces the stale "PASS (no edit)". Status row added.
- fe814b8a: reference goal PASS 18/18 (q1g1, accepted bundle c05a3c59 = bucket) -> stage_ref accept. STAGED + ACCEPTED.
- GX011440: the release agent confirms all 3 landed on the NAS (FILM ccdf40a4, TWIN 1a663053 twin_sewn, GOAL). I refreshed the
  fixes_staged ACCEPTED and VERIFY.kind/twin_staged (backups *.bak_1k) and appended a status row "released".
- Packer (isaac_pack_new.py, deployed on l4g fixes1c AND l4h fixes1g, md5 f9a1025f; backups .bak_1k*; regression on 3cf90ff
  matches run1 exactly: gate PASS, L1 PASS stable, same clearances). Three tested fixes:
  (1) self-item: a nested bag is skipped as an item of itself in the start-clearance and gate loops.
  (2) goal deformable_points: a bag the goal places by points (2dc16d71) is fitted onto the GOAL shape, not its start.
      Before this, the cases went to the goal and the bags stayed at start, 0.47 m apart.
  (3) articulated links: links that apply_goal left at their start pose are moved rigidly with the frame link
      (res.articulated_links_moved). On 2dc16d71 nothing needed moving (Asset is multi-body, so apply_goal moves both links).
      The goal "joints" (hinge = pi) are still not written to USD link poses; the closed lid already gives a 13.5 mm block, so not blocking.

RUNNING / WAITING
- 91ab9c25: twin_w85 (l4g fixes1c/<sid>/twin_w85 = staged ROUND 3 + zip_bag_1/2 size (.09,.075) -> (.09,.085); length, cells,
  lip/seal unchanged; finished_bag_* FormedBagSpec unchanged; task.json notes sentence only).
  Uploaded to gs://.../film_reexport/fixer1k/<sid>/twin + REQUEST.md.
  Measurement: capsule 46 mm (REPORT.md). Source frames t021.00 (first bag insert), t030.00 (first seal), t074.00 (filled pile,
  r91/crop74.png) show the capsule spanning about half the bag width; bag/capsule ratio 1.7-2.4 (fixer1i) -> 85 mm per the ruling.
  The film agent (ae01b53) is exporting on l4i with FR_TWIN_URL; it will message when it lands in out/<sid>.
  NEXT: pack (pg.sh on l4h with the new bundle) + standalone L1, then STAGE_INTO_EXISTING=1 stage_twin.sh with twin_w85 and a
  FIX.md that adds ROUND 4 to the ROUND 3 text (keep the ROUND 3 collider note) + status row.
- c1bce19b: the film agent is exporting it (egoinfinity__, missing-34 rebuild) to film_reexport/fixer1g/<sid>/ (not out/).
- 26552dad/5c4a7756/b9f27076: no export needed (the out/ exports exist; pouch_ids.txt lacked the egoinfinity__ prefix).
  q1g2 (pouch_ids2.txt, prefixed) is running their reference L1 now; then q1g3 (GX011112 ACCG).
- 36c262a5: already staged (fixer1g) on bundle 04fa7e75, but out/ is now 96f69690 (newer export). rv36.sh on l4g re-runs
  the ref L1 on the new bundle -> rv36.out (RV36_DONE). If PASS: re-stage needs STAGE_INTO_EXISTING (stage_ref refuses always;
  write VERIFY/ACCEPTED by hand or add the guard). If FAIL: treat as a new failure.
- ce2ee245: passes ref L1 (q1g1) but has no out/ export; already staged ROUND 4 (PASS). Nothing to do.

q1g1 TRIAGE (29 rows): 3 PASS (36c262a5, ce2ee245, fe814b8a), 22 FAIL, 4 SKIP (3 -> q1g2, c1bce19b -> film agent).
  Unstable (FAIL): 2dc16d71, 6dd5c6df, bec580c8, f36866f8, 019ff5d7, 019ff0a1.

STILL PENDING (not started unless noted)
- GX011138: self-item fixed; now the tent fails -1.53 mm vs resistance_band_1 (143 mm band in a 155 mm interior, instruction_card
  pokes past v by 2 mm). Needs a cfg layout (grid/centre, a recorded layout tweak), then the nested outer pass.
- 2dc16d71: after fixes (2)/(3) the cases sit centred in the zip bags, but the tent is -0.86 mm vs case_1. The case is
  52x49x13.5 mm in a 92x58 mm interior: wrapping the 49 mm side needs about 2*(49+13.5)=125 mm of film vs about 116 mm.
  This looks like a twin capacity bug like 91ab9c25 -> needs a source measurement + coordinator ruling (not acted on).
  Also nested: when an inner bag is an item of collection_bag, the packer still reads its START points/OBB
  (item_points/_collider_obbs); it should use new_points[inner] (the tent) -> packer bug, not yet fixed.
- Standing-pouch drape mode (39fc7ea2, then 81aae: "bag normal not up") - needs new code; per rules it's a NEW MECHANISM?
  It is a packer mode, not a sim mechanism; fixer1i's list says pilot it. Ask the coordinator if unsure.
- GX011136 (plastic_bag tent -0.19 mm; translate the bag into the box, then pack; a seal that won't close -> Level 2), GX011112 (q1g3),
  019fdbd0 (pack), 6dd5c6df (unstable; diagnose), a1 list: 0953fb97, 2243fac5, e0c9e555, 705bcec1, 77a9ce61, 019fe16c t0000,
  d678, 019fe1e1, 0ebed0ea. 7ea35b0d waits for Release K.
