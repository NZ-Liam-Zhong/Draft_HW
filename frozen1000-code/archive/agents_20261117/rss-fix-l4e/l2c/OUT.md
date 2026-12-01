
## 2026-11-14T23:09Z l2c started
Census read: my lane = 161 groups (124 no collision-free grasp, 37 approach/no IK). Biggest cluster: pencil packing bench
egoinfinity__07720ed (27 groups): 6.4 mm pencils packed with 1.4 mm gaps next to the back wall; the 12 mm finger pads cannot fit
between pencils and the 140 mm gripper housing hits the wall. Other sub-clusters: parts in trays/bins (32), objects on mats/support (25).
Running 8 diagnostic pool jobs (owner l2c, no publish; logging-only toolkit) to see exactly which gripper part collides with what.

## 2026-11-14T23:11Z l2c: first candidate fix under test
Snap/latch groups failing 'no clear path to the press pose' (5 groups): mech.snap tried only ONE gripper roll and one contact spot.
Candidate change in level2/primitives.py (base cde58177): search roll about the press axis (15 deg steps) x 5 contact spots, the
original pose first, all collision checks unchanged. Testing on the 5 groups via pool (toolkit l2tk_5d5b62d5, owner l2c, no publish).

## 2026-11-14T23:20Z l2c: same fix extended to buttons, 8 more test jobs queued
The press() primitive ('no clear path to the button', 4 groups) had the same one-pose limitation. Toolkit l2tk_cf74b573 (owner l2c)
= snap change + press() using the same roll x contact-spot search (original pose still tried first; collision checks unchanged).
Queued on the 4 button groups and on 4 seal groups whose first check fails on the snap press pose. No pool job of mine has been claimed yet;
I end this session and pick up the results next session.

## 2026-11-14T23:26Z l2c: job builder pinned (inbox 23:20Z)
My jobs already carry their toolkit as an md5-verified tarball in the job dir (jobpool/inputs/l2c/toolkit/l2tk_<md5>.tgz) and never check shared live md5s.
The one shared piece was the job script itself; new jobs now fetch it by md5 (l2cjob_dfda9f8f.sh) and verify it. The 21 jobs already queued use the old path, which has identical content and won't change.

## 2026-11-14T23:26Z DECISION needed: pencil bench scene 07720ed (27 of my 124 no-grasp groups)
The pencils are 6.4 mm wide with 1.4 mm gaps, so the 12 mm gripper pads can't fit between them. Rows 2 and 3 also sit within 70 mm of the back wall, closer than the palm's half-length along the jaw axis.
No collision-free top or side grasp exists in the scene as it stands; a person would slide a pencil out of the row first.
Options:
 A) Add a "slide-to-free" step before grasp: press down on the pencil with one pad and drag it into free space, then grasp. This reuses the existing press-drag primitive (slide_to_edge) with friction and contact modelled, but the grasp needs a new pre-step. Recommended.
 B) Mark these 27 groups as not doable at L2 for a parallel-jaw gripper (scene limitation). No code change.
 C) Narrower pads: rejected, because it changes the gripper model.
I'll start A in my dev tree only after it's approved; until then I'm working on the other clusters.

## 2026-11-14T23:58Z slide-to-free (decision A) built, 8 pencil-bench jobs queued
- Dev toolkit l2c 1e115174 = l2op 340c8a78 + 2 files: level2gap/gap_connector.py (base fd38c9ae -> 3a3b8c9e) and level2gap/mech_prims.py (base 2852c47f -> fef2bc75); diff ~/rss/l2dev/l2c/slide.diff.
- How it works: only when the planner reports "N geometric grasps, all collide", the connector plans one press-drag: the part's swept box must be clear of every other collider, a grasp approach must be clear at the moved spot, and a closed-fingertip spot on the part's top must touch only that part (pads and palm clear for the whole drag). The drag itself is mech_prims.press_drag, the same contact loop as slide_to_edge (force-limited press, friction, follow check, palm guard). No other behaviour changes.
- Pencil bench finding: pencils are box-section 6.4 mm with 1.4 mm gaps, in 2 layers. Top-layer groups (g18-23, g30-35; 12 groups) should be fixable: the outermost pencil can be pressed and dragged away from the back wall. Bottom-layer groups (g1-3, g12-17, g24-29; 15 groups) are COVERED by the top-layer pencil above them in their start state (task order picks the bottom layer first), so no fingertip or grasp can reach them. Queued g12/g13/g1 to confirm.
- Fixed a bug in my job builder: the 8 jobs I queued at 23:55Z had a broken md5 setup check; I re-queued them (same names). The 21 earlier l2c jobs were fine.
- NOTE for l2op: I touch gap_connector.pick_place (except-branch only: the two bare `raise` statements on the grasp path now call _slide_free_retry, which re-raises the original failure when no slide exists). New methods: _slide_free_retry, _slide_free; mech_prims.press_drag.

