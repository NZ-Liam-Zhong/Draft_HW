# l2d STATE (Level 2 dev lane: grasp slip/drop + finger force/closing-speed guard)
## Setup (done 2026-11-14)
- Census mine: ~/rss/l2dev/l2d/ref/mine.tsv (131 groups: 76 slip/drop, 55 finger force).
- Live toolkit extracted: ~/rss/l2dev/l2d/tk/rss (l2tk_340c8a78..., planner_lib.py md5 2852c47f...).
- Dev pool scripts: tk/l2djob.sh (copy of l2op l2job.sh; toolkit from jobpool/inputs/l2d/toolkit, out to jobpool/out/l2d, never publishes, arg6=repeats)
  and tk/l2dq.sh TKMD5 REPEATS PRIO TAG SID:K... (queues 'P_l2d_<jid>.md').
## Cluster 1: pencils (18 groups: 07720ed g0,4-11; d40ab1d g0,3,7,9,18,21,24; raw_6006659a86c0 g0; 916b2e03 g2 force)
- Symptom (old Nov-13 logs): top grasp, closed widths ~0, object moved 4 mm during close -> pencil squeezed out.
- Hypothesis: planner_lib.grasp_candidates clamps top-grasp TCP to zbot+0.020 (fingertips 5 mm above support) -> pads above a 6 mm pencil's equator.
- Repro jobs queued (live tk, repeats 1): l2d_base_{9597f5,5d700e,eca70b}_g0_340c8a -> jobpool/out/l2d/
## Inbox handled: 23:20Z pinning (jobs already pin own tgz+md5), 00:02Z bands (all mine band 4)
## Progress 23:15Z
- Patch v1 work/planner_lib.py md5 33f63a32 (base 23ca8515), diff ~/rss/l2dev/l2d/pencil_low_pinch.diff; toolkit l2tk_6517b5d5... uploaded to jobpool/inputs/l2d/toolkit.
  Offline numpy check (/tmp/l2d_gc_test.py): base picks tips 5.0 mm above support on a 6 mm pencil; patched 3.8 mm.
- base 07720ed g0 (live tk): now fails EARLIER: derive_goal "no free spot ... pencil_box_1" (placement lane, not mine) -> can't validate pencil fix there.
- Pending: base/pin jobs for d40ab1d g0 (5d700e), raw_6006659a86c0 g0 (eca70b); pin 07720ed (9597f5).
- Regression pick (thin strict passes): see ref/strict_ok.tsv; plan 10 thin-part groups (tag_pin/socket, card, sheet, pen, keycap, board).
## Progress 23:45Z
- base d40ab1d g0 & raw_6006 g0 reproduce: closed width 0, pencil pushed 4-5 mm, slipped.
- v1 (6517b5) d40ab1d g0: pencil stays put (0.3 mm), pads close on it (2.9-4.8 mm) but squeeze it out on lift (width -> 1.6 mm): tips (3.8 mm) still above equator of this 5 mm-tall pencil; v1 check (0.5 mm on S only) too lax.
- v2 planner_lib md5 234458b9 (toolkit db26e8ec...): check compares all band points below the tips vs pad-reach extremes (0.25 mm); level-0 thin cands rejected -> existing margin cascade gives tips at 2.3 mm. Offline OK on 5/6 mm pencils.
- Queued pin2: d40ab1d g0,g3; raw_6006 g0; 916b2e03 g2 (794413). pin_eca70b (v1) still running.
## Progress 00:20Z
- v2 d40ab1d g0 & raw_6006 g0: still slipped. d40ab1d: identical grasp to v1 (tips 3.8 mm, no margin shrink -> geometry check fine there);
  close -> width 2.9 mm on a 6 mm pencil = pads sink ~1.5 mm/side: hold target is F/k=15/4000=3.75 mm (cap 3 mm) past contact,
  a 6 g body cannot resist (mass ratio / depenetration cap) -> squeezed out on lift.
- v3 planner_lib md5 2113f317 (toolkit 435660da...): + force 5 N for parts m<20 g and height<25 mm. Queued pin3: d40ab1d g0,g7; raw_6006 g0; 07720ed g4.
- Still running v2: d40ab1d g3, 916b2e03 g2.
## Progress 00:36Z
- pin2 d40ab1d g3 (v2): slipped. pin3 07720ed g4: placement fail (not mine). Waiting pin3 d40ab1d g0,g7, raw_6006 g0; pin2 916b2e03 g2.
- Live LATEST still 340c8a (22:46Z).
- Cluster 2 = wallet bag insert cb12f671 (g2,6,8,10,12,14,16,18 finger_force; g0 lip closing speed). Code: gap_connector.bag_open_insert (l2op area -> NOTE before patch).
  Repro queued base_80ed84_g{12,14,6}_340c8a. Cluster 3 candidate: screw_out lid_screw (EM1-0699/0713/0721/0725, 10 groups).
## Progress 01:02Z
- pin3 (v3, 435660) d40ab1d g0: STRICT PASS but only 11th attempt (tmpl). d40ab1d g7: no_grasp (packed pencils, l2c lane). 07720ed: goal-pose fail.
- Diag build: work/planner_lib.py md5 202cec02 = v3 + 'l2d-diag' logs (raw pad overlaps at open pose, closed contacts). Toolkit cef3ea14. Jobs diag_{5d700e,eca70b}_g0_cef3ea.
  Hypothesis: open pads (3mm dyn graze allowed in hits_gripper) land on neighbour pencils. v3 saved as work/planner_lib.v3.py (2113f317).
- Wallet: base g6,g14 repro: g0 descends at open 0.08 onto wallet (aabb 96x206x25 mm) at t=12.6 -> 75-1460 N.
  Fix work/gc/gap_connector.py f64ebe40 (base fd38c9ae), diff bag_centre_fit.diff; toolkit 90692eee; jobs bagfit_80ed84_g{14,6,16}_90692e. base g12 still pending.
- Waiting: pin3 eca70b g0, pin2 794413 g2.
## Progress 01:20Z
- DIAG CONFIRMED (d40ab1d g0): at closed width the left pad overlaps neighbour pencils (pencil_3/4/39/40); grasp_ok only checks pads at w_open -> close sweep clamps/shoves neighbours, pencil never lifts.
- v4 = v3 + grasp_ok close-sweep check (pads at width+1mm and mid-width must pass hits_gripper) md5 361552bd, tk ea793224.
  v4a = base + sweep check only md5 7f5801b8, tk 99f11aed. Jobs v4_/v4a_ {5d700e g0,g3; eca70b g0}.
- raw_6006 g0 v3: relaxed only (palm touched flap later, other lane); pencils widths 10-15 mm = pads on neighbours too.
## Progress 01:35Z
- v4a d40ab1d g0: same grasp chosen, slipped -> neighbour overlap at closed width is within hits_gripper's 3 mm dyn graze. v4 d40ab1d g3: no_grasp (packed).
- v4s/v4as: sweep check now strict (raw world.overlap of pads +0.5 mm, no graze). v4 md5 07d4f91d (tk 7efea105), v4a md5 f05a8969 (tk 04656afc).
  Jobs v4s_/v4as_ {5d700e g0, eca70b g0}. Old graze v4/v4a jobs still running (claimed) - results superseded.
- Screw repro jobs base_{7e3fac g0 (EM1-0721), 45e1b9 g0 (0725), 466118 g1 (0699)}_340c8a. Bagfit g14/g6/g16 pending.
## Progress 02:05Z
- bagfit g14 (90692e): finger-force violation GONE (peak 4 N, valid strict) but insert fails "item outside" x2 then budget. Planner grasp holds wallet off-centre; insertion targets assumed TCP=item centre.
- bagfit2: gap_connector md5 413b4dfd (base fd38c9ae): + lift check (OpFailure physics if item not up 3 cm) + carry item centre (offset) along mouth axis, span_d for stand-off; centre-pinch path unchanged. tk ce00bc38; jobs bagfit2_80ed84_g{14,12}_ce00bc.
- v4s 5d700e g0 FAILED (runner gsutil transient fetching tk); requeued v4s2_5d700e_g0_7efea1. Watcher on v4as_5d700e_g0.
## Progress 02:20Z
- v4s (07d4f91d) d40ab1d g0: STRICT PASS but on tmpl1 attempt 3 (11 slips before). Closed widths 19/15/9/7 mm on a 6 mm pencil -> pads still stopped by something; strict sweep check did not stop it.
  Diag on v4s: work/planner_lib.v4sdiag.py c7edb333, tk f7c616c5; jobs v4sd_{5d700e,eca70b}_g0_f7c616. v4s eca70b g0: start_refused (op_start, infra?).
- Screws: live 340c8a: EM1-0699 g1 STRICT PASS; EM1-0725 g0 no guard now, fails screw_out stall (jar moves, needs 2nd-gripper hold) -> mechanism lane, not mine. 7e3fac (0721) pending.
- bagfit g6 (90692e): budget (insert fails) -> bagfit2 (ce00bc) g12,g14 running.
- Cluster 4 candidate: tray_top slips (Video_*, ~9 groups) + clips raw_019fe477 (5). Base jobs base_{b67f4b g4,28a641 g1,1d34fc g6,480676 g2}_340c8a.
## Progress 02:45Z
- v4sd (diag on v4s) d40ab1d g0: strict pass again (late). Diag: pads@open raw overlap [] but after close left pad touches neighbours pencil_3/4/39/40 (target = /root/Objects/pencil), width 19 mm, target moved 2-5 mm.
  => neighbours enter the sweep AFTER planning (they move during approach/close), or geometry mismatch. diag2 (v4sdiag2, tk 9e0e4bef) logs 1 mm close-sweep overlaps pre-approach and at grasp: job v4sd2_5d700e_g0_9e0e4b.
- v4sd eca70b g0: no_grasp (all collide: shell top, pencil_003) -> v4s check too strict there (base had a grasp).
- 7e3fac (EM1-0721) base: timeout/budget (screw mech lane).
- Watcher bg for v4sd2, bagfit2 g12/g14, tray/clip base jobs.
## Progress 03:35Z
- diag2 (d40ab1d g0): close sweep raw-empty both pre-approach and at grasp; yet after close left pad on pencil_3/4/39/40. Target pencil rolls ~5 mm in -y each attempt
  (y -0.040 -> -0.105 over 12 attempts) and many closes reach 6 mm (= on the pencil) but dz 0. Lifts only once it rolled clear of the array (shingled pencil mat, see video).
  Geometry/planner model look consistent -> remaining cause is contact physics of packed/shingled pencils. Parked v4s (also killed raw_6006 grasp).
- Candidate to gate = v3 (planner_lib 2113f317, tk 435660): 5 N squeeze for parts <20 g and <25 mm tall. Cluster batch v3c_{5d700e g3,9,18,21,24; 794413 g2; 9597f5 g5}
  + regression v3r_* (10 from ref/reg_pick.txt, band 5) + base_5d700e_g{9,18,21}_340c8a.
- Wallet bagfit2 g14: lift check shows planner grasp with 10 N hold never lifts wallet (so v1 "item outside" was really "not lifted").
  bagfit3 gap_connector e186bed2 (tk 308dc6c1): planner-style force 15-25 N + log. Jobs bagfit3_80ed84_g{14,6,12}_308dc6.
