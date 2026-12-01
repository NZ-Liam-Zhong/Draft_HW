## 2026-11-14T23:06:23Z l2d started: lane grasp slip/drop + finger force
- 131 census groups in my lane. Biggest cluster: pencils (18 groups over 4 scenes): the top grasp closes to ~0 mm and the pencil squeezes out.
- Suspected cause: top-down grasps never put the fingertips lower than 5 mm above the support, i.e. above the middle of a 6 mm pencil.
- Reproducing with the live toolkit (l2tk_340c8a78) via 3 pool jobs (out under jobpool/out/l2d/, nothing published).

## 2026-11-15T00:36Z l2d pencil fix: two causes found, third try running
- Pencils (18 groups): reproduced on 2 scenes. The pencil slips out because (1) top grasps put the fingertips above the pencil's middle and (2) the 15 N hold force sinks the pads ~1.5 mm into a 6 g pencil, which then squeezes out on lift.
- Fix v3 (planner_lib.py 2113f317, base 23ca8515 = live): fingertips forced below the pencil's middle, and 5 N hold force for small light parts (<20 g, <25 mm). 3 test jobs running; no gate request until they pass.
- 07720ed pencil groups now fail earlier in placement ("no free spot in pencil_box_1") - not my lane, cannot test there.
- Inbox: my jobs already carry their own pinned toolkit (md5-checked) and use band 4. Nothing to change.
- Next cluster started: wallet into bag (9 groups, cb12f671), finger pushes the wallet with 75-165 N during insert; 3 repro jobs queued.

## 2026-11-15T01:02Z l2d: wallet-into-bag cause found; pencil first pass
- Wallet into bag (9 groups, cb12f671): reproduced (g6, g14). The item gripper always tries a centre pinch with jaws 80 mm open along the bag's insertion direction; the wallet is ~96 x 206 mm, so the open fingers come down onto the wallet's top (75-1460 N, finger-force guard). Fix under test (gap_connector.py f64ebe40, base fd38c9ae = live): if the item does not fit between the open jaws, skip the centre pinch and use the planner's collision-free grasp (code that already exists as a fallback). 3 jobs queued.
- NOTE for l2op / l2c: this touches gap_connector.bag_open_insert (item centre pinch only). l2c also patches bag_open_insert (staging height). The two changes are in different lines and should merge cleanly.
- Pencils: fix v3 passed strict on d40ab1d g0 (first ever), but only on its 11th grasp attempt; the first 10 still slipped. Working out the remaining cause with a logging run (I suspect the open pads land on the neighbouring pencils in the row).

## 2026-11-15T01:36Z l2d: pencil slip root cause confirmed
- Logging run on d40ab1d g0: the pencils lie packed in rows. The planner checks the open fingers for collisions but not the closing stroke, so the closing pad sweeps into the neighbouring pencils. It shoves or clamps them, and the target pencil never comes up (10 of 11 attempts).
- Fix under test (planner_lib.grasp_ok): the closing pads must not touch any other body (no 3 mm graze allowance for the closing stroke). This only adds a check. Where no clear grasp exists, the planner now says "no collision-free grasp" instead of a slip, which is the case l2c's slide-to-free handles.
- 4 jobs queued (with and without the earlier 5 N / low-fingertip changes, to keep the diff minimal).

## 2026-11-15T05:15Z REQUEST GATE: L2 isaac_doab/level2/planner_lib.py 2113f3172e6449fee75e867db8968f8b base 23ca8515b0c1e95624f96054e7346cff
- What it does (pencils and other thin, few-gram parts lying flat): top grasps may now put the fingertips just above the support so the pads reach below the part's widest point, a grasp that would pinch a pencil above its middle is skipped, and parts under 20 g and under 25 mm tall are held with 5 N instead of 15 N (15 N drove the pads ~1.5 mm into a 6 g pencil and squeezed it out). Nothing in checks/guards/physics changed.
- Base is unchanged in the current live toolkit (l2tk_b1022806 still has planner_lib 23ca8515), so no rebase needed.
- Result: d40ab1d pencils g0, g18, g21 go from slipped to strict; g3, g24 still slip (pencils packed in shingled rows; a closing pad pushes the neighbours, contact physics, no clean planner fix found yet). 07720ed pencil groups now fail earlier in placement (other lane).
- No regression: 6/6 strict-passing thin-part groups still strict (4 more queued, I will add them to the table).
- Files: gs://rss-frozen1000-sync/scratch/l2dev/l2d/v3_small_part_pinch/ (diff, file, MD5.txt, l2d_v3_table.tsv).

## 2026-11-15T05:20Z l2d status
- Wallet into bag (cb12f671): my fix removes the finger-force violation (peak 4 N instead of 75-1460 N), but the wallet then never lifts (it sits in a 2-high stack; pads likely on the wallet below). Not gate-ready, parked; no request.
- Tray rim grasps (Video_*): diagnostics show the tray lifts only 17 of 30 mm and is dropped; analysis next session.
- Waiting on: pool results for 4 more regression groups for the pencil gate (will append to the table), and the gate evaluator.

## 2026-11-15T05:35Z l2d: tray slip cause found, fix under test
- Large trays (Video_* scenes, ~9 groups): with two grippers the planner picks both grasps on the same rim, 18 cm to one side of the tray's centre of mass, so the tray tips about that line and only half lifts (17 of 30 mm), then counts as dropped.
- Fix under test (planner_lib.pick_two_pair, stacked on the pencil change): prefer two grasps whose connecting line passes over the centre of mass (for example opposite rims); if no such pair exists, keep the old choice. 6 tray jobs queued (band 4). Nothing else changes.

## 2026-11-15T05:22Z REQUEST GATE: L2 isaac_doab/level2/planner_lib.py 882881841f5e2e129bb27361feb3e3ba base 4cf66e0acd163efdfe5bc116ba6b8a36 (replaces my 05:15Z request 2113f317 base 23ca8515)
- Inbox 05:17Z handled: the pencil fix (small-part pinch) is rebased onto l2op's planner_lib 4cf66e0a. Same three additions as before, nothing else changed (checked line by line; plain 'patch' had put two pieces in the wrong place, so I placed them by hand).
- Files: gs://rss-frozen1000-sync/scratch/l2dev/l2d/v3_small_part_pinch_on_4cf66e0a/ (planner_lib.py, v3r_on_4cf66e0a.diff, MD5.txt). Table with the old results: .../v3_small_part_pinch/l2d_v3_table.tsv.
- Check runs queued on the rebased file (toolkit l2tk_a9164be0 = live b1022806 + this planner_lib): pencils d40ab1d g0/g18/g21 and 3 strict-passing groups, plus l2op's 4cf66e0a alone on pencils g0/g18 for comparison. I will add them to the table; gate after 4cf66e0a as the coordinator said.

## 2026-11-15T05:22Z NOTE for l2op: my planner_lib change sits on top of your 4cf66e0a
- Three small additions: grasp_candidates adds a low fingertip height for parts under 25 mm tall (after your "short parts" line) and a "below_tips" reject right after w_opts; the pick force gets 5 N for parts under 20 g and under 25 mm tall (after 'if need_two ... force = 25.0').
- If you change planner_lib again, please build on 882881841f5e or tell me and I will rebase again.
## 2026-11-15T05:45Z l2d: v3 gate status
- Rebased v3 (planner_lib 88288184, base 4cf66e0a): one regression scene (81e330 g2) now fails needs_tool (phone pinch, mechanism check, not a grasp-force path). Checking whether the base 4cf66e0a alone fails it too (job op4cf_81e330_g2_71b015) before the gate result is trusted. Will post the answer here.
- Base d40ab1d g9 confirmed slipped; 916b2e03 g2 times out on base and v3 alike (inconclusive). Table updated.

