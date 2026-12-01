fixer1ah state, 2026-11-14 ~02:47Z (handed back; nothing of mine running on l4f) (successor: read this, then f1ag/STATE_1ag.md, f1ae/STATE_1ae.md). Laptop: scratchpad/f1ah/
(claim1ah.py, claim1ah_aa.py, status_row.py, FIX_*.md, mk_39fc_2st.py, mk_b9f2_r56.py).
MACHINE: rss-fix-l4f ~/rss/fixes1x. Runner q1ae.sh LIST; my lists qAH<n>.txt/.out/.sh. Evaluator on l4f = Release M (doab_eval 9187b244, level1
242f62f7). Packer isaac_pack_new.py 73a3fc43. Release N (2dc16d71 articulation tie) NOT live at 02:35Z (ledger last doab_eval 02:07:44Z).
My tools on l4f (private copies, nothing deployed):
  f1ah_exp.sh SID LABEL TWINDIR [settle]: trial film-pipe export (~/rss/film_reexport/pipe read-only, RSS_FR_REST_BEND=flat) + production
    isaac_check -> SID/f1ah/LABEL/. ~14 min per 39fc export.
  f1ah_chk/rss_isaac_export/isaac_check.py: copy with F1AH_DUMP=<name substrings> F1AH_DUMP_OUT=<json> -> start/end soft points.
  f1ah_doabdbg/: copy of Release M doab_eval/level1 adding detail.F1AH_DBG (centroid, pocket counts, pts box) to deformable-in-bag containment.
  f1ah_ext.py USD PREFIX: soft mesh extents/tilt from a scene.usda (isaac python).
  stage_twin_1ah.sh / stage_pack_1ah.sh = the 1ag scripts with agent fixer1ah.
CLAIMS: superseding claim rows appended (fix queue is append-only) for all 14 fixer1ag rows and for fixer1aa's 2dc16d71 + 91ab9c25.
  My aa-claim script also hit GX011136/GX011138 (fixer1aa DONE rows): superseding rows appended handing them back to fixer1aa.

DONE
 019ff5e2 seg_2: STAGED ACCEPTED (stage_twin_1ah.sh, twin_w86, goal ref_doab/goal.json, bundle de5c1cc6). Standalone L1 under Release M
   PASS 5/5 stable (r1M). FIX = f1ah/FIX_019ff5e2.md. Status row. Release agent RELEASED it to NAS (FILM+GOAL pair); re-score runs
   automatically from the RELEASE_LOG row (evaluator).
 c06c7816: STAGED ACCEPTED (stage_pack_1ah.sh y6c; fixer1x layout tweak). Standalone L1 Release M 16/16 stable on 07fbb805. FIX =
   f1ah/FIX_c06c.md. Status row. Release agent: queued goal-only, lands when the NAS film matches 07fbb805.