- Tray (Video_d4a0 g1, live): 2-gripper rim grasp, lift dz 0.017 of 0.03 every time -> held False. Diag tk af109596 (planner_lib.trdiag.py: tilt/drift after lift): jobs trd_{28a641 g1, 757ae6 g3}.
- Screws: not my lane on live (guard gone; screw_out stall). Clips base 480676 g2, trays b67f4b(placement fail), 1d34fc pending.
## Progress 03:40Z (session start, inbox: nothing new)
- v3 results: v3c d40ab1d g21 STRICT, g3 slipped; 07720ed g5 placement fail (not mine). base d40ab1d g18 slipped (v3c g18 pending).
- v3r regression 4/4 strict so far (1808cf g1, 2bafdf g0, 95cb15 g1, b7dc4f g0). base 480676 g2 (clips): budget.
- Watcher waiting on v3c g9/g18/g24, 794413 g2, base g9/g21, bagfit3 x3, trd x2, rest of v3r.
## Session 5 (05:05Z; inbox: nothing new)
- Live LATEST moved to l2tk_b1022806 but planner_lib still 23ca8515 -> v3 needs no rebase.
- v3 results: d40ab1d g0,g18,g21 STRICT (base g0,g18,g9 slipped); g3,g24 slipped; 07720ed g5 placement. v3c g9 + base g21 not out yet.
- Regression v3r 6/6 strict (1808cf,2bafdf,95cb15,b2659c,b7dc4f,fb4d5e); queued: 4654a3 g1, 551c00 g0, 81e330 g2, d03c6c g0 (band 5).
- GATE REQUESTED 05:15Z: planner_lib 2113f317 base 23ca8515; files scratch/l2dev/l2d/v3_small_part_pinch/ (add the 4 regression results to table when out).
- Wallet bagfit3 (308dc6): g6 wallet never lifts (planner top grasp width 62 mm closed ~50 mm, force 15 N; wallets stacked 2-high on conveyor, target near a bag) ; g12 path fail; g14 budget. Guard no longer fires but no strict pass -> not gated. PARKED; next idea: check whether pads land on the stacked wallet below (same packed-neighbour issue as pencils).
- Tray trd 28a641 g1: slipped again; 757ae6 g3 budget. Not analysed yet (logs in out/l2d/l2d_trd_*).
- Queued still: bagfit2 g12, base 1d34fc g6.
- Next session: collect 4 v3r + v3c g9 + base g21, append table, then tray diag logs.
- 05:35Z Tray cause (trd diag d4a0 g1): two-gripper pair chosen on ONE rim line (tcp x~-0.05, COM x -0.228, 18 cm off the hinge line) -> tray tilts 4 deg, lifts 17/30 mm, judged not held.
  v5 = v3 + pick_two_pair: prefer pairs whose segment passes within 3 cm of COM (t in 0.2-0.8), falls back to the old rule if none.
  work/planner_lib.v5.py md5 85266f7c, built on live b1022806 -> tk 21d1176c. Offline unit check OK. Jobs tray5_* (6: d4a0 g1, 458b g4, 47a9 g6, ae4d g7, 1317 g3, 0def g6).
  If trays improve: regression on two-gripper strict passes (need_two parts) before gating (gate base = 2113f317 after v3 deploy).
## Session 6 (05:11Z real clock; inbox: nothing new)
- Nothing new out: tray5 x6, v3c g9 + 794413 g2, base g21, base 1d34fc g6 all claimed/running; v3r 4654a3/551c00/81e330/d03c6c still queued (band 5).
- bagfit2 g12 FAILED (superseded by bagfit3, ignore). Note: earlier session timestamps (05:15/05:35) ran ahead of real clock.
- Next: collect above, append v3r rows to v3_small_part_pinch table; analyse tray5; ended session (waiting on pool only).
## Session 7 (05:17Z; inbox 05:17Z handled = rebase onto l2op 4cf66e0a)
- Rebased v3 -> ~/rss/l2dev/l2d/rebase/planner_lib.v3r.py md5 882881841f5e (base 4cf66e0a, from scratch/l2op/planner/planner_lib.py). patch fuzz misplaced 2 hunks -> inserted by anchors; additions identical to v3.
- Toolkits (in jobpool/inputs/l2d/toolkit): a9164be0... = b1022806 + v3r; 71b01541... = b1022806 + 4cf66e0a (base for comparison).
- Uploaded scratch/l2dev/l2d/v3_small_part_pinch_on_4cf66e0a/; new REQUEST GATE + NOTE for l2op in OUT.md.
- Queued band 4: v3rb_{5d700e g0,g18,g21; fb4d5e g1; 1808cf g1; 81e330 g2}_a9164b ; op4cf_5d700e_g{0,18}_71b015.
- Still pending from before: v3r 4654a3/551c00/81e330/d03c6c (435660), v3c g9 / 794413 g2, base g21, tray5 x6, base 1d34fc g6.
- Next: collect all of the above, update the table in v3_small_part_pinch_on_4cf66e0a/, analyse tray5 (v5 must be rebuilt on v3r if it helps).
## Session 8 (05:23Z; inbox: nothing new beyond 05:17Z, already handled)
- base d40ab1d g21 (340c8a) out: slipped (4 attempts) -> table updated (v3 g21 STRICT). Nothing else out yet.
- Still waiting on pool: v3rb x6 + op4cf x2 (a9164b/71b015), v3r 4654a3/551c00/81e330/d03c6c, v3c g9, 794413 g2, tray5 x6, base 1d34fc g6.
- Next: collect, fill table in v3_small_part_pinch_on_4cf66e0a/, analyse tray5 (rebuild v5 on v3r 88288184 if it helps).
## Session 9 (05:39Z; inbox: nothing new)
- Out: base d40ab1d g9 slipped; v3c 916b2e03 g2 budget timeout (pin2 base also timeout -> inconclusive); tray5 458b g4 placement no_path (other lane).
- v3rb d40ab1d g21: infra (twin rsync .gstmp) rc=1 in 10 s -> requeued v3rb2_5d700e_g21_a9164b.
- v3rb 81e330 g2 (regression scene): needs_tool pinch phone (not grasp). Queued op4cf_81e330_g2_71b015 (base 4cf66e0a, no v3) to tell if regression is mine. If base also fails -> not mine, note in gate.
- Table updated in both v3_small_part_pinch*/l2d_v3_table.tsv.
- Waiting: v3rb x4 (g0,g18,fb4d5e,1808cf), v3rb2 g21, op4cf x3, v3r 4654a3/551c00/81e330/d03c6c (435660), v3c g9, tray5 x5, base 1d34fc g6.
## Session 10 (05:56Z; inbox: nothing new)
- A/B on 4cf66e0a done: base op4cf d40ab1d g0,g18 slipped; v3rb (88288184) g0,g18 STRICT; 1808cf g1 STRICT; fb4d5e g1 start_trivial (harness level2.py 1c1af7d5, not planner). Table uploaded, OUT note posted.
- tray5 (v5 85266f7c): d4a0 g1 slipped again; 458b g4 placement; 0def g6 palm_contact guard; base 1d34fc g6 (47a9) slipped. v5 had no logs -> can't tell if COM pair was used.
- v5diag work/planner_lib.v5diag.py e3f76a08 (v5 + pair log + trdiag lift log), tk 808b6f37 on b10228. Queued band 4: t5d_28a641_g1_808b6f, t5d_1d34fc_g6_808b6f.
  grep 'l2d-diag: pair' and 'l2d-diag: lift' in out/l2d/l2d_t5d_*/logs.tgz (job.log / live result).