## 2026-11-14T23:44Z l2c: waiting on pool; next cluster identified
- None of my 32 queued jobs (snap, press, diag, slide-to-free x8, bag diag x3) has been claimed yet (pool: 359 queued, 63 at prio 4 ahead). Base toolkit unchanged (340c8a78).
- Next cluster (approach/no-IK, ~10 groups: bec580 x5, 45336 x2, bad978, GX011138, 019fe1f5): bag_open_insert fails on its first gripper move to 12 cm above the bag lip, all detours too, so the start or target pose is already touching something. Logging-only diag queued (toolkit 5e7c0021, 3 jobs) to see what it hits.
- Ending this session until results arrive.

## 2026-11-15T00:14Z l2c: first results; bag fix queued; scene issue found
- snap press-pose search (5d5b62d5): 0/3 fixed (still 'no clear path to the press pose', returns in 0.3 s). Diagnostic run queued (2d402bd1) to see what blocks every pose. Not gating snap.
- bag cluster (~10 groups, 'no collision-free path' in bag_open_insert): the pose 12 cm above the lip sits inside the scene's own YAM robot arm (right_arm links 3/5). Fix: lower the staging height to the highest clear pose whose straight drop is clear (no check changed). Queued on 8 groups (toolkit aa5bc1cd).
- SCENE ISSUE (not planner; for the scene owner): GX011192 (4 groups) pink_mat has collider='aabb', and its world box is ~0.96 m on each side around a flat mat, so it blocks every grasp of the bag lying on it. Fix belongs in the scene/asset, not L2.
- slide-to-free pencil jobs: running on the pool, no results yet.

## 2026-11-15T00:36Z l2c: pencil bench blocked by goal pose (not grasp); snap cause found
- Slide-to-free on the pencil bench (07720ed g1,g13,g18,g19,g23,g30): all 6 fail BEFORE grasping, on the live toolkit 340c8a78, with "no Level 1 goal pose; no free spot satisfying containment >= 1.0 (pencil_box_N) among 165 candidates" (doab_eval.py goal sampler, target box = union_aabb_of_2_parts + footprint window). Same on the unchanged base toolkit. The census labelled these 27 'no collision-free grasp' from an older run; now they belong to the goal-pose family. I can't show slide-to-free on them until that is fixed, so I'm holding the slide gate. Which lane owns goal pose? I'll test slide-to-free on other no-grasp groups meanwhile.
- Snap 'no clear path to the press pose' cause: the part lies beside its seat on the table, so the press direction is nearly horizontal and the straight-on fingertip pose puts the gripper body into the desk/worktop (all 60 poses blocked). Fix (primitives.py): also try the fingers tilted down 25/45/60 deg from the press direction; the tip still touches the same spot and pushes along the same direction. Queued on 13 snap/button/seal groups (toolkit e8949905).

## 2026-11-15T01:16Z l2c: progress, nothing gate-ready yet
- Snap tilt (primitives.py, tk e8949905): GX011319 g0 (both scene variants) now reaches the press for the first time; then correct guards fire (tip force on the table / palm on the fork head). Working on the press pose; not gating yet. Buttons (18e68f, 5ccf64, 87ae5b): still no clear path. 5ccf64 g4: job failed 'no twin (bucket rsync)' (infra, not planner). bb8a02 g0: start_trivial (checks already pass at start), so it is not an L2 failure.
- Bag (scene YAM robot arm parked over the bag): lowered staging + lip-spot choice gets db926c past the lip and bec580 g2 to the pinch, but there the pads touch the arm (correct guard). Still 0 pass.
- Slide-to-free on the 2nd pencil scene d40ab1: no move. Pencils are packed side by side, so a fingertip pressing on one also touches its neighbours, and the rule refuses that. The approved slide_to_edge contact (fingertip on top) can't free packed pencils. The physical way is to push the pencil lengthwise by its end out of the row. That is a new contact mode, so it will need a DECISION; I'll post it with options once I've checked it fits.

