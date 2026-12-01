fixer1ak state, 2026-11-14 ~05:20Z (handed back). Successor: read this, then f1ag/STATE_1ah.md (SESSION 4).
Laptop: scratchpad/f1ak/ (claim1ak.py, resolve_1ak.py, status_row.py, mk_*_1ak.py, *_ana_1ak.py, FIX_5c4a.md, REQUEST_91ab.md).
MACHINE: rss-fix-l4f ~/rss/fixes1x (32 cores). Runner q1ae.sh LIST; my lists qAK<n>.txt/.out. Live: Release N (doab_eval 7bc4ab57,
level1 9df9422c), packer isaac_pack_new.py 71a8cdae. A stale gsutil (pid 1098483, 6 h old, fixes_staged cp) on l4f is NOT mine - untouched.
My tools on l4f: f1ak_exp.sh SID LABEL TWINDIR (= f1ah_exp.sh -> SID/f1ak/LABEL); f1ak_exp91.sh (same + RSS_SOFT_UNCAP=off + bag_test drop
capsule_base_1:zip_bag_1); l1rep_1ak.sh SID TWIN GOAL OUTPREFIX N (standalone L1 repeats); stage_twin_1ak.sh (stage_twin_1ah with agent
fixer1ak); f1ak_stack.py USD (parcel layer/payload z); pocket_ana_1ak.py / pocket_axis_1ak.py / zmap_1ak.py (bag pocket analysis of a goal);
slot_ana_1ak.py (39fc pouch x-gaps vs stock faces); coll_1ak.py (collider list). NB: isaac python needs OMNI_KIT_ACCEPT_EULA=YES.
CLAIMS: superseding claim rows appended for all 15 fixer1ah rows (line ~234-248).