- Still pending: v3rb2 g21, op4cf 81e330 g2, v3r 4654a3/551c00/81e330/d03c6c (435660), v3c g9, tray5 47a9 g6/ae4d g7/1317 g3.
- Next: analyse t5d; wallet idea (pads on stacked wallet below) if time.
## Session 11 (06:13Z; inbox: nothing new)
- v3c d40ab1d g9 slipped (base also slipped) -> table updated in both scratch dirs. Pencil v3 tally: 3/6 fixed (g0,g18,g21), g3/g9/g24 unchanged.
- tray5 (v5 85266f7c) complete: d4a0 g1, ae4d g7, 47a9(1d34fc) g6 slipped; 1317 g3 budget; 458b g4 placement; 0def g6 palm guard -> v5 as-is fixes 0/6. Await t5d diag to see whether COM pair was even chosen.
- Still pending: t5d x2 (808b6f), v3rb2 g21, op4cf 81e330 g2, v3r 4654a3/551c00/81e330/d03c6c (band 5 queued).
## Session 12 (06:30Z; inbox: nothing new)
- Nothing new out: t5d x2, v3rb2 g21, op4cf 81e330 g2 claimed; v3r 4654a3/551c00/81e330/d03c6c still queued band 5. Live LATEST still b10228 (gap_connector fd38c9ae, planner_lib 23ca8515).
- Wallet bagfit3 g6 log: planner grasp top width 0.062, force 15 N, closed 0.050-0.053, holding() True (width-only test) but lift exactly 0.000 on all 7 attempts.
  Diag build work/gc/gap_connector.bf3diag.py 47ad37ad (bagfit3 + 'l2d-diag: pads@closed' overlaps/tcp/item bbox, 'l2d-diag: lift' tcp_z vs target), tk 56d312f8 on b10228.
  Jobs bf3d_80ed84_g{6,14}_56d312 (band 4). grep 'l2d-diag' in live/*/level2gap_run1.log inside logs.tgz.
- Next: collect t5d (pair/lift logs), bf3d, v3rb2, op4cf 81e330, v3r x4; update v3 tables.
## Session 13 (06:47Z; inbox: nothing new)
- t5d 28a641 g1 (v5diag): pair always on near rim (fallback; 40-valid early stop -> no COM pair offered); attempt 13 diagonal COM pair lifted & PLACED tray. Group failed on a finger_force guard in an earlier tmpl (t=79.6 s, 93 N) + check fail.
- v6 = v3r (88288184, base 4cf66e0a) + _com_pair first in pick_two_pair + need_two keeps searching until a COM pair exists (cap 600). work/planner_lib.v6.py d5bd1f10, diff tray_com_pair.diff, tk 783d5d29 (= 71b015 + v6).
  Jobs band 4: tray6_{28a641 g1, 1d34fc g6, 1c3110 g7, 757ae6 g3, f7f570 g6, 1d34fc g0}_783d5d. NOTE for l2op posted.
- Next: collect tray6; if better -> regression on two-gripper strict passes (need_two parts) + thin-part reg, then gate (base 4cf66e0a, after v3 gate). Also check the 93 N finger_force in t5d (which pair/when).
- Still pending: t5d 1d34fc g6, bf3d x2, v3rb2 g21, op4cf 81e330 g2, v3r x4.
## Session 14 (07:05Z; inbox: nothing new)
- op4cf 81e330 g2 (base 4cf66e0a): same needs_tool phone pinch -> not caused by v3; row added to both v3 tables.
- tray6 (v6 d5bd1f10, tk 783d5d): 1d34fc(47a9) g6 STRICT PASS (base & v5 slipped); 1d34fc g0 screw_out finger_force guard on ring_bolt (screw lane, not tray); 757ae6 g3 FAILED no authored graph (infra/other lane, drop).
- Queued v6 regression band 4 t6r_* (7 tray/two-gripper strict passes): eee21e g2(21f111), af9bd9 g2(706f31), 1c3110 g2(ae4dd8), 65095e g5(de5fb0), e36822 g1(GX011523), f1be3f g0(gladom), 2d6c08 g4(1ddaa6).
- Still running: tray6 28a641 g1/1c3110 g7/f7f570 g6, t5d x2, bf3d x2, v3rb2 g21, v3r 4654a3/551c00/81e330/d03c6c.
- Next: collect; if tray6 >=2 fixes and t6r no regression -> upload scratch/l2dev/l2d/v6_tray_com_pair/ + REQUEST GATE (base 88288184 = v3r, i.e. after v3 gate).
## Session 15 (07:22Z; inbox: nothing new)
- tray6 28a641(d4a0) g1 (v6): tray now LIFTS (held True, dz 0.030 every attempt) but transit no_path: descent at goal blocked by computer_tower for the chosen COM pair (front/back rim). Planner releases + returns after the lift.
- v7 = v6 + _pair_transit_ok: need_two pairs pre-checked for a straight transit (rrt=False) before approach; up to 6 next pairs, else keep the first (old behaviour).
  work/planner_lib.v7.py 602eb5c3 (base v6 d5bd1f10), diff tray_transit_precheck.diff, tk 649f399a (= 783d5d + v7). Jobs band 4 tray7_{28a641 g1, 1d34fc g6}_649f39.
- v3r regression: 551c00 g0 STRICT, 81e330 g2 needs_tool (base same) -> 7/7; v3rb2 d40ab1d g21 slipped (flaky). Tables updated in both scratch v3 dirs.
- t5d 1d34fc g6 (v5diag) slipped (consistent; v6 passes it).
- Live: l2op c0d59dda uploaded 07:23Z (LATEST still b10228), planner_lib still 23ca8515.
- Pending: tray7 x2, tray6 1c3110 g7 / f7f570 g6, t6r x7 (783d5d), bf3d x2, v3r 4654a3/d03c6c.
- Next: if tray7 g1 passes and t6r clean -> gate v7 (v6+v7 together) base 88288184; t6r must be re-run on v7 too only if precheck changes pairs (check 'l2d: pair transit precheck' logs).
## Session 16 (07:40Z; inbox: nothing new)
- v3r regression: d03c6c g0 STRICT; 4654a3 g1 start_refused = op_start probe timeout 1800 s (infra, before planner). v3 reg 8/8 where runnable; both v3 tables updated.
- tray6 (v6) f7f570(0def) g6 STRICT PASS (v5: palm guard; base failed) -> v6 fixes 2 trays (47a9 g6, 0def g6). t6r af9bd9 g2, f1be3f g0 STRICT (2/2).
- New cluster (thin/small parts): reka ced3eaa9 gaskets g0-3, reka 1b4829c7 nut_06 g8, EM1-0114 fragment_02 g1,11. Queued band 4:
  v3sp_{638558 g0,g1; cf84de g8; 380e1e g1}_a9164b (v3r) and op4cf_{638558 g0, cf84de g8}_71b015 (base 4cf66e0a).
- Pending: tray7 x2 (649f39), tray6 1c3110 g7, t6r x5 (1c3110 g2, 2d6c08 g4, 65095e g5, e36822 g1, eee21e g2), bf3d x2, v3sp/op4cf x6.
- Next: if tray7 g1 passes + t6r clean -> gate v7 (scratch/l2dev/l2d/v6_tray_com_pair/, base 88288184). Analyse gasket/nut A/B.
## Session 17 (07:55Z; inbox 07:55Z handled = rebase onto l2op 09ff6d75)
- Rebased: ~/rss/l2dev/l2d/rb09/ (base planner_lib.09ff.py 09ff6d75 verified = live 23ca8515 + l2op diff).
  v3on09.py 70fae6ee (GATE CANDIDATE, clean apply, additions identical); v6on09.py fb3aa35f (v3+tray COM pair); v7on09.py 9c444a69 (v6+transit precheck, DROPPED).
  Uploaded scratch/l2dev/l2d/planner_on_09ff6d75/ ; NOTE for l2op in OUT.md 07:58Z.
- Toolkits (b10228 base): 5d03c39b = +09ff only; 563c0126 = +v3on09; 63c39e12 = +v6on09.
- Queued band 4: v309_{5d700e g0,g18; 1808cf g1; 551c00 g0; d03c6c g0}_563c01, op09_5d700e_g{0,18}_5d03c3, v609_{65095e g5,1d34fc g6,1c3110 g7}_63c39e, op09_65095e_g5_5d03c3.
- Results: tray6 1c3110(ae4d) g7 STRICT (v6 now fixes 3 trays: 47a9 g6, 0def g6, ae4d g7). tray7 d4a0 g1: every pair fails transit -> goal blocked (other lane), v7 useless.
  t6r (v6): eee21e g2, 1c3110 g2, af9bd9 g2, f1be3f g0 STRICT; 65095e g5 palm_contact guard at tray_place (COM pair opposite rims) -> A/B op09 vs v609 pending.
  tray7 1d34fc g6 start_refused (infra). bf3d g14 path fail, g6 budget (wallet diag logs not yet read). v3sp 380e1e g1 no_grasp fragment (all collide, start:dining_table) - no base yet.
- Note: RESULT.md 'strict None' is not a verdict; grep '"pass_strict"' in logs.tgz.
- Pending older: t6r 2d6c08 g4 / e36822 g1, v3sp 638558 g0,g1 / cf84de g8, op4cf 638558 g0 / cf84de g8.
- Next: if 65095e g5 fails on base too -> v6 clean -> upload v6on09 + REQUEST GATE (base 70fae6ee, after combined merge). If base passes -> look at palm contact at place with the COM pair.
- Wallet bf3d g6 diag: pads@closed touch ONLY the target (wallet_14_aabb, no stacked neighbour -> neighbour idea ruled out). Gripper lifts to target (tcp_z +5 cm), width 0.049 'holding' True, but wallet z unchanged 0.7841 -> pads lose it entirely.
  Grasp tcp (0.18,0.18) is ~9.5 cm from item origin (0.13,0.10) = near the wallet end; closed width 49 mm vs wallet aabb 96x206x25 doesn't match any side -> next: check what the pads span (collision is an aabb proxy named *_aabb? verify wallet asset collision) and item mass.
## Session 18 (08:15Z; inbox: nothing new)
- v3sp 638558 g0,g1 (gaskets, v3r) STRICT; cf84de g8 goal placement no_path (not mine); t6r e36822 g1 STRICT (v6 reg 5/6 + 65095e A/B pending).
- Wallet: corner wedge grasp (96 mm short side > 85 mm stroke) -> DECISION posted 08:30Z, PARKED.
- Queued band 4 gb_{9ea8e8 EM1-0307 g1 bottle closing speed, b394c2 GX011457 g1 box 78N, 730222 GX010838 g2 114N, a3efe6 019ff66d g2 body}_5d03c3 (base 09ff on b10228).
- Still claimed: v309 x5, op09 x3, v609 x3, op4cf 638558 g0 / cf84de g8, t6r 2d6c08 g4, bf3d g14.
- Results dir /tmp/l2dres (grep '"pass_strict"' after tar xzf logs.tgz).
- Next: v309 vs op09 -> table in planner_on_09ff6d75/; v609/op09 65095e g5 -> gate v6on09 if clean; analyse gb_* guards.
## Session 19 (08:33Z; inbox: nothing new)
- v309 (70fae6ee) d40ab1d g0, g18, 1808cf g1 STRICT; op09 (base 09ff) d40ab1d g18 FAIL (slipped). Table rb09/l2d_v3on09_table.tsv uploaded to planner_on_09ff6d75/.
- bf3d g14: fail (wallet, parked).
- Pending: v309 551c00/d03c6c, op09 5d700e g0 + 65095e g5, v609 x3, op4cf 638558 g0/cf84de g8, t6r 2d6c08 g4, gb_* x4.
- Next: fill table; v609/op09 65095e g5 -> gate v6on09; analyse gb_* guards.
## Session 20 (08:49Z; inbox: nothing new)
- op09 (base 09ff) 65095e g5: FAIL tray_top no_path (transit) -> base fails this scene too; v6 palm guard there (t6r) is not a strict->fail regression caused by v6 alone. Await v609 65095e g5.
- Nothing else out: v609 x3, v309 551c00/d03c6c, op09 5d700e g0, op4cf 638558 g0/cf84de g8, t6r 2d6c08 g4, gb_* x4 all still pending.
- Next: when v609 out -> if 1d34fc g6 / 1c3110 g7 pass on 09ff -> upload v6on09 (fb3aa35f) + table to planner_on_09ff6d75/ + REQUEST GATE (base 70fae6ee); fill v309 table; analyse gb_*.
## Session 21 (08:55Z; inbox 08:55Z handled = gap_connector rebase onto l2c 27f40517)
- Rebased bagfit3 (e186bed2, base fd38c9ae) onto 27f40517: ~/rss/l2dev/l2d/rbgc/gc27_bagfit3.py md5 a50c26db (clean, offset 51). NOT gating: wallet parked (no strict pass, DECISION 08:30Z).
- Nothing new out from pool (v609 x3, v309 551c00/d03c6c, op09 5d700e g0, op4cf x2, t6r 2d6c08 g4, gb_* x4 pending). Next same as session 20.
## Session 22 (09:10Z; inbox: nothing new)
- Nothing out. Pool queue 977 deep. Just claimed 09:08-09:10: t6r 2d6c08 g4, v609 1d34fc g6/1c3110 g7, v309 d03c6c, op09 5d700e g0, gb 730222 g2.
  Still queued band 4: gb 9ea8e8/a3efe6/b394c2, v309 551c00, v609 65095e g5. op4cf 638558 g0 / cf84de g8 claimed since 07:44 (s9) - old A/B, low value.
- Next: same as session 20 (v609 -> gate v6on09; v309 table; gb_* guards).
## Session 23 (09:26Z; inbox: nothing new)
- v609 (63c39e) on 09ff: 1d34fc g6, 1c3110 g7 STRICT. v609 65095e g5 infra (tk fetch Terminated) -> requeued v609b_65095e_g5_63c39e.
- v309 d03c6c g0 STRICT. gb 9ea8e8 EM1-0307 g1 STRICT on base 09ff (bottle closing-speed guard gone, nothing to do).
- gb 730222 GX010838 g2: transfer_box 2 kg, two top grasps 15 N on rim, slipped x45, budget; finger peak 121 N (not the verdict). Same family as tray -> queued v609_730222_g2_63c39e.
- Uploaded planner_lib.v3v6_on_09ff6d75.py fb3aa35f + tray_v6_on_v3_09ff.diff + tables to planner_on_09ff6d75/; NOTE l2op 09:35Z.
- Pending: v609b 65095e g5, v609 730222 g2, v309 551c00, t6r 2d6c08 g4, gb a3efe6/b394c2.
- Next: fill v6 table with pending rows; analyse gb a3efe6/b394c2 when out.
## Session 24 (09:43Z; inbox: nothing new)
- Nothing out. Queued band 4: v609_730222_g2, v609b_65095e_g5. Claimed: gb a3efe6/b394c2, v309 551c00, t6r 2d6c08 g4, op4cf x2 (old). Pool queue 465.
- Next: same as session 23 (fill v6 table; analyse gb a3efe6/b394c2).
## Session 25 (09:58Z; inbox: nothing new)
- Nothing new out (v609 730222 g2 / v609b 65095e g5 queued; gb a3efe6/b394c2, v309 551c00, t6r 2d6c08 g4 claimed).
- New cluster 5 = press mechanisms hitting finger_force (60 N F_MIN on static/unknown-mass bodies): GX011587 g0 (control_box), ef6fe8 g1 (bag_bin),
  raw_6dd48 g0 (device), raw_019fea0b g0 (window_sill), raw_019ff06f g3 (table). Base repro (09ff, tk 5d03c3) band 4: pr_{aa0b36 g0, ae4724 g1, a426f8 g0, 6a4a67 g0, e532ac g3}_5d03c3.
  Code: level2/primitives.py press() (l.1176): position-controlled steps depth*(0.6+0.3k) past the bbox face of bodies[-1]; no force limit -> hypothesis: pushes a stiff/static body > 60 N.
  Check which body is hit (mechanism bodies order / button vs base) and whether Gripper.press (level2.py:1079, force-limited) could be used.
- Next: analyse pr_* logs; collect pending jobs; fill v6 table.
## Session 26 (10:15Z; inbox: nothing new)
- Nothing out. Queued band 4: pr_* x5, v609_730222_g2, v609b_65095e_g5. Claimed: gb a3efe6/b394c2, v309 551c00, t6r 2d6c08 g4, op4cf x2 (old).
- press() read (primitives.py:1176): 5 position steps back=-depth*(0.6+0.3k) past contact, guard.check only after each step; Gripper.press (level2.py:1079) regulates force. Candidate fix after repro: replace position steps by g.press(axis, force<=~20N, max_travel=depth*2) and poll mech state. Wait for pr_* logs to confirm which body/force.
- Next: same as session 25.
## Session 27 (10:31Z; inbox: nothing new)
- pr GX011587(aa0b36) g0: harness "group numbering changed since authoring ... re-author" -> not runnable, not mine (reported OUT).
- v609 730222 g2 (v6 on 09ff): COM pair (3rd) lifts+places transfer_box, but group fails: finger_force 98 N at t=14.8 = gripper1 DESCENDING (open 82.8 mm) on 1st COM pair -> pads cut into the target itself (target is in ign, so grasp_ok can't see it). Also final distance check fail (box ended on stack top z1.44).
  Diag diag730/planner_lib.py 28bea352 (v6on09 + 'l2d-diag: descent-vs-target' pad/palm overlaps & point counts vs target along descent), tk 8fcecbc3. Jobs d730_730222_g{2,0}_8fcecb band 4.
  Row added to rb09/l2d_v6on09_table.tsv (uploaded).
- Pending: d730 x2, pr_ x4 (ae4724,a426f8,6a4a67,e532ac), v609b 65095e g5, v309 551c00, t6r 2d6c08 g4, gb a3efe6/b394c2.
- Next: if diag shows pads in target points during descent -> candidate check: open pads + descent sweep must not contain target points (band w-slice misses walls above tz+0.011?); then fix + test trays/boxes.
## Session 28 (10:48Z; inbox: nothing new)
- Live LATEST = l2tk_8251d159 (planner_lib 09ff6d75 DEPLOYED, gap_connector 27f40517, primitives cde58177, level2 1c1af7d5). Copy: ~/rss/l2dev/l2d/tk8251/.
- Cluster 5 repro (base 5d03c3): ae4724 g1 (bag_bin), a426f8 g0 (device, label_adhesive), 6a4a67 g0 (window_sill, membrane_seat), e532ac g3 (table, ribbon plug) all guard:finger_force <support> "pressing".
  Path: gap_connector.run_check -> primitives.run -> snap() (goal == joined) -> position push up to 12 mm past the thin part's face -> tips driven into the support. (press() not involved.)
  Fix v_sf: snap push = g.press(d, SNAP_PRESS_N=25 N, max_travel 10 mm + push) then stop; + '[l2d-diag] snap' print. ~/rss/l2dev/l2d/snapf/primitives.py c99db82d (base cde58177), diff snap_force_press.diff. tk 1709540c (= 8251 + it).
  Jobs band 4: sf_{ae4724 g1,g2; a426f8 g0; 6a4a67 g0; e532ac g3}_170954. Joining is pose-based (mech_runtime _Unit: dp<pos_tol 3 mm after being armed), so 25 N should suffice unless a catch drive resists.
- v309 551c00 g0 STRICT (v3on09 reg). Still pending: d730 x2, v609b 65095e g5, t6r 2d6c08 g4, gb a3efe6/b394c2.
- Next: sf results -> if guard gone & states reached: regression on 10 strict-passing snap groups (grep mech checks snapped/closed in ref/strict_ok.tsv) then gate primitives (base cde58177). Remove diag print before gating.
- Regression queued band 5 (tk 170954): sfr_{4fd3ad g0 (1a860e plugged), cd0983 g0 (6bb379 snap), 410447 g0 (a90c18 mech.snap), fb4d5e g1 (019fd53b run_check), 1808cf g1, 81e330 g2, b7dc4f g0, 551c00 g0, 4654a3 g1, b2659c g1}.
  Known non-strict on base already: 81e330 g2 (needs_tool), 4654a3 g1 (infra start), fb4d5e g1 (start_trivial) -> compare like-for-like.
- Session ended 11:00Z waiting on pool.
## Session 29 (11:07Z; inbox: nothing new)
- v609b 65095e g5 (v6 on 09ff): FAIL tray_top no_path = same as base op09 -> not a v6 regression; table row 5 updated + uploaded (planner_on_09ff6d75/).
- gb a3efe6 (019ff66d g2): base 09ff fails penetration curtain_side_rail vs curtain_rail 12 mm + curtain rest drift (authored scene/asset, not grasp lane) -> drop.
- Pending: sf_ x5 + sfr_ x10 + d730 g0 queued; d730 g2, t6r 2d6c08 g4 claimed.
- Next: sf results (grep '[l2d-diag] snap' in level2gap_run1.log) -> strip diag line 1168 snapf/primitives.py -> gate (base cde58177) if sfr clean; d730 diag -> descent-vs-target check.
## Session 30 (11:23Z; inbox: nothing new)
- sf_* (snap force, tk 170954): snap() never called -> hypothesis wrong. Real path: primitives.run() falls back to press() for stick + soft plug
  mechanisms (not in rt.mechs/screws) -> pushes bodies[-1] (the support) -> guard. DECISION 11:45Z in OUT (recommend no_engage + mechanism lane). sfr_* queue files removed.
- d730 diag: transfer_box collider='aabb' (solid), planner samples visual open-carton mesh -> pads into solid box. Fix hullpts/planner_lib.py 7142d528 (base 09ff6d75 = live 8251):
  _surface_samples honours physics:approximation (boundingCube/convexHull) + logs 'colliders [...]' on the collision-points line. Diff collider_approx_points.diff. tk 34695d98.
  Jobs: hp_730222_g{2,0}_34695d (band 4); hpr_* x10 (band 5): 69c2ca g15, 5d700e g20, 17dcb1 g1, 839854 g2, 65095e g5 (base fails), 81e330 g2 (needs_tool on base), b7dc4f g0, 551c00 g0, 4654a3 g1 (infra on base), 2bafdf g0.
  Check: grep 'colliders' in hp logs -> transfer_box should show boundingCube; if token differs, fix not exercised.
- t6r 2d6c08 g4 (v6): path fail derive_goal no free spot (placement, pre-grasp, not v6) -> row added to v6 table + uploaded.
- Pending: sf 6a4a67 g0 (claimed, superseded), hp x2, hpr x10.
- Next: hp results -> if carton guard gone, check hpr -> upload scratch/l2dev/l2d/collider_approx_points/ + REQUEST GATE (base 09ff6d75; NOTE l2op since planner_lib shared, v3/v6 merge pending).
## Session 31 (11:29Z; inbox: nothing new)
- Nothing out yet (hp x2, hpr x10, sf 6a4a67 g0 pending). Next same as session 30. Ended (waiting on pool).
## Session 32 (11:30Z; inbox 11:30Z handled = decision (c) + carton go-ahead)
- (c) done: ~/rss/l2dev/l2d/noeng/primitives.py f62ec852 (base cde58177 = live 8251), diff stick_soft_no_engage.diff: run() fallback returns
  no_engage "stick/soft plug: no primitive" when manifest type=='stick' or params.soft.attachment (verified on the 3 repro manifests: label_adhesive/liner_adhesion stick, pickup_ribbon_plug plug+soft.attachment). tk 91fdf91d (= 8251 + it).
  Jobs band 4 ne_{a426f8 g0, ae4724 g1, e532ac g3}_91fdf9 (expect PRIMITIVE no_engage, no finger_force guard); band 5 ner_* x10 (run_check/snap/seal_press strict passes + 3 plain).
- Carton: hp x2 / hpr x10 (34695d) still not out. Merged planner ee49720b: rebase 7142d528 onto it if it passes first, then REQUEST GATE planner_lib + primitives together.
- Next: collect ne/ner + hp/hpr; upload scratch/l2dev/l2d/stick_soft_no_engage/ and collider_approx_points/; REQUEST GATE.
- Pre-rebased carton fix onto merged ee49720b: rbee/planner_lib.py 083dd75b (clean apply, same changes), diff rbee/collider_on_ee49.diff.
  Combined tk e4f4ab60 = 8251 + ee49720b+collider + noeng primitives. Jobs band 4 hpee_730222_g{2,0}_e4f4ab.
## Session 33 (11:50Z; inbox: nothing new)
- ne_* (91fdf9) all 3 = PRIMITIVE no_engage, no guard -> (c) verified. Uploaded scratch/l2dev/l2d/stick_soft_no_engage/ (+table).
- hpee (e4f4ab): transfer_box colliders ['Cube'] -> collider fix not exercised; still finger_force 126 N. Cause: surface-only sampling (4000 cap) -> fake pinches across gaps / single wall, pad inside solid.
- Fix solid/planner_lib.py 45a74d0a (base 083dd75b): _inside_self() PhysX overlap of pads/palm (1 mm deflated) vs target's own colliders in grasp_ok approach loop ("self:" reject). Diff solid/solid_self_overlap.diff, uploaded scratch/l2dev/l2d/solid_self_overlap/.
- tk 4c3d097e = e4f4ab (8251 + ee49+collider + noeng) with solid planner. Jobs band 4 so_730222_g{2,0}_4c3d09; regression band 5 cr_* x15 (4c3d09). Deleted queued hpr_* and ner_* (superseded).
- Next: so results (grep 'self:' in GAPNODE/no_grasp reasons; finger_force gone?) + cr_* -> REQUEST GATE planner_lib 45a74d0a (base ee49720b if deployed, else note) + primitives f62ec852 (base cde58177) together. If transfer_box gets no_grasp (only legal grasps are none: 41-44 cm solid, 85 mm stroke) that is an honest fail -> still gate (guard gone).
## Session 34 (11:56Z; inbox: nothing new)
- Nothing out: so_730222 g2/g0 + cr_* x15 (4c3d09) queued/claimed (4 claimed).
- Re-census of old thin-part slip groups on current combined tk 4c3d09 (8251 + ee49+collider+solid + noeng), band 5:
  rc_{380e1e g1 (EM1-0114 fragment_02), 5851dd g2 (pink_liner), 2f0f6c g1 (tag_pin_1), 06a492 g6 (snap_06), 05a671 g9 (leaflet), aa0b36 g1 (washer), 33f955 g0 (chip_fragment), f1be3f g2 (support_ring), 5af5cd g0 (loose_bit), bed6de g0 (clip_body)}_4c3d09.
  Purpose: find which slip groups still fail after the deployed/pending planner changes -> next cluster.
- Next: so results ('self:' rejects, finger_force gone?) + cr_* -> REQUEST GATE planner_lib 45a74d0a + primitives f62ec852; then cluster from rc_*.
## Session 35 (12:12Z; inbox: nothing new)
- so_730222 g2 (4c3d09, solid self-overlap): finger_force guard GONE (self: rejects ~550/1300) but group fails guard palm_contact t=70 s on transfer_box:
  remaining grasps are corner wedges (side yaw 330/120, closed 0.069, lift 0, one attempt shoved box 0.68 m). Cause: band (pad+4 mm) extremes on an oblique face sit beyond the pad.
- Fix edge/planner_lib.py 9c8744a9 (base 45a74d0a): 'edge_contact' reject in grasp_candidates (points within 1.5 mm of each jaw extreme must be under the pad or straddle its centre).
  Offline /tmp/l2d_edge_test.py OK. tk a747a006 (= 4c3d09 + edge). Uploaded scratch/l2dev/l2d/edge_contact/.
- Requeued all 25 queued cr_*/rc_* from 4c3d09 to a747a0 (same names _a747a0); new jobs ed_730222_g{2,0}_a747a0 band 4. so_730222 g0 (4c3d09) still pending.
- Next: ed results (edge_contact count in grasp rejects; guard gone? honest no_grasp acceptable) + cr_* clean -> REQUEST GATE planner_lib 9c8744a9 (solid+edge, base ee49720b-line 45a74d0a chain) + primitives f62ec852; rc_* -> next cluster.
- 12:30Z verified: 27 jobs queued on a747a0 (25 cr/rc + 2 ed), none left on 4c3d09 queue. Session ended waiting on pool.
## Session 36 (12:19Z real clock; inbox: nothing new)
- so_730222 g0 (4c3d09 solid self-overlap): honest no_grasp (self: ~572 of 1306, rest start:), NO guard -> solid check works on g0.
- All 27 a747a0 jobs (ed x2 band 4, cr x15 + rc x10 band 5) still in queue (pool queue 500 deep). Nothing else to do; session ended waiting on pool.
- Next: same as session 35 (ed -> gate planner_lib 9c8744a9 + primitives f62ec852 if cr clean; rc -> next cluster).
## Session 37 (12:35Z; inbox: nothing new)
- Nothing out on a747a0: 4 claimed, 25 still queued (pool queue 475). Session ended waiting on pool.
- Next: same as session 35 (ed -> gate planner_lib 9c8744a9 + primitives f62ec852 if cr clean; rc -> next cluster).
## Session 38 (12:50Z; inbox: nothing new)
- ed_730222 (a747a0, edge_contact): g0 honest no_grasp (no guard); g2 still corner wedges (side yaw 120/330) -> palm_contact t=70. edge check looked only along u; side-grasp corners slope along w.
- Fix wedge/planner_lib.py 68c3a2ca (base solid 45a74d0a; edge check removed): _wedge_side() per jaw: seated if touch patch 2-D (>=3 mm minor extent); else RANSAC planes (>=4 inliers in 1.5 mm, >=8 mm, contain touch pt, angle<=80 deg) -> min angle > atan(mu)-5deg -> 'wedge' reject.
  Offline harness wedge/harness.py (needs PYTHONPATH=/tmp/l2dpy numpy via pip --target): cube 304->0, others ok. Uploaded scratch/l2dev/l2d/wedge_antipodal/.
