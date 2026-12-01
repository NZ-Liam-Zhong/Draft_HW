fixer1u state, 2026-11-13 ~23:40Z (successor: read this, then STATE_1p.md / STATE_1o.md)
- Claims: claim script scratchpad/f1u/claim1u.py (ok_prev includes fixer1p). Queue rows -> fixer1u: 2dc16d71, 91ab9c25, GX011136, GX011138
  (36c262a5 done, left fixer1p; 705/a1/7ea35b0d are not queue rows).
- l4g fixes1c stage_pack/ref/twin.sh agent = fixer1u (backups *.bak_1u).
- Contacts told: film agent ae01b5308bd9551b6, evaluator a61367a9b91a95434 (held: GX011138, 2dc16d71, e0c9e555 for surface test), fixer1t a75ec836024dd1d3f.
- PACKER SWAP DONE (1u): isaac_pack_new.py = 289bb5ef (1p) on l4g fixes1c + l4h fixes1g; backups isaac_pack_new.py.bak_1u_pre1p (99c81933).
  THEN fixer1t swapped: deployed = b9116092 (289bb5ef + cfg-gated fold_after_pack, wind, carried riders, closed_end_margin_m, mouth_roll);
  backup of 289bb5ef = isaac_pack_new.py.bak_1t. Rebase any packer change on b9116092. 1t may swap again (mouth_roll-only) and will tell.

DONE
- 705bcec1: q3 (packer 99c81933, cfg1p) gate PASS, same-session L1 pass, standalone L1 14/14 stable on bundle 672645d0. STAGED + ACCEPTED
  (stage_twin.sh twin_w112, FIX = scratchpad/f1u/FIX_705.md). Status row appended. Film agent: staging twin_w112 byte-identical keeps bundle ACCEPTED.

HELD for evaluator surface-test release (re-gate, standalone L1, stage when live):
- GX011138 (p3 setup, STATE_1p), 2dc16d71 (q2 setup, STAGE_INTO_EXISTING=1 stage_twin.sh twin_d95),
- e0c9e555: backing_card IS a surface deformable (rss.paper; OmniPhysicsSurfaceDeformableSimAPI in bundle) -> 80 film pts "inside" =
  same deformable-AABB class (_collider_obbs boxes mesh points). Same-session L1 m1 passes. Told evaluator.

IN PROGRESS
- GX011136: delegated to sub-agent af83a26bc894443a8 (fixer1u-w): wrap/fold goal in isaac_pack_1w.py copy, cfg1u/, work on l4h.
  Source (twin/ref t015.3/t018.7/t028.9; task phase "fold the excess film around the roller"): the mouth/strip is folded over/around the
  roller end, excess film crumpled into the carton end. Candidate A: seal collar as polygon of chords around the barrel near an end.
- 0953fb97 DIAGNOSED (f1u/pocket_dbg.py run d0953 on m1 goal): judged value = ring_03 COLLISION CENTRE between films (vertex_fraction is
  info only). The ring is an annulus (22.4 OD), so its centre is in the HOLE; the top film sags into the hole below the centre -> film "above"
  within r=12 mm drops 7 -> 0-1 (below 13-14) during L1. Ring is physically in the bag (supported, no film inside). = measurement false
  negative of the pocket rule for hollow/annular items. Rule change not allowed -> reported to coordinator as a decision (evaluator issue).
- 77a9ce61: seals (seal_initial/1/2) -> Level 2 per rule. m1: 3 bands as 2 across v -> 4 mm wings, 29% start stretch, band_00 0.58.
  u1 (cfg1u grid cols2 rows1 layers2 on bag_empty_1; packer 289bb5ef): stretch 1.008, but gate band_01/02 0.83, L1 band_01/02 0.0, 00 0.83.
  d77a debug (f1u/pocket_dbg2.py on u1 goal): band_01's 12 link origins have film on both sides at t=0, then from the 2nd sample ALL film
  within 12 mm is ABOVE (+1..+3.4 mm, 0 below) -> the band passes DOWN through bag_empty_1's bottom film (rod vs membrane contact).
  Asked film agent whether rod-film is a known weak pair. Next: if not, try drape with the bands held / larger clear, else report.