DONE
 5c4a7756: STAGED ACCEPTED fixes_staged/5c4a7756929b483c8b1c59e1b05bf7ad (stage_twin_1ak.sh; twin_l2r region tweak 110 mm + EXPLICIT FLAT goal
   shapes for BOTH bags = as-built restShapePoints translated (mk_5c4a_flatgoal_1ak.py, goal f1ak/goal_flat2.json, cfg f1ak/cfg_p2.json);
   p1 (bag_1 only) left bag_2 jolting 3 m/s). Pack p2 gate PASS; standalone L1 Release N 3/3 PASS stable on d86a4506. FIX = f1ak/FIX.md.
   Status row + fix-queue resolution appended; release agent (a9a5d1626ca41b2b5) told (goal+twin, no film change).
 6dd5c6df: PARKED "blocked: film fidelity under load (f7b/f1zb)" (coordinator). Option (a) failed in 6 trial exports (f1ak/fa..fg, flatter
   filled_mailer at 15-17 mm pitch, and 1/1.5/2 mm background skins at 21-25 mm pitch): RSS rest state ALWAYS has payloads stacked at exactly
   15.0 mm pitch (rigid payloads through the 1 mm E2e8 film) and the top 1-2 slide/eject (66-729 mm); fa passed the gate (18.5 mm) only after a
   slide. Numbers sent to fixer 7b and fixer 1zb (exporter/library backlog; both ack'd: SuperDex rigid-vs-shell contact under load). 2b07abad
   stays released. Nothing sent to the film agent.

WAITING
 91ab9c25: bag-drop regression of twin_w85 = the widened zip bags (85 mm at 10 cells = 8.5 mm particle spacing vs shipped 7.5 mm), NOT the
   components colliders (accepted 91e9aab8 has the same 49 colliders). Twin fix tw_c12: zip bag cells (12,10)->(12,12) only. Trial exports
   (flat + uncap=off): c10 (as is) rest STRICT 6.7 mm, drop THROUGH; c11 through; c12 rest STRICT 6.5 mm, drop in_or_on 3/3 (84 film pts, =
   shipped). Uploaded gs://.../film_reexport/fixer1ak/<sid>/twin (scene.py 19aa32b1) + REQUEST.md; film agent (ae01b5308bd9551b6) asked to
   export flat + RSS_SOFT_UNCAP=off + full VERIFY. On ACCEPTED: sync acc_bundle, pack (capsules in zip bags), L1 x3, stage (twin change: cells;
   roundtrip arena overflow = tool_limit note). 91e9aab8 stays released meanwhile. Convex-hull charms NOT approved.
 2dc16d71: DONE, STAGED ACCEPTED (fixes_staged/<sid>, staged over the earlier non-accepted staging with STAGE_INTO_EXISTING=1). twin_d95
   (zip bag 75->95 mm capacity), rN1 goal + ring_03/04 re-seated in case_2 at z .7750 (f1ak/gB, goal dde07398); Release O L1 5/5 PASS stable
   (rB_r1-3, rBx_r1-2); z .7740 variant 2/3. Baseline twin = film_reexport/src/<sid>/twin = NAS twin. Status + resolution rows appended,
   release agent told; RELEASED to NAS by the release agent (FILM+GOAL pair, backup .pre_pair). (Shared packer is now 31400aa0 - no re-pack was needed.)
 2dc16d71 UPDATE (Release O live on l4f 06:02Z: doab_eval 3ba10266, twin_info dd087855): rN1 goal re-run x3 (l4f fixes1x/<sid>/
   f1ak/gO/goal.json = rN1/goal_GATE_FAILED.json + npy, 30377d6b; runs rN1O_r1..r3): zip bags in collection_bag 1.0 in all 3; all 3 STABLE;
   run 2 PASS 102/102; runs 1 and 3 fail only ring_03/ring_04 in case_2 (final 1.0, hold-window min 0.0: ring origin z .7709 vs case_2 box_lo
   .7706 -> transient ~1 mm dips through the thin case floor). NEXT: goal-side ring seating in case_2 (e.g. re-pack with the rings lifted
   0.5-1 mm / centred on the case_2 floor, compare case_1 which holds), then 3 stable runs -> stage STAGE_INTO_EXISTING=1. Evaluator2 told.
 2dc16d71 (history): evaluator defect, coordinator sent it to evaluator2 (a7f35667289a6af98) as Release O: bag_pocket uses spec +z as the film normal,
   but open_collection_bag (twin pouch_geometry.py) maps its layers to the +-y walls of an open liner sack in the bin. On rN1 goal: along z
   above 0 / below 2 film pts; along y zip_bag_1 50/26, zip_bag_2 50/46 (pocketed). Workspace copied to l4f fixes1x/<sid> (acc_bundle bf2fadd0,
   twin_d95, rN1). WHEN O LANDS: re-score rN1 (goal = rN1/goal_GATE_FAILED.json + its *_points.npy; copy to goal.json), l1rep_1ak.sh x3,
   stage STAGE_INTO_EXISTING=1 if stable 3/3 (see STATE_1aa.md for the stage_twin twin_d95 route). Rule unchanged.
 39fc7ea2 (bundle 910e46da, twin f1ah/tw_2st): per-slot lean that rests on the stock columns, goal maker f1ak/mk_39fc_goal_slots_1ak.py
   (args "tilts" dx). Findings: the old 7 deg lean is fine for clearance (packed pouch only ~25-30 mm thick); the failures were (i) bottom-corner
   ties in the tent ramp -> standing_wing_margin_m .003->.018 + grid 5x2x2 (exactly 20 ties) fixes most, (ii) pouch falls are chaotic run to
   run. Runs (cfg f1ak/cfg_s*.json, goal f1ak/goal_s1 = 7/7/5.5/5.5/5.5 deg dx 1.5 mm):
     s3 (wing .012) all upright, 5 ties, tie_030 unstable; s4 (wing .018) gate PASS stable, 4 ties (k=10 corner); s5/s6 (dv -.005) no better;
     s7 (wing .018, 5x2x2) gate PASS stable deformable_ok, 2 ties at .875 (pouch_3); s7b (same) pouch_1 region .94 + 3 ties, unstable;
     s8 (wing .012 5x2x2) pouch_3 fell; s9 (wing .024) / s10 (clear .004) pouch_1/3 fell;
     s11 (s7 cfg + goal_s11: pouch_3 6.5 deg) gate PASS, ALL CHECKS PASS, deformable_ok, NOT stable (ties 090/100 slid 70-80 mm inside pouch_5).
     s12/s13 (s11 + drape_s 6 / 8): ALL CHECKS PASS again, deformable_ok (s13 gate PASS), NOT stable: 1-3 of 100 ties slide 60-80 mm
       inside their pouch in the L1 settle (s12 tie_044/070, s13 tie_050/059/060; mostly the top column of the block, k=9/18/19).
   SESSION 2 (coordinator: seat the ties at their settled rest before release, or a denser grid; ask rather than relax):
     s14/s15 (s11 + packer release_settle {2-6 s} / {3-10 s}): s14 STABLE, but the 8 stock pouches (re-attached at their drape-perturbed
       live shape) moved 30-147 mm in the release and knocked pouch_2 over (region .54/.48, upright .84/.46) -> fail.
     s16 (s14 + release_settle other_deformables "start"): STABLE, deformable_goal_ok, fails only pouch_1 region 0.947 (< .95), tie_070 .75,
       tie_086 .875 and pouch_4_seal OPEN (seal broke in the release). Stock pouches still move 20-76 mm in the release (not written to goal):
       the stock_pouch shells are not at rest in Isaac = the film-under-load family (7b/1zb), which drives the residual chaos.
     Next candidates: s16 + grid gap_m .001 / cols 4 x rows 2 x layers 3 (denser, less free volume), pouch_1 tilt 6 deg (region margin),
       release_settle max_s 4. Seal opening in the release: if it persists, precedent = seals that will not close at L1 go to L2 unchanged.
   => checks now pass consistently without release (s11/s12/s13: only 1-3 ties slide); with release (s16) stable but 4 near-misses. Ideas not tried: tie block
      lower / tighter (cols 4 x rows 2 x layers 3 = 24 slots, or gap_m .001), drape_s 12, or a release_settle pass for the ties.
   NEXT: once a run is stable, standalone L1 x3 (l1rep_1ak.sh SID f1ah/tw_2st <run>/goal.json ...); only then tell the film agent 910e46da passes
   (send level1_result path) and stage (stage_twin_1ak.sh, twin f1ah/tw_2st, kind twin change ruling 1 + 2-stack layout + lean goal; FIX
   from f1ah/CHANGE_39fc_1ah.md + the recorded in-bag tweaks: lean per slot, wing margin .018, grid 5x2x2, drape_s).

UNCHANGED / NOT STARTED
 b9f27076, 61ffc4dc: blocked on 7b (now handing off to 1zb). 019fd5ca: out/<sid> still the ACCEPTED 16:24Z 11-13 export; no new re-export.
 019ff5d7: a fresh verdict exists now: Release M targeted re-score 2026-11-14T03:47Z = NOT SHOWN (doability_l1_rerun_20261113_results.csv).
   Scene: label onto red device + spring_cord + device into packing_bag sleeve, into white tray (film out/<sid> ACCEPTED, 08:05Z). The film
   agent's L1 (old goal) fails device/cord in bag (0) and label distance 19.2 mm. Coordinator (session 2): build the packed goal, L1 x3, stage.
   Bundle 45e8eb5b + twin synced to l4f fixes1x/<sid> (acc_bundle, twin). Checks: device + spring_cord in packing_bag >= .95, bag + device in
   finished_region (tray frame, z .006-.115), label centroid to housing centre <= 12 mm, packing_bag_seal closed.
   GEOMETRY / PLAN (not run yet):
   - red_device = articulation /root/Robots/Device (frame body .../housing, 32 g; start CENTER (.112,-.015,.971) tilted 30 deg about x on a
     static support; device asset is flat at identity, label face = local +z). Goal orientation identity (label up).
   - adhesive_label is BONDED to the housing (OmniPhysicsVtxXformAttachment adhesive_label_bonded_housing_attachment): it must move rigidly
     with the device (goal deformable_points = start label points x device rigid delta), else the bond yanks it.
   - spring_cord is a CLOSED rod threaded through the device eyelet (local +.0351 x) with a 90 mm helix hanging down: it must also move
     rigidly with the device (packer cfg "carried": {"spring_cord": "red_device"}; rods move per segment), but after rotating the device flat
     the helix points down/sideways - it needs re-posing beside the device without unthreading (rotate the cord about the eyelet so the helix
     lies along the device side, 20+ mm off its axis, inside the 125 x 95 mm bag). The packer pops goal deformable_points for non-bags, so the
     label points must be added to the packed goal.json AFTER the pack (device delta from pack_result / goal pose).
   - packing_bag start: flat on the table at x .4975-.6437, y -.238..-.1425 (rest flat, 1.5 mm). Target: on top of the tray stock layer
     (in-tray stock_device_00..14 boxes z .7647-.7773 + their StockSleeves, tray centre (-.295,-.052,.756), yaw -.055); bag pose = rigid delta.
   - Seal: try "closed"; precedent if it will not hold at L1: move the seal check unchanged to Level 2 (as 019ff5e2 twin_l2).
   - Model: 019ff5e2 (f1ah/FIX_019ff5e2.md) and its doability notes (stiff film needs a tent; label on device top face).
 GX011112 parked (fixer1z exporter); 26552dad, GX011422, 019ff0a1, 019fe1eb, 019ff5e2, c06c7816: DONE rows carried by the claim (no action).
Nothing of mine running at handback except what the handback says.