- Live LATEST = 11a54b8f (gap_connector 82cf3ed5; planner 09ff, primitives cde58177 unchanged). tk ce7e5bd9 = 11a5 + wedge planner + noeng primitives (tk11a5/).
- Queued: wd_730222_g{2,0}_ce7e5b (band 4); wr_* x15 (cr list) + wc_{aa0b36 g1, bed6de g0, f1be3f g2} band 5 on ce7e5b. Removed queued rc_* a747a0. a747a0 cr: 17dcb1,1808cf,2bafdf,551c00 STRICT; 11 still claimed.
- Next: wd g2 guard gone? + wr clean -> REQUEST GATE planner_lib 68c3a2ca (chain on ee49720b) + primitives f62ec852 (base cde58177).
## Session 39 (13:03Z; inbox 12:55Z handled = bagfit3 rebased onto 82cf3ed5 -> rb82/gc82_bagfit3.py fd0211c6, uploaded scratch/l2dev/l2d/bagfit3_on_82cf3ed5/, not gating (parked))
- a747a0 cr: 410447, 4fd3ad, 5d700e g20, 839854, b7dc4f STRICT (9/10 total); 1c3110 g0 FAIL guard finger_force screw_out support_ring (pinch no palm-clear grasp) -> A/B queued op8251_1c3110_g0_8251d1 (band 4). rc_06a492 infra (tk fetch transient).
- Pending: wd_730222 g2 (claimed), g0 queued; wr x15 + wc x9 (ce7e5b band 5); op8251 1c3110 g0.
- Next: if base 8251 passes 1c3110 g0 -> solid/edge/wedge reject kills the screw_out pinch grasp -> investigate (screw pinch uses planner grasp?). Then gate as session 38.
- screw pinch path (primitives.py:330-385) does not call planner_lib -> 1c3110 g0 likely not mine; op8251 will confirm. Session ended 13:15Z waiting on pool.
## Session 40 (13:20Z; inbox: nothing new)
- wd_730222 g2/g0 (ce7e5b wedge): honest no_grasp, NO guard. wr 9/9 STRICT (+cr 69c2ca, cd0983 strict). op8251 1c3110 g0 base also fails (palm_contact screw pinch) -> not mine.
  cr 65095e g0 (Video_de5fb0) FAIL screw-loosen palm_contact tray_top (screw path, not planner) -> A/B queued op8251_65095e_g0_8251d1 band 4. wc aa0b36 g1 = graph re-author (harness).