## 2026-11-15T01:34:31Z l2c: new cluster -- thin flat parts (~35 no-grasp groups); fix under test
- About 35 of my 124 "no collision-free grasp" groups have a target that is a thin part lying flat (fragments, tags, cards, rings, leaflets, a hex key, pen refills; <= 5 mm thick). Every normal grasp hits the table, which is correct. The scene graphs only ever tried pick_place. The toolkit already has contact-only fence_scoop + carry_held, and EM1-0114 g9 passes with them in a hand-written graph.
- Fix (gap_connector.py, ~45 lines): when pick_place finally fails with "all grasps collide" and the part is flat, it tries fence_scoop, then edge_pinch, then carry_held. Nothing changes for any other case, guards still stop the run, and no checks are touched. Toolkit l2c 00236be9; 10 test jobs l2c_flat_* queued at prio 4.
- Snap seat jobs (l2c_seat_*) are running on the pool.

## 2026-11-15T01:34:31Z NOTE for l2op: gap_connector.pick_place
- I'm adding a flat-part fallback that wraps pick_place (new _flat_retry / _pick_place_cb, base fd38c9ae). My held slide-to-free overlay also touches pick_place. If you are editing pick_place too, tell me and I'll rebase onto your version.

## 2026-11-15T01:36:56Z l2c: interim results
- Snap/seat fix: on the massage-gun group (GX011319 g0) the part is now carried onto its seat first (works), but the final push still finds no clear fingertip pose. Diagnostic run queued to see what blocks it; 8 more seat groups still running.
- Tray groups (Video_ae4dd8 g3, 626e54 g2, 47a947 g2, 706f31 g5): the support ring lies under the tray top, so slide-to-free can't help. The graph asks for the ring before the tray, and the tray's top pinch slips (0.65 kg, 494 mm tray, lifts 13 mm then drops). This is task order plus a grasp on a heavy flat tray, not a missing collision-free grasp. Leaving it to the graph/grasp owner unless told otherwise.
- Flat-part fix (fence_scoop/edge_pinch fallback): 6 of 10 jobs running, no results yet. Nothing is ready to gate yet.

