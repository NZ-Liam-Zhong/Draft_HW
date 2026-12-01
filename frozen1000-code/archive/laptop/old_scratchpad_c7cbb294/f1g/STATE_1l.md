fixer1l state, 2026-11-13 ~22:35Z (successor: read this, then STATE_1k.md, then STATE_1i.md)
- Claims: 30 film-bag-pouch rows moved from fixer1k to fixer1l (scratchpad/f1g/claim1l.py; flock; queue CSV mode 664 kept).
- l4g ~/rss/fixes1c stage_pack/ref/twin.sh: the agent field and the ACCEPTED/FIX text now say fixer1l (backups *.bak_1l).
- Work files: scratchpad/f1l/ (pack_nest.py = the deployed packer, patch_nest.py, pg1l.sh, reg1l.sh, cfg_GX011138.json, r2dc/ = 2dc16d71 frames).

DONE
- Packer bug fix (ruling 4: nested bags read the inner bags' start points). Deployed as isaac_pack_new.py on l4g fixes1c and l4h fixes1g,
  md5 3ce23105 (backups .bak_1l_nest = f9a1025f). The changes:
  * Inner bags are packed first (topological order).
  * For the outer bag, an inner bag's item points = its TENT (new_points) plus its contents.
  * move_item(): moving an inner bag moves its tent points and all its contents. Its prim xform is never touched.
  * The stacking/footprint is padded by the inner film's rest offset.
  * In the outer clearance loop, an inner bag's box = its tent AABB in the outer frame (was _collider_obbs from the USD start points).
  * Inner bags are not held kinematic.
  * Every rigid item's goal pose is refreshed after the loop.
  Regression on 3cf90ff (reg1l, l4g): gate PASS, L1 PASS stable, items and clearances identical to run1.
  On GX011138 the outer pass now reads the zip_bag tent (bubble_mailer footprint ok, height 18.6 mm).
- 36c262a5: rv36 re-check on the new out/ bundle 96f69690 = PASS (stable). NOT yet re-staged: stage_ref always refuses, so write
  VERIFY.json/ACCEPTED by hand (or add the STAGE_INTO_EXISTING guard to stage_ref.sh), using l4g fixes1c/<sid>/ref1k as the run dir.

IN PROGRESS
- GX011138 (ruling 3): cfg l4h fixes1g/cfg/<sid>.json = grid zip_bag 1x1x2 (card and band centred; the card is now inside the interior).
  Pilot n1: the tent went from -1.53 to +0.80 mm clear of resistance_band_1; it needs 3.0 mm. The tent is in lifted mode: the band is 141 mm in a
  155 mm interior (7 mm to each u seam, cm 3.5 mm). The lifted ramp cuts the corner near the u seams.
  Next: inspect where the min point is (u-seam edge midpoints?). Options: the seam_gap note path; a smoother lifted ramp (a packer change,
  so regress again). Do not change any threshold.
- 2dc16d71 (ruling 1): source clip copied to scratchpad/f1l/r2dc/clip.mp4 (from NAS Finished_Scenes/rss/_sources/egoinfinity/<sid>/clip.mp4).
  Frames are in r2dc/fr/. A case is in a bag at t=19.5-21 s (h19.5..h21.0.jpg; crops c19.5..c21.0.png not yet viewed). The packed bag is
  held up at t=24 s (h24.0.jpg). t023 crop: the zip mouth held is ~190 px vs the case ~80 px (the same case on the tray, slightly farther)
  -> mouth about 2.0-2.4 case widths, about 105-120 mm. NOT finished: the bag depth (the twin's 0.075 side; 58 mm interior) is not yet measured.
  Twin: zip bags size=(.10,.075) cells (12,9) in scene.py line ~47. Case 52x49x13.5 mm.
  Next: measure the depth from the t19.5-21 frames, decide fit, widen the size, then a REQUEST to the film agent (ae01b5308bd9551b6),
  pack, L1, and stage into the existing dir.
- 7ea35b0d (coordinator: work it now; Release K = l4i ~/rss/isaac_doab_relK, doab_eval 66f23d08, not yet deployed; everywhere else
  is still f2e5e8bc).
  Debug: l4i /tmp/cavdbg_goal{,_case_moved}/l1/level1_result.json. The bundle and goal are in l4i ~/rss/isaac_doab/regress/cases/cavity_7ea35b0d.
  Source: l4g fixes1c/<sid> (twin/twin_info_overrides.json, film/isaac, ref_doab/goal.json).
  Findings so far:
  * The cases are SoftSpec deformables with world-space points. The goal pose is applied to the prim as a world transform, so a pose of
    (-0.78,0.16,0.04, yaw -0.45) maps the start points (0.365,0.025,0.771, yaw .45) to about (-0.443,0.026,0.812, yaw 0).
  * Release K's cavity frame = the twin_info start pose (world; checked) carried by the Kabsch motion start->now. deform_ref = the pre-goal start (L1 line 598).
  * Cavity: case local [-.0357,-.0776,.002]..[.0357,.0776,.0085].
  * insert_02 passes: case_02 points bottom 0.7998, insert 0.8028.
  * insert_03 fails at 0.0: bottom 0.8091, insert 0.8123, and the xy centres match. So the cause is likely the cavity yaw (case_02 aabb x 94 mm vs case_03 80.5 mm,
    i.e. different final yaws; inserts are yaw -0.1 or 0) or the insert's extent vs the 71x155 cavity.
  Next: with ~/rss/isaac/bin/python + pxr only (no sim) on l4g, replicate: the start points, the goal transform, the Kabsch frame and the insert
  collider points vs the cavity. Then rebuild the case poses (target yaw -0.10 like the assembled stacks, cases stacked on the assembled_* tops) and each
  insert pose = case frame + cavity centre. Run L1 with relK (copy it to l4g as a separate dir, or run on l4i). FIX.md must cite "user decision 2026-11-13:
  open cases get a cavity". Stage only after K deploys and a standalone L1 on the accepted bundle.

NOT STARTED (carried over)
- Standing-pouch drape mode (ruling 2: approved as packer tooling; 39fc7ea2, then 81aae; regress 2 passing scenes after).
- 91ab9c25: waiting on the film agent's twin_w85 export (see STATE_1k).
- q1g2: 26552dad ref L1 FAIL (some checks false; read l4g fixes1c/q1g2.out). 5c4a7756/b9f27076 still running. Then q1g3 (GX011112).
- c1bce19b (waits on the film agent), GX011136, 019fdbd0, 6dd5c6df, the a1 list, and the 22 failing triage rows.