- REQUEST GATE posted 13:30Z: planner_lib 68c3a2ca (base ee49720b chain) + primitives f62ec852 (base cde58177). Table wedge/l2d_wedge_table.tsv uploaded to wedge_antipodal/.
- Pending: op8251 65095e g0; wr x6 (2d6c08,410447,65095e,66a615,69c2ca,1c3110), wc x8 (thin-part re-census on ce7e5b) -> next cluster from wc.
## Session 41 (13:38Z; inbox: nothing new)
- wr 1c3110 g0 (wedge) = same screw-pinch palm guard as base 8251 (not mine). wc (wedge, ce7e5b): f1be3f g2 STRICT; 380e1e g1 fragments unstable in start no-motion probe (0.31 m, scene) + palm_contact; 5851dd g2 pink_liner_2 (24 g, 76x158x6 convexHull): top grasp width 0.018 tcp z+19mm, held (lift 22 mm) then 0.29 m off in transit, then no_grasp (start: desk / central_case floor).
  Offline rounded-slab test of wedge planner: no top grasps at all -> the real hull has an 18 mm feature; need the points.
- Diag build linerdiag/planner_lib.py 477de8b6 (wedge 68c3a2ca + 'l2d-diag: pts <name> ... b64' zlib int16 0.1mm points rel. centroid + 'l2d-diag: chosen' json, only for parts <25 mm tall), tk cbad4994.
  Jobs band 4 lnd_{5851dd g2 (liner), 2f0f6c g1 (tag_pin), 07ac9d g3 (pile_tag_35), 05a671 g9 (leaflet)}_cbad49.
- Next: decode pts offline (python: zlib.decompress(b64) -> int16 reshape(-1,3)/1e4 + c), run grasp_candidates via wedge/harness.py-style loader, see why 18 mm pinch is chosen and whether it is a wedge/tip pinch.
## Session 42 (13:56Z; inbox: nothing new)
- op8251 65095e g0 (base 8251): FAIL needs_tool screw pinch (no palm-clear grasp) -> base fails too, not a regression; row added to wedge table + uploaded.
- lnd x4 (cbad49) all claimed/running; wr x3 (2d6c08,65095e,66a615) + wc x3 (05a671,33f955,bed6de) queued band 5. Session ended waiting on pool.
- Next: same as session 41 (decode lnd pts, see why 18 mm liner pinch chosen).
## Session 43 (14:12Z; inbox: nothing new)
- wc (wedge ce7e5b) thin re-census: 5af5cd g0 STRICT; 05a671 g9 (leaflet), 2f0f6c g1 (tag_pin), 33f955 g0 (chip_fragment) slipped; bed6de g0 no_grasp+slipped (clip_handle).
  33f955: chip 32x34x4 mm 1 g, top grasp w 27-31 mm, object moved 0, closed widths 50-53 mm (> span!) -> pads never touch the chip, stopped by something else.
  Diag lnd2/planner_lib.py ee7de5c1 (= linerdiag 477de8b6 + pads@open/pads@closed overlap logs from v4sdiag), tk ba5637d1 (= cbad49 + it). Jobs band 4 lnd2_{33f955 g0, bed6de g0}_ba5637.