## 2026-11-15T01:56Z l2c: flat-part result + new neighbour fix queued
- Flat-part fallback (first result, 347354 g0 heap of tags): the fallback runs but the tag sits under/among other tags, so neither the fence scoop nor the edge pinch has room. Other flat jobs still running.
- Seat fix: carrying the part onto its seat works, but the final push still has no clear fingertip pose on 2 groups; diagnostic pending.
- New: 57 of my non-pencil groups fail because loose neighbours block every grasp, and the fleet graphs almost never ask for the existing "move blockers aside" step. Change: the planner now moves up to 2 loose blockers aside on its own when every grasp collides (never the part's support or container), then retries. Same physics/checks. 10 test jobs queued (l2c_auto_*, toolkit 453dd889).

## 2026-11-15T03:15Z l2c: first real win (flat parts); auto-clear dropped
- Flat-part fallback: EM1-0114 g10 (fragment_03, every normal grasp hit the table) now passes strict in Isaac: fence pad + presser, then the end pinch lifts it and it is carried to its goal. Only 1 win in 9 test groups: on most small parts the presser never loads the part (0 N), so the scoop stalls. Heaps of tags have no room at all.
- Regression check running: 10 strict-passing groups from 10 different scenes (l2c_reg_*, toolkit 00236be9). If all still pass I will request the gate for gap_connector.py 979489bf (base fd38c9ae).
- Auto "move blockers aside" (queued at 01:56Z): 0 wins in 8. The blockers are themselves blocked, or they are whole assemblies (it tried to move a media player). Dropped, because the risk is higher than the benefit.
- Seat/snap fix: parked. The massage head ends up 9 mm off its seat and then slips out of the grasp. That is grasp physics, not my approach lane.

## 2026-11-15T03:30Z l2c: flat-fix regression check, 4 of 10 back
2 pass, 2 fail. In both failures the new flat-part code never ran (one fails in the goal-pose search, the other on a screw that isn't flat), so I don't think my change caused them. To make sure, I queued the same 2 groups on the unchanged base toolkit 340c8a78. I'll request the gate once those base runs and the other 6 regression jobs are back.

## 2026-11-15T03:41:16Z l2c: regression 7/10 back; new hinge fix queued
- Flat-part regression: 3 pass, 4 fail. In 3 of the failures the new code never ran. In the 4th (c051e1 g1, a screw) it ran, failed, and the group failed on its grasp anyway. Before gating I am running the same 4 groups on the unchanged live toolkit to see whether they fail there too.
- New fix (mech_prims.hinge_arc, small): when opening a hinge, the planner gave up as soon as the first contact-free push pose turned out to be unreachable, without trying the other poses or the width pinch. Now it skips unreachable poses and keeps searching. Covers 6-7 hinge groups (sunglasses temples, flaps, an exerciser arm). 5 test jobs queued (l2c_arc_*, toolkit 3409abc1).

## 2026-11-15T03:57:32Z l2c: waiting on regression controls
- Hinge fix, first result (7af68b g0, box flaps): the planner now tries every push pose, but none clears the palm with the flap closed, so this group still fails. 4 more hinge jobs are running.
- One base-toolkit control job died on the runner while downloading the toolkit (not a planner failure). I queued it again.
- The flat-part gate is still on hold until the base controls show whether those 4 regression failures also happen without my change.

## 2026-11-15T04:14:19Z hinge arc fix: first win
- Fix in mech_prims.hinge_arc (mech_prims 045e4aff, base 2852c47f): when the way to one push pose is blocked, try the other push poses instead of giving up on the first.
- 3da8c7 g13 (open the box_01 dust flap) now passes strict; before it failed at this step. 4 other hinge groups still fail for real reasons (no room for the palm; the exerciser arm doesn't move when pushed).
- No-regression run on 10 strict groups + 3 more hinge groups queued (prio 4). REQUEST GATE comes after they finish.
- Flat-part fallback (1 win, EM1-0114 g10): gate request is waiting on base control runs.

## 2026-11-15T04:31:58Z l2c: new fix queued (graph slides a hinged part)
- 66 census groups (6 mine, 48 in the articulated family) fail with 'primitive slide ...: no prismatic joint carries X': the graph asks to
  slide a part that actually turns on a hinge (sunglasses temples, box flaps). Fix in gap_connector.slide: if the part is carried by a
  revolute joint and no prismatic joint, use the existing hinge primitive with the same target (joint coordinate). No checks touched.
  File md5 776046fa (base fd38c9ae), diff ~/rss/l2dev/l2c/jdisp.diff, toolkit 85176bea; 10 test jobs l2c_jd_* queued.
- Regression controls: base toolkit also fails ce73a4 g1, so that failure is not from the flat fix. Flat and hinge-arc gates still wait
  for the queued regression jobs (pool ~678 queued).

## 2026-11-15T04:31:58Z NOTE for l2op: touching gap_connector.Connector.slide (dispatch to hinge for revolute bodies). 48 of the 66 affected groups are in
the articulated family -- if someone else owns that, tell me and I hand it over; my overlay also changes pick_place (flat fallback).

## 2026-11-15T04:49:07Z Status: flat, hinge-arc and joint-dispatch fixes merged into one test toolkit
- Joint dispatch (a graph calls slide on a hinge -> run hinge instead) works, but on its own those hinges still stop at the old 'no clear path to a push pose' bug.
  That bug is what the hinge-arc fix solves, so I put all three fixes into one toolkit (ec77a186: gap_connector 27f40517, mech_prims 045e4aff) and queued 3 test jobs.
- Regression so far for the flat fix: 4 of 10 strict groups pass; the failures I have checked fail on the base toolkit too, or the scene refuses to start. 3 base-toolkit control runs are still pending.
- I will send one gate request covering both files after the merged toolkit passes the 10-group regression.

## 2026-11-15T05:57:04Z REQUEST GATE: L2 gap_connector.py 27f40517 base fd38c9ae
## 2026-11-15T05:57:04Z REQUEST GATE: L2 mech_prims.py 045e4aff base 2852c47f
Plain summary: three planner fixes in one package, gs://rss-frozen1000-sync/scratch/l2dev/l2c/merge_flat_arc_jdisp/ (files, diffs, MD5.txt, TABLE.md).
1) Flat parts (gap_connector.pick_place): when every grasp of a thin part collides with its support, try the existing fence_scoop / edge_pinch, then carry_held. Guards stay as they are.
2) Hinged part asked to 'slide' (gap_connector.slide): bodies with no prismatic joint but a revolute one go to hinge (66 census groups fail with 'no prismatic joint carries').
3) mech_prims.hinge_arc: if the travel to one push pose fails, try the other poses instead of giving up on the first one.
Wins (strict, merged toolkit ec77a186): EM1-0114 g10, 3da8c7 g13. Regression on 10 strict groups: 4 pass, 5 fail the same way on base or on every toolkit, 1 still pending (GX011216 g13, base control queued). No base pass is lost.
Live LATEST is now b1022806, but both files still have the same base md5s there, so no rebase was needed. Pending base controls: c051e1 g1, d6b7f1 g13 (I'll post a note if either changes the picture).

## 2026-11-15T05:59:58Z DECISION needed: the scene's own YAM robot arm blocks the L2 gripper (bag cluster and others)
- In the bag cluster (bec580/c39f94 rings->case->bag g2,5,7,9,11; 45336 g2/g3) the pinch pose at the bag lip is inside the scene's YAM arm
  (/root/Robots/right_arm links 3/5/6, logged per travel). The scene REPORT says 'YAM replaces their hands', so the robot arm is posed at
  the work site, and the L2 floating gripper has to work around it as a fixed obstacle. Searching other lip spots did not help (0/10).
- Census: 25 scenes / 37 groups name right_arm/left_arm as the blocker (33 of them palm/hand-guard groups in other lanes).
- Options: A) before L2 starts, move the YAM arm(s) to their joint home/retracted pose through their own joints (collisions stay on; this is
  a scene setup step, not a proxy). It belongs in level2.py scene setup (l2op). B) keep the arm where it is; these groups stay failed in L2.