OPEN
 39fc7ea2: rest gate cause = the 33 mm stock_pouch shells hold their shape in RSS but flatten under load in Isaac; each pouch above sinks ~19 mm
   more (drops 19/38/58/77 mm). RSS settle 600 (s600) changes nothing (RSS state already at rest; same drops). FIX = tw_2st: two flat stacks
   3+2 side by side (y -.07/+.07, yaw 0, pitch .034, entity/material unchanged; mk_39fc_2st.py; CHANGE_1ah.md). Trial export + production
   isaac_check: ok + STRICT, worst drop 42 mm, peak 49 mm. Uploaded gs://.../film_reexport/fixer1ah/<sid>/twin (scene.py 0e0619fd, task
   08f462b8 unchanged); film agent asked to re-export (02:46Z). NEXT on ACCEPTED: sync out/<sid>/isaac -> acc_bundle, twin=f1ah/tw_2st, lean goal
   (f1ae/make_goal_lean.py, 7 deg on stock), pack, L1 (Release M), stage (stage_twin_1ah.sh, kind twin change ruling 1 + 2-stack layout).
   FILM AGENT (after handback): 39fc re-export from scene.py 0e0619fd RUNNING on l4e (flat rest bend, full VERIFY -> out/<sid>/; released
   864c89c3 backed up in out_prev/, auto-restored on FAIL with the FAIL kept in fixer1ah/<sid>/failed_export/). Its L1 replay uses the old
   doability goal drafted for the single stack -> containment flips there are expected; our pack + L1 is the real test.
   91ab9c25: its two twin_w85 depenetration-cap variants run on l4h (~02:35Z / 03:15Z); it will message results.
 b9f27076: DECISION NEEDED (sent to coordinator in handback). Isaac dumps (f1ah_chk debug isaac_check):
   failed export (30 deg, settle 100): back bags 1/4 fold over the 64 mm rim (top z .861 -> .825), front bags 3/6 tip forward and lie flat.
   s600 (same twin, 600-frame RSS settle): rest numbers pass STRICT (peaks 66-89 mm < 100) BUT back bags still fold over the rim and middle+front
     bags 2/3/5/6 fall flat (plane 39-43 -> 2-6 deg from horizontal).
   r56 (reclined so the back-bag top rests on the rim): passes STRICT (peaks 38-47 mm) BUT all six slump flat (33 -> 1-7 deg from horizontal).
   => with the twin film (1 MPa, 0.6 mm, 3 loose loops per bag) a filled bag cannot hold any lean above its support in Isaac; the gate passes
   only because the collapse stays under the motion limits. Not sent for re-export. Released version stays the restored b657cd53.
 5c4a7756 u3 under Release M (u3M): NOT the false-negative family. bag_1 (over bag_2 mouth end) blows up in L1 (film box z 124 m, unstable);
   bag_2 clasps 0 with 1-2 film pts inside items. Needs a new bag layout (no overlap); twin_l2 unchanged.
 61ffc4dc under Release L/M: gate PASS now (x1M, c4, c6, c4d3) but L1 card-in-bag 0: debug L1 (f1ah_doabdbg) shows the top film ends BELOW the
   card centroid (pocket counts 0 above / 8 below; card top .7718 above the bag box .7697): the film tunnels through the thin hair_tie_card
   SURFACE sheet during the L1 settle. Larger tent clear_m .004/.006 and drape_s 3 do not help. Next: card/film contact (soft-soft) ->
   film agent / exporter owner, or a pose with the card not under the closing seal.
 019fe1eb g1M (Release M): gate F, L1 blue_file + file_02 0: both files end ABOVE all pouch film (file_02 bottom .783 > film box top .7788;
   film points around centre: 0 above / 12 below). Hypothesis: pouch cells (12,8) = ~13x11 mm particle spacing vs 12 mm wide, 3 mm thick
   files -> the film passes between particles around them. Fix candidate: twin pouch cells finer (e.g. 24,16) + film re-export (not tried).
 6dd5c6df: film agent fallback chain still running; nothing in out/ (02:30Z).
 019fd5ca: out/ still the original-twin export (base original, 15:52Z 11-13); wait for the real re-export.
 2dc16d71 (from fixer1aa): wait Release N. Then l4h ~/rss/fixes1g/f1aa/qL2d.sh <fresh run>; zip_bag_1 bag_pocket -> recorded goal tweak;
   re-measure stability (2/4 unstable). Stage STAGE_INTO_EXISTING=1 stage_twin.sh twin_d95 (see STATE_1aa.md).
 91ab9c25 (from fixer1aa): wait for film agent depenetration-cap variants on twin_w85 (~02:35Z/03:15Z). Accept with roundtrip tool_limit
   note is approved. Convex-hull twin_w86 NOT approved.
 019ff5d7: still no fresh verdict in doability_l1_rerun_20261113_results.csv (last 2026-11-13T03:35).
 GX011112: parked (fixer1z exporter total-load fix). raw_81aae0002258: needs_decision row (status CSV), not touched.