- wr 2d6c08 g0 (wedge ce7e5b): budget (screw needs_tool loop, wall 3091 s) while cr (a747a0) STRICT on a late attempt -> A/B band 4: op11a5_2d6c08_g0_11a54b (live 11a5 base) + wr2_2d6c08_g0_ce7e5b (repeat). Gate 13:30Z still pending; mention if base also fails/flaky.
- NOTE l2dq.sh needs the FULL scene id (SID), not the md5 prefix.
- Pending: lnd x4 (cbad49), lnd2 x2, op11a5/wr2 2d6c08 g0, wr 66a615.
- Next: grep 'l2d-diag: pads@closed' in lnd2 logs (what stops the pads at 50 mm); decode lnd pts for liner.
## Session 44 (14:30Z; inbox: nothing new)
- Live LATEST = 0bf41dc1 = 11a5 + planner ee49720b (merged planner deployed). Gate 13:30Z (68c3a2ca on ee49) needs no rebase.
- lnd (cbad49 diag): 5851dd g2 liner STRICT (flaky slip before). wr 66a615 g0 (wedge) FAIL press no_engage "no clear path to the press pose" (primitives press path, not planner) - cr a747a0 same fail -> A/B op11a5_66a615_g0_11a54b band 4.
- tag_pin (2f0f6c g1): 26x26x2 mm plate + 3.5 mm pin; top pinch across plate, tips 1.3 mm above support -> 0.7 mm bite -> closed 0, slipped. pile_tag_43 (07ac9d g3): tilted ~1 mm sheet, same (closed 0).
- Fix bite/planner_lib.py f2858083 (base 68c3a2ca): thin top grasps need >= 1.5 mm of part above the tips within 3 mm of each contact ('thin_bite' reject). Offline: pencil top grasps kept, tagpin/piletag top pinches gone (-> honest no_grasp / flat_retry). Uploaded scratch/l2dev/l2d/thin_bite/.
- tk a0141982 (= ce7e5b + bite). Jobs band 4 bt_{2f0f6c g1, 07ac9d g3, 05a671 g9, 33f955 g0, 5d700e g0,g18,g21}; band 5 btr_ x9 (1808cf,551c00,5af5cd,f1be3f g2,638558 g0/g1,d03c6c,b7dc4f,2bafdf).
- Pending also: op11a5 66a615 g0 / 2d6c08 g0, wr2 2d6c08 g0, lnd 05a671 g9, lnd2 x2.
- Decode tool: PYTHONPATH=/tmp/l2dpy python3 /tmp/l2d_dec.py <file with one 'l2d-diag: pts' line>; harness bite/harness.py, h1.py/h2.py (margin levels 1/2).
## Session 45 (14:37Z; inbox: nothing new)
- Nothing new out: bt x7 / btr x9 (a01419), op11a5 x2, wr2 2d6c08 g0, lnd 05a671 g9, lnd2 x2 all queued/claimed (19 queued + 19 claimed; pool queue 926). Session ended waiting on pool.
- Next: same as session 44 (bt -> thin_bite works? tagpin/piletag honest no_grasp, pencils still strict; btr clean -> fold bite f2858083 into gate (base 68c3a2ca); lnd2 pads@closed for chip).
## Session 46 (14:52Z; inbox: nothing new)
- bt (a01419 thin_bite): d40ab1d g0,g18,g21 STRICT (pencils kept); 2f0f6c g1 tag_pin honest no_grasp (all collide start: neighbours), no guard. btr 1808cf g1, 551c00 g0 STRICT.
- 2d6c08 g0 A/B: base op11a5 FAIL needs_tool; wedge repeat wr2 STRICT -> flaky screw scene, not a wedge regression (for gate 13:30Z).
- lnd 05a671 g9 (leaflet, diag) slipped+budget.
- Pending: bt 07ac9d g3/05a671 g9/33f955 g0, btr x7, op11a5 66a615 g0, lnd2 x2.
- Next: when btr clean -> fold thin_bite f2858083 into gate (base 68c3a2ca); lnd2 pads@closed for chip; leaflet pts decode.
## Session 47 (15:08Z; inbox: nothing new)
- bt 07ac9d g3 (pile_tag): fail fence scoop/presser + slipped, no guard (flat-sheet lane). btr 9/9 STRICT (2bafdf,5af5cd,638558 g0/g1,b7dc4f,d03c6c,f1be3f g2 + 1808cf,551c00).
- REQUEST GATE 15:12Z: planner_lib f2858083 base 68c3a2ca (after/with gate 13:30Z). Table bite/l2d_bite_table.tsv uploaded to thin_bite/.
- Pending (claimed): bt 05a671 g9 / 33f955 g0, lnd2 33f955/bed6de, op11a5 66a615 g0. Stale lock files in queue/claimed from old jobs (v3r, base, pin2, bagfit3) - ignore.
- Next: fill bite table with leaflet/chip; lnd2 pads@closed for chip (closed 50 mm > span).
## Session 48 (15:25Z; inbox: nothing new)
- op11a5 66a615 g0 (base 11a5): FAIL press no_engage too -> not a wedge regression (row in wedge table, uploaded). bt 33f955 g0 (chip, thin_bite) STRICT on t3 (t1/t2 slipped) -> bite table.
- lnd2 chip diag (ba5637): pads@open: one pad already overlaps a neighbour chip_fragment (3 mm dyn graze in hits_gripper); tips 2.3 mm above support, fragments 4 mm tall -> pad lands ON the neighbour, pins it to the table, close stalls at ~50 mm, target never touched.
  bed6de lnd2: clip_handle pads@open empty -> different cause (not analysed).
- Fix pin/planner_lib.py 7c20aa0d (base bite f2858083): hits_gripper(pin=True) for the grasp pose (k==0 in grasp_ok) of downward approaches: pad graze deflation only lateral (no z deflation) -> pad tips may not sink into a dynamic neighbour's top. Diff pin/pad_pin.diff; uploaded scratch/l2dev/l2d/pad_pin/.
- tk 43a86c6a (= a01419 + pin). Band 4 pn_{33f955 g0, 5d700e g0,g3,g9,g24, eca70b g0, 2f0f6c g1, 07ac9d g3}; band 5 pnr_ x10 (btr list + 5d700e g18).
- Pending older: bt 05a671 g9 (a01419).
- Next: pn results (fewer slips on chip/pencils? no new no_grasp on strict ones) -> fold into gate after 15:12Z bite gate (base f2858083).
## Session 49 (15:44Z; inbox: nothing new)
- pn (43a86c pad_pin): 5d700e g0 STRICT (kept); g3, g9 slipped before -> now honest no_grasp (all collide start: neighbour pencils), no guard. bt 05a671 g9 (leaflet, bite) honest no_grasp, no guard.
  Tables: pin/l2d_pin_table.tsv (uploaded pad_pin/), bite table row added (uploaded thin_bite/).
- Pending: pn 33f955 g0, 5d700e g24, eca70b g0, 2f0f6c g1, 07ac9d g3; pnr x10 (band 5).
- Next: if chip 33f955 passes first attempt and pnr clean -> REQUEST GATE planner_lib 7c20aa0d (base f2858083, after bite gate 15:12Z).
## Session 50 (16:00Z; inbox: nothing new)
- pn (43a86c pad_pin 7c20aa0d): chip 33f955 g0 STRICT, raw_6006 eca70b g0 STRICT (new), g24 no_grasp, 2f0f6c no_grasp; pnr 6/6 STRICT but 5d700e g18 REGRESSION (no_grasp, all pin neighbours); b7dc4f infra. -> pad_pin NOT gated.
- pin2/planner_lib.py 30fb0de2 (base f2858083): pinned grasps ranked last (c['pinned'], log 'l2d: pinned grasps n/m'), early stop needs an unpinned one. Diff pin2/pad_pin_rank.diff, uploaded scratch/l2dev/l2d/pad_pin_rank/. tk 90665008 (= 43a86c with pin2).
- Queued band 4 pr2_{5d700e g0,g3,g9,g18,g24; 33f955 g0; eca70b g0; b7dc4f g0}_906650. Table pin2/l2d_pin2_table.tsv (header only).
- Also queued band 5 pr2r_{1808cf g1,2bafdf g0,551c00 g0,638558 g0,g1,d03c6c g0}_906650 (regression).
- Next: pr2 + pr2r -> if g18 STRICT again, chip/raw_6006 still STRICT, pr2r clean -> REQUEST GATE 30fb0de2 (base f2858083, after bite gate 15:12Z).
## Session 51 (16:18Z; inbox 16:18Z handled = profile 1a860e42 g0 slowness of 68c3a2ca/f2858083 gate)
- Live LATEST = 329fa824 (planner ee49720b, primitives cde58177, gap_connector d678cae5, mech_runtime fe9961e8). Copy tk329/.
- Dev data: wr_4fd3ad (wedge ce7e5b) STRICT 537 s, cr (a747a0) 449 s on loaded fix hosts (load 22-24); live gate 150 s on s10.
- Profiling block prof/prof_block.py (wraps pick_place, grasp_candidates, grasp_ok, _inside_self, _wedge_side, hits_gripper, world_points, rrt_connect...; logs '[routine] l2d-prof: {...}' per top-level pick_place and per grasp_candidates).
  Jobs band 4 on 1a860e42 g0 (SID egoinfinity__1a860e423b1a451ebe1a63d7fa4a5c82, md5 4fd3ad): pfa_ef22ae (live ee49+prof), pfb/pfb2_5981f3 (f2858083+prof+noeng), pfc_509f9d (fast+prof+noeng).
- Fix candidate 1 fast/planner_lib.py c09a5b1b (base f2858083): grasp_ok start-side checks (start/self/pre-drop) cached per candidate (_start_side) instead of per goal variant. Exactly equivalent. diff fast/start_cache.diff.
- Next: read l2d-prof lines (grep 'l2d-prof' level2gap_run1.log); if _wedge_side/grasp_candidates dominate -> bound/cheapen wedge RANSAC; then new candidate = fast (+wedge opt) -> regression + REQUEST GATE. pin2 30fb0de2 must be rebased onto the new candidate.
- pr2 (pad_pin_rank 30fb0de2, tk 906650) RESULTS: 5d700e g0,g3,g18,g24 STRICT (g3,g24 newly fixed, g18 regression gone), g9 grasp fail; eca70b g0 STRICT; b7dc4f STRICT; pr2r 6/6 STRICT. 33f955 g0 claimed. Table pin2/l2d_pin2_table.tsv uploaded.
- Offline (fast/tprof.py, teq.py): wedge made grasp_candidates 3-8x slower (tray 3.0 s vs 0.36 live). Speed fix (identical candidate lists on 8 shapes):
  _wedge_side distances as one matmul, extents only for passing planes by increasing angle, closed-form 2x2 eigen, wedge check moved last among per-run tests. tray 0.69 s.
  fast/planner_lib.py fc0586b4 (base f2858083, diff speed.diff); fast/pin2fast.py e6d67255 (= pin2 30fb0de2 + speed + start cache; diff pin2_speed.diff) = NEW GATE CANDIDATE once timed.
  tk on 329: 39ea3bff (pin2fast + noeng, clean), 4268655c (pin2fast+prof+noeng) -> job pfd_4fd3ad_g0_426865. Watcher bg on pfa/pfb/pfc.
- pf results (prof block ineffective: routine_gap cuts planner_lib at '\n_placed = 0\n' -> block must go BEFORE it; fixed in prof/pl_*_prof2.py):
  Isaac wall 1a860e42 g0 on 329: live ee49 262 s, f2858 265/395 s, fast 290 s; all STRICT. No hang reproduced.
- Queued: pq{a=live e30854, b=f2858 aff145, g=pin2fast 621269} x3 repeats (band 4, timers work); p2f_* x4 (band 4) + p2fr_* x10 (band 5) on clean pin2fast tk 39ea3b. pfd (426865) superseded.
- OUT 16:50Z: asked evaluator for the gate run log. Next: pq timings -> REQUEST GATE planner_lib e6d67255 (base f2858083 chain; tk 39ea3b) once p2f/p2fr clean. Upload fast/ to scratch/l2dev/l2d/planner_speed/.
- pq results (1a860e42 g0, timers working): identical grasps/motions in live/f2858/pin2fast; planner compute total live 0.8 s, f2858 3.6 s (wedge 1.9 s), pin2fast 1.8 s. pick_place wall 247/397/246 s = sim stepping, host-dependent (f2858 ran on s2). => candidate code cannot explain a 3600 s timeout here.
- pr2 33f955 g0 STRICT (pin2 table final). p2f 5d700e g18, g24 STRICT on 39ea3b. Waiting p2f g3/eca70b + p2fr x10.
- p2f 4/4 STRICT, p2fr 9/9 STRICT (d03c6c pending), pfd STRICT. Table fast/l2d_speed_table.tsv uploaded to planner_speed/.
- REQUEST GATE 17:45Z: planner_lib e6d67255 (fast/pin2fast.py; base f2858083 chain) + primitives f62ec852. Supersedes 68c3a2ca/f2858083/30fb0de2.
- Next: d03c6c row; wait for evaluator verdict / gate log. Other open items: pencil d40ab1d g9 (grasp fail), wallet parked. Tray COM pair (_com_pair) confirmed present in the chain.
## Session 52 (17:02Z; inbox 16:52Z handled = l4k check)
- l4k check: none of my p2f/p2fr/pr2 results ran on rss-pool-s* l4k (hosts s2-s16) -> nothing to re-post.
- p2fr d03c6c g0 FAILED infra (tk fetch Terminated on s13) -> requeued p2fs_d03c6c_g0_39ea3b band 4.
- Re-census on gate candidate tk 39ea3b, band 5 rc2_* x10: GX011082 g0 (purple_pack), GX011113 g0 (carton_top), GX011452 g0 (package_1), GX011457 g0 (cardboard_box_1),
  Video_29e3 g9 (wrench), Video_8e0c g2 (frame_outer), raw_019fe473 g0 (clip_body), raw_019fe477 g2 (next_clip), raw_019fe629 g1 (black_cap), raw_019febfe g1 (clear_cap).