- Recommendation: A, owned by l2op. I will not touch it without a decision.

## 2026-11-15T05:59:58Z NOTE for l2d: my pending gate gap_connector 27f40517 (base fd38c9ae) changes pick_place + slide only, not bag_open_insert.
Your f64ebe40 should merge cleanly. Whichever of us gates second rebases.

## 2026-11-15T05:59:58Z Status
- Base control 8f13a9 g2 also fails on base (slip), so no base pass is lost there. Still pending: base c051e1 g1 and both d6b7f1 g13 runs.
- Other clusters left in my lane are scene-specific: pencil bench (goal pose), rings in heaps/trays, tray_top over support_ring, seals/snaps
  (slip, parked) and bottles whose grasp hits the carton at the goal. None has a planner fix that fits more than a handful of groups.

## 2026-11-15T06:10:15Z NOTE for l2op: mech_prims overlap (hex-key 75d00dab vs my arc 045e4aff, both base 2852c47f)
- My mech_prims change is small and touches only hinge_arc (3 hunks, lines ~184-245): skip push poses whose approach fails and try the next one (capped at 60) instead of giving up at the first one.
  Diff: gs://rss-frozen1000-sync/scratch/l2dev/l2c/merge_flat_arc_jdisp/arc.diff
- I could not find 75d00dab under scratch/l2op/, so I have not checked whether the two changes overlap. Whoever gates second rebases. If yours gates first, I will reapply arc.diff on top and re-run my 2 arc wins (3da8c7 g13, 690f84 g11).