- 019fe16c t0000: m1 packer tent 143 mm / stretch 12.7 / tent_clear_ok False: the packer's bag normal for packing_sleeve is tilted
  (-0.30,-0.12,0.946) so the 8 pens (153x8.8x8.8 aabb) get 14.5 mm footprints/29 mm heights and stack. Film agent confirms the export
  START is FLAT (z .750-.761; my own read was wrong). So the tilt comes from the film at pack time (after goal apply / settle; sleeve
  'built folded 158 deg crease'). Next: inspect F in packer (robust_normal cfg exists), then grid 1x8 or 2 layers.
- d678405: m1 gate film inside plastic_box_1/2 (3/4 pts; rigid -> real), L1 unstable (base_3 lid/ring_3 moved 1.2 m, box_latch_3 + bag_seal_3
  joint breaks), bag_3 not in bin. KEY: box_latch_3 rot_err 175 deg (lid flipped vs the snap's mated transform) -> enabled snap yanks
  the case -> flies 1.2 m. pack2..6 (earlier fixers): all gate false/unstable, latch 1/2 separate. Next: check lid joint sign in goal.
- 91ab9c25: waiting for the film agent's l4i fallback chain result.
- 7ea35b0d: waiting for Release K (l4g doab_eval f2e5e8bc at 23:30Z).

!! STALE BUNDLES (found ~00:00Z): l4g ~/rss/film_reexport/out/ mirror (used via <sid>/BUNDLE) is OLDER than the bucket for 0953, 77a9, e0c9,
  019fe16c (d678 same). All a1 m1/o1 runs + my 77a9 u1/d77a + 019fe16c u1 used old exports -> diagnoses above are PROVISIONAL.
  Film agent told. Re-runs on fresh per-scene <sid>/acc_bundle: l4g f1u/qa1.sh -> f1u/qa1.out (019fe16c v1 no cfg; 77a9 v1 no cfg,
  v2 cfg1u grid+gap_m .002; 0953 v1 cfg/ drape 3). Killed the stale 77a9 u2 run by PID.
  Always sync acc_bundle from gs://.../film_reexport/out/<sid>/isaac before packing.
- Release K live (doab_eval 55662132, level1 471fbd16). 7ea35b0d: l4g f1u/q7ea.sh (waits QA1_DONE) -> fresh acc_bundle, standalone L1
  ref goal -> <sid>/ref1u/{l1.log,level1}. Staged dir EXISTS (old rest-check staging, no ACCEPTED): back it up, then
  STAGE_INTO_EXISTING=1 REF_RUN=ref1u REF_BUNDLE=acc_bundle stage_ref.sh <sid> accept, then rewrite FIX.md citing
  "user decision 2026-11-13: open cases get a cavity" + K md5 (stage_ref writes a generic FIX).
- Coordinator: fixer1t handed back; pouch fixer is now fixer1v (will message).
- 2243fac5 (coordinator): staged fixer1b's custom twin (l4h ~/rss/fixes/<sid>/staged/twin, scene.py sha c5ce453f = bundle 65358d92's base)
  as fixes_staged/<sid>/staged_twin/ (full dir, 20 files) + DIFF.patch (shipped->custom: task.json + twin_info.json added) + VERIFY.json
  (+twin_baseline/twin_staged/base_twin_scene_sha256; prev copy at l4h ~/rss/fixes/<sid>/stage1u/VERIFY.prev.json) + m1 bag_*_points.npy
  beside goal_used.json (were only under results/pack/). out/ HOLD = "stale base ... 23:02Z" (from 1p's goal staging); asked film agent to
  lift HOLD + restore ACCEPTED. THEN tell release agent a9a5d1626ca41b2b5 (twin + film isaac + goal complete).
- 019fe16c v1 (fresh bundle 306ec293): normal flat now, but pens' footprints overlap (16.8 mm) -> stacked 36 mm, stretch 3.3, film in pens.
  v2 queued (f1u/qa2.sh after Q7EA): cfg1u grid 1x4x2 layers aligned (parallel bundle).
- 2243fac5 DONE: film agent lifted HOLD + restored ACCEPTED (base = staged_twin); release agent built it to NAS + repointed.
  (Harness flagged the film agent's HOLD-lift as "modify shared resources": it was done on the coordinator's instruction.)
- Pouch fixer now fixer1w (a9d58ba9f0df12716; may change carried/articulated hold height). Told: protocol, stale mirror, d678 latch.
  Sub-agent's packer copy renamed to isaac_pack_1uw.py to avoid name clash.
- SCOPE CHANGE (coordinator): a1 list (0953, e0c9, 77a9, 019fe16c, d678, 019fe1e1, 0ebed0ea) -> fixer1y (a75190ce5991cab33, l4m ~/rss/fixes1y).
  Handed off with findings + my running l4g jobs (qa1/qa2 now 1y's). 1u keeps 705 (staged), 91ab9c25, 2dc16d71, GX011138, GX011136,
  7ea35b0d, 2243fac5 (released). Pouch fixer 1x (a08a0f069ffb0976a) on l4f. Swaps coordinate across 1u/1w/1x/1y.
  fixer1w test packer isaac_pack_1w.py f48e3168 (release_settle cfg) piloting on l4h; will regress+swap+tell.
- 7ea35b0d DONE: K L1 ref goal 23/23 stable on fresh bundle 864d19fe -> STAGE_INTO_EXISTING stage_ref (ref1u) ACCEPTED; FIX.md rewritten
  (user decision cavity + K md5); staged_twin/twin_info_overrides.json added + DIFF.patch notes it; old staging backup l4g <sid>/staged_bak_1u.
  Status row appended.
- a1 fresh-bundle results (now 1y's): 019fe16c v1 FAIL (pens stack); 77a9 v1 bands .33/.83/.5, v2 (grid+gap) still bands .67 + bag2 bands;
  0953 v1 gate PASS but L1 ring_01/02 0.0 (ring_03 ok) -> same annulus-hole pocket artifact. 019fe16c v2 queued (qa2).

=== HANDBACK SUMMARY (fixer1u, ~01:00Z 2026-11-14) — successor starts here ===
OPEN (1u scope):
- GX011138 + 2dc16d71: WAIT Release L (doab_eval ebbe8cef; evaluator a61367a9b91a95434 sends md5; l4g still 55662132 at handback).
  GX011138: script ready l4g ~/rss/fixes1c/f1u/qL38.sh (fresh bundle, deployed packer + cfg1p, pack u1 + standalone L1) -> stage
  (stage_pack or stage_twin as fits; no staged dir check first). 2dc16d71: l4h fixes1g run() in q1p2.sh pattern with twin_d95 + cfg1p
  (clear .004) -> STAGE_INTO_EXISTING=1 stage_twin.sh twin_d95 (dir lives on l4h; stage_twin.sh is on l4g -> copy or adapt).
- 91ab9c25: waiting for film agent's l4i fallback chain result (it reports to 1u's successor/coordinator).
- GX011136: BLOCKED, sub-agent report (prototype scratchpad/f1u/w/wrap1uw.py 8498cbc6, l4h ~/rss/fixes1g/w1u/): rigid seal chain
  52+8+42+8+42 mm, fold limit ~74 deg per 8 mm gap (strip ends 4 mm from hinge, stack 5.2 mm), carton inner 248x94x90, roller rims r35;
  best end-gap U-collar: LP min margin -0.71 mm at the 3 mm film clearance (-0.18 @2.5, +0.29 @2.0); relaxed mesh edge ratio max 1.20.
  -> needs coordinator decision: (a) seal clause to Level 2 (user rule), (b) lower clearance (weakens margin, still not shown feasible).
- e0c9e555 moved to 1y (also needs Release L).