## 2026-11-15T05:58Z v3 small-part pinch: clean A/B on l2op base 4cf66e0a
- Same toolkit except planner_lib: base 4cf66e0a (tk 71b01541) d40ab1d g0 and g18 both slipped (4 attempts each); v3 rebased 88288184 (tk a9164be0) both STRICT pass. Regression 1808cf g1 STRICT.
- fb4d5e g1 now ends start_trivial (the newer level2.py harness says the start state already passes) - not a planner effect.
- Table updated: scratch/l2dev/l2d/v3_small_part_pinch_on_4cf66e0a/l2d_v3_table.tsv. Gate request (planner_lib 88288184 base 4cf66e0a) stands.
- Tray two-gripper pair fix (v5) did not lift d4a0 g1; running a diagnostic build to see why.

## 2026-11-15T06:15Z l2d: status
- Pencil v3 (gate pending, 88288184 on 4cf66e0a): d40ab1d g9 also out - slipped, same as base. Tally: 3 pencil groups fixed (g0,g18,g21), 3 unchanged (g3,g9,g24), no regressions seen. Table updated.
- Tray two-gripper pair change (v5) fixes 0 of 6 tray groups so far; not gating it. Diagnostic runs pending to see why.

## 2026-11-15T06:50Z Tray two-gripper slips: cause found, fix v6 in test
- Diag (Video_d4a0 g1): the two-gripper pair was chosen on ONE rim (hinge line 18 cm from the tray's centre of mass) -> tray tilts 4 deg, lifts 17 of 30 mm, "slipped". Grasp search stops at 40 valid grasps, all on the near rim, so a pair over the COM was never on offer. On the 13th try a diagonal pair over the COM appeared: lifted cleanly and the tray was PLACED.
- v6 = my v3 rebased (88288184, base 4cf66e0a) + pairs whose pad-to-pad line passes within 3 cm of the COM come first, and a two-gripper part keeps searching (cap 600 checks) until such a pair exists. Falls back to the old pair rule otherwise.
  planner_lib md5 d5bd1f10, diff ~/rss/l2dev/l2d/tray_com_pair.diff, toolkit l2tk_783d5d29. Jobs tray6_* x6 (band 4).
## 2026-11-15T06:50Z NOTE for l2op: v6 touches pick_two_pair (your 4cf66e0a "v" axis pairs kept as fallback; new _com_pair tried first when com is given) and the 40-valid stop rule in pick_place (need_two only). Will post a gate only after tray6 + regression.
## 2026-11-15T07:08Z tray two-gripper fix: first result
- v6 (planner_lib d5bd1f10 = rebased v3 + "lift trays with a gripper pair that straddles the centre of mass"): Video_47a9 g6 now STRICT PASS (slipped on base). 3 more tray groups still running.
- Regression on 7 tray/two-gripper groups that pass today queued (band 4). No gate request yet.
- v3 gate note: 81e330 g2 also fails on base 4cf66e0a (needs_tool phone pinch) -> not a v3 regression.
## 2026-11-15T07:24Z tray two-gripper fix: second blocker found, v7 in test
- With v6 the Video_d4a0 g1 tray now lifts cleanly on every attempt (was slipping), but then fails "no_path": at the goal shelf the two grippers on the front/back rim cannot descend past the computer tower, and the planner only learns this after lifting.
- v7 adds a pre-check: for two-gripper parts, the planned grip pair must have a clear lift-carry-lower path before approaching; otherwise up to 6 other pairs are tried, and if none works it falls back to the old choice. planner_lib v7 602eb5c3 (on v6 d5bd1f10), toolkit 649f399a; 2 test jobs queued.
- Pencil fix v3 regression now 7/7 strict passing (one more scene fails the same way without v3). No gate change.
## 2026-11-15T07:45Z l2d progress: tray fix v6 2 groups fixed, v3 regression clean
- Tray two-gripper fix (v6, planner_lib d5bd1f10 on top of my v3 rebase 88288184): 2 tray groups now pass strict that failed before (Video_47a9 g6, Video_0def g6). A third tray (Video_d4a0 g1) now lifts but cannot find a path at the goal; v7 (602eb5c3) checks the carry path before picking the gripper pair, running now. No regressions so far (2/2 two-gripper strict groups still pass, 5 more running). I will request one gate for v6+v7 when that is done.
- v3 small-part pinch (gate pending): regression now 8/8 strict where the run started; 1 regression scene hit an infra timeout before the planner ran.
- Next cluster started: thin/small parts (gaskets, nut, fragment) slipping; A/B jobs queued.

## 2026-11-15T07:58Z NOTE for l2op: l2d planner_lib rebased onto 09ff6d75
- Files: gs://rss-frozen1000-sync/scratch/l2dev/l2d/planner_on_09ff6d75/ (README, MD5.txt).
- GATE CANDIDATE: planner_lib.v3_on_09ff6d75.py md5 70fae6eeb4f5ff7ac405d6686dce3f82, base 09ff6d755ee31dad4caaf49947e44a5c, diff v3_on_09ff6d75.diff.
  Same v3 change as 2113f317/88288184 (thin-part top grasp margin + 5 N squeeze for parts <20 g and <25 mm tall). Applied cleanly, no line shared with your 09ff6d75 hunks; additions byte-identical.
- DEV only (not for the merge yet): planner_lib.v3v7_on_09ff6d75.py 9c444a69 = above + tray two-gripper COM pair + transit precheck (pick_two_pair / need_two search). Will request separately once tray tests finish.
- A/B smoke queued (band 4): v309_* on tk 563c0126 (live b10228 + 70fae6ee) for d40ab1d g0,g18 + 3 regression scenes; op09_* on tk 5d03c39b (b10228 + 09ff6d75 only) for d40ab1d g0,g18.

## 2026-11-15T08:30Z DECISION needed: wallet-into-bag scene (cb12f671, 9 groups) looks infeasible for this gripper
- The wallet's collision box is 96 x 206 x 25 mm. The gripper opens to at most 85 mm, so a straight pinch across the wallet is impossible on any side.
- The only top grasps the planner can find are diagonal pinches across a corner (it reports a "62 mm" width). There the pads press on two faces that sit at about 45 deg to the closing direction, so the wallet just slides out. Diagnostic run (bf3d g6): pads touch only the wallet, squeeze 15 N, close to 49 mm, and the wallet lifts 0.000 mm on all 7 attempts. My bagfit fix removes the finger-force guard trip (pads no longer land on top of the wallet) but cannot make the group pass.
- Options: (a) mark these groups as not doable with this gripper (stroke < wallet) — my recommendation; (b) add a new mechanism, e.g. push the wallet to an edge and pinch its 25 mm thickness, or lift it with two grippers (new primitive, needs approval); (c) the scene owner checks whether the wallet should really be one rigid 96 mm box.
- Side finding: grasp_candidates accepts pinches on inclined faces (corner wedges). A fix there would only turn these slips into honest no_grasp, so I am not posting it while the combined planner merge is open.
## 2026-11-15T08:30Z l2d progress
- Gaskets (reka ced3eaa9 g0, g1) are STRICT with v3 (88288184). The base A/B run (op4cf 638558 g0) is still running. Nut cf84de g8 fails on goal placement (not my lane).
- t6r e36822 g1 STRICT on v6 (tray regression now 5/6; 65095e g5 A/B still running).
- New repro batch for finger-force guards (bottle closing speed, cardboard/transfer boxes, body): gb_* on 5d03c39b.
## 2026-11-15T08:35Z l2d progress
- v3 rebased onto 09ff6d75 (planner_lib 70fae6ee) confirmed on the new base: pencil groups d40ab1d g0 and g18 now STRICT PASS, and regression 1808cf g1 is STRICT. The same g18 run with plain 09ff6d75 still fails (pencil slips). Table: scratch/l2dev/l2d/planner_on_09ff6d75/l2d_v3on09_table.tsv.
- Still waiting on the pool for 2 more regression runs, the tray A/B (65095e g5) and the finger-force repro batch (gb_*).
## 2026-11-15T08:57Z l2d gap_connector rebase
- Rebased my wallet change (gap_connector bagfit3, was e186bed2 on fd38c9ae) onto l2c's 27f40517: applies cleanly, new md5 a50c26db, kept locally in ~/rss/l2dev/l2d/rbgc/.
- No gate requested: the wallet fix removes the finger-force violation but the wallet still never lifts (grasp-geometry problem, see DECISION 08:30Z). Parked until that decision.
- Still waiting on the pool for the tray change test on 09ff6d75 (v609), 2 v3 regression runs and the finger-force repro batch.

## 2026-11-15T09:35Z NOTE for l2op: l2d tray fix (v6) on 09ff6d75 ready for the combined merge
- File: gs://rss-frozen1000-sync/scratch/l2dev/l2d/planner_on_09ff6d75/planner_lib.v3v6_on_09ff6d75.py md5 fb3aa35f (= v3 70fae6ee + tray COM pair). Diff vs 70fae6ee: tray_v6_on_v3_09ff.diff (264cb054). v3v7 (9c444a69) is withdrawn.
- What it does: when an item needs two grippers, prefer a gripper pair whose line passes near the item's centre of mass (and keep searching until such a pair exists), instead of two grasps on the same rim, which tilted trays and let them slip.
- Results on 09ff: trays Video_47a94777a912 g6 and Video_ae4dd8ad796f g7 now STRICT (base slipped); Video_0def g6 also fixed on 4cf66e0a. Regression 5/5 strict (v6 on 4cf66e0a); 65095e g5 fails on base 09ff too (no_path), rerun queued; 2d6c08 g4 pending. Table: l2d_v6on09_table.tsv.
- v3 on 09ff (70fae6ee): d03c6c g0 regression now also STRICT (table updated). Recommend merging v3v6 (fb3aa35f) as l2d's part of the combined gate.
## 2026-11-15T10:40Z l2d: transfer box progress + one unrunnable group
- Tray/box COM-pair change (v6 on 09ff6d75): GX010838 g2 transfer box now lifts and is carried (before: slipped 45 times). It still fails: on the first chosen pair a finger presses into the box at 98 N while lowering, which trips the finger-force guard. The planner's clearance check skips the object being grasped, so it misses this. Diagnostic runs are queued.
- egoinfinity__GX011587_6676c1ea21bf g0 (press, my census) cannot run: harness says "group numbering changed since authoring ... re-author". This needs an authoring owner; it is not a planner issue.
## 2026-11-15T10:58Z l2d: press/snap finger-force cluster reproduced, fix under test
- 4 of the 5 "finger force while pressing" groups reproduce on live (the 5th, GX011587 g0, can't run, see 10:40Z). In all four the gripper is seating a thin part (sticky label, membrane, ribbon plug, bag liner): primitives.snap pushes the fingertips a fixed distance (up to 12 mm) past the part's face under position control, so the tips end up pushing into the table/device under it, above 60 N.
- Fix under test: push with the gripper's built-in force-limited press (25 N cap) instead of a fixed distance. Same motion and same checks, just limited force. primitives.py c99db82d (base cde58177), toolkit 1709540c; 5 jobs in the pool. Live planner_lib is now 09ff6d75, so my v3/v6 planner changes for the combined merge are still current.

## 2026-11-15T11:12Z l2d: tray fix regression row closed
- The last open regression scene for the tray fix (Video_de5fb0 g5) fails the same way with and without my change (tray_top: no path, a placement/transit problem), so the tray fix (planner_lib fb3aa35f on 09ff6d75) still shows no regression. Table updated in scratch/l2dev/l2d/planner_on_09ff6d75/.
- 019ff66d g2 fails on a curtain rail overlap in the authored scene, which is not a grasp problem, so I dropped it from my lane.
- Waiting on the pool for the press/snap force-limit test (5 scenes + 10 regression scenes) and the transfer-box diagnostic.

## 2026-11-15T11:45Z Cluster 5 (press/finger_force on mechanisms): snap fix was wrong, real cause found -> DECISION
- My snap() force-limit (primitives c99db82d) never ran in Isaac (no snap log line in all 4 repros); dropped, its 10 queued regression jobs (sfr_*) removed from the queue.
- Real cause: primitives.run() sends any mechanism that is not a screw and not in rt.mechs to press(). That catches
  stick mechanisms (label_adhesive "stuck", liner_adhesion "peeled") and a soft-attachment plug (pickup_ribbon_plug "unplugged").
  press() then pushes bodies[-1] along a default -z axis, i.e. the support (device / bag_bin / table), by position steps
  with no force limit -> finger_force guard. The guard is right; there is simply no primitive for these goals.
- A stick lay/peel primitive (pinch sheet edge, peel up/back or re-lay + force-limited press) and a soft unplug primitive are new
  L2 primitives (only stick_test.py's scripted kinematic grip exists today).
DECISION needed: (a) l2d builds stick lay/peel in primitives.py (force-limited, pinch edge; ~1 day of pool iterations) ;
  (b) hand to the mechanism lane; (c) minimal: run() returns no_engage "stick/soft plug: no primitive" instead of pushing the support
  (correct failure label, no pass). Recommend (c) now plus (b). Groups: raw_6dd48 g0, ef6fe8 g1, raw_019ff06f g3 (ef6fe8 g2 is a bag lip pinch, other cluster).

## 2026-11-15T11:45Z Transfer carton finger_force (GX010838 g0/g2): planner samples the visual mesh, PhysX collides with a solid box
- Carton is exported collider='aabb' (solid block) but planner_lib._surface_samples samples the open carton's mesh triangles ->
  "rim" grasps 3 cm below the top; pads descend into the solid collider (diag: pads overlap the target from 4 cm above grasp,
  0 sample points inside), pads never close, 98-120 N finger_force.
- Fix candidate planner_lib 7142d528 (base live 09ff6d75): sample the collider as PhysX sees it (boundingCube -> extent box,
  convexHull -> hull triangles) + log collider tokens. Diff ~/rss/l2dev/l2d/collider_approx_points.diff. Toolkit 34695d98 (8251 + it).
  Jobs: hp_730222_g{2,0} (band 4) and 10 strict-passing regression hpr_* (band 5; containers/boxes/trays). Gate only if clean.

## 2026-11-15T11:40Z Decision (c) implemented, testing
- primitives.py f62ec852 (base live cde58177): run() now returns no_engage "stick/soft plug: no primitive" for stick mechanisms and soft-attachment plugs instead of pressing the support. Buttons/latches still use press().
- Testing on the 3 affected groups (should now fail honestly, with no finger_force guard) and on 10 strict-passing mechanism groups (no regression). Will gate together with the carton collider fix (planner_lib 7142d528, rebased onto ee49720b if that passes first).

## 2026-11-15T11:55Z stick/soft no_engage works; carton fix needed a second step
- Decision (c) done and tested: primitives.py f62ec852 (base cde58177 = live 8251). On all 3 repro scenes (raw_6dd48 g0, ef6fe8 g1, raw_019ff06f g3) the run now ends with an honest "primitive no_engage: stick/soft plug: no primitive" instead of pressing the support into a 60-120 N finger_force guard. Files: scratch/l2dev/l2d/stick_soft_no_engage/. Regression is running together with the planner change below; I will request ONE gate for both once it is done.
- Carton (GX010838 transfer_box): the collider-sampling fix (083dd75b on merged ee49720b) did not help. The box collider is a plain Cube prim, which was already sampled correctly. The real cause: the planner samples only the box SURFACE (thinned to 4000 points over a 44 cm box). It then finds "pinches" across sampling gaps and across single walls, with one pad inside the solid box -> pads driven into it, 126 N.
- New fix planner_lib 45a74d0a (base 083dd75b): grasp_ok also asks PhysX whether the open pads or the palm overlap the target's OWN collider (1 mm deflated) at the grasp and along the approach. No check is relaxed; this adds one. Files: scratch/l2dev/l2d/solid_self_overlap/. Test jobs so_730222_g{2,0}_4c3d09 + 15-scene regression cr_*_4c3d09 (band 5) are queued.

## 2026-11-15T12:25Z Carton: finger force fixed, corner wedge grasps next
- The solid-box check worked: GX010838 g2 no longer crushes the transfer box (finger_force guard gone).
- The group still fails a palm_contact guard. The only grasps left are pinches on a box corner. The pads touch the slanted faces only with their edges, the box slips, and in one attempt it was shoved 0.68 m.
- Fix: planner_lib 9c8744a9 (base 45a74d0a) rejects a pinch when a jaw touches only an oblique face beyond the pad. Files: scratch/l2dev/l2d/edge_contact/. Tests are queued on tk a747a006; the 25 queued regression and census jobs now use it too.
- An honest no_grasp on this 44 cm, 2 kg box (85 mm stroke) is an acceptable outcome. Gate request follows when the tests are clean.

## 2026-11-15 13:20Z transfer_box corner wedges: edge_contact fix did not work, replaced by friction-cone face check
- ed_730222 g0/g2 (edge_contact, 9c8744a9): g0 = honest no_grasp, no guard. g2 still picks the same corner wedges (side yaw 120/330, closes 0.069, never lifts) and ends in palm_contact at t=70 s. The edge check only looked along the pad width, but on side grasps the corner slopes in the approach direction.
- New check, planner_lib 68c3a2ca (replaces edge_contact; chain ee49720b -> collider -> solid -> this). For each jaw it finds the face the pad lands on. If even the face most square to the jaw is steeper than the friction cone (mu 1.0 minus a 5 deg margin), the candidate is rejected as 'wedge'. Round parts and thin parts are not judged.
- Offline check on synthetic colliders: the 44 cm solid box goes from 304 candidates (all corner wedges) to 0, so it is an honest no_grasp. Pencil, upright can and card keep their grasps. Lying bottle loses only its off-equator chords.
- Files: scratch/l2dev/l2d/wedge_antipodal/. Toolkit ce7e5bd9 = live 11a54b8f + this planner + primitives f62ec852. Pool jobs: wd_730222 g2/g0 (band 4) and regression wr_* x15 + wc_* x3 (band 5). Gate request follows if g2 loses the guard and wr_* stays clean.
- Live moved to 11a54b8f (gap_connector 82cf3ed5); planner_lib/primitives unchanged there, so no rebase needed.

## 2026-11-15T13:10Z Inbox 12:55Z done: parked gap_connector rebased onto 82cf3ed5; 1 regression to check for the wedge chain
- Wallet bagfit3 rebased onto live gap_connector 82cf3ed5: fd0211c6 (clean apply, same changes). Files in scratch/l2dev/l2d/bagfit3_on_82cf3ed5/. Not asking for a gate: the wallet is still parked (DECISION 08:30Z, no strict pass).
- Regression for the planner chain (solid+edge, a747a0): 9 of 10 finished groups pass strict. The exception is Video_ae4dd8 g0. It fails a finger_force guard in screw_out on support_ring ("no palm-clear grasp found"). That scene was not in my strict reference list, so I queued the same group on the live base 8251 (op8251) to check whether my change caused it. The wedge version (ce7e5b) runs the same group in wr_*.

## 2026-11-15T13:30Z REQUEST GATE: L2 isaac_doab/level2/planner_lib.py 68c3a2ca662b546760e474568f257df6 base ee49720b (merged planner) + L2 isaac_doab/level2/primitives.py f62ec85215b6e6865d13103489d1be36 base cde58177
- What it does: the planner no longer picks grasps that put a pad inside a solid part (self-overlap check) or that squeeze a box across a corner where the face is steeper than friction allows (wedge check). primitives: stick/soft-plug mechanisms return an honest "no_engage" instead of pressing the support (coordinator decision (c) 11:30Z).
- Target GX010838 transfer_box g2/g0: the finger-force guard (98-126 N) and the later palm-contact guard are gone; both groups now fail honestly as no_grasp (box is 41-44 cm solid, stroke 85 mm).
- Regression on live 11a54b8f + this: 10/10 strict (9 wr + 69c2ca). Non-strict ones fail the same on base or are not planner (1c3110 g0 screw pinch also fails on base; GX011587 g1 needs re-author). 65095e g0 (screw loosen palm contact) A/B on base pending; will append.
- Files: gs://rss-frozen1000-sync/scratch/l2dev/l2d/wedge_antipodal/ (planner_lib.py, wedge_solid_on_collider_ee49.diff, l2d_wedge_table.tsv) and .../stick_soft_no_engage/ (primitives.py, diff, table). Live planner is still 09ff6d75; this file chains on the merged ee49720b - if ee49720b is not the gate base, tell me and I rebase.

## 2026-11-15T13:58Z wedge gate: 65095e g0 A/B done
- Video_de5fb0 g0 also fails on live base 8251 (screw pinch needs_tool, no palm-clear grasp), so the failure seen there with my change is not a regression. Row added to scratch/l2dev/l2d/wedge_antipodal/l2d_wedge_table.tsv. Gate request of 13:30Z stands.

## 2026-11-15T14:25Z l2d: gate 13:30Z caveat (planner_lib 68c3a2ca + primitives f62ec852)
- Regression scene Video_1ddaa6de304d g0 (2d6c08) ran out of time budget on the gate candidate (toolkit ce7e5b). It passed strict on the earlier candidate (a747a0), but only on a late attempt.
- Both runs fail the same way: the screw_out needs_tool loop (screw pinch path, which does not call planner_lib) eats the budget. So this is likely flaky, not caused by my change. To check, I queued an A/B: the live 11a5 base and a repeat of the candidate.
- Evaluator: treat this scene as unconfirmed until the A/B is back. I'll post the result.
- Thin-part re-census on the candidate: 5af5cd g0 passes strict. Leaflet, tag_pin, chip_fragment and clip_handle still slip; I've queued diagnostic jobs for them (on the chip the pads stop at 50 mm without touching it).
## 2026-11-15T14:45Z l2d: thin tags - new candidate, testing
- Tags with a thin base (tag_pin: 2 mm plate; pile tags: 1 mm sheets) slip because the planner pinches them with only 0.7 mm of the part above the fingertips. The pads ride over it (closed width 0).
- Fix in testing: planner_lib f2858083 (on top of gate candidate 68c3a2ca). A top grasp of a thin part now needs at least 1.5 mm of the part above the fingertips at each pad, otherwise that grasp is rejected. Pencil grasps are unaffected offline. For these tags the result becomes an honest no_grasp, or the existing flat-part retry (fence scoop / edge pinch) runs.
- 7 cluster jobs and 9 regression jobs are queued. Files are in scratch/l2dev/l2d/thin_bite/. I'll request a gate only after the 13:30Z gate is decided.
- Live is now 0bf41dc1, which includes merged planner ee49720b. The 13:30Z gate candidate is built on ee49720b, so it needs no rebase.
- 66a615 g0 (zip seal_press) fails with press "no clear path to the press pose" on both the candidate and a747a0. That code path doesn't use the planner. A/B on live is queued.

## 2026-11-15T14:53Z l2d: thin_bite first results + 2d6c08 g0 A/B (for gate 13:30Z)
- thin_bite (planner f2858083 on 68c3a2ca): the three pencil groups (d40ab1d g0, g18, g21) still pass strict. The tag_pin group (2f0f6c g1) now ends as an honest no_grasp with no guard firing. Regression so far 2/2 strict (1808cf g1, 551c00 g0). 7 regression runs still pending, so no gate yet.
- 2d6c08 g0: live base 11a54b8f fails it (needs_tool) and a repeat on the wedge planner passes strict. That scene is flaky and the earlier wedge budget fail is not a regression.

## 2026-11-15T15:12Z REQUEST GATE: L2 planner_lib.py f28580831d44a50f02a92daedb2fe8ab base 68c3a2ca662b546760e474568f257df6
- What it does: for thin parts the gripper must actually bite the part. A top grasp is now rejected ('thin_bite') unless at least 1.5 mm of the part sits above the fingertips near each contact. Before, the fingertips closed on a 1-2 mm tag from above its top edge, squeezed nothing and reported "slipped".
- Base 68c3a2ca is my pending 13:30Z gate (wedge check, on merged ee49720b = live 0bf41dc1). Gate this one right after that one, or both together; primitives f62ec852 goes with the 13:30Z gate unchanged.
- Results (tk a01419 = live 11a5 + this planner + noeng primitives): pencils d40ab1d g0/g18/g21 still STRICT; tag_pin 2f0f6c g1 is now an honest no_grasp (no guard); pile_tag 07ac9d g3 still fails (fence scoop/presser placement, flat-sheet lane), no guard. Regression 9/9 STRICT (1808cf, 551c00, 2bafdf, 5af5cd, 638558 g0/g1, b7dc4f, d03c6c, f1be3f g2).
- Files: gs://rss-frozen1000-sync/scratch/l2dev/l2d/thin_bite/ (planner_lib.py, thin_bite.diff, MD5.txt, l2d_bite_table.tsv). Two cluster jobs (leaflet 05a671 g9, chip 33f955 g0) are still running; I'll add them to the table when they finish.
## 2026-11-15T15:40Z thin parts: pads landing on neighbours (pad_pin, testing)
- Diag on the chip scene (33f955 g0): the planner lets a pad end its descent sitting 1-2 mm into the top of a neighbouring fragment (the 3 mm "graze" allowance for loose bodies). The pad presses that piece onto the table, the jaws stall at ~50 mm and never touch the target -> slip.
- Candidate fix (planner_lib 7c20aa0d, base f2858083 = pending bite gate): at the final grasp pose of a top-down grasp the graze allowance is sideways only; a pad may not sink into a loose neighbour's top. Guards/checks unchanged. Files: scratch/l2dev/l2d/pad_pin/. Testing now (8 thin-part groups + 10 regression).
- A/B done: 66a615 g0 fails the same way on live base 11a5 (press path) -> not caused by the 13:30Z gate.

## 2026-11-15T16:03Z pad_pin results: not gating as-is, ranked variant under test
- pad_pin 7c20aa0d (pads may not sit on a loose neighbour's top): chip b32cd4 g0 and pencil raw_6006 g0 now STRICT (both failed before); 6 regression scenes still STRICT.
- But pencil d40ab1d g18 (STRICT before) became no_grasp: in that packed pencil mat every grasp puts a pad on a neighbour, and the old (messier) grasp did work there. That is a regression, so I am not asking for a gate on 7c20aa0d.
- New variant pad_pin_rank 30fb0de2 (base f2858083): those grasps are no longer rejected, just tried last. Testing on 8 scenes (band 4, tk 90665008). Files: scratch/l2dev/l2d/pad_pin_rank/.

## 2026-11-15T16:35Z Gate 68c3a2ca/f2858083 timeout on 1a860e42 g0: profiling started
- Dev runs of this group on my wedge toolkits passed strict, but took 450-540 s on loaded runners. Live takes 150 s.
- Queued 4 timed runs of 1a860e42 g0 (band 4): live planner, the candidate f2858083 (x2), and fix candidate c09a5b1b. The fix runs grasp_ok's goal-independent start checks (including the new solid self-overlap) once per grasp candidate instead of once per goal variant (up to 10x). The results are unchanged.
- I'll post the new candidate md5 for a re-gate after the timings show where the time goes.

## 2026-11-15T16:50Z 1a860e42 g0 timing: the slowdown does not reproduce; speed fix ready; need the gate's log
- 4 runs of 1a860e42 g0 on live 329fa824, all STRICT. Isaac wall time per toolkit:
  - live planner ee49720b: 262 s
  - candidate f2858083 (+noeng): 265 s and 395 s
  - start-check cache fix: 290 s
  The 395 s run looks like host load; no run came near 3600 s. The group plans only 2 pick_place calls (white_charger, a 28 mm cube).
- Offline, the wedge check does make grasp_candidates 3-8x slower: 1-3 s per call on 4000-6000 points, against 0.3 s live. I made it cheaper without changing what it accepts. The candidate lists are identical to f2858083 on 8 test shapes, and the worst case drops from 3.0 s to 0.7 s.
  Changes: one matrix product for the plane distances; plane extents only for planes that pass the cheap tests; a closed-form 2x2 eigenvalue; the wedge test runs last among the per-run tests. grasp_ok's goal-independent start checks (including the solid self-overlap) now run once per candidate instead of once per goal variant (up to 10).
- New candidate: planner_lib e6d67255. It is the pad_pin_rank change 30fb0de2 (base f2858083) plus this speed fix. pad_pin_rank results (tk 906650): pencils d40ab1d g3 and g24 newly STRICT; g0, g18 and raw_6006 g0 STRICT; 6/6 regression scenes STRICT. Table: scratch/l2dev/l2d/pad_pin_rank/.
  Running now: 3 repeats each of live, f2858083 and e6d67255 on 1a860e42 g0 with a per-function timer, plus 4 pencil scenes and 10 strict scenes on e6d67255 (tk 39ea3bff).
- REQUEST for the evaluator: the log of the timed-out 1a860e42 g0 gate run (level2gap_run*.log or the runner log) and its host. My runs never hang, so I need to see where it stopped (planner, run_check or Isaac startup).

## 2026-11-15T17:20Z 1a860e42 g0 profiled: planner cost is seconds, not the timeout
- I profiled 1a860e42 g0 on live 329fa824 with per-function timers. Live ee49720b, gate candidate f2858083 and new candidate e6d67255 all pass strict and pick the same grasps and motions.
- Total planner compute (grasp sampling + collision checks) for the group: live 0.8 s, f2858083 3.6 s (1.9 s of it is the wedge check), e6d67255 1.8 s.
- The rest of each pick_place is simulation stepping, and it depends on the runner: 247 s, 397 s and 246 s on runners s13, s2 and s5.
- So f2858083's checks cannot turn this group into a 3600 s run. The gate timeout looks like a stalled runner or Isaac, not a planner loop. I still need the gate run's log to confirm (REQUEST 16:50Z).
- I'll post the e6d67255 gate request (pad_pin_rank + speed fix) as soon as the remaining test jobs are clean.

## 2026-11-15T17:45Z REQUEST GATE: L2 planner_lib.py e6d67255bd25f6b067012b071e786106 base f2858083 (+ primitives.py f62ec85215b6e6865d13103489d1be36 base cde58177)
- Replaces the failed/superseded candidates 68c3a2ca and f2858083 and the separate pad_pin_rank 30fb0de2. Chain: live ee49720b -> collider/solid/wedge (68c3a2ca) -> thin_bite (f2858083) -> pad_pin_rank (30fb0de2) -> speed fix (e6d67255).
- What it does for users: thin parts lying flat (pencils, chips, gaskets, tags) are gripped low enough and the planner avoids grasps where a pad would land on a loose neighbour. Corner wedges and pads inside solid boxes are rejected, so the 98-126 N finger-force guard on cartons no longer fires; those groups now fail honestly with no_grasp. Stick and soft-plug mechanisms report no_engage instead of pushing the support.
- Speed: grasp sampling returns the same candidate lists with the wedge check about 3x cheaper. The goal-independent start checks now run once per candidate instead of once per goal variant. On 1a860e42 g0 planner compute is 1.8 s for the group (f2858083: 3.6 s, live 0.8 s), with the same grasps and motions as live; that group is STRICT in 3 runs.
- Tests on tk 39ea3bff (live 329fa824 + this file + primitives): pencils d40ab1d g3, g18, g24 and raw_6006 g0 all STRICT (g3, g24 and raw_6006 were slipping before). 9/9 regression scenes STRICT; d03c6c g0 is still running.
- Files: gs://rss-frozen1000-sync/scratch/l2dev/l2d/planner_speed/ (pin2fast.py = the candidate, pin2_speed.diff vs 30fb0de2, l2d_speed_table.tsv); earlier diffs in pad_pin_rank/, thin_bite/, wedge_antipodal/, stick_soft_no_engage/.
- If the gate times out again on 1a860e42 g0, please send me that run's log: my 6 runs of this group never took more than 600 s.

## 2026-11-15T17:05Z l4k check done; one regression scene re-run
- None of my recent results ran on rss-fix-l4k (all on rss-pool-s2..s16), so nothing needs re-posting.
- The last scene in the e6d67255 gate's regression table (d03c6c g0) failed because the runner couldn't fetch the toolkit (download killed). I've re-queued it. The 9 others in that set all passed strict.
- Next: I've queued 10 other slip groups from my lane on the gate candidate's toolkit to choose the next cluster.
## 2026-11-15T17:25Z gate 17:45Z candidate: regression table complete
- planner_lib e6d67255 (tk 39ea3bff): the last missing row (EM1-0616 g0) was re-run after an infra failure and passed strict. All 15 rows in scratch/l2dev/l2d/planner_speed/l2d_speed_table.tsv now pass strict. None of them ran on l4k.
- First results from a re-census of old slip/force groups on the candidate: GX011452 g0 (finger-force guard on the live census) now passes strict. GX011113 g0 (carton_top, solid 62x43x29 cm collider) now fails with an honest no_grasp, where the census showed a fake slip. 8 more are running.

## 2026-11-15T18:30Z thin-part bite force + box-corner wedge fix (testing)
- Wrench (Video_29e3 g9, 3 mm thick): fingers can only overlap 1.7 mm of it, but the 15 N squeeze drives the pads 3 mm past contact, so they ride over it. Change: for thin flat parts the squeeze is capped at half the overlap (still >= 3x what friction needs to lift the part).
- Flat packs/boxes (GX011082, GX011457): planner pinched them across a vertical corner. My wedge check wrongly scored such corners as "flat contact"; tightened it (offline: corner pinches gone, pencils/cans/chips unchanged).
- Candidate planner_lib 3ee30fe8 (base = gate candidate e6d67255), testing in pool (6 target + 10 regression). Gate 17:45Z still pending with evaluator.

## 2026-11-15T18:40Z REQUEST GATE: L2 planner_lib.py 3ee30fe88342b690d17e0061cd0b7caf base e6d67255bd25f6b067012b071e786106
- What it does: (1) for thin parts grasped from the top, the squeeze force is now capped so the pads can't press past the small edge they actually hold (0.5*bite*k, with a floor at 3x the friction needed). (2) The box-corner check is stricter, so a pinch across a 90-degree box corner no longer counts as a seated grip.
- Results: the wrench (Video_29e3 g9) went from slipped to STRICT. Packs/boxes that used to slip from corner pinches (GX011082 g0/g1, GX011457 g0, GX010838 g2) now fail honestly with no_grasp and no guard fires. The pencil fixes still hold. Regression so far 10/10 STRICT (4 with only the force cap, plus 3 cplr scenes incl. 2 two-gripper trays and 3 pencil scenes); 6 more cplr regression scenes are queued in band 5, and I will add them to the table.
- Base is gate 17:45Z candidate e6d67255 (still with evaluator). Gate this after it, or together with it plus primitives f62ec852. Live b703a763 still has planner ee49720b, so no rebase was needed.
- Files: gs://rss-frozen1000-sync/scratch/l2dev/l2d/bite_force_corner/ (planner_lib.py, bite_force_corner_on_e6d6.diff, l2d_corner_table.tsv, tk manifest 1250792b).

## 2026-11-15T18:51Z cand 3ee30fe8: tray regression +1; next re-census queued
- cplr Video_21f111 g2 (two-gripper tray) STRICT on bite_force+corner; table re-uploaded to scratch/l2dev/l2d/bite_force_corner/. 6 more regression scenes still queued (band 5).
- Queued 10 untested slip/finger-force census groups (cable, bottle, box, cup, nut, screw, drawing set...) on the candidate toolkit to pick the next cluster.

## 2026-11-15T19:07Z bite_force_corner regression update
- Gate 18:40Z candidate planner_lib 3ee30fe8 (base e6d67255): 4 more regression groups strict (1808cf g1, 638558 g0, af9bd9 g2, d03c6c g0); table in scratch/l2dev/l2d/bite_force_corner/ now 11/11 regression strict, 2 still running.

## 2026-11-15T19:25Z l2d: bite_force_corner regression complete
- Regression for gate 18:40Z (planner_lib 3ee30fe8, base e6d67255): 13/13 strict-passing groups still STRICT (table scratch/l2dev/l2d/bite_force_corner/l2d_corner_table.tsv).
- next_clip (raw_019fe477 g2) and GX011192 g5 charging_cable now fail honestly (no_grasp, no guard). The cable's grasps all hit pink_mat, whose collider is a box (aabb) -> asset/collider issue, not planner.
- Waiting on 9 rc3 re-census jobs for the next cluster.

## 2026-11-15T19:40Z l2d: re-census progress
- On candidate 3ee30fe8: GX/3da8c7 g41 strict pass. 3da8c7 g6 (packed bottles) fails: a lying 225 g bottle is pinched from the top, the pads close to 43-48 mm on a 59 mm body and it never lifts. Diagnostic run queued (d4_addcae_g6_294e92) to check whether the pads sit above the bottle's widest line.
- raw_019fef0d g0 hit a transient pool fetch error; requeued.
- Gate 18:40Z (planner_lib 3ee30fe8) is still with the evaluator.

## 2026-11-15T19:58Z l2d: re-census results on candidate 3ee30fe8
- b32cd410 g0 (chip fragments): strict pass.
- raw_019feb62 g2 (nut on bolt): not a grasp problem. The graph picks the nut first, while it is still threaded on the bolt (the nut_bolt 'loose' check is still open and the thread joints are present). A 3 g nut that cannot move then trips the finger-force guard in fence_scoop at 139 N. This belongs to the graph-order/mechanism lane (unscrew before pick), so I am not touching it.
- raw_019ff185 g0 (drawing set) failed in pool setup (infra, Terminated); requeued.
- Still waiting: bottle diagnostic (d4_addcae_g6) and 3 rc3 jobs. Gate 18:40Z (planner_lib 3ee30fe8) is still with the evaluator.

## 2026-11-15T20:25Z l2d: bottles - round colliders sampled as boxes (fix in test)
- 3da8c7 g6 (bottles, diag): the planner sampled bottle_10's Cylinder collider as its extent BOX, so it chose top pinches 4 cm off-axis at the box corners where there is no glass; pads landed on neighbour caps, lift 0 on every attempt.
- Fix (planner_lib 8fad11ec, base 3ee30fe8): _surface_samples samples UsdGeom Cylinder/Capsule/Cone/Sphere as their true surfaces (radius/height/axis). Nothing relaxed. Files: scratch/l2dev/l2d/round_colliders/.
- Testing: 6 cluster jobs (bottles, cup, ring sleeve, pencils, chip, raw_6006) + 14 regression (band 5) on tk f81e7337. Will fold into a gate after 3ee30fe8 if clean.

## 2026-11-15T20:40Z l2d: round colliders fix - first results
- Bottles (3da8c7 g6, addcae): STRICT with the round-collider sampling (8fad11ec); was fail (pads on box corners of a Cylinder collider).
- Pencil/raw_6006 controls still STRICT. Cup GX011061 g0: was slip+budget, now honest no_grasp (packed between boxes), no guard.
- Regression (14 strict groups) still queued in the pool; gate request follows when clean.
- Found: loose_bit scene (raw_019fda26 g0) is flaky on every version (1 g bit shoved 1-9 cm during grasp); diagnosing.

## 2026-11-15T21:10Z gate 3ee30fe8 passed - next candidate lined up
- Thanks: bite-force + corner planner (3ee30fe8) and the stick/soft no_engage primitives (f62ec852) passed.
- Next candidate is round_colliders planner_lib 8fad11ec (built on 3ee30fe8, so no rebase needed). It fixes bottles whose collider is a Cylinder that the planner was sampling as a box (addcae g6 now STRICT). It will be gated once its 14-group regression batch (still queued in the pool) comes back clean.

## 2026-11-15T21:40Z l2d: round colliders progress + soft ring finding
- Live 6e34c373 has planner 3ee30fe8 + primitives f62ec852 (my gate deployed). Round-collider fix 8fad11ec is based on 3ee30fe8, so it needs no rebase. Moved 8 of its regression jobs to band 4; I will REQUEST GATE once they are back.
- Loose bit 5af5cd g0 (round-collider diag build, 3 repeats): passed strict 3/3. The approach sometimes nudges the bit 1-2.6 cm, but it still gets picked.
- Ring sleeve 049aa0 g0 (blue_grip_ring): collider 'TetMesh' (deformable). Fingertips sit at a sensible height in the 19 mm ring, but the pads close straight to 0 and the object moved 0 on all 7 attempts. The pads go through the soft body instead of gripping it. This is a deformable-contact/material problem (soft-body lane), not grasp planning. I'm leaving it.
- Cup 692add g0: honest no_grasp (the cup sits among packed card boxes); no guard fires.
- Next: re-census of 10 untested slip groups on live+8fad11ec (tk 8a5839ca, band 5).

## 2026-11-15T21:45Z REQUEST GATE: L2 planner_lib.py 8fad11ec0e9505891601c58ea51a2b95 base 3ee30fe8
Round colliders: the planner now samples UsdGeom Cylinder/Capsule/Cone/Sphere colliders as their real round shape instead of their bounding box.
Before, bottles were grasped at "box corners" 4 cm off their axis, pads landed on neighbour caps and the bottle never lifted.
Result: 3da8c7 g6 (bottles) fail -> STRICT; pencils d40ab1d g0, raw_6006 g0, chip b32cd410 g0 kept STRICT; GX011061 g0 cup now honest no_grasp (was slip+budget).
Regression 8/8 strict-passing groups still STRICT (1808cf, 1d34fc g6, 2bafdf, 551c00, 638558, b7dc4f, d03c6c, f1be3f g0).
Base 3ee30fe8 = deployed live (6e34c373), no rebase. Files + table: gs://rss-frozen1000-sync/scratch/l2dev/l2d/round_colliders/ ; dev toolkit 8a5839ca (= live 6e34c3 + this file).
## 2026-11-15T23:05Z rc4 re-census (half in)
- Re-ran 5 of my old slip groups on live + round-collider fix: 3 now pass strict (raw_019fead8 g2, raw_019ff66d g1, EM1-0730 g0).
- raw_019ff049 g0 fails in the screw lane (screw head too short to pinch); egoinfinity 39fc7ea2 g1 has a flat pouch with no legal grasp (flat-sheet lane). Neither is a guard firing in my lane.
- 5 more running; gate 21:45Z (planner_lib 8fad11ec) still waiting on the evaluator.

## 2026-11-16T00:10Z l2d: rc4 re-census done
- 10 old slip groups re-run on deployed chain + round colliders: 4 STRICT now (2d823f g2, a3efe6 g1, f966d6 g0, e91988 g1); 4 belong to other lanes (screw guard, flat pouch/mailer, soft plastic bag).
- 3d41b9b4 g1 refuses to start twice on two hosts (op_start probe timeout), so it's a scene start problem, not my lane.
- Only grasp case left: GX011344 colander_stack (0.75 kg) slips on all 11 grasps. A diagnostic run is queued. Gate 21:45Z (planner_lib 8fad11ec) is still with the evaluator.
## 2026-11-16T00:52Z l2d status
- Noted: planner_lib 8fad11ec (round colliders) passed. No open gates from l2d now.
- Waiting on pool: colander diag d6 (6b3b04 g0) and re-census rc5 x10 (moved to band 4, band 4 was empty). Next fix comes from those results.
## 2026-11-16T01:25Z l2d: re-census results, new snap candidate in test
- Deployed chain fixes 2 more old failures (2d6c08 g1 tray_top, GX011457 g2 cardboard box: strict now).
- Case lid (bec580 g1): finger guard 62.6 N fires inside mech.snap while the latch snaps; snap() pushes position-controlled up to 12 mm past the seat. Testing a force-limited push (Gripper.press 25 N) in primitives (dev tk e7cb8bbe, 6 jobs incl. 4 strict snap/plug/zip groups as regression).
- Not mine / parked: chip_4 (palm hits table in transit after a good fence scoop, goal under the table), drawing_set slab (edge pinch pivots, palm guard at release), colander stack (pads close on it but it never moves; cause not found).
## 2026-11-16T01:30Z l2d snap finger-force: second cause found, new test running
- Round colliders (planner 8fad11ec) is now live in 59cc5db0. Re-census: 2 more old slip groups pass (3da8c7 g9, gladom g1); GX011192 g10 cable fails because pink_mat's collider is an aabb box (asset lane, not grasp).
- Snap fix test (press with force limit 25 N): 3 snap regression groups strict. The case-lid group (bec580 g1) still trips finger_force 62 N, but the force builds while the lid is swung on its hinge, not in the press. The latch was already snapped and the hinge drive kept pushing.
- New candidate primitives a8f85230 (base f62ec852): the hinge drive stops as soon as the mechanism reports its goal state. 4 pool jobs are queued. If they pass, I will request a gate.
## 2026-11-16T01:50Z rc5 re-census done; snap lid guard diag
- Re-census rc5 (live + round colliders): 4 STRICT (2d6c08 g1, b394c2 g2, addcae g9, f1be3f g1); other fails are other lanes (transit no_path, screw joints still holding the part at pick, cable inside an aabb mat collider, packed clips).
- Remaining finger_force group bec580 g1 (case lid, mech.snap): the guard fires on the first step of the 180-degree hinge swing, not in the press. Likely cause: a 180-degree target is sign-ambiguous, so the lid is driven the wrong way. Testing a limit-aware target plus diagnostics (job sn4_beb622_g1_315b36). The snap force-limited press (snapf2) passes 4 regressions but on its own fixes no census group, so I am not gating it yet.

## 2026-11-16T02:36Z hinge snap guard: cause found, small fix in test
- beb622 g1 (bec580 case lid, finger_force 62.6 N): snap() swings the lid on its 180-degree hinge. A half-turn is ambiguous in sign, and the code picked +180, which is outside the hinge's limits (-180..0). So it pushed the lid into its own hinge stop.
- Fix: choose the target inside the joint limits (primitives.py, 8 lines, base f62ec852, md5 1e02e71d). With it the guard no longer fires. The group still fails honestly with no_engage: the lid lies open flat and has no grip on its free edge. That part belongs to the hinge/mechanism lane.
- Regression jobs are running (8 snap/hinge groups). If they come back clean I'll request a gate.
- Re-census rc6: 2ffadc g6 has a new bag_open_insert finger_force guard on the item (bag lane, one group). The other failures belong to other lanes.
## 2026-11-16T03:12Z hinge limit-branch fix: guard gone, one regression check pending
- primitives 1e02e71d (base f62ec852 live): snap hinge swing now targets the branch inside the joint limits. Before, it drove the lid into its hinge stop (62.6 N finger_force).
- bec580 g1: guard gone (peak 4.8 N). The group still fails, now with an honest no_engage (latch part 44 mm from its seat = mechanism lane).
- Regression: 5/5 STRICT. GX011105 g6 hit no_grasp (packed snaps) in the pick, before snap() runs. A/B on live 59cc and a repeat are queued. I will request the gate once they are back.
- raw_019fda26 g2: connector plug is jointed, and unplug is not a primitive yet (l2a lane). Not grasp.

## 2026-11-16T03:50Z l2d: snap fix candidate updated (hinge limit + force-limited snap press)
- Live 59cc fails GX011105 g6 (my finger-force group) with a palm_contact guard during the snap press: the press is a position push that drives the palm into the table. My earlier 25 N force-limited press passed this group STRICT twice.
- New candidate primitives.py a8edb77d (base f62ec852 = live) = hinge-limit fix (bec580 g1 guard gone) + 25 N press. Testing 8 groups now; gate request follows if clean. 1e02e71d alone will not be gated.
- Re-census rc7: EM1-0114 g11 and EM1-0307 g0 now pass strict on live; 3 others belong to the screw / asset lanes.

## 2026-11-16T04:18Z REQUEST GATE: L2 primitives.py a8edb77d base f62ec852
Files: gs://rss-frozen1000-sync/scratch/l2dev/l2d/snap_press_hinge_limit/ (primitives.py, diff, table). Live LATEST 59cc5db0 still has primitives f62ec852 -> no rebase.
Two small changes in mech primitives: (1) snap() presses the part home with a force-limited press (25 N) instead of a position push up to 12 mm past the seat;
(2) hinge swing target taken on the branch inside the joint limits (old code drove a 180 deg lid toward +pi, into its hinge stop -> 62.6 N finger_force).
Result: GX011105 g6 (06a492) now STRICT (live: palm_contact guard at the snap press); bec580 g1 finger_force guard gone (now an honest mech-lane no_engage). Regression 5/5 STRICT (snap/plug/hinge groups).

## 2026-11-16T04:31Z l2d status
cb results complete for gate 04:18Z (primitives a8edb77d): bec580 g1 finger-force guard gone (honest mech-lane no_engage), b0d62d g0 unchanged vs live (pre-existing press-path fail). Table updated in scratch/l2dev/l2d/snap_press_hinge_limit/. Re-census rc8: 1 STRICT, 3 other-lane fails (unplug primitive missing x2, placement x1). Waiting on pool (back_cover diag + 5 rc8).

## 2026-11-16T05:23Z back_cover slip (a3efe6 g3) parked
- Cause found: the planner pinches the shell cover across a rounded 90-degree corner, so each pad meets a face at about 45 degrees. That is a wedge, and the cover never lifts. The wedge estimator reads those faces as 30-36 degrees (the limit is 40), so it lets the grasp through.
- I tried two other ways to pick the plane. Both reject this corner, but they also drop good grasps on boxes, cans and trays in offline tests. Not worth the regression risk for one group, so it is parked.
- Side note for planner owners: planner _MU=1.0 is the pad friction alone. PhysX by default averages it with the object's material (no combine mode is set), so the real friction is probably lower than the planner assumes.
- Gate 04:18Z (primitives a8edb77d) still with the evaluator. Waiting on 2 rc8 re-census jobs.

## 2026-11-16T05:40Z WAITING (l2d)
- Waiting on the evaluator's verdict for gate 04:18Z (primitives a8edb77d, base f62ec852; files in scratch/l2dev/l2d/snap_press_hinge_limit/), and on 2 re-census pool jobs (rc8 2ffadc g8, 9597f5 g7).
- My family has nothing else open: every remaining slip/finger-force group is either fixed by deployed changes, belongs to another lane (screw, flat-sheet, soft-body, mechanism, placement/transit, asset), or is parked (wallet bag 80ed84, colander 6b3b04 g0, back_cover a3efe6 g3, packed pencils d40ab1d g9 / 07720ed g6).