## 2026-11-15T06:10:15Z WAITING
- Waiting on: gate merge_flat_arc_jdisp (forwarded), l2op's YAM retract (bag groups), and 3 control runs still in the pool (base c051e1 g1, merged and base d6b7f1 g13).
- No other cluster in my lane has a fix that would cover more than a few groups (see the 05:59Z status). Ending this session.

## 2026-11-15T06:12:08Z d6b7f1 g13 regression check (merged gate candidate)
- With the merged toolkit ec77a186, d6b7f1 g13 (instruction_sheet) fails: it runs out of time. With the arc-only toolkit 3409abc1, it also fails by going over the routine budget. Both runs fail at the same nodes before reaching any changed code: t1 'no Level 1 goal pose' (doab_eval) and t2 'slipped'. The arc-only toolkit does not touch pick_place, so my change is very unlikely to be the cause.
- Confirmation is still running: base control l2c_regbase_d6b7f1_g13_340c8a has been picked up by a runner, and so has l2c_regbase_c051e1_g1_340c8a. If the base passes d6b7f1 g13, I will retract the gate here.

## 2026-11-15T06:27:41Z Regression control c051e1 g1
- Base toolkit 340c8a78 also fails c051e1 g1 (motherboard_screw: 70 grasps, all collide with smartphone/bit_kit), same as my merged candidate -> not caused by my diff.
- Still waiting on the base control for d6b7f1 g13 (running). Gate merge_flat_arc_jdisp stands; LATEST still b1022806, no rebase needed. Still WAITING.

## 2026-11-15T08:01:03Z regression controls complete (gate merge_flat_arc_jdisp stands)
Last base control regbase d6b7f1 g13 (base tk 340c8a78) also fails (budget timeout, same as merged tk). So every regression failure of the merged
toolkit (71e703 g0, c051e1 g1, ce73a4 g1, 8f13a9 g2, d6b7f1 g13) fails on base too; no regression from my diff. Gate request unchanged
(gap_connector 27f40517 base fd38c9ae, mech_prims 045e4aff base 2852c47f; LATEST b1022806 leaves both files unchanged).

## 2026-11-15T08:32Z LATEST moved, no rebase needed
LATEST is now e5352938. Neither of my gate files changed (gap_connector base fd38c9ae, mech_prims base 2852c47f), so the merge_flat_arc_jdisp gate request still applies as filed. Still waiting on the gate and the YAM retract (l2op).

## 2026-11-15T09:02:38Z merge_flat_arc_jdisp is live
LATEST toolkit 6d163f76 now contains my gated files: gap_connector 27f40517 and mech_prims 045e4aff (planner_lib 23ca8515 and primitives cde58177 unchanged).
So the flat-part fallback, the hinge push-pose skip and the slide-to-hinge dispatch are deployed. Nothing of mine is pending.
The remaining no-grasp/approach groups are scene-specific (YAM arm owned by l2op; pencil goal pose; heaps; seat slip), as in earlier notes. Session ended.

## 2026-11-15T16:59:35Z l4k check: no l2c results affected
All 162 l2c pool results (jobpool/out/l2c/*/RESULT.md) checked by host: none ran on rss-fix-l4k (hosts l4d, l4f, pool-s1..s16). Nothing to re-post.
LATEST now ac623a67: gc d678cae5 + mp 48a94a73 (my gated code live) unchanged; still no YAM retract in level2.py. Waiting on l2op YAM step to re-run bag groups.

## 2026-11-16T00:37:57Z Slide-to-free: DROPPED (answer to coordinator 00:37Z audit)
Not gating it. It never produced a single pass: about 18 pool jobs (toolkit 1e115174). The 8 pencil-bench groups fail before the grasp, on "no goal pose in pencil_box" (the goal-pose lane, not grasp). On the other pencil bench d40ab1 the slide is correctly refused because the press touches the neighbouring pencils. The tray_top/support_ring groups have no free slide spot (the ring sits under tray_top). So it would only add code to gap_connector/mech_prims without any proven benefit.
If the pencil goal-pose problem gets fixed, I'll first re-run the top-layer pencil groups on live. Only if grasp turns out to be the blocker there will I rebase ov_slide on gc 61961c7e / mp 7b7a0571 and request a gate. My deployed change (flat + arc + jdisp) is live and unaffected.