- Gate 17:45Z (e6d67255 + primitives f62ec852) pending with evaluator.
- Next: p2fs row into fast/l2d_speed_table.tsv (upload planner_speed/); cluster next from rc2 failures.
## Session 53 (17:18Z; inbox: nothing new)
- p2fs d03c6c g0 STRICT -> speed table 15/15 STRICT, uploaded planner_speed/. OUT 17:25Z.
- rc2 (39ea3b): GX011452 g0 STRICT (was finger_force); GX011113 g0 honest no_grasp (solid carton aabb > stroke). Table rc2/rc2_table.tsv (local).
- Pending rc2 x8 (claimed): 02cc60 g1, 1d0430 g9, 480676 g2, 4c3173 g2, b394c2 g0, b71574 g1, bed6de g0, d962ee g0. Gate 17:45Z with evaluator.
- Next: collect rc2, cluster failures -> next fix.
## Session 54 (17:34Z; inbox: nothing new)
- rc2 (39ea3b) out: 02cc60 g1 clear_cap honest no_grasp; 1d0430 g9 wrench slipped (closed 0); b71574 g1 black_cap slipped (pushed 9 mm, closed 0); d962ee g0 purple_pack slipped (closed 27-37 on 45 mm, lift 0). Table rc2/rc2_table.tsv.
- Diag build diag3/planner_lib.py 1be424ee (= gate cand e6d67255 + lnd2 pts/pads@open/closed logs for ALL parts + 'l2d-diag: lift tcp_z' after lift), tk d7f40d7e.
  Jobs band 4 d3_{d962ee g0,g1 (purple/green pack), 1d0430 g9 (wrench), b71574 g1 (keycap)}_d7f40d.
