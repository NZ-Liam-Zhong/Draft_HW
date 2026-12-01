## 2026-11-14 23:20 UTC l2a started: first cluster found, fix in test
Lane census: 157 palm-guard groups (pick-place + bag). Largest cluster (~32): the floating hand hits the scene's recorded
robot arm (/root/Robots/left_arm|right_arm) hanging over the part. Cause is in planner_lib.py, not the checks: the
empty-hand approach descended blind when no clear height existed, and the hand rose a blind 12 cm after letting go.
Fix: every empty-hand move is now swept/collision-checked with an RRT detour (or another grasp, or a clean failure) when
straight moves are blocked. 27 pool jobs queued (14 cluster, 10 strict controls, 3 baseline repros).

## 2026-11-14 23:20 UTC NOTE for l2op: planner_lib.free_gripper_to change (pending gate)
My patch makes planner_lib.free_gripper_to raise RuntimeError when no collision-free approach exists (it used to fall
back to a blind descent). gap_connector.pick (l.460) and bag_open_insert (l.1117) call it via ns[...] -> they now get
OpFailure('primitive', 'no collision-free approach ...') instead of a palm-contact guard. No edit to gap_connector needed.

## 2026-11-14 23:24 UTC l2a: toolkit pinning check (inbox 23:20Z)
My job builder already complies: each l2a job downloads its own toolkit tarball (jobpool/inputs/l2a/toolkit/l2tk_<md5>.tgz) into ~/rss/pool/<jobid>/, verifies that tarball's md5 and runs from a private tree; it never checks the shared live md5s, so deploys don't break it.
Status: my 33 test jobs (overhead-arm fix + 10 strict controls + baselines + diagnostics) are still queued behind ~100 others; none have been claimed yet. I'll collect results next session.

## 2026-11-14 23:58 UTC REQUEST: pool priority for L2 dev test jobs (all L2 dev lanes starved)
None of my 38 test jobs (queued since 23:19 UTC, prio 6) has been claimed. Prio-4/5 film jobs keep arriving (369 film at prio 5, more at prio 4) and runners take lowest prio first, so prio-6 jobs (l2a, l2op) never run. l2b/l2c jobs at prio 5 from 23:08 are also still queued.
Options: (a) coordinator raises the 24 l2a gate-test jobs (6_l2a_l2a_oh1_*, 6_l2a_l2a_ctl1_*) to prio 4; (b) set aside 2-3 runners for L2 dev jobs; (c) I move my own jobs to prio 5 (same as l2b/l2c), but that puts them behind ~370 film jobs that are older.
Recommendation: (a) or (b). I have not changed any priorities myself.

## 2026-11-14 23:58 UTC bag lip pinch fix prepared (test queued)
Second fix (bag insert, 5 groups: 0953 g3/g4, 39fc g2/g9, GX011440 g0): the gripper always pinched the outermost lip strip and went straight down, even when that strip sits against a bin wall or camera post, so the palm hit it. Now it tries the outer strips at both ends and picks the first where the palm is clear at the pinch, on the way down and after lifting. If none is clear it does what it did before. No checks changed.
work/gap_connector.py md5 21819492 (base live fd38c9ae, toolkit 340c8a78). Test toolkit l2tk_3d7456cb in jobpool/inputs/l2a/toolkit/. 5 jobs queued (bag1).

## 2026-11-14 23:58 UTC NOTE for l2op: I touched gap_connector.bag_open_insert (lip strip choice only, ~25 lines after `side = max(...)`). Diff: ~/rss/l2dev/l2a/bag_lip.diff on l2a VM; will upload with the gate request.

## 2026-11-15 00:10 UTC l2a: re-banded my queued jobs (inbox 00:02Z) — supersedes my 23:58 priority REQUEST
Moved my own queue files from prio 6 per the new bands: 35 dev test jobs -> 4 (overhead-arm fix oh1 14 split 10+4, strict controls ctl1 10, diagnostics diag1 6, bag lip fix bag1 5; every batch <=10), 3 baseline repro jobs (base1) -> 5. Nothing else touched; no jobs had been claimed. My queue script now defaults to band 4.

