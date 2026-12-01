fixer1m state, 2026-11-13 ~22:45Z (successor: read this, then STATE_1l.md)
- Claims: 5 queue rows -> fixer1m (scratchpad/f1m/claim1m.py, flock, 664): 2dc16d71, 36c262a5, 91ab9c25, GX011136, GX011138.
  7ea35b0d and the a1 list are not in the film-bag-pouch queue (other families; fixer1n confirmed).
- l4g ~/rss/fixes1c stage_pack/ref/twin.sh: agent field = fixer1m (backups *.bak_1m).
- stage_ref.sh now has the guard: STAGE_INTO_EXISTING=1, plus REF_RUN (default ref1g) and REF_BUNDLE (default acc_bundle) env vars.
  Backup: stage_ref.sh.bak_1m_guard.
- Packer protocol with fixer1n (a7af9624d1f298916): copy, test, back up, swap, then message. fixer1n is swapping isaac_pack_1n3.py
  (standing / carried / extra_items; cfg-gated), base 3ce23105. Check the md5 before any edit.
- Work files: scratchpad/f1m/ (cav2.py = K frame replication, cav4.py = fitted frame, patch_obb.py, patch_relax.py, pack_dbg*.py, REQ_2dc.md).

DONE
- 36c262a5: re-staged INTO the existing dir (STAGE_INTO_EXISTING=1 REF_RUN=ref1k REF_BUNDLE=acc_bundle_new stage_ref.sh <sid> accept).
  VERIFY 96f69690 = the current out/ bundle, ref goal 26/26 stable, ACCEPTED rewritten. FIX.md has a re-stage note.
  Old staging is backed up at l4g fixes1c/<sid>/staged_bak_1m. Status row appended. Release agent a9a5d1626ca41b2b5 told.

WAITING
- 7ea35b0d: root cause found = Release K's start frame. K carried the twin spec pose, but the exported start points of the stacked cases had
  settled 0.4..2.9 mm lower (case_01..08). So the cavity frames sat too high, and the inserts read 1-3 mm below the cavity floor (03-08 OUT).
  Offline (pxr only), a frame fitted from case_tets.npz vertices -> start points puts all 8 inserts IN (local z 2.1-2.4 mm, xy <0.03 mm).
  The goal poses are already consistent; no rebuild is needed.
  The K agent (a61367a9b91a95434) took the fix: doab_eval 55662132 (unit_softframe; cavity_7ea35b0d pins 8/8 pass).
  It will send the md5 when K deploys; l4i slots are busy until its gate ends.
  NEXT: on the deployed K, run L1 with the existing goal (l4g fixes1c/<sid>: film/isaac, twin incl. twin_info_overrides.json, ref_doab/goal.json),
  then standalone L1 on the accepted bundle, then stage (STAGE_INTO_EXISTING only if the dir exists).
  FIX.md must cite "user decision 2026-11-13: open cases get a cavity" (and K md5).
- 2dc16d71: measured from the source (f1l/r2dc/c19.5-c21.0): a closed case (52x48) hangs in a bag about 2 case sizes deep
  (~95-100 mm) and ~105-120 mm wide at the mouth. So it FITS the real bag. The twin bag (.10,.075) has a 58 mm interior.
  twin_d95 (l4g fixes1c/<sid>/twin_d95: size (.10,.095), cells/lip/positions unchanged, a scene.py comment + one task notes sentence;
  base = the staged twin, md5 22e084f6 -> 6cf06971) is uploaded to film_reexport/fixer1m/<sid>/twin + REQUEST.md.
  Film agent ae01b5308bd9551b6 is exporting it on l4e -> out/<sid>/ and will message.
  NEXT: pack (pilots4.sh on l4g with BUNDLE / or pg on l4h), L1, standalone L1, then STAGE_INTO_EXISTING=1 stage_twin.sh with twin_d95
  (a staged dir exists: DIFF.patch, FIX.md (BAG-FLAT text), VERIFY, staged_twin). Status row.
- 91ab9c25: the film agent is exporting twin_w85 on l4i -> out/<sid>/ (will message). NEXT as in STATE_1k (pack, L1,
  STAGE_INTO_EXISTING=1 stage_twin.sh twin_w85, FIX.md ROUND 4).
- a1 re-pilots: pilots4.sh m1 is running on l4g (1 job at a time; log l4g fixes1c/m1_1m.out) with the deployed packer 3ce23105, for
  0953fb97, 2243fac5, e0c9e555, 77a9ce61, 019fe16c t0000, d678. Old runs (pre-fix packers) failed: 0953 ring_03 in bag_2 = 0;
  2243 clip_batch_2_6 in bag_2 = 0; e0c9 gate false; 77a9 seals open + band containment; 019fe16c unstable, pens not in sleeve;
  d678 latch, seal, box not in bag. 705bcec1: sleeve_1 tent 2.63 mm (run8; best) -> same lifted/film-length class as GX011138.
  019fe1e1 and 0ebed0ea: dirs only (BUNDLE, film); need the start state first.

NEEDS A DECISION (report to the coordinator)
- GX011138: the min point is an edge midpoint, not the ramp shape:
  (a) the grid align (point PCA) left the band's collider OBB yawed 2.4 deg past the plateau;
  (b) the relax drew the bag corners in under the items, and edges from them cut the band.
  The fixes, cfg "align":"obb" + a lifted-only relax keep-out (l4h fixes1g/isaac_pack_1m.py md5 4da7f740, NOT deployed, NOT regressed),
  took it from 0.80 to 1.08 mm. The remaining gap is film length: 7.3 mm cells, a 144x12.5 mm band (OBB) in a 155 mm interior.
  Wrapping with 3 mm clearance needs ~170 mm of top film. This is a capacity-class problem: source measurement + capacity precedent
  (like 2dc/91ab), or a coordinator ruling. No threshold changes were made.
- GX011136: "translate the bag into the box" cannot be done flat. The bag is 330x170 mm flat (interior 300x150); the carton is
  250x98x94 mm (world x -0.275..-0.025, y -0.329..-0.231). The roller is 219x71x71 (the goal puts it in the box).
  The packer keeps the bottom film flat, so the bag needs a wrapped/folded start shape around the roller = a new packer mode
  (like the standing-pouch drape). Ask before building it. Its seal goes to Level 2 if it won't close.