=== SESSION 2 (coordinator decisions 2026-11-14, after handback) ===
81aae: row appended handing it to "evaluator" (upright-on-deformable check defect).
61ffc4dc: sent to fixer 7b (a1f0170406004f9d7) as a soft-on-soft tunnelling case; row appended PARKED / BLOCKED on 7b. 7b ack'd, queued.
Fixer 7b also got the 39fc/b9f2 Isaac film-fidelity numbers (same family as its rest-puff mapping item); it says keep the STOCK_FILM work going.
019fe1eb: finer pouch mesh APPROVED. tw_fine = twin with blue_pouch cells (24,16) (mk_019fe1eb_fine.py; CHANGE_1ah.md). Trial export with
  RSS_SOFT_CAP 0.5 (the film agent's setting; without it background files drift 62 mm): rest ok + STRICT. Pack on the trial bundle:
  cfg_g1 -> gate PASS, L1 file_02 ok, blue_file pocketed but 1 film pt inside; cfg_f1 (= g1 + clear_m .004) -> L1 PASS 5/5 stable,
  deformable_goal_ok, gate F (1 film pt in blue_file at pack time); cfg_f2 (+gap .006) worse. Uploaded gs://.../film_reexport/fixer1ah/<sid>/twin
  (scene f6202b32, task 43b796f3 unchanged); film agent asked to re-export (RSS_SOFT_CAP 0.5). NEXT on ACCEPTED: sync bundle, pack cfg_f1
  (try clear_m .0045/.005 if the gate still sees 1 pt), standalone L1 (Release M), stage_twin_1ah.sh (twin tw_fine; FIX from CHANGE_1ah.md).
5c4a7756: non-overlapping layout APPROVED. Geometry: two UNROLLED bags (rest films 214 / 208 mm x 130) cannot sit side by side (170 mm wide area)
  or end to end (330 mm) in packet_area -> twin_l2r = twin_l2 with the two containment(plastic_bag_i, packet_area) checks given an explicit region
  {ranges [.34,-.20,.51,.23], z 0-.1, note_fixer1ah} (100 mm toward the front; that strip is empty table; area was sized for ROLLED packets, source
  t079; rolling is L2). RECORD as region tweak / mention to coordinator (30% longer region).
  n1 overlap (my centre estimate wrong) tent fail; n2/n3 tent fail; n4 NaN. n5 (cfg_n5: bag_2 dy -.225, bag_1 dy +.011, 4 mm apart): stable,
  but bag_1 clasps end UNDER its bottom film (film above the clasp centre) and bag_2 points far below the table -> broken goal. n6 (bag_1
  turned 180 deg about its start centre (.2510,.1140)) same family. NEXT: inspect pack_result items/layers of n5 (are clasps placed on the
  table before the bag? bag_1 rest z), probably bag z deltas wrong for the new y (bag_2 dz -.0198 put film z .739 < table).
b9f27076: coordinator: apply (a) STOCK_FILM to stock AND targets by the 39fc precedent IF same product. EVIDENCE (f1ae/src/b9_t030/t065/t070,
  task text): the empty target bags are taken from the right-hand stack and the same clear zip-lock bags, filled, stand in the left bin ->
  same product; the twin already gives both one `film`. Caveat: 39fc STOCK_FILM was a printed-laminate pouch value set.
  Trials (mk_b9f2_mat.py): sf = STOCK_FILM verbatim (1e7, 1 mm, .3, r 3.5 mm, mu .6), 30 deg: rigid ok, deformables ok, stock peaks 30-69 mm,
    ALL six stay leaning (46-54 deg from horizontal; no fall-flat) BUT the tops still bend over the rim and stock_seal_1/4 slip 6.1 mm / 0.10 rad
    (tol 2 mm / 0.02) -> rest FAIL on mechanisms only.
  sy = stiffness only (1e7, thin): worse (stock 132-145 mm, a band thrown 0.84 m). sf40 (STOCK_FILM, 40 deg): worse (11 rigid over, 110 mm).
  sfr56 (STOCK_FILM + back-bag top on the rim, 56 deg): rest ok + STRICT (peaks ~50 mm, seals held) BUT Isaac dump: all six slump flat
    (31-34 -> 2-8 deg from horizontal) -> misleading pass, like r56/s600. NOT sent.
  RESULT: no variant gives a supported rest lean. Best = sf (leans hold, tops bend over the rim, 2 seals slip). Nothing sent to the film agent;
  released b657cd53 stays. Fixer 7b's film mapping fix is the open lever (it will test against b9f2/39fc twins).
5c4a n5 detail: bag_2 film crumpled to 122 mm during the drape (p95 speed spike 0.6 m/s at t=1.0 s); bag_1 clasps under its bottom film.
STATE at second handback (~03:45Z): nothing of mine running on l4f.

=== SESSION 3 (coordinator 2026-11-14 ~03:10Z) ===
b9f27076: PARKED "blocked: film mapping (f7b)" (row appended). b657cd53 stays released. Re-test l4f <sid>/f1ah/tw_sf and tw_sfr56 (f1ah_exp.sh
  + Isaac dump via f1ah_chk) when 7b's film mapping fix deploys. A pass needs: rest strict AND the dump showing the stock still leaning.
5c4a7756: twin_l2r region extension APPROVED (follows from the film-folds-to-L2 ruling). Region now [.34,-.21,.51,.23] (110 mm toward the front,
  empty table; x, z, 0.95 unchanged; scene RegionSpec + L2 copy unchanged - verified: only success.checks differ). FIX draft on l4f
  <sid>/FIX_draft_1ah.md (update 100 -> 110 mm, add L1 when it passes).
  Packs: n7 (16 mm gap) / n8 (bag_1 turned 180): bag_1 jolts 0.25-1.0 m/s in the drape (n7 NaN at 1.25 s); n9/n10 (bag_1 lowest point at the
  table, dz -.0119): bag_1 NaN at the first drape sample. bag_2 packs cleanly at every position tried (also u3M).
  FINDING: bag_1 is the top of the 8-bag start stack with settle_frames 90 (bag_2 is below it); its rest film droops ~12 mm over the stack
  edges, and placed flat on the table it either jolts (table level) or blows up (raised). NEXT: inspect bag_1 start points (droop/wrinkle),
  e.g. give bag_1 an explicit goal shape (deformable_points = bag_2's packed film moved by the bag_1 offset; counts equal 1454) or ask the
  evaluator/packer owner how to pack a bag whose start shape is draped.
2dc16d71 (Release N live: doab_eval 7bc4ab57, level1 9df9422c): l4h fixes1g/f1aa/qN_1ah.sh -> rN1 (packer 71a8cdae, bundle bf2fadd0):
  stable, 99/102; case_2/rings now OK; failing zip_bag_1 + zip_bag_2 in collection_bag (both 0), gate F (no goal.json -> no L1 repeats).
  Debug (l4h fixes1g/f1aa/f1ah_doabdbg = Release N + F1AH_DBG): both zip bags fully in the collection-bag box (in_box 1.0), but within
  r 15.9 mm of each centroid only 3-4 film pts, ALL below (0 above) -> the collection bag's top film is not over them (they sit on / out
  through the top film). Goal-side layout fix needed (rule unchanged): e.g. clear_m up / zip bags placed deeper under the tent plateau.

=== SESSION 4 (~03:30-04:30Z) ===
019fe1eb: DONE. Film ACCEPTED 5cbed67a (tw_fine). Packs on it (twin f1ah/tw_fine): clear_m .004 (Af1) and .005 (Af5) L1 PASS, .0045 fail
  (blue_file) -> sensitive; standalone L1 Release N 3/3 each, all PASS stable. Staged ACCEPTED with Af5 (stage_twin_1ah.sh), FIX f1ah/FIX.md,
  status row; RELEASED by the release agent (NAS FILM+GOAL pair). Gate F note: blue_file not yet pocketed in the tented pre-settle state.
39fc7ea2: film agent export of tw_2st = 910e46da: rest OK, VERIFY failed only on saved-goal L1 regression (old goal). Released 864c89c3 is back
  in out/. Film agent will publish 910e46da as ACCEPTED gated on OUR pack + standalone L1 (send it the level1_result path).
  l4f <sid>/acc_bundle = 910e46da now (old one in acc_bundle_864). Lean goal maker fixed for yaw 0: f1ah/make_goal_lean_2st.py
  (fixer1ae's had z -0.35 for the old 20 deg start). Packs (cfg f1ae/cfg_lean.json, twin f1ah/tw_2st):
    L7 (gap 18.4 mm, 7 deg) 96/115 unstable (pouch_2 region .60/upright .74, pouch_4 upright .36, ~16 ties); L10 97/115 unstable;
    L7g5 (gap 5 mm) 96/115 unstable (pouch_4 upright .52); L4g5 tent fail (pouch_3 1.21 < 3.0 mm).
  STOCK_FILM improved it (fixer1ae l7 had 20/100 tie fails + slumps), but the leaning row still is not stable. NEXT: look at which pouches
  fall (pouch_4: its stock neighbour face?), maybe ties 5x3x2 overfill the thicker shell (interior smaller with the 3.5 mm radius).
6dd5c6df (now mine; coordinator): twin305 rest failure reproduced on l4f (t305: payload_06 593, _07 528 mm). Cause: the authored 7-high
  existing parcel stack is not at rest in RSS; filled_mailer shells (33 mm) flatten to ~17 mm under load and the stack slides during the
  whole-scene construction settle. Original export: it had already slid (payload_07 at y -.33, z .81) and finished; twin305 exported it
  mid-slide. Baseline t290 (original twin) in my pipeline: rest ok (26.9 mm) -> pipeline matches.
  Layout variants all perturb the cloth green_cover settle -> cartons drift: t305s (4+3 along x) 8 cartons up to 90 mm, cover 140 mm;
  t305y (4+3 along y) payload_04 72.5 mm; t305t (3+2+2 along y) parcels fine but 12 cartons up to 81 mm, cover 222 mm.
  t305w (layout unchanged; existing_parcel_07 settle_frames 300 -> whole-scene settle): max drift 52 mm, 4 over tol (payload_06/07 ~50 mm,
    cartons ~42 mm), cover 89 mm -> closer but FAIL. t305w6 (600 frames): WORSE, payload_07 875 mm, cover 289 mm.
  CONCLUSION: the scene's construction settle (7-high pillow stack + 140-frame cloth cover under cartons) is chaotic; any change (the mailer
  length, stack layout, settle length) gives a different outcome. No twin sent. Options for the coordinator: (a) author the existing parcels
  without the pillow collapse (e.g. pitch at the payload thickness with a flat filled_mailer profile - a geometry change of background
  parcels), (b) export twin305 with the cover settled separately / fixed (exporter-side, film agent), (c) keep the original 290 mm export
  and solve the capacity issue another way. Released bundle (out_prev 2b07abad) stays.
39fc: L7g5 (5 mm gap) 96/115 unstable, pouch_4 upright .52; L4g5 tent fail. pouch_4 slot: stock columns only 48 mm apart; at an 18.4 mm gap
  pouch_4 (x .714-.747) overlaps stock_pouch_08 (x .743-.771). Not converged; film agent waits for a passing pack + L1 on 910e46da.
STATE at fourth handback: nothing of mine running.
91ab9c25 (film agent, after 4th handback): no film setting passes twin_w85. Charm pile holds only with shipped caps (uncap=off); capsule_base_1
  ends UNDER zip_bag_1 in every setting (twin-side: wider bag or components colliders); saved-goal L1 15/18 = shipped; roundtrip = MuJoCo arena
  tool_limit. out/<sid>/ restored to 91e9aab8 (original twin); failures in film_reexport/fixer1ah/<sid>/failed_export/. Hull twin e56fa58e
  still held. Options with the coordinator: (a) accept uncap=off + record the bag-drop regression, (b) test the hull twin, (c) fixer looks at
  the bag drop with the wider bag. Waiting for the ruling.