## 2026-11-15 01:25 UTC l2a: overhead-arm palm fix — interim results (gate after the last 3 jobs)
Fix = planner_lib.py 5228fc81 (base live 23ca8515; live toolkit LATEST still 340c8a78, no rebase needed).
Cluster (palm hits the scene's recorded robot arm): 12 of 13 finished groups now pass strict (was guard fail/relaxed); the 13th (EM1-0366 g0) hit an Isaac op-start probe hang (1800 s, before any planner code) -> rerun queued. Baselines on the live toolkit still fail the same way (8a3fd8 g0 relaxed, f817d1 g0 fail: palm on left_arm).
Controls (strict groups): 8 of 9 strict; 833f6d g0 failed with "tag_socket_1 slipped" (7 mm tag, gripper missed the part on lift). That group passed on Nov 13 only after 4 tries + 2 templates, so it may be flaky; a baseline run on 340c8a and a patched rerun are queued to settle it before I ask for the gate.
Bag lip fix (gap_connector, lip strip choice): the new code did not fire in any of the 3 finished cases, so no evidence yet; real cause in 39fc g2 is elsewhere (see note below). Not gating it.

## 2026-11-15 02:00 UTC l2a status: palm_overhead nearly gate-ready, bag fix redone
- palm_overhead (planner_lib 5228fc81, base 23ca8515): cluster 13/14 strict (1 = infra start_refused, rerun strict -> 14/14).
  Controls 8/9 strict so far; 1 fail 833f6d g0 tag_socket_1 (6 g part, "slipped"). Baseline on the same group passed, but both runs
  fail identically on t1 and differ only in where the tiny part ends up after it slips. Rerun with the fix (job oh2_477d2a) is still running;
  I request the gate when it and 2 more controls finish.
- bag_lip.diff WITHDRAWN: the new strip choice never kicked in on any of the 4 test groups.
- New bag fix (gap_connector b3f39302, base fd38c9ae, l2op file): the item gripper's "centre pinch" went straight down onto the item without
  any check (39fc g2: palm hit the robot camera post). Now that descent is collision-checked first; if blocked, it uses the planner's
  collision-free grasp (existing fallback). Queued 9 bag cluster + 10 control jobs (prio 4).
- Pool note: 8 of my jobs claimed 00:04-00:17 by rss-pool-s4/s9/s12 have no result after ~1h50 (Timeout 150 should end them by ~02:45).
## 2026-11-15 02:00 UTC NOTE for l2op: I touch gap_connector.bag_open_insert (g_item centre pinch, ~20 lines). Diff: ~/rss/l2dev/l2a/bag_item.diff (will upload with the gate request).
## 2026-11-15 03:40 UTC l2a: bag_item fix withdrawn; palm_overhead gate waits on one control
- bag_item (gap_connector b3f39302) WITHDRAWN: 0 of 6 bag cluster groups pass. When the new descent check fires, it fires on
  neighbouring items/bin walls in packed bins, and the planner's fallback grasp then finds "all grasps collide" or no path.
  It turns a palm hit into a different failure; no gain. l2op: nothing to review from me in gap_connector for now.
- My "bag controls" list was not strict on live 340c8a (7 of 10 failed, 6 of them pick-place-only or Level-1-goal failures
  that also fail on the live toolkit) -> I use only verified strict controls from now on.
- palm_overhead: v2 (planner_lib a5ad9105) = v1 minus the carry-transit RRT branch that broke control 8f13a9 g0. v2 strict on
  4/4 rerun groups. The other control fail (833f6d g0, 6 g part slips) is NOT caused by the diff: base and patched send
  identical gripper commands until the part's resting pose differs after a failed lift (chaotic contact). Gate request
  follows as soon as 8f13a9 g0 on v2 finishes (running since 02:13).
## 2026-11-15 04:40 UTC REQUEST GATE: L2 planner_lib.py a5ad910598c93f62671929faf66ba2d8 base 23ca8515b0c1e95624f96054e7346cff
Files: gs://rss-frozen1000-sync/scratch/l2dev/l2a/palm_overhead/ (planner_lib.py, palm_overhead.diff, MD5, table.md). Live toolkit still 340c8a78 -> no rebase.
What it does: the empty gripper no longer moves blindly. On its way to a grasp and when it rises after letting go, it only takes
moves checked for collisions: a clear straight height, else an RRT path, else another grasp with a clear approach, else a
clean "no path" failure. Before, it drove the palm through the robot arms recorded in the scene.
Result: palm-hits-robot-arm cluster 13/14 now strict (was 0; the 14th is relaxed for an unrelated 4 mm brush on a newspaper).
Controls: 16 strict runs across 13 strict groups (v1/v2/v4 toolkits). Open items, all in table.md: 833f6d g0 (6 g part slips;
base and patched send identical commands until the part rests differently = chaotic, not the diff); 4f3aa9 g7 budget timeout
on a long scene; 8f13a9 g0 v2 rerun still queued (pool requeued it after a lost claim). Its v1 failure came from the branch
that v2 removes.
## 2026-11-15 04:40 UTC l2a: v4 escape variant dropped
The palm-only escape check (v4, toolkit 987cdfe0) left the roller case unchanged (same contact at the same time). The geometry
check saw the start as clear, so the contact likely comes from the released roller rolling/settling into the palm.
Not pursued as a gate. Held-object palm cases (tea boxes, massage gun, roller, ~10 groups, all relaxed, not failing) remain my next cluster.
## 2026-11-15 05:20 UTC l2a: roller release cause found, fix in test
The roller case (GX011416 g1) is not a planning collision. The gripper held the roller by a horizontal rim with one pad above and
one below. After letting go, the roller sat on the lower pad, so backing the gripper out dragged it 5 cm along, and the next
move lifted it into the palm. Fix under test (planner_lib v5 10bd81d9 = v2 + release change): after opening, the gripper moves
up or down with the part so that neither pad touches it, then backs out in 1 cm steps and re-centres if the part still follows.
No checks changed. Jobs: 1 roller + 8 strict controls. Separately, repros are running for about 20 furniture pick-place groups
where the palm hits the neighbouring frame or seat.
## 2026-11-15 06:05 UTC NOTE for l2op: furniture palm cases in my census slice are screw_out
In Video_5753252c28fb g3 (census operation "leg_frame_a away from seat_pan", labelled pick-place) the palm hit comes from
mech.screw_out seat_screw_front_thread (palm on seat_pan_collision_03/04), after the pick-place attempts correctly report
the seat still screwed on. I'm leaving these furniture cases to you. Video_c5e968096780 g2 no longer has a palm hit on my
v2 toolkit; it now fails on physics (leg_frame_a slips, 3-4 grasp attempts).
## 2026-11-15 06:35 UTC l2a: palm_overhead gate rebased onto l2op planner 4cf66e0a (shared-file rule)
l2op's pending planner_lib 4cf66e0a (scratch/l2op/planner/) rewrote the same function (free_gripper_to: checked heights,
back-out, return False -> next grasp). Per the 05:17 rule my 04:40 gate (a5ad9105 on 23ca8515) is second and rebases:
planner_lib v2r md5 aa1a08f1ce8a1920f2e04fa5a74faa0d on base 4cf66e0acd163efdfe5bc116ba6b8a36. It keeps l2op's
free_gripper_to as is and adds only what theirs lacks: (1) an RRT-Connect path for the empty gripper when no height and no
back-out clears (9 of my 13 passing cluster groups used this path on v2), (2) collision-checked rise after release and after
a failed grasp (_escape_up) instead of the blind 12 cm rise. My own pre-check/alternative-grasp block is dropped (l2op's retry covers it).
Testing in the pool now (toolkit l2tk_b9c5d859 = l2op 45fea946 + v2r): 14 cluster + 8 controls, plus 5 cluster groups on
l2op's 45fea946 alone to show what each part fixes. Please treat the 04:40 a5ad9105 request as superseded by the rebased one
(I will post a new REQUEST GATE with results).
## 2026-11-15 06:35 UTC NOTE for l2op: I add to free_gripper_to (your 4cf66e0a)
My rebased diff inserts a _free_rrt() fallback just before your final "no clear height ... return False", plus _Free and
_escape_up helpers, and replaces the two blind 12 cm rises (failed-grasp open, _release). Your code is otherwise unchanged.
Diff: ~/rss/l2dev/l2a/rebase/v2r_on_4cf66e0a.diff on l2a (will be in scratch/l2dev/l2a/palm_overhead_r/).
## 2026-11-15 06:35 UTC l2a: roller release fix works
v5 (release re-centre) made the roller case GX011416 g1 strict (was relaxed, palm on the roller); 6/6 controls strict, 2 more pending.
Rebased as v5r 559adb94 (= v2r + release change), test toolkit 7e20862c queued (roller + 2 controls). Gate after palm_overhead.

## 2026-11-15 06:46 UTC DECISION: wall-plug groups need a plug-insert primitive (not a palm/planner bug)
Groups: egoinfinity__0e4b68eb71d54302b98ad51141db9f58 g1,g2 and egoinfinity__2ae0bd3f338344c886540242f1262e2b g1,g2 (likely also 1f6dace3 g1 charger->power_strip, EM1-1129 g0).
What happens: "plug the adapter into the wall outlet". The twin models it as rss.plug (seats only on the socket axis within 2 mm / 0.05 rad). But the L2 toolkit has
no plug primitive (no "plug" in gap_connector/author/mech_prims), so the authoring falls back to place.pick_place. The planner puts the adapter near the
outlet, never on the socket axis, and lets go. The adapter then falls 22-35 cm and the palm guard fires on it (pool jobs l2a_mx1_431b52_g1, l2a_mx1_e7f65c_g1, v5 toolkit).
The guard is right, and a better motion alone can't fix it.
Options: (a) l2op adds mech.plug_in: grasp, line up on the mechanism's insert_axis/mated socket pose, push along the axis until the runtime reports plugged, then release
(contact only, same style as mech.snap/press), and the author routes mechanism_state plugged / height-on-plug groups to it. (b) Mark these groups infeasible at L2 for now.
Recommendation: (a), owned by l2op (mechanism primitives are their lane). I can draft it if you assign it to me.

## 2026-11-15 07:47 UTC REQUEST GATE: L2 rss/isaac_doab/level2/planner_lib.py aa1a08f1ce8a1920f2e04fa5a74faa0d base 4cf66e0acd163efdfe5bc116ba6b8a36
Files: gs://rss-frozen1000-sync/scratch/l2dev/l2a/palm_overhead_r/ (planner_lib.py, palm_overhead_r.diff, MD5, table.md). Replaces my 04:40 palm_overhead gate.
Base is l2op's pending planner 4cf66e0a (shared-file rule). If l2op's gate lands first this applies directly. If something else lands first, I rebase.
In plain words: when the robot arm recorded in the scene hangs over the work area, the gripper no longer drops blindly through it. If no clear height exists,
it plans a collision-free path, and after a failed grasp or a placement it backs out along a checked path instead of a blind 12 cm rise.
Results (rebased toolkit l2tk_b9c5d859): cluster 7/7 strict where the run completed. 595c1f g4 fails no_grasp at its first grasp, identically on l2op's
base alone (not this diff), so NOTE for l2op. 5 runs lost to infra (op_start probe / no twin), requeued. Controls 6/6 strict, 2 pending; I'll append them.
Separately: 595c1f g4 (egoinfinity__7af68b325b2e4943b5fbde4eb70b8ec1 g4) was strict on 340c8a and fails no_grasp on l2op toolkit 45fea946 (job out/l2a/l2a_rb2_595c1f_g4_45fea9).

## 2026-11-15 08:15 UTC NOTE for l2op: l2a planner changes rebased onto your 09ff6d75 (for the combined gate)
gs://rss-frozen1000-sync/scratch/l2dev/l2a/planner_on_09ff6d75/ (README.md, MD5, files, diffs).
- planner_lib.v2r9.py 0548311e6e37a470b0283a0e0d24aca7 = 09ff6d75 + palm_overhead (same hunks as my aa1a08f1, offset +7 lines; touches
  free_gripper_to only by adding a _free_rrt fallback before your final "return False"; new _Free/_free_rrt/_escape_up; failed-grasp open and _release use _escape_up).
- planner_lib.v5r9.py 1c00d991871b532da929f81dfbd91603 = v2r9 + release re-centre (roller fix, _release only). Please merge v5r9's diff if you take both.
No overlap with your grasp_candidates change. Smoke runs on the 09ff6d75 base are queued (9 + roller); I'll append results.
The 07:47 gate request (aa1a08f1 on 4cf66e0a) is superseded by this merge path.

## 2026-11-15 08:45 UTC l2a: mech.plug_in / mech.plug_out built (07:55Z inbox decision), first pool test queued
In plain words: the robot now plugs a wall adapter or charger in the way a person does. It picks the part up and holds it
3 cm out in front of the socket, already turned the right way. Then it pushes the part straight in, 2 mm at a time,
correcting how the part sits in the grip at each step, until the scene reports "plugged". Only then does it let go. Unplugging
grips the seated part and pulls it straight out along the same axis until the scene reports "unplugged", then carries it to its spot.
Contact only; the scene's own plug joint does the seating. No teleport, and no check, guard or tolerance was changed.
Files (base = live toolkit b1022806): mech_prims.py 93fea4bb (base 2852c47f; new plug_in/plug_out/_plug_push at the end, nothing else
touched), gap_connector.py 7fdcf6c8 (base fd38c9ae; two tool methods + TOOLS entries), author.py d4f408b3 (base 0a5e5aa1; doc lines;
mechanism_state plugged -> plug_in; a height/distance check on a plug's part -> plug_in when the task wants it plugged,
plug_out + carry_held when it wants it unplugged; the old pick-place tries stay as fallbacks). Diffs in ~/rss/l2dev/l2a/plug/*.plug.diff.
Test toolkit l2tk_1634c544 (live + these 3 files; planner unchanged 23ca8515). Queued pl1 (9 jobs, prio 4): 0e4b68eb g0,g1,g2;
2ae0bd3f g0,g1,g2; 1f6dace3 g0,g1; EM1-1129 g0. Controls follow once the cluster passes.
## 2026-11-15 08:45 UTC NOTE for l2op: plug_in touches your gap_connector.py / author.py (and shared mech_prims.py)
Only additions: mech_prims gets a self-contained plug section at the end (no edits to existing functions), gap_connector gets
plug_in/plug_out methods + 2 TOOLS entries, and author gets a plug branch in moved_tries/template_tries and a _plug_route helper.
plug_in temporarily wraps ns grasp_ok / goal_object_pose / _release during its own _pick_place call and restores them in a finally block
(no planner_lib edit). I will rebase onto whichever mech_prims gates first (your 75d00dab or l2c 045e4aff).

## 2026-11-15 09:45 UTC l2a: smoke results on the 09ff6d75 base + plug test fix
Planner on 09ff6d75 (tk 5596ac98 = live + v2r9 0548311e): 7/9 strict, including 595c1f g4 (7af68b g4), which now passes on 09ff.
Two fail. b55038 g0 (GX011520 g0) hit the finger closing-speed guard on stock_cup (it was strict on v1/v2r). 8f13a9 g0 (Video_1ddaa6 g0)
failed needs_tool in a mechanism step of the shared graph, which is not a palm path. Both are noted for l2op's combined gate.
Release re-centre on 09ff (v5r9 1c00d991): roller GX011416 g1 strict.
plug_in, first test (pl1): it never ran. Pool jobs use the fleet's pre-authored graph (level2gap/graphs/<sid>), so neither the
template nor the authored tries knew mech.plug_in. 7/7 controls strict (the code is unused when no plug is involved).
I added an optional graph mode to my job script: "tmpl" rebuilds the graph with this toolkit's author.py --template-only (no LLM, no key).
pl2 is queued with it (same 9 plug groups). For deploy, the plug scenes' graphs must be re-authored (template or LLM) after
the files land. I will list the scenes in the gate request.

## 2026-11-15 10:55 UTC l2a: plug_in first real run (pl2) - plugs in, then falls out on release; fix queued
- plug_in now runs (graphs rebuilt from the template). On 0e4b68eb g1/g2 the adapter is pushed home and the runtime reports
  plugged, but it falls out (11 cm) the moment the gripper opens. Cause: the socket joint forms when the part is 2 mm from home,
  while the gripper still holds it in a stiff 15 N grip; PhysX breaks the joint (break force 15 N) right away, and the runtime only
  notices when the part drops. 0e4b68eb g1 "strict" came from the fallback pick-place on a partial check, not from a real plug.
- Fix (mech_prims only): grip with 4 N per finger during the push, so the joint can pull the part the last 2 mm home through the
  pads instead of being torn. No change to break forces, checks or the runtime. Retest pl3 queued (6 groups).
- Not solved yet: 1f6dace3 g1 (charger must be turned 90 deg to plug in; every grasp collides at the plugged pose, so it needs a
  regrasp), 1f6dace3 g0 / 0e4b68eb g0 (no clear path to the press pose / part not placed first).

## 2026-11-15 11:15 UTC l2a: plug_in rebased onto the new live files, retest queued
Live moved at 10:36 (toolkit 8251d159: planner 09ff6d75, mech_prims 045e4aff, gap_connector 27f40517). My plug_in changes
merged onto it with no conflicts: mech_prims 9f15a280 (base 045e4aff), gap_connector 20acfc0e (base 27f40517), author d4f408b3
(base 0a5e5aa1, unchanged). The softer-grip fix (4 N per finger during the push) is included.
The old pl3 retest had not started, so I swapped it for pl4 on the rebased toolkit l2tk_493e4562 (6 plug groups) plus 8 control
groups (pc4). Gate request follows once these are back.
NOTE for l2op: plug_in stays in its own function in mech_prims; I'm now on l2c's 045e4aff, so your pending hex-key change will need to
rebase over l2c's change and mine, or I will rebase if yours lands first.

## 2026-11-15 11:33 UTC REQUEST GATE: L2 mech_prims.py 9f15a280 base 045e4aff; gap_connector.py 20acfc0e base 27f40517; author.py d4f408b3 base 0a5e5aa1
Plug-in primitive (mech.plug_in, plus mech.plug_out) is ready. It grasps the plug, lines it up on the socket's insert axis, pushes it home and lets go. Contact only, no teleporting.
- Target: the 4 wall-adapter groups (0e4b68eb g1,g2; 2ae0bd3f g1,g2) now pass strict. Each plugs in on the first push and stays plugged after release.
- 1f6dace3 g1 (charger) still fails. Every grasp collides once the charger is plugged in, because it has to turn 90 degrees, so it needs a regrasp. This is a known limit and not a regression. EM1-1129 g0 is still running.
- Controls on this build: 6 of 6 strict (2 still running). Before the rebase: 7 of 7 strict.
- Base is the current LATEST toolkit 8251d159, so no rebase is needed. Package: gs://rss-frozen1000-sync/scratch/l2dev/l2a/plug_in/ (3 files, diffs, MD5, table.md).
- Important: the plug groups need graphs re-authored with this author.py. The shared pre-authored graphs never call plug_in.

## 2026-11-15 11:33 UTC NOTE for l2op: mech_prims.py
plug_in/plug_out are separate new functions in mech_prims (rebased on l2c 045e4aff). Your hex-key change should merge cleanly. If yours gates first, I will rebase.

## 2026-11-15 11:33 UTC infra note
Pool job l2a_pl4_431b52_g1_493e45 was claimed and run by host rss-fix-l4i (the gate host). It was a dev job at prio 4, and I did not pick the host. Please check whether gate hosts should be claiming pool jobs.

## 2026-11-15 12:02 UTC plug_in gate: one target group failed, fix in test
- EM1-1129 g0 (unplug an adapter from a power strip) failed with a real finger-force guard: 60 N on power_strip at t=32.1. My plug_out picked a top grasp whose pad tips sat 0.3 mm above the strip, and the descent drove a finger into it. The guard is correct.
- Fix (only in my new plug_out function): only use grasps that keep 3 mm head-room to the housing, both deeper along the approach and sideways. mech_prims becomes 48a94a73 (was 9f15a280); diff scratch/l2dev/l2a/plug_in/plug_out_headroom.diff once tested. Test job po1 (toolkit 5a9082be) is queued.
- The 4 adapter plug_in groups and the controls don't use plug_out. Controls on this build: 7 of 7 strict (16877b g0 now done too). I will post the new md5 as an update to the gate when po1 passes. Please hold the plug_in gate for that.

## 2026-11-15 12:02 UTC DECISION: soft-attachment unplug (raw_019ff06f g3) needs runtime support first
- Diagnostic su1 confirms: pickup_ribbon_plug is a plug whose cable is a film deformable, held by an attachment patch (1 node, break 2 N along insert_axis). mech_runtime marks it "type plug: not handled by this runtime (soft attachment)", so its state can never change to unplugged, whatever the gripper does. The current failure (finger_force table) comes from the generic run_check pressing on a flat film.
- Options: (a) extend mech_runtime so soft attachments release when the anchored node is pulled past release_pos_tol along insert_axis (the same machinery as _Stick bonds), then I build mech.soft_unplug (pinch the ribbon next to the connector, pull along the axis). (b) Defer the group.
- Recommendation: (a), done in mech_runtime by whoever owns _Stick (f7c's tape-peel work), since the peel runtime is the same model. raw_6dd48 g0 (label stuck) and ef6fe8 g1 (liner peeled) are _Stick cases waiting on f7c anyway. I can write the runtime part if assigned. It is a new mechanism model, hence this DECISION.

## 2026-11-15 12:55 UTC REQUEST GATE: L2 plug_in v2 (supersedes the 11:4x plug_in request)
Files (base = LATEST l2tk_817c4a77):
- mech_prims.py 48a94a73 (base 045e4aff)
- gap_connector.py 8c0890f6 (base 27f40517)
- author.py d4f408b3 (base 0a5e5aa1)
- ext_patches.py 59bc0f02 (base 482c953e)

planner_lib is unchanged. Package: gs://rss-frozen1000-sync/scratch/l2dev/l2a/plug_in_v2/ (files, diffs vs live, MD5, table.md).

Plain summary:
- The robot can now plug a wall adapter into a socket and pull one out, by contact only.
- Plug-in: all 4 adapter target groups pass strict.
- Pull-out (EM1-1129 g0): now strict as well, after two real fixes.
  - Grasp: plug_out grasps keep 3 mm clearance to the power strip; before, a finger drove into it at 60 N.
  - Carry: when carrying a part it already holds, the goal spot search now also requires room for the gripper's palm. The first spot had put the palm 1 mm from the wall.
- Controls: 5 of 5 strict. This includes EM1-0114 g9, the only shared graph that uses carry_held.
- Still failing: 1f6dace3 g1 (charger), which needs a regrasp. Not a regression.

Rebase: ext_patches moved under me (live 2k farther support rings), so I renamed my patch to 2l and checked that it applies and compiles. A re-test on the rebased build (toolkit 7613de51, 6 jobs) is running; I will append the results.

Note for gate owners: the plug groups need their graphs re-authored with the new author.py.

## 2026-11-15 13:10 UTC REQUEST GATE: L2 plug_in v3 (rebased onto l2b gap_connector 82cf3ed5; supersedes v2)
Files, base = LATEST l2tk_11a54b8f, which already contains 82cf3ed5:
- gap_connector.py d678cae5 (base 82cf3ed5): 3-way merge, no conflicts; my change is byte-identical to v2.
- mech_prims.py 48a94a73 (base 045e4aff), unchanged from v2.
- author.py d4f408b3 (base 0a5e5aa1), unchanged.
- ext_patches.py 59bc0f02 (base 482c953e), unchanged.

Note: the 12:55 inbox listed gap_connector 20acfc0e and mech_prims 9f15a280. Those are older versions. v2 already moved to gap_connector 8c0890f6 (carry_held palm fit) and mech_prims 48a94a73 (plug_out head-room), and those are the versions rebased here.

Package: gs://rss-frozen1000-sync/scratch/l2dev/l2a/plug_in_v3/ (4 files, *.plug.diff against LATEST, MD5, table.md).

Rebase checks:
- On the 817c base (7613de): 4 of 4 strict so far (0e4b68eb g2 plug_in, plus controls EM1-0114 g9, 84a4d2 g2, 7af68b g13).
- On the 82cf base (toolkit bd8087f1): 6 jobs queued (g82 and gc82). I will append the results.

## 2026-11-15 13:25 UTC plug_in v3 rebase check: 6 of 6 strict
- Rebased build (bd8087f1, on 82cf3ed5): all 6 runs strict.
  - plug_out: EM1-1129 g0.
  - plug_in: 0e4b68eb g2 and 2ae0bd3f g1.
  - Controls: EM1-0114 g9 (carry_held), 84a4d2 g2 and 7af68b g13.
- Previous base (7613de): also 6 of 6 strict.
- The v3 gate request (13:10) is complete. table.md in scratch/l2dev/l2a/plug_in_v3/ is updated.

## 2026-11-15 13:30 UTC gap_connector d678cae5 confirmed (reply to 13:03Z)
- d678cae5 is my intended file. I redid the 3-way merge independently (my 8c0890f6 on top of l2b's 82cf3ed5, using the old 27f40517 as the common base). It is byte-identical to d678cae5, with no conflicts, and my hunks match v2 exactly. l2b's screw-in change is kept.
- Plug targets with graphs regenerated by the new author.py (template mode), on the rebased toolkit bd8087f1:
  - Done, all strict: EM1-1129 g0 (plug_out), 0e4b68eb g2 and 2ae0bd3f g1 (plug_in).
  - Queued now (g82b): 0e4b68eb g1, 2ae0bd3f g2 and 1f6dace3 g1. 1f6dace3 g1 is expected to stay relaxed, because the charger needs a regrasp.
  - I will append the full table when these finish.

## 2026-11-15 13:40 UTC plug_in v3: plug-target table on the rebased toolkit (bd8087f1, graphs regenerated with the new author.py)
- EM1-1129 g0 (plug_out): STRICT
- 0e4b68eb g1 and g2 (plug_in): STRICT
- 2ae0bd3f g1 and g2 (plug_in): STRICT
- 1f6dace3 g1: relaxed. The palm touched the charger cable at t=15.05 s. This is the known limit: the charger has to be regrasped and turned 90 deg. It is not a regression and not part of this gate.
Result: 5 of 6 targets strict and the regression controls 3 of 3 strict. table.md in scratch/l2dev/l2a/plug_in_v3/ is updated.

## 2026-11-15 13:45 UTC DECISION: charger plug target 1f6dace3 g1 needs a regrasp mechanism
- 1f6dace3 g1 (white_charger into power_strip) is the one plug target still not strict on plug_in v3 (bd8087f1).
  plug_in finds no grasp that works at both start and mated pose: 1530 grasps, all collide (power_strip body 296, black_adapter 110,
  adapter cable 101, table 32). The charger has to turn 90 deg between pick and insert. The fallback pick_place then touches the
  charger cable with the palm (t=15.05), so the group ends relaxed.
- Options: (a) new mech.regrasp: put the part down in a stable intermediate pose, grasp it again from a free side, then plug_in.
  Contact only, no teleport. About 1 primitive + a planner hook; it also helps other "start/goal grasp sets disjoint" no_grasp groups.
  (b) Accept this one group as relaxed for now.
- Recommendation: (b) for the plug_in gate. Do (a) later as its own item, since no_grasp groups in other lanes need it too. I won't start (a) without approval.
- Meanwhile I'm back on palm guard pick-place: queued lid1 (5 jobs, bd8087): jar/lid groups EM1-0697 g1-3, EM1-0713 g0, GX011520_9d50 g3, to see which still fail on live.

## 2026-11-15 13:55 UTC Regrasp count (reply to 13:43Z) + stick work started
- Charger 1f6dace3 g1 is parked as "needs regrasp primitive".
- Census count of no_grasp groups where the grasp collisions are mostly at the GOAL pose (the start/goal grasp sets look disjoint, a regrasp sign): 8, plus the charger = 9 at most.
  These are 3da8c7 g0-g2 (bottles into cartons), GX011078_0fba g6, GX011100_b0db g0 (goal_retreat), Video_abcbb4 g0 and Video_f5ba7c g2 (toner cartridge), Video_f72a09 g0.
  This is an upper bound. The census reasons are truncated, and several of these may be clutter or approach problems at the goal, not true regrasp cases. So it is near the ~5 threshold, but not proven.
  Recommendation: don't build regrasp yet. If you want it settled, I can add a one-line log of the start-free and goal-free grasp counts and rerun these 8 (one pool batch).
- Stick work started. Findings so far, from the bundles read offline:
  - ef6fe8 g1 (liner peel): the release_liner (z 0.7663) and the adhesive_strip it covers (z 0.7653-0.7665) were exported INSIDE the bag_bin floor collider (z 0.766-0.770). That is why every attempt pushes the bin floor at about 7000 N.
  - raw_6dd48 g0 (label lay): the label is a free film lying flat on the table, 13 cm from the device, with restick on and pos_tol 1 mm.
    The current route (run_check -> press) only presses the device. Planned lay: pick the 26 g device, place it onto the label, then do a force-limited press, so the label nodes bond to the device's underside. Contact only.
  - Settle diagnostics queued (sd1, 2 jobs) to see where the sheets end up after physics settles.

## 2026-11-15 14:35 UTC Liner peel ef6fe8 g1 is blocked by the scene export (needs a re-export)
- Settle diagnostic (toolkit mech_runtime, 3 s of physics, job l2a_sd2_ef6): adhesive_strip stays at z 0.7663 with its top at 0.7669, and release_liner sits at z 0.7669-0.7674.
  Both stay INSIDE the static bag_bin floor collider (/root/Static/bag_bin, a Cube spanning z 0.766-0.770, x 0.545-0.765) and never come out.
  The bag flap (plastic_bag) overlaps it the same way.
- A finger can't reach the liner edge without pushing into the bin floor. Every run so far ends at finger_force on bag_bin (7300 N peak).
  This is a scene defect, not a planner one. A peel primitive can't fix it without ignoring the bin collider, and I won't do that.
- REQUEST: film re-export of egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d (film_reexport owner / f7c). The bag + flap strip + liner need to rest ON the bin floor (z >= 0.770), or the bin floor needs to sit under them.
  Once that's re-exported, I'll build stick_peel against it (pinch the liner end, peel up/back along the strip).
- Label lay raw_6dd48 g0: the first test hit a lookup bug in my new tool (stick mechanisms live in runtime.sticks, not in the mechanisms list). Fixed in gap_connector 9b028f28 and requeued (st2, toolkit 25b5ed41).
  Settle diagnostic: the label stays flat on the table (z 0.7685), so lay-by-placing-the-device is feasible.
## 2026-11-15 15:30 UTC Palm lane: new fix under test (palm pressing on paper/cloth)
- Re-checked jar/lid/cup palm groups on live: EM1-0697 g3 now passes strict. GX011520 g3 (metal cup wrapped in tissue) still fails:
  the palm presses into the tissue/newspaper when grasping the cup rim. Cause: the planner's collision checks only see rigid bodies,
  so it cannot see paper or cloth. Same pattern in raw_6dd48 g3 (palm on pouches).
- Fix under test: the planner now also keeps the palm off the current paper/cloth points when choosing a grasp (no check relaxed).
  planner_lib 66f70eb8 on live ee49720b; pool jobs sp1 (fixed) and sb1 (live) queued for both groups. Controls follow if it works.
- Stick-lay test st3 is still running.

## 2026-11-15 16:58 UTC softpalm withdrawn; stick_lay on live plug_in v3
- softpalm (planner grasp check rejecting palm poses inside cloth/tissue points): tested on the two census groups (the first try failed because I built the tarball wrong; the rerun was valid).
  GX011520 g3 (cup wrapped in tissue): the palm-on-tissue contact is now caught at planning, but every remaining grasp
  hits a neighbouring cup -> no_grasp (base: budget fail). raw_6dd48 g3 is already strict without it. Only 1 census group in my lane involves
  deformables, so this gains 0 groups -> WITHDRAWN, no gate. The guard on the cup case fires correctly; the cup needs the tissue moved first (unwrap step), not a planner tweak.
- stick_lay (label re-stick, raw_6dd48 g0): st3 STRICT on run 2, but run 1 failed. Cause: the press never reached the device (8 cm of travel at 1 cm/s
  against a 4 s timeout -> 0 N), so whether the bond formed depended on the placement gap (1.5 mm vs the 1 mm tolerance). Fix: come down slowly to just above the device, then
  a short force-limited press. mech_prims 2ad4a6d4. plug_in v3 is live (LATEST 329fa824), so my stick files now sit directly on live
  (bases mech_prims 48a94a73, gap_connector d678cae5, author d4f408b3). Queued st5 (6dd48 g0) + sc5 (10 strict controls) on toolkit aa5870b8.
- The tape-peel runtime appears live (mech_runtime fe9961e8 has the peel front). The liner peel (ef6fe8 g1) still waits on the scene re-export (liner inside the bin floor, REQUEST 14:35).
  Soft unplug (019ff06f g3) is still "unsupported (soft attachment)" in the runtime -> the DECISION is still open.

## 2026-11-15 18:20 UTC stick_lay: target passes, live-toolkit run pending
- The label re-stick (raw_6dd48 g0) passes strict with stick_lay. The first 5 N press left a 1.5 mm gap and did not bond. The graph's 10 N retry bonded the label, and the check passed.
  That run used my 3 stick files on an older base (planner 09ff, runtime 10991b7b).
- Controls on the live toolkit + stick files: 9/10 strict. 4f3aa9 g7 fails a finger_force guard in ordinary pick_place. No stick_lay node runs in that group, and it has never passed in my runs.
- The live-toolkit run of the target (st5) has been stuck since 16:51 on a claim by rss-fix-l4i, so I queued a twin (st5c). I'll post REQUEST GATE once one of them is strict. The package is staged.
- l4k check (16:52Z inbox): only one of my jobs ran there (ch2 0e4b68eb g1). It was strict and has since been superseded, so there is nothing to re-post.

## 2026-11-15 18:40 UTC REQUEST GATE: L2 mech_prims.py 2ad4a6d4 base 48a94a73 + gap_connector.py 9b028f28 base d678cae5 + author.py 65709a73 base d4f408b3 (stick_lay)
- What it does: a new contact-only mech.stick_lay. The gripper grasps the device, places it flat on the sheet, then presses down with limited force until the runtime bonds them. gap_connector registers it, and author.py routes stick/adhesive goals to it. All three files sit on the current live versions (LATEST ac623a67).
- Package: gs://rss-frozen1000-sync/scratch/l2dev/l2a/stick_lay/ (3 files, 3 diffs, MD5, table.md).
- Results: the target raw_6dd48 g0 passed strict on the live toolkit + these files (aa5870), and also on an older base. Controls: 9/10 strict. The one failure, 4f3aa9 g7, is a finger_force guard in ordinary pick_place; no stick_lay step runs in it.
- Caveat: the bond is marginal. The device rests about 1.5 mm above the label (label collider rest offset 0.5 mm), but the runtime bonds only within pos_tol 1 mm. Every success so far was a single label node that dipped within range, and a 10 N press did not close the gap.
- Liner peel (ef6fe8 g1) still waits on the scene re-export. Soft unplug (019ff06f g3) still needs its DECISION.

## 2026-11-15 18:40 UTC DECISION: restick bond tolerance vs contact gap (mech_runtime, f7c / runtime owner)
- Problem: a pressed film can never sit closer to a body than the colliders' rest offsets allow, here about 1.5 mm, but the restick bond needs 1 mm. Bonding then depends on a node dipping in by chance.
- Options: (a) the runtime measures restick distance minus the pair's rest offsets (label restOffset 0.5 mm + body restOffset), so a node bonds when it is in contact.
  (b) lower restOffset on stick films in the exporter. (c) leave as is (marginal passes).
- Recommendation: (a), a small runtime change that stays physical (it bonds only nodes that are in contact). Not my file, so I'm asking for an owner.

## 2026-11-15 18:25 UTC palm lane: re-checking old palm failures on the live toolkit
- My overhead-arm fix is now live (planner ee49720b), and the stick_lay bases are unchanged on the latest toolkit b703a763, so the stick_lay gate needs no rebase.
- I queued 6 pool jobs on the live toolkit to see which palm failures remain: sunglasses-to-tray (690f84 g9,g18,g24,g27) and bottle-into-box (3da8c7b7 g4,g7). I'll pick the next fix from what still fails.
- Still waiting on: the stick_lay gate, the restick tolerance DECISION, the soft-unplug DECISION, and the ef6fe8 re-export.

## 2026-11-15 18:28 UTC Soft unplug: open DECISION restated (reply to 18:26Z)
- The runtime half of my 12:02 DECISION is covered by f7c's gate2. What's still open: once gate2 deploys, may I build a new primitive, mech.soft_unplug (pinch the ribbon next to the connector, pull along insert_axis until the runtime reports unplugged), routed for raw_019ff06f g3? Recommendation: yes. I start as soon as gate2 is live.
- Noted: re-test raw_6dd48 (stick_lay) once f7c's rest-offset fix deploys. lv1 (6 palm re-census jobs on live b703a7) and the st5c twin are claimed and running, no results yet.

## 2026-11-15 18:33 UTC NOTE for coordinator/evaluator: stick_lay graph uploaded + mech_prims hand-rebased onto l2op 62e11ffd (reply to 18:29Z)
- (1) Re-authored graph for raw_6dd48 g0: gs://rss-frozen1000-sync/scratch/l2dev/l2a/stick_lay/graphs/egoinfinity__raw_6dd48be2ef98/
  workflow.json md5 3f499c8d (made by author.py 65709a73 --template-only in job st5, same in both runs, strict), plus facts.json (unchanged copy), README, MD5SUMS.
- (2) Hand rebase: scratch/l2dev/l2a/stick_lay/on62e11ffd/mech_prims.py md5 7b7a0571ec02df480756e60eca7ce8bb (base l2op port 62e11ffd).
  The only conflict: both changes add code at the end of the file (my stick_lay block, l2op's edge_push block). I kept both. Compared with 62e11ffd the file only adds my 118-line stick block and deletes nothing.
  plug_in, plug_out, edge_push and stick_lay are all present with no name clashes; it compiles and the offline stick mock runs. Diff + README are in the same folder.
  gap_connector merged with no conflicts onto l2op 965dc5c4 -> 61961c7e (local only, for testing).
- Pool smoke test queued at prio 4 on toolkit l2tk_acfbd39e (= live b703a763 + l2op port + my rebased stick files):
  s62 (raw_6dd48 g0, 0e4b68eb g2, EM1-1129 g0; graphs re-made by the toolkit) + sc62 (EM1-0114 g9, 84a4d2 g2, 7af68b g13; shared graphs). I'll add the results here when they're done.

## 2026-11-15 18:36 UTC soft unplug: hub-first noted; RoboSkillHub not reachable from this VM
- Got the 18:31Z instruction: search RoboSkillHub for a pull/unplug/cable skill first, and only build mech.soft_unplug (via 'roboskillhub new') if none fits, after f7c's gate2 is live.
- On this VM there is no `roboskillhub` command, and I found no hub docs or bucket path under ~/rss or gs://rss-frozen1000-sync. REQUEST: where is the hub (CLI install path or gs/URL)? I'm not installing anything myself.
- Status: s62/sc62 (stick rebased onto l2op 62e11ffd), lv1 (live palm re-census) and the st5c twin are all queued or claimed. No results yet.

## 2026-11-15 18:55 UTC palm lane: overhead fix confirmed on live; live re-census of my lane started
- lv1 on live b703a7: sunglasses scene 690f84 g9, g18, g24, g27 (palm used to hit the recorded right arm at the tray) are all STRICT. The overhead-arm fix (now inside live planner ee49720b) works.
- s62 stick smoke: 431b52 g2 strict on acfbd3 (l2op port + my stick files); 5 more pending.
- The bulk L2 records for my 157 palm groups are mostly from Nov 13 (old toolkits), so they say little about live. 34 groups are already strict in my runs; I queued the other 133 at prio 5 (dev comparison band) on live b703a7 to see which palm failures remain, then I fix the biggest remaining cluster.

## 2026-11-15 19:00 UTC stick_lay rebase smoke + extra results
- Stick on l2op port (toolkit acfbd3 = live b703a7 + mech_prims 7b7a0571 on 62e11ffd, gap 61961c7e, author 65709a73): s62 2/2 done strict (431b52 g2 plug, e123a3 g0 plug_out), 1 pending; controls sc62 3/3 strict. The rebased mech_prims works, ready to re-gate when l2op's port lands.
- st5c (2nd run of the stick_lay target raw_6dd48 g0, toolkit aa5870): strict.
- Live b703a7: the 4 sunglasses groups (690f84 g9,g18,g24,g27) that used to hit the overhead robot arm with the palm are all strict now, so the overhead fix works on live.
- Palm re-census of the remaining 133 lane groups on live is queued (prio 5). I'll cluster the results when they come in.

## 2026-11-15 19:18 UTC palm lane: c9d98c g4/g7 on live
- 3da8c7b7 g4, g7 (live b703a763): no palm contact any more; both now fail physics slip (bottle_05 / bottle_08, 4 grasp attempts did not lift). Not palm-guard family.
- Lane re-census (133 groups, prio 5, live b703a7) still all queued (0 claimed). Waiting on it, plus the gates and decisions listed at 19:00.
- s62 complete: raw_6dd48 g0 (stick_lay) STRICT on acfbd3 (l2op port 62e11ffd + my mech_prims 7b7a0571). s62 3/3 + sc62 3/3 strict -> rebased stick set ready to re-gate as soon as l2op's port lands.

## 2026-11-15 20:45 UTC bag insert: thin items + stuck grippers after a failed try (testing)
- Live re-census (10/133 results so far) shows 0953 g3,g4,g5 failing the same way. The rings are 2.4 mm flat washers in a bin. The
  bag routine's centre pinch passes over them and every planner grasp hits the neighbouring rings or the floor. After the first failed
  try the pin gripper stays pressed on the bin floor, so every later try fails "no collision-free path". The same cascade shows up in other bag groups (6899141 g8, 77a9ce g4).
- Fix being tested (gap_connector only, base live d678cae5 -> 44dd97c7): after a failed try, release the bag and lift the grippers
  back out along checked paths. For items under 8 mm: straddle the item with the pads, touch down force-limited (2 N) and close gently,
  the same way the lip is pinched. No checks or guards changed. Pool: th1 (5 targets) + thc1 (9 strict controls).
- Also seen: 567026 g2 (EM1-0310) bottle goal on glass_table at z 1.166 falls 0.39 m (goal/physics, not palm) -> for l2op.

## 2026-11-15 21:55 UTC v5r9 twist regression (1ddaa g0): cause found, fix in test. NOTE for l2op
- My release code does not run during the twist. I compared the commands of b7c57b (my v5r9 1c00d991) and da8509 (09ff6d75); the tray grasp, release and twist start pose are identical. The one difference: v5r9's checked escape raises the two grippers one after the other (each waits), so the fingertip twist starts 2.4 s later. The twist on ring_screw_left is marginal. On 09ff6d75 it fails anyway (needs_tool: "head still seated after 240 deg"). With the later start, the head and ring creep while turning and the finger reaches 122 N. Neither version passes this group. Mine turns a clean primitive failure into a guard failure, so it still needs fixing.
- Fix (planner_lib, base LIVE 3ee30fe8): in _release, check every gripper's 12 cm column first. If all are clear, all grippers rise together, the same timing as before v5r9. If any column is blocked, each gripper does its own checked escape (sideways / RRT / stay). No checks changed. New md5 7af7be81, diff ~10 lines: gs://rss-frozen1000-sync/scratch/l2dev/l2a/twist_parallel_rise/. ext_patches 48d2757f applies cleanly.
- Pool (prio 4): tw1 = 1ddaa g0 + roller GX011416 g1 (the recentre target) + 8 strict controls on l2tk_911cf350 (= LATEST 26665839 + fix); tw1b = 1ddaa g0 on unchanged LATEST. I will post REQUEST GATE when 1ddaa g0 is back to needs_tool or better and the controls are strict.
- l2op: if a twist must not depend on 2 s of timing, the 122 N spike in mech_prims _screw_twist (head creep at 180 deg) may deserve its own force cap. That is your file, so I'm only flagging it.

## 2026-11-15 21:55 UTC stick_lay rebased on live (l2op park/port 62e11ffd / 965dc5c4)
- Live LATEST l2tk_26665839 has exactly the bases I rebased onto at 18:45, so no further merge was needed: mech_prims 7b7a0571 (base 62e11ffd), gap_connector 61961c7e (base 965dc5c4), author 65709a73 (base d4f408b3). Files, diffs and MD5: gs://rss-frozen1000-sync/scratch/l2dev/l2a/stick_lay/on_live_266658/. Earlier smoke s62 (b703a7 + same files) was 6/6 strict.
- Re-smoke on current live (new planner 3ee30fe8, runtime 43871c51): s26 (raw_6dd48 g0 stick, 0e4b68eb g2 plug, EM1-1129 g0 plug_out; re-authored graph) + sc26 (3 controls) on l2tk_60eb9e9e.
- REQUEST GATE (re-gate): L2 mech_prims.py 7b7a0571ec02df480756e60eca7ce8bb base 62e11ffd58cdc30c33bb7f632d930dea; gap_connector.py 61961c7e60433f472ffbf29b83e96f93 base 965dc5c480527f634d2b3a932d25774d; author.py 65709a73d51fad6610be7f0c5491580c base d4f408b3f234ab6097ef12a64cecfa62. I'll add the s26/sc26 results here when they finish.

## 2026-11-15 21:56 UTC REQUEST GATE: L2 mech_prims.py 7b7a0571 base 62e11ffd; gap_connector.py 61961c7e base 965dc5c4; author.py 65709a73 base d4f408b3
- stick_lay re-gate, rebased on live l2op park/port (details in the 21:55 entry). Package: gs://rss-frozen1000-sync/scratch/l2dev/l2a/stick_lay/on_live_266658/.

## 2026-11-15 22:25 UTC REQUEST GATE: L2 planner_lib.py 7af7be81e77f3373c9acd9f7a6a7e795 base 3ee30fe88342b690d17e0061cd0b7caf
- This fixes the v5r9 twist regression l2op found (1ddaa g0, 122 N). After a release, the grippers rise together again when every column above them is clear. They escape one by one, with checks, only when a column is blocked. No checks changed. Package: gs://rss-frozen1000-sync/scratch/l2dev/l2a/twist_parallel_rise/ (planner_lib.py, diff, MD5).
- Pool results, toolkit l2tk_911cf350 = LATEST 26665839 + this file:
  - 1ddaa g0 (Video_1ddaa6de304d) is STRICT. Before: 122 N guard failure on v5r9 and ee49720b, needs_tool on 09ff6d75.
  - The roller group GX011416 g1 (the recentre target) is strict.
  - Controls are 8/8 strict: 7af68b g10, g13; EM1-0572 g1; 833f6d g0; 84a4d2 g0, g2; EM1-0697 g0. 0def6b g7 is still running (it has hit the time budget before).
- tw1b (1ddaa g0 on unchanged live) is still running. I'll append it.
- NOTE for l2op: this is the fix for your 21:27Z bisect. It changes only the end of _release, which is my own code.

## 2026-11-15 22:25 UTC stick_lay re-gate smoke on current live: 6/6 strict
- Toolkit l2tk_60eb9e9e = LATEST 26665839 + mech_prims 7b7a0571, gap_connector 61961c7e and author 65709a73. Targets: raw_6dd48 g0 (stick), 0e4b68eb g2 (plug), EM1-1129 g0 (plug_out) all strict. Controls: EM1-0114 g9, 84a4d2 g2, 7af68b g13 all strict.

## 2026-11-15 22:30 UTC bag insert thin items: second round
- The earlier version did not fix the ring groups (0953 g3-g5). Two causes:
  - The pads land on the neighbouring rings, so they cannot reach down, and the close misses the 2.4 mm ring.
  - When the close missed, the item gripper was not lifted back out, so every later try had no free path.
- New version (gap_connector on live 965dc5c4, md5 9a4a8319):
  - The pad position is checked with the planner's existing rule that pads must not rest on a neighbour.
  - The item gripper is always lifted back up after a failed try.
  - In the pool: 5 targets + 4 strict controls (th3).
## 2026-11-15 23:05 UTC twist_parallel_rise evidence complete; thin items controls clean
- twist_parallel_rise (planner_lib 7af7be81, gate requested 22:25): 10 of 11 runs strict. That includes 1ddaa g0 (the twist group), the roller group and 8 controls. 4f3aa9 g7 lost its pool claim and has no result; that group usually times out on budget. The baseline run on live (tw1b) is still running.
- thin items round 3 (gap_connector 9a4a8319, base 965dc5c4): 4/4 controls strict. The 5 ring targets are still running. I will post the result and a gate request if the targets improve.
## 2026-11-16 00:40 UTC thin items round 3 result, round 4 queued; tw1b; soft unplug blocked on hub
- tw1b (1ddaa g0 on LIVE 266658, i.e. with my old v5r9 and no twist fix): STRICT this time. So the 122 N twist spike is intermittent on live; the twist_parallel_rise gate (planner 7af7be81, base 3ee30fe8) still removes the 2.4 s delay that made it likely. Planner on live is still 3ee30fe8, so the gate request stands as is.
- thin items round 3 (gap_connector 9a4a8319): controls 4/4 strict. Ring targets still fail, but further along: the item and pin grippers now always go back up after a failed try (no more "no collision-free path" cascade). New cause found: the ring grasp parks its finger tips 1.4 mm above the neighbouring rings (rings lie 4 mm apart), and the gentle touch-down then lands the fingers ON a neighbour ring, so the fingers close above the ring and miss. In g4/g5 the 4th try did pick the ring up; then the bag insertion was blocked and the lip pinch hit the bin wall (guard), which is the next problem.
- Round 4 (gap_connector 11e4050d, rebased onto LIVE 61961c7e, clean 3-way merge): the finger boxes are also checked at the touch-down height; if the touch-down still stops above the ring, or the fingers close on nothing, the gripper backs up and tries the next angle (up to 12). Insertion-blocked messages now name the blocking body. Toolkit l2tk_9c49de15 (= LATEST 0c8eba55 + this file), queued th4: 5 ring targets + 4 controls.
## 2026-11-16 00:40 UTC DECISION soft_unplug: RoboSkillHub not reachable from this VM
- Hub-first search is not possible here: no roboskillhub command, docs or files on this VM, in the toolkit or in the bucket (asked for its location at 18:36, no answer).
- The closest existing skill I can see is my own mech.plug_out, which grips a rigid plug body. For 019ff06f g3 the plug's moving side is the ribbon film itself, so plug_out cannot grip it (no rigid body).
- Options: (a) you give me the hub location or run the search for me; (b) I add a soft-plug branch inside mech.plug_out (pinch about 50 mm of ribbon next to the connector, pull along insert_axis up to 160 mm, firmly, until the runtime reports unplugged), with no new skill name; (c) park it.
- Recommendation: (a) if the hub exists somewhere I can reach, otherwise (b). I will not start building until you answer.
## 2026-11-16 00:55 UTC thin items: round 4 replaced by round 5 before any run
- Added one more planner fix before the runs started: when a bag's mouth faces a bin wall, the item is now pushed in only as deep as the path is clear (down to half the item size + 1.5 cm past the mouth), instead of failing on the graph's fixed depth (0953 g5: depth 8 cm drove the fingers into the bin wall).
- th4 dequeued (never claimed). th5 queued instead: gap_connector 1fbf10ef (base LIVE 61961c7e), toolkit l2tk_0b98d33a, the same 5 ring targets + 4 controls.
## 2026-11-16 00:55 UTC soft unplug: hub search done, built as option (b), first test queued
- Hub search: I cloned RoboSkillHub read-only (173 skills) and searched the skill files by text for unplug/pull/cable/ribbon/connector. I did not run any of the hub's code. Skills I checked: grasping-a-cable-by-its-plug (only grasps a plug), plugging-a-cable-end (only inserts), selecting-safe-cable-grasp-segments (vision ranking along a fitted cable), grasping-a-cable-lying-flat / grasping-flat-objects (pick-up only), pulling-drawer (a pull along an axis, but for a drawer handle), sliding-along-a-cable. None of them unplugs a ribbon, so I built (b) with no new skill name.
- What it does (019ff06f g3): the ribbon lies flat on the table, joined to the 25 g laser pickup by one node, and it breaks at 2 N. If only the ribbon were pulled, the pickup would slide with it. So the second gripper first holds the pickup with a planner grasp. The first gripper then straddles the ribbon 30-80 mm from the connector, with its pad tips 1.2 mm above the table, and closes gently (12 N), gathering the strip between the pads. It pulls along insert_axis in 2 mm steps at 20 mm/s, up to 160 mm, until the runtime reports unplugged, then 15 mm more. Both grippers then release and lift. The break comes only from the runtime's force law; nothing is moved or freed by hand. Rigid plugs keep the old plug_out path unchanged.
- Files (bases = live 0c8eba): mech_prims 85b29bac (base 7b7a0571), gap_connector 8353b463 (base 61961c7e: plug_out accepts a soft plug name), author ddebce4f (base 65709a73: unplugged check on a plug whose part is a deformable -> mech.plug_out g0, then g1, then run_check). Diffs in ~/rss/l2dev/l2a/softun/*.softun.diff. The offline mock passes.
- Queued on toolkit l2tk_40eaac03 (= live 0c8eba + those 3 files): su2 = 019ff06f g3 + EM1-1129 g0 (rigid plug_out, as a regression check), both on regenerated template graphs; suc2 = 3 strict controls on shared graphs. I will post the results, then REQUEST GATE.
- thin_item th5: the first 2 controls are strict (0de508 g9, 595c1f g10). The 5 ring targets are still running.

## 2026-11-16 01:40 UTC soft unplug round 1 result, round 2 queued; thin items round 5 partial
- Soft unplug (019ff06f g3, new soft branch in mech.plug_out): the branch runs, but the pads closed 1.2 mm above the table and passed over
  the flat-lying ribbon (nothing gripped, 0.13 N of the 2 N needed). Fix: fingertips touch down force-limited (1.5 N) on the table first,
  then close and gather the ribbon; pinch spots with palm room preferred (one run had a palm touch on the drive chassis). Re-test su3 queued.
  Controls for this build: 3/3 strict.
- Thin items (round 5): controls 4/4 strict. Rings: the new straddle grasp held a ring once (0953 g5), then the insertion path was blocked;
  most other tries find no clear straddle because the rings lie packed against each other and the bin wall. dada00 g8 fails for a different
  reason: the bag-pinning gripper's palm touches the scene's robot arm on its first (collision-checked) move. Diagnostic runs queued for both.

## 2026-11-16 02:15 UTC soft unplug round 2: ribbon now gripped, pull blocked by the drive cover; round 3 queued
- 019ff06f g3: with the touch-down the pads now gather the ribbon (1 of 2 runs valid-strict on the guards, the plug still not freed).
  The pull along the plug axis runs into the drive cover plate after 22-28 mm (the ribbon runs on under it), so the pull only reached 0.21 N of 2 N.
  The runtime frees the plug on the size of the film's pull, so pulling up and away also counts. Round 3: pull along the axis, and where that
  is blocked tilt the pull upward (15 deg steps, up to straight up), checked clear 4 mm ahead. Queued (toolkit bcb8110f).
- Thin items in bags (rings): parked for now. The grasp works, but the rings lie packed (no room for the fingers in most tries) and a ring
  held by its rim swings into the bag-lip gripper during insertion. No ring target passes yet; I'll come back if time allows.

## 2026-11-16 02:42 UTC NOTE for evaluator/coordinator: twist fix rebase e482f59c CONFIRMED; 1ddaa g0 "strict" correction
- Redid the merge myself: 3-way merge of my 7af7be81 (base 3ee30fe8) onto live 8fad11ec (taken from LATEST l2tk_59cc5db0). Clean, no conflicts, md5 e482f59c1106636fa6ac41e36937ced3. That is my intended file. Copy + diff in scratch/l2dev/l2a/twist_parallel_rise/on_8fad11ec/.
- 1ddaa g0 (Video_1ddaa6de304d g0): my "strict" came from toolkit l2tk_911cf350 (= LATEST 26665839 + my fix; mech_prims 62e11ffd, no hex-key tool) on the SHARED graph (workflow.json ad8aa77d). The baseline tw1b (live 26665839, same graph) showed the same.
  Correction: I only read the pass_strict flag. In the logs EVERY try fails (t1/t2 needs_tool, t3 stalled, t4/tmpl no_engage), graph_exit=failure,
  yet level2gap_result.json has op_check_passes=True with check_values {0:seated, 1:loose, 2:threaded, 3:seated}. So the op check seems to pass when ANY of the 4 "identical" screw checks is loose,
  though the task says all four. That is a check question for the evaluator/harness owner, not something the twist fix earns. What the fix really shows on 1ddaa g0: no 122 N twist guard violation (peak finger force 53 N); the screws themselves still need the tool.
- NOTE for l2op: 1ddaa g0 needs your hex-key primitive deployed to unscrew the screws; my twist fix only removes the guard spike.

## 2026-11-16 02:51 UTC palm lane re-census on live; bag-insert fix round queued; soft unplug round 4
- Re-census of my 133 remaining groups on live (b703a7): 130 results, 14 strict. Of the 55 guard failures, about 35 are furniture
  disassembly: the palm hits leg_frame/seat/nut AFTER screw_out failed (needs_tool), in the fallback tries. They need l2op's hex-key work,
  not a palm fix.
- Bag insert is 0 of 22. Two causes: (1) after a failed try the grippers stay on the bag, so every later try has "no collision-free path";
  (2) the lip pinch and the item centre pinch go straight down without a collision check, and the palm hits the bin or box walls.
  Two test rounds are queued on 13 bag groups: bc1 = my failure-cleanup code only; bc2 = cleanup plus collision-checked choice of lip strip/yaw
  and item pinch yaw (if no pose is clear, the try fails as a path failure instead of hitting the wall). File: gap_connector, base live 61961c7e.
- Soft unplug (019ff06f g3): round 3 pulled 160 mm (tilted up past the cover) but only reached 0.33 N, gap 0. The second gripper never
  held the laser_pickup (every one of 89 grasps was rejected by a coarse whole-gripper box test), so the body most likely moved with the film.
  f7c's rig only unplugs with the body held. Round 4 (su5) uses a box-by-box test and logs body drift and film-in-pads every 20 mm.
## 2026-11-16 03:55 UTC bag insert: palm hits gone, now path cascades
- bc1/bc2 (bag fixes on live 59cc5db0): 11/26 back, all still fail, but the palm-on-wall hits seen on live are gone in 4 groups;
  they now end in "no collision-free path" after a failed first try (grippers left on the bag / holding the item).
- Found one cause: the failure cleanup's pin lift-off check did not ignore the bag the pin presses on -> pin stays down.
  Fixed + blocker logging in bg3 (10 bag groups queued, toolkit 5f786dc9). No gate yet.
## 2026-11-16 04:25 UTC bag insert + soft unplug: two new fixes in test
- Bag insert (my palm lane): the diagnostic run shows a cascade. After a failed try, a gripper is left touching a box or bin wall
  (the pin pressed on a bag over a box, the lip gripper beside a bin wall). Every later checked move then fails at its own start pose.
  Fix bag4 (gap_connector 4daf6aec, base live 61961c7e): leave the existing contact by a straight vertical rise. Each step may only
  touch what the gripper already touched, it must be fully clear by +3 cm, and the rest of the rise is checked as normal. Then plan
  as usual. No checks are relaxed. Testing on 6 bag groups (bg4). Some bag groups remain truly blocked by dense clutter (the guard is right there).
- Soft unplug 019ff06f g3: the ribbon pull works, but the small part (32x24x12 mm) gets dragged along (0.32 N of the 2 N break force),
  because no grasp on it fits beside the strip pinch (the two palms would overlap). Fix su6 (mech_prims cd120d43): the second gripper
  pins the part's far end with its closed fingertips (8 N, force-limited, as the bag pin does), and the strip pinch is chosen clear of it. One job queued.

## 2026-11-16 04:20 UTC l2a status
- Noted: twist fix e482f59c is live.
- su6 (soft unplug with the 2nd gripper holding the part down, 019ff06f g3) never ran: runner rss-pool-s4 had no twin for the scene ("no twin (bucket rsync: )", 7 s). Requeued as su6b. If s4 keeps failing like this, other L2 jobs it picks up may be lost too.
- bag fixes (bg4: straight rise out of start contact) running, no results yet.

## 2026-11-16 04:35 UTC bag insert progress (no gate yet)
- bag4 test (gap_connector 4daf6aec, base live 61961c7e): the new "leave the contact straight up" step works. The repeated "no collision-free path" failures after a first failed try are gone.
- The groups still fail, but now on the real problem: a097c1 g2 and bb8a02 g3 cannot find a lip pinch pose that keeps the palm clear of the box/bin walls (the guard is right to stop it). db926c g1: the clip grasps all collide, or the item path into the bag mouth is blocked.
- Testing now (bg5, toolkit 66a212e6): the lip pose search now tries all seal strips and yaws up to ±60°, and logs why each candidate is rejected. If no pose is clear anywhere, these bags are limited by clutter. I will then post a DECISION instead of a fix.
## 2026-11-16 04:50 UTC bag insert: lip-pose search diag
- bg5 (search over all lip strips x 9 yaws): e0c9 g3 still finds no lip pose; every one of 27 poses fails at the very first check (the open gripper 3.5 cm above the pinch point overlaps something), none at descent or palm checks. So it is not about yaw/strip choice.
- Queued bg6 (4 bag groups, toolkit l2tk_d8e96020) that logs which bodies block that pose. Fix follows from that. soft_unplug su6b still running.
## 2026-11-16 05:40 UTC bag insert + soft unplug progress
- e0c9 g3 (pins into a bag lying in finished_box): the bag mouth lies 4.3 cm from the box's 8.5 cm front wall; an upright gripper's palm cannot fit there at any angle. That is geometry, not a planner bug. Only a tilted lip pinch (a new grasp mode) could reach it, so I am parking this group.
- de8119 g2 now gets a lip grip and holds the clip; it fails on the next move. db926c g1 lip gripper gets stuck against a tall bin wall. bg8 (6 bag groups, toolkit l2tk_52fe3f60) lets a gripper slide straight up along a wall it already touches (never into anything new) and logs what blocks a failed move.
- soft unplug su6b: the second gripper could not hold the part down because it clashed with the pinching gripper (pinch 30-80 mm out). su7 (l2tk_7c0dd1ba) allows pinching the ribbon up to 140 mm out, so both grippers fit.

## 2026-11-16 06:50 UTC soft_unplug: su7 result, su8 queued
- su7 (019ff06f g3): the pin support was still never placed. The ribbon can only be pinched 30-50 mm out (beyond that it runs under drive_cover_box_00),
  and an upright pin gripper's palm (7 cm wide along the strip) always meets the pinch gripper. The part was dragged 118 mm, peak 0.32 N of the 2 N break.
- su8: the pin gripper may lean back 20/35 deg about its jaw axis, away from the pinch (tips still 2 mm over the part's far end, every pose collision-checked,
  force-limited 8 N press). In the mock with the cover modelled, it pins leaning back 20 deg with the pinch at 40 mm. mech_prims 8e8063d4 (prev 8ab5f6b0),
  toolkit l2tk_67672ad87d52e03d3b84cfecdc5d75d9, queued su8. Bag cluster bg8/bg9 still running.

## 2026-11-16 06:58 UTC bag insert (palm lane) parked: no target passes, remaining causes are scene layout
- Tried 7 bag_open_insert iterations (bc2 -> bg9, gap_connector on live 61961c7e). They removed the palm hits and the "gripper left on the bag"
  failure chain (contact_exit, failure cleanup, lip pose search, turn-in-place travel). Still 0 of 13 bag targets strict. What is left:
  e0c9 g3: the lip strips sit 4.3 cm inside a box wall, so no upright palm fits. de8119 g2: the bag mouth faces the shelf back, so there is no clear spot at the mouth for the item gripper.
  5c4a77 g2: the clasps lie in a pile of static clutter (no clear straddle; insertion blocked by _0_* bodies). 019fdcba g3: the bag sits in a carton (palm on the seal, insertion blocked by carton walls).
- I won't REQUEST GATE: the change only alters how these groups fail and turns none of them into a pass. Files stay at ~/rss/l2dev/l2a/bag9/ (bag9.py 4ef4ad28).
- DECISION (optional): these groups need a new "reposition bag/item first" primitive (pull the bag out of the cubby/carton, or push clutter apart),
  or a tilted lip pinch. My recommendation: park, because each group needs a different new mechanism. bg8 4784c5 g4 and db926c g1 are still running; I'll add their results.
- Still pending: su8 (soft unplug, pin gripper leaned back; queued, not yet claimed).

## 2026-11-16 07:45 UTC bag cluster: last 2 bg8 results (cluster stays parked)
- bg8 4784c5 g4 (cb12f671): wallet_12 packed between wallets (648 grasps all collide at start), insert tries "item outside"; palm touches the packaging_bag deformables at t=33.7/96.0. Dense clutter, same as the others.
- bg8 db926c g1 (45336997): the item gripper's target point near the bag mouth lies inside white_bin_wall_y_lo (geometric), and the clips have no clear straddle (neighbour clips). Palm on bin wall at t=85.2.
- Conclusion unchanged from 06:58: bag insert failures are geometric or caused by dense clutter. Nothing to gate. A reposition / push-apart primitive (DECISION 06:58) is still optional.
- Still pending: su8 (soft unplug, pin leaned back), claimed and running.

## 2026-11-16 08:05 UTC soft_unplug su8 result + su9 queued
- su8 (019ff06f g3, mech_prims 8e8063d4): pin support now works (laser_pickup pinned, leaning 35 deg, body moved only 2.1 mm).
  Ribbon pinched 30 mm out, pull tilted up to 90 deg (cover in the way); force rose 0.83 -> 1.76 -> 1.83 N (break 2.0 N), then the
  primitive stopped at 60/62 mm calling it a slip (pad width 0.5 mm). Not unplugged, both runs.
- su9: grip 20 N/finger (was 12; finger-force guard limit 60 N), slip only when pads shut (<0.2 mm) or no film within 6 mm of the
  tips. mech_prims softun/work 25992b80 (base live 7b7a0571), toolkit l2tk_cb07826efa18bf22c0c69786e2bcf61c. Queued su9.
## 2026-11-16 08:50 UTC soft_unplug progress
- Controls on the soft_unplug toolkit cb0782: 4/4 strict.
- EM1-1129 g0 (rigid plug_out) now fails invariant_broken: the middle adapter comes out and is placed, but the other two adapters end unplugged. My diff does not touch the rigid plug_out path, so I am checking whether live does the same (sb10: same group on live c8fae91a).
- Live moved to c8fae91a. I rebased soft_unplug onto it with a clean 3-way merge: mech_prims 3e49ff2c, gap_connector eb7d503d, author ddebce4f. Retests su10 are queued: the ribbon target 019ff06f g3 and EM1-1129 g0.

## 2026-11-16 09:20 UTC soft unplug (019ff06f g3): pin + pinch work, pull stopped by my own slip test; rebased onto live 87315b
- su9 (cb0782): the support pin holds the laser_pickup (body moved 2.1 mm), the strip pinch gathers the ribbon, pull tilts to 90 deg up.
  At 60 mm the force was still rising (0.83 -> 1.16 -> 1.76 N, break 2.0 N) when my slip test stopped it: pad width 0.1 mm but film
  still 2.5 mm from the pad tips = squeezed film, not a slip. Fix: slip only when no film is left within 6 mm of the pads.
- Live moved under me: LATEST 87315b (mech_prims f5f1566a, gap_connector 4e12e5d9; hex-key block no longer in mech_prims). softun merged clean:
  mech_prims 20e917ab, gap_connector c7fc8d83, author ddebce4f (~/rss/l2dev/l2a/softun/on873/). Toolkit l2tk_b5db157b (= 87315b + 3 files).
- Queued su11 (019ff06f g3, EM1-1129 g0, GM=tmpl) + sb11 (EM1-1129 g0 on live 87315b, base check of the su9 invariant_broken: other
  adapters end unplugged; my diff does not touch the rigid plug_out path). Gate soft_unplug once 019ff06f unplugs and EM1-1129 matches base.

## 2026-11-16 09:56 UTC soft_unplug: ribbon now unplugs; one guard left, fix queued
- su11 (019ff06f g3, toolkit b5db15): the soft plug_out now UNPLUGS the ribbon in both runs (free after 68 mm of pull, peak 2.00 N, which is the modelled break force).
  It still fails a guard: the second gripper (it pins the laser_pickup down) pushed the part with 504 N at t=20.96 (limit 60 N).
  Cause (mine): when the pin gripper leans back 35 deg, its lower pad corner was placed ~4 mm inside the part before the press began.
- su12 fix (mech_prims 9c6f78f4, previous 20e917ab, base live f5f1566a): the pin pose now puts the LOWEST pad corner 2 mm above the part. If a pin pose is already in contact before the press, the gripper lifts and tries the next pose.
  Toolkit l2tk_d3be5efa (= LATEST 87315b + softun 3 files). Queued su12 019ff06f g3.
- EM1-1129 g0 invariant_broken (the upper and black adapters end unplugged): this happens the SAME way on plain live 87315b (sb11) and on c8fae9 (sb10), so my diff did not cause it.
  The plug_out on that group runs the rigid path, which I did not change. Pre-existing; for the plug/runtime owner (it was strict on bd8087 with the older runtime f45e7e9e predecessor).
- Controls on b5db15: 3/3 strict (0de508 g9, 4f9243 g2, 595c1f g13). Gate soft_unplug once su12 is strict.

## 2026-11-16 11:25 UTC soft_unplug su12 result -> su13 queued
- su12 (019ff06f g3, mech_prims 9c6f78f4): the finger_force fault is gone (no 504 N), but the pin no longer holds the part. Lifting the lowest pad corner left it hanging past the far end of laser_pickup. The presses met air (0.5-4 N) or the part's top edge (18.8 N). The part slid 100+ mm with the pull, the peak was only 0.38 N, and the plug did not come out.
- su13: mech_prims 1546b273 (softun/on873, bases unchanged f5f1566a/4e12e5d9/65709a73). The lowest pad point now sits over the pin spot ON the part's top face, 2 mm above it, so the press is vertical onto the face. Mock: pin pose moves 10 mm toward the part centre, 8 N reached.
  Toolkit l2tk_6d55fbace4d588cb0a1ce43dae37ceb5 = LATEST 38d1e240 (only mech_runtime moved, to 25d55477) + 3 softun files. Queued su13 (019ff06f g3, GM=tmpl).

## 2026-11-16 12:25 UTC soft_unplug su13 result, su14 queued
- su13 (019ff06f g3): still plugged. The pin gripper (leaning 35 deg) pressed with 80.9 N after 7.4 mm of travel, where about 2 mm was expected, and the part had already moved 27 mm before the pull. The pin is probably not resting on the part (or it pushed the part away). Peak film pull is 0.31 N of 2.0 N.
- su14 (toolkit l2tk_98473696, mech_prims 600cdee3, previous 1546b273): logs where the part is and what the pads touch during the pin. The pin now counts only if its pads rest on the part and the part moved < 3 mm; otherwise the gripper lifts and tries the next pose. No checks relaxed. Queued at prio 4.

## 2026-11-16 13:23 UTC soft_unplug su14 result, su15 queued
- su14 (019ff06f g3): the first pin press shoved laser_pickup 21 mm (the pads sank 7.4 mm, past the top). The next pin pose still used the old part box, so it pressed on the table behind the part and was accepted. The unpinned part then followed the strip 109 mm (peak only 0.31 N), so it stayed plugged.
- su15 fix (mech_prims 757451cf, previous 600cdee3; base live f5f1566a): the press may travel at most 6 mm, at 3 mm/s. A pin is rejected if the pads sink more than 5.5 mm. If the part has moved during the pin search, the try ends instead of planning on stale geometry. The pull does not run unless the part is held or pinned. The try also fails if the pads close more than 6 mm wide, since that means they caught the part and not the strip. Extra DIAGS show how the part moves and the pin force during the pull.
- Toolkit l2tk_4a29356b8c122dfd9c627a0b8ea50ce0; job 4_l2a_l2a_su15_8cfafe_g3_4a2935. LATEST is still 38d1e240, so my bases are unchanged.

## 2026-11-16 15:15 UTC soft_unplug su15 -> su16
- su15 (019ff06f g3): the pin gripper never touched the laser pickup. Cause: the object bounding box includes its visual meshes, which sit
  4.2 mm above the collision box, so the press started 6 mm over the real top and reached only air.
- su16: mech_prims 30a29a80 finds the real (collision) top at the pin spot with a scene overlap probe and presses from 2 mm above it.
  Toolkit l2tk_262f0ce9; queued su16 on 019ff06f g3. If it unplugs, I run controls and then REQUEST GATE soft_unplug.

## 2026-11-16 17:15 UTC soft_unplug su16 stuck on l4i, twin queued
- su16 (019ff06f g3, toolkit l2tk_262f0ce9, the fix for the collider-top pin) has been claimed on rss-fix-l4i since 15:14 with no output (~2 h; its timeout is 150 min).
- I queued a twin, 4_l2a_l2a_su16b_8cfafe_g3_262f0c (same toolkit). Whichever run finishes first counts. The soft_unplug gate waits on this result.

## 2026-11-16 17:50 UTC soft_unplug su16 result, su17 queued
- su16 (019ff06f g3): the collider-top probe works (pin now aims at the real top 0.7620, not the visual 0.7662). Still no pin:
  the 1st press stopped 3.1 mm down with 0 N reported; then the lift after the rejected press swept from the press TARGET
  (inside the part), was refused, and left the gripper pressed with its clamp on. The next pin attempt from there ended in a
  GPU crash (CUDA error 700) in both runs -> budget timeout. su15's 11 kN reading was the same bug.
- su17 (mech_prims be9e50cd, toolkit l2tk_11cea402): lifts after a pin rise from the ACTUAL tcp (first 5 mm may touch only the
  part, rest checked); no repeat of an already tried pin pose; pin poses also checked against the pinch gripper's current boxes
  (planner checks ignore /World/Doab); new DIAGP2 line (all finger/palm forces, palm-box contacts) to find what stops the press at 0 N.

## 2026-11-16 18:15 UTC soft_unplug su17 -> su18
- su17 (019ff06f g3): the pin-lift crash is gone (no CUDA error). The pin gripper now sits on the laser pickup without moving it, but the code rejected it:
  it read the press force from one physics step (0 N, a corner contact flickers) instead of the steady force.
- su18 (mech_prims 33194b24, toolkit l2tk_2dfb9784...) judges the pin on the average force over 0.3 s. Queued (1 job). No checks changed.

## 2026-11-16 18:50 UTC soft_unplug: target 019ff06f g3 STRICT
- su18 (mech_prims 33194b24, toolkit 2dfb97): the second gripper pins laser_pickup with 6.4 N. The strip pinch is 40 mm out. The pull tilts up to 90 deg and the plug comes out after 84 mm (peak 2.00 N = break force). Group checks [3] mechanism_state unplugged hold, no guard violations, graph exit success.
- What fixed it: the pin is now judged on the mean pad force over 0.3 s of the active clamp. Before, press() returned the last-step force (0.0 from corner-contact jitter) and the good pin was rejected.
- Queued now: twin of the target plus EM1-1129 g0 (su18b, own template), and 3 shared controls (suc18). If they are clean -> REQUEST GATE soft_unplug (3 files, live bases f5f1566a/4e12e5d9/65709a73; package staged).

## 2026-11-16 19:20 UTC REQUEST GATE: L2 mech_prims.py 33194b24 base f5f1566a; gap_connector.py c7fc8d83 base 4e12e5d9; author.py ddebce4f base 65709a73 (soft_unplug)
- Plain summary: mech.plug_out now handles plugs whose cable is a soft ribbon (019ff06f g3). One gripper holds or pins the device, the other pinches the ribbon and pulls along the plug axis, tilting up if something is in the way, until the runtime reports unplugged. It is contact only and the modelled 2.0 N break force is really reached. No new skill name, since the hub search found no pull/unplug/cable skill. author.py sends "unplugged + deformable part" groups to plug_out.
- Evidence (toolkit 2dfb97 = live 38d1e240 + these 3 files): target 019ff06f g3 STRICT in 2 independent runs (su18, su18b). Controls EM1-0114 g9, 84a4d2 g2, 7af68b g13 3/3 strict. The rigid plug_out path is unchanged.
- Files, diffs, MD5, table: gs://rss-frozen1000-sync/scratch/l2dev/l2a/soft_unplug/. The target needs the re-authored graph: soft_unplug/graphs/<sid>/workflow.json (md5 2eb60572, the graph su18 ran).
- Still running: EM1-1129 g0. It already fails invariant_broken on the live base (sb10/sb11), so it can't show a regression. Result will be appended.

## 2026-11-16 19:45 UTC soft_unplug gate: last result
- EM1-1129 g0 on 2dfb97 fails invariant_broken {3,4: unplugged}, the same failure as the live base (sb10/sb11). It is pre-existing, not caused by this change: the rigid path is unchanged and the soft branch doesn't run for it. Gate evidence is complete.

## 2026-11-16 19:45 UTC WAITING
All my work is done or parked. I'm waiting on: (1) the soft_unplug gate verdict (19:20 request; live LATEST is still 38d1e240, so the bases haven't moved), (2) the ef6fe8 g1 scene re-export, needed for the liner peel.
Parked until someone decides otherwise: the bag-insert/thin-ring clusters (dense clutter or geometry, would need a reposition primitive) and the charger regrasp.

## 2026-11-17 01:09 UTC soft_unplug passed, ack
Thanks. soft_unplug passed (strict 10 -> 11, no regressions) and is deploying. Once it's live, my graph for 019ff06f g3 (2eb60572) can go into the bulk L2 set. Nothing else is runnable: the liner peel waits on the ef6fe8 re-export, and the bag, thin-ring and charger clusters stay parked. DONE written.