- Pending rc2: 480676 g2, 4c3173 g2, b394c2 g0, bed6de g0. Gate 17:45Z with evaluator.
## Session 55 (17:51Z; inbox: nothing new)
- rc2 out: 4c3173 g2 (Video_8e0c frame_outer) transit no_path + slipped (transit lane); bed6de g0 (clip_body) honest no_grasp, no guard. rc2 table 8 rows.
- Claimed/running: d3 x4 (d7f40d diag: purple/green pack, wrench, keycap), rc2 480676 g2 / b394c2 g0. Gate 17:45Z with evaluator.
- Next: read d3 diag (grep 'l2d-diag' in live/*/level2gap_run1.log: pads@closed, lift tcp_z) -> cause of closed-0 slips on wrench/keycap and lift-0 on pack.
## Session 56 (18:07Z; inbox: nothing new)
- d3 diag (d7f40d): wrench 1d0430 g9 = 99x22x3 mm, 32 g, tips 1.3 mm above support -> bite 1.7 mm; force 15 N -> hold target 3 mm past contact > bite -> pad rides over (closed 0 on 15/23), rest lift 0/14 mm.
  green pack d962ee g1: top CORNER pinch (yaw 225, w 40 mm on 139x217 Cube pack), pads end on red_pack. keycap b71574 g1: unsnap no_engage + no_grasp (start) - not mine. b394c2 g0 (1.15 kg Cube box) top w 44 mm slipped (likely corner too).
- Cause 2 (offline corner/h.py, h2.py, h4.py): _wedge_side 'seated' patch at 1.5 mm makes any 90 deg vertical corner >=3 mm wide; RANSAC also accepts L-shaped planes (touch line + top-face strip).
- sink/planner_lib.py 3706e8e5 (base e6d67255): thin top grasps store 'bite'; force capped at 0.5*bite*k (k 4000), floor 3x friction need. tk 31e17a (on 39ea3b). Jobs tbf x6 (band 4) + tbfr x4 claimed.
- corner/planner_lib.py 3ee30fe8 (= sink + seat patch 0.3 mm + _planar_2d (0.5 mm inliers 2-D) + w end caps dropped in RANSAC). Offline: pack corner top grasps 34->0, block5/tray lose only oblique-yaw corner pinches, pencil/can/chip unchanged.
  Diffs corner/corner_planar.diff, corner/bite_force_corner_on_e6d6.diff. tk 1250792b. Jobs band 4 cpl_{d962ee g0,g1; b394c2 g0; 730222 g2; 1d0430 g9; 5d700e g0}; band 5 cplr x10 (trays/two-gripper + thin strict).
- Next: tbf (bite force alone) + cpl/cplr -> if wrench/pack improve and cplr clean -> upload scratch/l2dev/l2d/bite_force_corner/ + REQUEST GATE planner_lib 3ee30fe8 (base e6d67255, after gate 17:45Z).
## Session 57 (18:16Z; inbox: nothing new)
- Nothing out on tbf/tbfr (31e17a, claimed) or cpl/cplr (125079, queued). Gate 17:45Z still with evaluator.
- rc2 480676 g2 (raw_019fe477 next_clip, 9 mm span, mass ~0, force 5 N): top w 7-10 mm, closed 0 x4, budget 3626 s -> same thin-bite family; queued cpl_480676_g2_125079 (band 4). rc2 table row added.
- Next: same as session 56 (tbf + cpl/cplr -> upload bite_force_corner/ + REQUEST GATE 3ee30fe8 base e6d67255).
## Session 58 (18:32Z; inbox: nothing new)
- tbf (31e17a bite force): wrench 1d0430 g9 STRICT, pencils g0/g18 + eca70b STRICT, tbfr 4/4 STRICT.
- cpl (125079 = bite force + corner): wrench STRICT, 5d700e g0 STRICT; packs d962ee g0/g1, box b394c2 g0, 730222 g2 honest no_grasp (no guard). cplr 1c3110 g7, 1d34fc g6, f1be3f g0 STRICT.
- Live LATEST b703a763: planner ee49720b, primitives cde58177 -> no rebase.
- REQUEST GATE 18:40Z planner_lib 3ee30fe8 base e6d67255; files scratch/l2dev/l2d/bite_force_corner/ (table corner/l2d_corner_table.tsv).
- Pending: cplr x6 band 5 (1808cf,5af5cd,638558 g0,af9bd9,d03c6c,e36822), cpl 480676 g2 (next_clip). Fill table + re-upload.
- Next: then re-census remaining slip groups on 125079 for next cluster.
## Session 59 (18:50Z; inbox: nothing new)
- cplr eee21e g2 (125079) STRICT -> corner table updated + uploaded (bite_force_corner/). Gate 18:40Z (3ee30fe8) with evaluator.
- Still pending: cplr x6 band 5 queued (1808cf,5af5cd,638558,af9bd9,d03c6c,e36822), cpl 480676 g2 claimed.
- Re-census rc3_* x10 band 5 on 1250792b (untested census scenes): GX011192 g5 cable (05a671), 3da8c7 g6 bottle/g41 box (addcae), b32cd410 g0 chip (33f955), raw_019fda26 g0 (5af5cd), GX011061 g0 cup (692add), GX011134 g0 ring sleeve (049aa0), raw_019feb62 g2 nut (0f53c3), raw_019fef0d g0 screw (8bb34b), raw_019ff185 g0 drawing_set (c1f040).
- Next: fill corner table; cluster rc3 failures -> next fix.
## Session 60 (19:06Z; inbox: nothing new)
- cplr (125079) 1808cf g1, 638558 g0, af9bd9 g2, d03c6c g0 STRICT -> corner table 11 reg STRICT, uploaded bite_force_corner/. Gate 18:40Z (3ee30fe8) with evaluator.
- Pending: cplr 5af5cd g0 / e36822 g1, cpl 480676 g2, rc3 x10 (2 claimed, 8 queued band 5).
- Next: fill corner table; cluster rc3 failures -> next fix.
## Session 61 (19:22Z; inbox: nothing new)
- cplr 5af5cd g0, e36822 g1 STRICT -> corner reg 13/13 STRICT; cpl 480676 g2 (next_clip) honest no_grasp (neighbour clip contacts) + slipped, no guard. Table uploaded bite_force_corner/.
- rc3 05a671 g5 (GX011192 charging_cable): no_grasp, all 454 grasps collide start: pink_mat_aabb (mat collider is an aabb box -> cable inside/at its top; asset/collider lane, not planner), no guard.
- Live LATEST still b703a763. Gate 18:40Z (3ee30fe8) with evaluator.
- Pending rc3: claimed 33f955 g0, addcae g6/g41; queued 049aa0, 0f53c3, 5af5cd, 692add, 8bb34b, c1f040 (band 5).
- Next: cluster rc3 failures -> next fix.
## Session 62 (19:38Z; inbox: nothing new)
- rc3 (125079): addcae g41 (3da8c7 box) STRICT; addcae g6 (bottles) FAIL: bottle_07 no_grasp (packed: start bottle_9/10/11 + goal carton back), clear_blockers bottle_10 (225 g, lying?) top pinch w 57-59 -> closed 43-48 mm, lift 0 x6 (suspect pads above cylinder equator).
  rc3 8bb34b g0 infra (tk fetch transient s13; tk IS in inputs) -> requeued rc3b_8bb34b_g0_125079 band 5.
- Diag build diag4/planner_lib.py 47839aa0 (= corner 3ee30fe8 + diag3 logs), tk 294e9241. Job d4_addcae_g6_294e92 band 4.
- Pending rc3 claimed: 049aa0, 0f53c3, 33f955, 5af5cd, 692add; c1f040 queued. Gate 18:40Z (3ee30fe8) with evaluator.
- Next: decode d4 pts for bottle_10 (l2d_dec.py) -> tips vs cylinder equator; if above -> extend bite/band check to curved (non-thin) top pinches.
## Session 63 (19:55Z; inbox: nothing new)
- rc3 (125079): 33f955 g0 (chip) STRICT. 0f53c3 g2 (raw_019feb62 nut on bolt): first node pick_place nut while nut_bolt mechanism still threaded (check 'loose' pending; joints seated/threaded_slide/turn present); top grasp lift 0, then fence_scoop guard finger_force 139 N "dragging nut into the fence" -> nut is held by the thread joint -> graph-order/mechanism lane, not grasp. Reported OUT.
- rc3 c1f040 g0 infra (Terminated in setup) -> requeued rc3b_c1f040_g0_125079 (band 5). rc3b 8bb34b queued.
- Pending: d4_addcae_g6_294e92 (claimed, bottle diag), rc3 049aa0/5af5cd/692add claimed, rc3b x2 queued. Gate 18:40Z (3ee30fe8) with evaluator.
- Next: d4 bottle pts (tips vs equator); cluster rc3 rest.
## Session 64 (20:11Z; inbox: nothing new)
- d4 bottle diag (addcae g6): bottle_10 collider 'Cylinder' sampled as extent box (pts r 36.5-51.6 mm) -> top pinches at box corners (tcp 4 cm off axis), pads on neighbour caps, lift 0.
- Fix cyl/planner_lib.py 8fad11ec (base corner 3ee30fe8): _round_samples() for UsdGeom Cylinder/Capsule/Cone/Sphere (offline shape test OK). diff cyl/round_colliders.diff; uploaded scratch/l2dev/l2d/round_colliders/. tk f81e7337 (= 125079 + it).
- Queued band 4 cy_{addcae g6, 692add g0, 049aa0 g0, 5d700e g0, 33f955 g0, eca70b g0}_f81e73; band 5 cyr_ x14 (reg_pick top10 + 638558 g0, 1d34fc g6, f1be3f g0, 5af5cd g0).
- Live LATEST 0aa4a2c3 (planner ee49720b, primitives cde58177) -> no rebase. Gate 18:40Z (3ee30fe8) still with evaluator.
- Pending older: rc3 049aa0/5af5cd/692add (125079), rc3b 8bb34b/c1f040.
- Next: cy results (bottle lifts? no new no_grasp on reg) -> REQUEST GATE 8fad11ec (base 3ee30fe8).
## Session 65 (20:30Z; inbox: nothing new)
- cy (f81e73 round colliders 8fad11ec): addcae g6 (bottles) STRICT (was fail) ; 5d700e g0, eca70b g0 STRICT (kept); 692add g0 (GX011061 cup) honest no_grasp (start: packed_box cards) - base 125079 slipped+budget. cy 049aa0 g0 claimed.
- rc3 (125079): 049aa0 g0 (ring sleeve) slipped+budget; 692add g0 slipped+budget; 5af5cd g0 (loose_bit 1 g, 26x4x5) palm_contact guard bit_case at release (part follows back-off) - same scene STRICT in cplr/btr/wc -> flaky; in all runs the bit is shoved 1-9 cm "during approach+close".
- diag5/planner_lib.py 7fbb392d (= 8fad11ec + 'l2d-diag: approach moved' after move_all), tk d9bb78be. Jobs band 4 repeats 3: d5_{5af5cd g0, 049aa0 g0, 692add g0}_d9bb78.
- Pending: cyr x14 (band 5 queued), cy 049aa0 g0, rc3b 8bb34b/c1f040.
- Next: cyr clean -> REQUEST GATE 8fad11ec (base 3ee30fe8). d5: approach-push vs close-push on loose bit.
## Session 66 (20:48Z; inbox: nothing new)
- cy 33f955 g0 (chip, round colliders f81e73) STRICT -> table cyl/l2d_round_table.tsv uploaded to round_colliders/.
- Pool queue 985 deep: cyr x14 + rc3b x2 (band 5) and d5 x3 (band 4) still queued; cy 049aa0 g0 claimed. Session ended waiting on pool.
- Next: same as session 65 (cyr clean -> REQUEST GATE 8fad11ec base 3ee30fe8; d5 approach-push vs close-push on loose bit).
## Session 67 (21:04Z; inbox: nothing new)
- Nothing out: cyr x14, rc3b x2, d5 x3 still queued (16 of mine in pool queue, 980 deep); cy 049aa0 g0 not out. Gate 18:40Z (3ee30fe8) with evaluator. Session ended waiting on pool.
- Next: same as session 65 (cyr clean -> REQUEST GATE 8fad11ec base 3ee30fe8; d5 approach-push vs close-push on loose bit).
## Session 68 (21:09Z; inbox 21:09Z handled = gate 3ee30fe8 + primitives f62ec852 PASSED, deploying)
- round_colliders 8fad11ec is based on 3ee30fe8 -> no rebase needed once deployed (verify live LATEST planner md5 next session).
- Nothing out: d5 x3 + cy 049aa0 g0 now claimed; cyr x14 + rc3b x2 still queued band 5. Session ended waiting on pool.
- Next: cyr clean -> REQUEST GATE 8fad11ec (base 3ee30fe8 = deployed); d5 approach-push vs close-push on loose bit.
## Session 69 (21:25Z; inbox: nothing new)
- Live LATEST 6e34c373 = planner 3ee30fe8 + primitives f62ec852 (deployed). Copy /tmp/tk6e. 8fad11ec needs no rebase.
- d5 5af5cd g0 STRICT x3 (approach nudges bit 1-2.6 cm, fine). d5 692add g0 honest no_grasp. cy 049aa0 g0 slipped: ring is TetMesh deformable, closed widths 0, moved 0 -> soft-body lane, dropped (OUT 21:40Z).
- Moved cyr {1808cf,1d34fc g6,2bafdf,551c00,638558 g0,b7dc4f,d03c6c,f1be3f g0} to band 4; cyr 4654a3/5af5cd/81e330/95cb15/b2659c/fb4d5e stay band 5.
- tk 8a5839ca = live 6e34c3 + cyl 8fad11ec (tk6e/). Re-census rc4_* x10 band 5 (untested slip groups: wooden_lid, shell, pouch, frosted_shell, mailer, plastic_bag, colander, clear_frame, screw_top, driver_bit). Untested list /tmp/l2d_untested.tsv (62, regenerate from ref/mine.tsv vs out/l2d).
- Pending: d5 049aa0 g0, rc3b x2.
- Next: cyr clean -> upload table round_colliders/ + REQUEST GATE planner_lib 8fad11ec base 3ee30fe8; cluster rc4 failures.
## Session 70 (21:42Z; inbox: nothing new)
- cyr (f81e73 round colliders) 8/8 STRICT (1808cf,1d34fc g6,2bafdf,551c00,638558 g0,b7dc4f,d03c6c,f1be3f g0). cy 049aa0 row = soft-body (not mine).
- REQUEST GATE 21:45Z planner_lib 8fad11ec base 3ee30fe8 (deployed); table uploaded round_colliders/. Removed remaining 6 cyr band-5 queue files (superseded).
- Pending: rc4 x10 (8a5839, band 5 queued), rc3b 8bb34b/c1f040 (125079). Session ended waiting on pool.
- Next: cluster rc4/rc3b failures -> next fix; watch gate 21:45Z verdict.
## Session 71 (21:59Z; inbox: nothing new)
- Nothing out: rc4 x10 (8a5839) + rc3b x2 (125079) all still queued band 5. Gate 21:45Z (8fad11ec) with evaluator. Session ended waiting on pool.
- Next: cluster rc4/rc3b failures -> next fix; watch gate 21:45Z verdict.
## Session 72 (22:14Z; inbox: nothing new)
- Nothing out: rc4 x10 (8a5839) + rc3b x2 (125079) still queued band 5 (pool queue 939). Gate 21:45Z (8fad11ec) with evaluator. Session ended waiting on pool.
- Next: cluster rc4/rc3b failures -> next fix; watch gate 21:45Z verdict.
## Session 73 (22:29Z; inbox: nothing new)
- Nothing out: rc4 x10 (8a5839) + rc3b x2 (125079) still queued band 5 (pool queue 939, none claimed). Gate 21:45Z (8fad11ec) with evaluator. Session ended waiting on pool.
- Next: cluster rc4/rc3b failures -> next fix; watch gate 21:45Z verdict.
## Session 74 (22:45Z; inbox: nothing new)
- Live LATEST 26665839: planner 3ee30fe8, primitives f62ec852 (gap_connector 965dc5c4) -> gate 21:45Z (8fad11ec) still needs no rebase.
- Pool had 0 band-4 jobs queued, rc4 x10 stuck in band 5 for >1 h -> moved rc4 x10 (8a5839) to band 4 (dev re-census, 10 = batch limit). rc3b x2 stay band 5.
- Next: cluster rc4/rc3b failures -> next fix; watch gate 21:45Z verdict.
## Session 75 (23:01Z; inbox: nothing new)
- rc4 (8a5839) 5/10 out: 2d823f g2, a3efe6 g1, f966d6 g0 STRICT (old slips fixed by deployed chain); 63dbe9 g0 screw_top hard_drive pinch guard (screw lane); 23864e g1 pouch_1 flat honest no_grasp, no guard (flat-sheet lane). Table ~/rss/l2dev/l2d/rc4/rc4_table.tsv.
- Pending: rc4 44a375 g1, 5851dd g1, 6b3b04 g0, e91988 g1, ea6763 g2 (claimed); rc3b x2 (band 5 queued). Gate 21:45Z (8fad11ec) with evaluator.
- Next: collect rest of rc4 -> cluster -> next fix.
## Session 76 (23:17Z; inbox: nothing new)
- rc4 (8a5839): e91988 g1 STRICT; ea6763 g2 mailer_07 flat honest no_grasp (no guard) + scene rest drift (carton_24 26 m) -> not mine. rc4 tally 4 STRICT, 3 other-lane fails; table rc4/rc4_table.tsv.
- Pending (claimed): rc4 44a375 g1, 5851dd g1, 6b3b04 g0; rc3b x2 band 5 queued. Gate 21:45Z (8fad11ec) with evaluator. Session ended waiting on pool.
- Next: collect the last 3 rc4 -> cluster -> next fix.
## Session 77 (23:33Z; inbox: nothing new)
- rc4 5851dd g1 (8a5839): start_refused (op_start probe timeout 1800 s, host l4i) = infra before planner -> requeued rc4b_5851dd_g1_8a5839 band 4. Row in rc4 table.
- Pending: rc4 44a375 g1, 6b3b04 g0 (claimed), rc4b 5851dd g1, rc3b x2 (band 5). Gate 21:45Z (8fad11ec) with evaluator. Session ended waiting on pool.
- Next: collect last rc4 -> cluster -> next fix.
## Session 78 (23:49Z; inbox: nothing new)
- rc4 44a375 g1 (GX011176 plastic_bag): slipped + no_grasp, budget; bag is a /root/Deformables soft body -> soft-body lane, no guard. Row in rc4 table.
- Pending: rc4 6b3b04 g0 (claimed), rc4b 5851dd g1, rc3b x2. Gate 21:45Z (8fad11ec) with evaluator. Session ended waiting on pool.
- Next: collect last rc4 -> cluster -> next fix.
## Session 79 (00:04Z 11-16; inbox: nothing new)
- rc4 6b3b04 g0 (GX011344 colander_stack_1 0.75 kg, 300x300x79 convexHull): slipped 11 attempts (side/top/oblique, closed 18-62 mm, lift 0), no guard.
  Diag tk 4c4e9c2b (= 8a5839 + diag3 logs on cyl 8fad11ec; diag6/planner_lib.py a42312c1). Job d6_6b3b04_g0_4c4e9c band 4.
- rc4b 5851dd g1: start_refused again on s14 (op_start probe 1800 s) -> scene start issue, not infra/planner; dropped.
- rc4 complete: 4 STRICT, rest other lanes + colander. Gate 21:45Z (8fad11ec) with evaluator. rc3b x2 band 5 queued.
- Next: d6 diag -> where pads sit on the colander hull (decode pts with /tmp/l2d_dec.py), why lift 0 with 15 N.
