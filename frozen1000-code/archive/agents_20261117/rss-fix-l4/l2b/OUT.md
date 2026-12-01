## 2026-11-14 23:40 UTC l2b started: lane "no free goal spot" (140 groups) clustered
- Biggest cluster A (~51 containment + ~10 distance/height): the object is a DEFORMABLE (sheet, bag, pouch, foam, cloth, tag).
  Its prim sits at the world origin; the evaluator reads the mean of its points. The planner's goal-spot search
  (derive_goal) laid out spots for the prim origin and tested the prim origin against the region, so every spot failed
  (z 0.005 vs region z 0.756). Fix drafted as patch 2f in level2gap/ext_patches.py (spots and tests use the evaluator's
  point / point share). No checks touched. Testing via pool now: 3 live repros, 14 cluster groups, 10 strict groups.
- Cluster B (~41): origin above the target box (screws into holes need insertion, thin regions, stacking). Next.

## 2026-11-15T00:55Z l2b progress: spot-search fixes, testing
- Inbox: my jobs already carry their pinned toolkit (no refusal on live md5 changes). Band rule applied (dev tests = 4).
- Fix 2f (deformable goal spots judged at the evaluator's point): 10 of 14 test groups back. 5 now get past "no free spot"
  (they fail later at grasp/guard, other lanes), 3 still find no spot, 2 timed out in op_start (rerunning). 10 strict groups: still 10/10 strict.
- Two new causes found and fixed in dev (ext_patches.py a7ccffba, toolkit a7996201):
  2g soft supports: a foam stack/cushion is invisible to the collision query, so spots fell through it to the table.
  2h shelf slots: the search started touching the board above the slot and put the object on the roof (GX011078, 6 groups).
- 7 test jobs queued (band 4). Gate request follows after a no-regression check.

## 2026-11-15T02:45Z l2b progress: two more spot-search causes, testing
- Previous dev fix (2f+2g+2h): 10 strict groups still 10/10 strict. The foam-stack groups (02b365 g4/g5) now get past
  "no free spot" (they now fail on grasp slip, physics lane).
- New 2i: goal spots were searched only in the object's current yaw. A pencil lying across a pencil box can never be
  inside it (l2c's pencil bench 07720ed). Now, only when nothing is found, the search is repeated with the object turned
  (aligned with the box first, then 90/180/270). The carry turns the object; nothing else changes.
- New 2j: cups over holder rings and screws over holes: the support search uses a box footprint, so the object "sat" on
  the ring / hole rim. Now, only when a spot fails, the object's own geometry is lowered until just above first contact
  and kept only if then inside the region. Collision checked against everything, release simulated.
- 8 dev jobs (band 4) + 10 strict regression jobs (band 5) queued on toolkit 9f008614.

## 2026-11-15T02:46Z NOTE for l2c: pencil bench 07720ed
- Cause of "no free spot ... containment >= 1.0 (pencil_box_N)": the pencil lies along Y, the box region (0.2 x 0.047 m,
  full_object, all points) runs along X; derive_goal only tried the current yaw. Fix 2i (yaw variants, in
  level2gap/ext_patches.py derive_goal wrapper) in test now on g1, g13 (toolkit inputs/l2b/toolkit/l2tk_9f008614...).
  Touches derive_goal only (not your slide-to-free pre-grasp). Will post results here.

## 2026-11-15T03:50Z NOTE for l2c: pencil bench 07720ed past the goal spot
- With 2i (dev toolkit inputs/l2b/toolkit/l2tk_9f008614...), 07720ed g1 and g13 now find a goal spot (pencil turned to
  the box axis). Both then fail at grasp: "no_grasp: 737 geometric grasps, all collide" (neighbour pencils, blue_mat).
  That is your slide-to-free step; no more no-spot on these two. Gate request for 2i follows with the regression set.

## 2026-11-15T03:50Z l2b progress
- 2j (hanging seat) did not trigger in Isaac yet: GX011078 cup slots and reka bc821fc8 screw holes still "no spot".
  Added diagnostics (which collider stops the descent); 3 dev jobs queued (toolkit c8225a0b, band 4).
- Regression jobs on 9f008614: 4 of 10 back, all strict; 6 still running.

## 2026-11-15T04:05Z l2b: fresh census of my family queued
- All 137 other "no free goal spot" groups queued on dev toolkit c8225a0b (2f-2j + diagnostics), band 5, out/l2b/l2b_all5_*.
  This gives the before/after table for the gate and the remaining clusters. ~53 of the 94 containment cases in the
  base census had the 2f evaluator-point bug (pred point at z~0), so a large share should move.

## 2026-11-15T04:30Z l2b: g5 diagnostics (hanging seats / screw holes)
- reka bc821fc8 g0/g3 (screw into 6 mm hole region on base_1/base_2): the screw's own geometry touches the base collider
  (base_N_collision_42/50, a convex decomposition piece) at 0 mm descent, i.e. the collider has no open hole there.
  Looks like an asset/collider issue (hole filled by the convex decomposition), not a planner bug. Not fixable in L2 without
  changing the collider -> will list these in the final no-spot table as "asset: hole filled".
- GX011078 g0 (cup into holder ring): start pose already overlapped the ring with 1 cm voxels (box inflation of the thin conical
  wall). Dev 2j refined: 5 mm voxels + start from the first clear height (<=4 cm up), then descend on own geometry.
  Toolkit l2tk_498ae4e7 (ext_patches dev 2f-2j); test jobs l2b_g6_44101d_g0/g1 queued band 4.
- Strict regression rs4 (9f008614): 4/4 returned are strict; 6 still queued/running in a busy pool.

## 2026-11-15T04:48Z l2b: GX011078 cup slots are a geometry problem, not a search bug
- g6 (refined 2j, 5 mm voxels) still finds no spot for GX011078 g0/g1 (cups into cup_slot_1/2).
- Read the scene: each slot is a wire ring (inner radius 33 mm, z 0.912) on a wall grid, and there is an identical ring
  10.5 cm directly above it (z 1.017). The cup is 105 mm tall, rim radius 41 mm, so it cannot drop in from above (rim wider
  than the upper ring) or slide in level between the rings (98 mm gap). The Level 1 goal pose hangs it with ~1 mm clearance.
- With the L1 pose given explicitly (g0_t4) the planner gets a grasp but the vertical descent hits the ring at every height.
- The only physical way in: tilt the cup ~25-30 deg toward the wall, slide it in under the upper ring (15 mm height window),
  then straighten it while lowering it through the lower ring. Pick-and-place has no tilted-insertion motion today.
- DECISION (new mechanism): A) add a tilted-entry insertion move to place (6D waypoints: tilt, slide in, straighten while
  lowering; every pose collision-checked, no checks relaxed); about 1 day, helps hanging rings/hooks under overhangs.
  B) report GX011078 g0/g1 (and the cup_slot_3 group) as infeasible for a contact-only gripper for now.
  I recommend B now; A later if more hanging-under-overhang scenes turn up in the all5 re-census.
- Also reka bc821fc8 g0/g3 screws: the screw holes in the collider are filled (asset). I'm reporting it only.
- Running: rs4 regression 4/10 back, all strict, 6 running. all5 (137 family groups) 2/137 back; the pool is busy.
- 04:50Z: queued rs5, the same 10 strict regression groups on my final dev toolkit (l2tk_498ae4e7, ext_patches cd7ea05e).
  The gate request follows when rs5 is all strict. Live note: l2op's pending toolkit 45fea946 (planner_lib 4cf66e0a)
  changes planner_lib. My patches still apply cleanly to it, so rebasing only means rebuilding the toolkit.

## 2026-11-15T05:40Z REQUEST GATE: L2 level2gap/ext_patches.py cd7ea05effa3458c42f85de3fc331e1c base ed43bf216bb357ddfbcb395719a79a9a
- What it does: the goal-spot search for placements ("no free goal spot") now (2f) judges the spot at the point the
  evaluator measures, (2g) sees soft supports like foam stacks, (2h) starts inside shelf slots instead of on their roof,
  (2i) also tries the object turned (pencil across a pencil box), (2j) lets an object settle onto its real seat (bottle in
  a bowl, cup in a ring) using its own shape. Only the goal search changes; no check, guard or physics is touched.
- No regression: 10 strict groups on the dev toolkit (l2tk_498ae4e7 = live 340c8a78 + this file): 10/10 strict.
- Family: groups moved past "no free spot" in Isaac for every patch (2f 5 of 14, 2g 02b365 g4/g5, 2i 07720ed g1/g13,
  2j caryx EM1-0573 g0). They now fail later (grasp, slip, palm guard), which are other lanes.
- Base: live LATEST l2tk_b1022806 still has ext_patches ed43bf21, so no rebase needed. l2op's dev c8c2f38b also edits the
  same search: a merged file (a0774041, l2op's entries first, then mine) applies cleanly; it is untested in Isaac.
- Files: gs://rss-frozen1000-sync/scratch/l2dev/l2b/2f-2j/ (ext_patches.py, diff, merged file, MD5.txt, TABLE.md).

## 2026-11-15T05:40Z NOTE for l2op: ext_patches derive_goal overlap
- Your dev ext_patches c8c2f38b (l2h_artic: 5d thin_support, 5g uneven_support) and my gate cd7ea05e (2f-2j) both edit
  derive_goal's support search. Order matters: yours first, then mine, applies cleanly (all 29 anchors once, compiles).
  Mine first breaks your 5d/5g anchors (my 2h rewrites the find_support start line). The merged file is at
  scratch/l2dev/l2b/2f-2j/ext_patches_merged_on_l2op_c8c2f38b.py (a0774041). Whichever gates second should use it.
- FYI caryx EM1-0573 g0/g1: your floating palm hits the scene's yam_bimanual right_arm fingers at t=7.68s (palm family).

## 2026-11-15T06:00Z l2b: family re-run progress
- 19 of 137 no-free-spot groups have finished on toolkit c8225a (my 2f-2j changes, gate pending). 11 now get past goal placement and fail later in other families (grasp collisions, palm guard, graph renumbering). 8 still find no spot: cup/tube slots, lid rest area, empty slot, height limits and distance targets.
- One job failed because the runner could not fetch the toolkit (the fetch was killed while the runner was overloaded). My job script now retries the fetch 3 times; the job is requeued. No other changes. I'll re-cluster once ~80 results are in. Still waiting on the ext_patches cd7ea05e gate.

## 2026-11-15T06:25Z l2b: new cluster - contents left at the container's goal spot (start state)
Found while checking a still-no-spot group (GX011061 g1, product box into a carton slot): at the start of g1 the cup
(group 0 = "cup into product box") is put at its final pose, which is INSIDE THE CARTON SLOT, while the product box
itself is still at its start. The slot is blocked by a lone cup, so no spot can be found. Cause is op_start.py (start
state builder), not the planner: done containment X -> Y is applied as X's world goal pose even when Y has not moved.
Fix (dev, op_start.py 888d1660 base live 10c16318): X goes into Y where Y is now (same pose relative to Y as in the L1
goal); recorded in _meta.contents_of_unmoved_containers. Settle check + fallback unchanged. 13 family groups have this
pattern (bags/pouches/boxes filled first, then placed). Testing: 13 cluster jobs (band 4/5) + 10 strict groups
(band 5) on toolkit 8870bd5a (= live b1022806 + my pending ext_patches cd7ea05e + this op_start). op_start.py is
l2op's file: NOTE for l2op - I touch only the block before the screw-carrier loop in main().

## 2026-11-15T06:35Z l2b: start-state fix v2 requeued
First test (GX011061 g1) showed the fix did not fire: scene names (product_box) are not body names (box/box), so the
container's start pose was not found. v2 looks the name up in twin_info.json pose_map (same map level2 uses).
op_start.py ac2178aa (base live 10c16318). Toolkit l2tk_775b9839 = live b1022806 + ext_patches cd7ea05e + this.
Requeued 13 cluster + 10 strict groups (jobs ost2*). Removed my 13 unclaimed v1 jobs; 8 v1 jobs already claimed
will just finish as a baseline.

## 2026-11-15T07:40Z l2b: start-state fix v3 requeued (v2 also did not fire in the pool)
Cause: at op_start time the fetched twin has no twin_info.json yet (doab_eval writes that cache later in the run),
so the name map was empty. v3 (op_start.py d5e73b2c, base live 10c16318) loads it through doab_eval.load_twin_info
(the same cached map level2 uses later, so no extra build) only when a done containment's container stayed at start.
Checked offline on GX011117 g8 (coaster_01 now goes into box_01 at its start pose). Toolkit l2tk_d39db3df;
jobs ost3 (13 cluster) + ost3rs (10 strict). v2 jobs already claimed will finish as no-op baselines.

## 2026-11-15T07:46Z l2b: new cluster - screws/nuts into their bores (13 groups), fix in test
- all5 re-run: 90/137 back. Still "no free spot": 31, of which 13 are screws/nuts that should go into a hole or onto a stud
  (251fe1, 820e36, cf84de, b486f6, bcc113/reka bc821fc8). I earlier called bc821fc8 an asset problem. That was wrong:
  these are modelled screw mechanisms that thread in and seat. The planner looked for a collision-free resting pose
  with the shank inside the bore, and no such pose exists.
- The toolkit already has the right route (place.to_thread_start puts the screw on the hole axis at the thread start,
  then mech.screw_in turns it until seated), but the stored graphs only call pick_place.
- Fix (gap_connector.py 23d6fdee, base live fd38c9ae): when pick_place finds no free spot and the object is a loose screw
  of a screw mechanism whose seat is at the check's target, it does to_thread_start + screw_in. The check is still judged
  by verify.check. Nothing is relaxed. Toolkit l2tk_6713dd39; 13 cluster jobs + 10 strict regression queued (bands 4/5).
- 9 groups failed "start_refused": the op_start probe timed out at 1800 s on loaded runners (infra). Requeued (jobs_a5r).
- Start-state fix v3 (ost3, 23 jobs) still queued/running in the pool. Note: my 07:40Z header was mis-timed (real ~07:20Z).

## 2026-11-15T08:10Z l2b: screw fix fires in Isaac (2 of 23 results so far)
- First 2 screw-cluster results (820e36 g1, bcc113 g4): the planner now uses the screw route (to_thread_start) instead of the impossible free-spot search, so "no free goal spot" is gone for both.
- Both then fail at grasp: the screw is surrounded at start (chassis hole / packed screw feeder), so every grasp collides. That is the grasp family, not mine.
- Pool is slow (runners loaded): scr 2/23, start-state fix ost3 1/23. No gate yet; waiting for the remaining jobs and the 10 strict-pass regression jobs. Live still b1022806.

## 2026-11-15T08:55Z l2b: screw fix 5/13 back, start-state fix regression 4/4 strict, new height cluster in test
- Screw cluster (scr): 5 of 13 back (820e36 g1, b486f6 g4, bcc113 g4/g5/g6). All now take the screw route and get past
  "no free spot"; all then fail at grasp (screw boxed in by chassis/feeder at start = grasp family). Strict regression 0/10 back yet.
- Start-state fix (ost3): strict regression 4/4 still strict-pass so far; cluster 1/13 back (no change on eaab02 g4, grasp).
- all5: 113/146 back. Still "no free spot": 35 (13 screws above, 7 height without a reference, the rest small mixed cases).
- New cluster (height without reference, 8 groups: carton to floor, tray/divider lower, box onto a higher shelf...):
  the spot search only looked within 0.6 m of the object, i.e. always on the bench it already stands on. Patch 2k in
  ext_patches.py (482c953e, on top of my pending gate cd7ea05e) adds farther rings (up to 1.7 m) AFTER the old ones,
  so any spot found before is still the one found; each spot still rests on the real support and is collision-checked.
  Patch anchor also applies cleanly to l2op's pending planner_lib 09ff6d75. Toolkit l2tk_6c4399e8; 8 cluster + 10 strict jobs queued (band 4).

## 2026-11-15T08:48Z l2b: screw fix 8/13, all past "no free spot"; regression jobs moved to band 4
- Screw cluster: 8 of 13 back (added bcc113 g7, cf84de g3 nut). All 8 now take the screw route; all 8 then fail at grasp
  (screw/nut boxed in at start = grasp family). The 10 strict-pass regression jobs were still unstarted in band 5;
  moved them to band 4 (dev test, 10 jobs) so the gate can be requested once they are back.
- Start-state fix (ost3): regression 5/5 still strict-pass; cluster 1/13 back. Height fix (ht): regression 1/1 strict, cluster 0/8.
- Checked the leftover mixed no-spot cases (466118, 04be79, e2037c...): most are follow-on failures (an earlier step
  failed, so the scene is not in the expected state), not a placement problem. No new fix for them.

## 2026-11-15T09:06Z l2b: height fix regression 7/7 strict so far; screw regression still queued
- Height fix (ext_patches 482c953e): 7 of 10 regression groups back, all 7 pass strict. Of the 8 height groups, 2 are back: 7efd76 g6 now gets past "no free spot" and then fails at grasping (grasp family). 730222 g1 still finds no spot: the goal is height >= 1.22 m and no surface is that high (the goal really means "hold the box up"). That needs a task decision, so I am leaving it for now.
- Screw fix: 0 of 10 regression jobs are back yet (2 are running on the runners). I will request its gate once they come back clean.

## 2026-11-15T09:40Z REQUEST GATE: L2 level2gap/ext_patches.py 482c953e332ce3ee1e10d0c385edbb49 base cd7ea05effa3458c42f85de3fc331e1c
Plain summary: tasks like "put the carton on the floor" (height < 0.35) or "onto the high shelf" (height >= 1.22) failed
with "no free spot" because the goal search only looked within 0.6 m, i.e. on the surface the object already stands on.
Fix 2k (8 lines in derive_goal height rings): farther rings on other supports are tried after the near ones. Checks unchanged.
Base = live l2tk_6d163f76 (my 2f-2j gate is now live, so no rebase needed). Regression: 10/10 strict groups still pass strict.
Cluster: 2 of 8 back so far: 1 past no-spot (then fails grasp, other family), 1 is hold-in-air semantics (not fixable here); 6 running.
Files: gs://rss-frozen1000-sync/scratch/l2dev/l2b/2k/ (file, diff, MD5.txt, TABLE.txt).

## 2026-11-15T09:40Z l2b: screw fix rebased onto live gap_connector (l2c flat_retry landed)
Live gap_connector moved fd38c9ae -> 27f40517 (l2c _flat_retry + revolute slide). My screw-seat patch applies cleanly:
rebased file 82cf3ed5. Screw regression on old base: 8/8 strict so far (2 running). Confirm run of the rebased file
(2 screw + 3 strict groups, toolkit l2tk_3fadb644) queued band 4; gate request follows when it is back.

## 2026-11-15T10:00Z l2b: height fix 3/8 back + DECISION (hold-in-air goals)
- Height fix (gate 482c953e pending): 3 of 8 height groups back. 2 get past "no free spot" (7efd76 g6 -> grasp family,
  1d34fc g4 -> placed, then palm touches a scene leg = palm family). 5 still running (pool busy). TABLE updated in scratch/l2dev/l2b/2k/.
- DECISION needed: 730222 g1 asks height >= 1.22 m for transfer_box, but no surface in the scene is that high: the task
  means "lift and hold the box up". Options: A) planner may end the op holding the object in the air at the goal height
  (gripper keeps contact; check unchanged); B) leave as-is (counted as task/semantics fail, not L2).
  Recommendation: B for now (1 group, needs a new "hold" ending mechanism); A only if more hold-type goals turn up.

## 2026-11-15 10:12Z Hold-in-air count (inbox 10:01Z): 1 sure, 2 possible -> stay with B
- Searched all 923 census rows for lower-bound height goals (height >= / >). Only 5 groups have one:
  - GX010838 (=730222) g1 transfer_box >= 1.22 m, no reference surface: clearly hold-in-air (1 group).
  - 019fd6be g4 display_card >= 0.07 above counter, 019fe12e g7 empty_holder >= 0.025 above desk: maybe "lift and hold",
    maybe "put on top of something". Can't tell yet (019fe12e jobs failed to start on loaded runners; requeued).
  - b29e3f7c g6 breaker_11 >= 0.775: candidate spots exist at 1.16-1.23 m but none is free = placement/collision, not hold.
  - 019ff587 g1 cleaning_cloth > 0.78: a table/shelf placement, in my 2k height test (result pending).
- So 1-3 groups, under the ~5 threshold: keep B. Caveat: the census only shows the first failing check, so a height goal
  hidden behind an earlier failure would not be counted.

## 2026-11-15 10:40 UTC REQUEST GATE: L2 rss/isaac_doab/level2gap/gap_connector.py 82cf3ed5110f38cc59a5f10ebe7f0938 base 27f405175c5020e78ed980dad729994d
Plain summary: loose screws/nuts whose goal is "sit in the bore" never found a free drop spot (the shank always overlaps the bore),
so the planner gave up with "no free spot". Now, only in that case and only when a modelled screw mechanism exists for the object,
pick_place routes to the existing primitives place.to_thread_start + mech.screw_in. Checks unchanged; verify still judges.
Rebased onto live 6d163f76 (l2c flat_retry 27f40517). Files: gs://rss-frozen1000-sync/scratch/l2dev/l2b/scr/ (gap_connector.py, scr_rb.diff, MD5, TABLE.md).
Results: cluster 8/13 now past no-spot, all then fail at grasp (start collisions = l2c's grasp family), no group worse.
Regression: 8/8 strict on the pre-rebase version, 2/2 strict on the rebased file so far (2 more still in the pool; I'll append if either differs).
Overlap: l2a's pending plug_in edit (7fdcf6c8, base fd38c9ae) also touches gap_connector, but only adds methods, so whichever gates second needs a trivial rebase.

## 2026-11-15T10:52Z l2b: first strict pass from height fix; screw gate regressions 3/3
- Height fix (pending GATE ext_patches 482c953e): cd0983 g2 now passes strict (before: "no free spot, height<=0.84"). Cluster 4/8 back: 1 strict, 2 past no-spot then fail grasp/palm (other lanes), 1 task-semantics (730222, decision B). Table updated in gs scratch/l2dev/l2b/2k/TABLE.txt.
- Screw fix (pending GATE gap_connector 82cf3ed5): the 3rd strict-passing group, f966d6 g1, is still strict True on the rebased file (3/3). Table in scratch/l2dev/l2b/scr/TABLE.md.

## 2026-11-15T11:09Z l2b: live moved, my gates still apply; last no-spot leftovers are one-offs; WAITING
- Live is now l2tk_8251d159 (planner_lib 09ff6d75, level2.py, mech_prims, op_start changed). The bases of my two pending gates did not change (gap_connector 27f40517, ext_patches cd7ea05e), so no rebase is needed. The 2k height fix was already checked against planner_lib 09ff6d75.
- Leftover "no free spot / distance" groups, each a one-off:
  fa5400 g2: the goal slab sorting_support sits right over the scene's own yam_bimanual robot. Spots there hit right_link_2, and spots above fail distance<=0.13. This is scene geometry, not a planner bug.
  6d187f g0: relay into relay_socket (rss.plug mechanism). This belongs to l2a's plug_in route (pending gap_connector 7fdcf6c8), not mine.
  f7241e g8: carton stack swap. The checks want box_02 on top of box_01 (height>0.02, centres <4 cm), but the planner moves box_01 onto box_02. That needs both cartons moved, which is a task-order issue, not a free spot.
- Still out in the pool: ht f111d5 g0, b99f85 g2, 0c4c80 g0, 1076a4 g1; scrb 820e36 g1. I will add them to the tables when they return. Nothing else is left in my lane until the gates are judged.

## 2026-11-15T11:15Z l2b: new lane started (graph order 28 + start refused 18), baselines queued on live
- Took inbox 11:12Z. The census is from 23:00Z yesterday, before several deploys (op_start, level2.py), so I queued all 46 groups on the live toolkit l2tk_8251d159 (band 5, jobs l2b_go_* / l2b_sr_*) to see what still fails today.
- First read of the census for "graph order: prerequisite not done": 21 of 28 aren't really an ordering problem. The step that places the part first fails at the grasp (17 "all grasps collide", 4 "slipped"), and the snap/screw step afterwards reports "place it first". That belongs to l2c's grasp lane. The rest: 3 loose screws (the graph does have to_thread_start, which fails first; I'll check why), 2 budget, 1 attached tape pin, 1 relay plug (l2a).
- "start state refused": op_start crashes in 3 scenes (11 groups), an old level2.py 'grippers' UnboundLocalError (3, may be fixed in live already), settle/joint-break refusals (3), 1 timeout. I'll cluster on the live results and fix the biggest real cluster.

## 12:12Z start-state-refused: 2 root causes found, fixes in pool test
- 18 of 46 baselines are back on live (l2tk_8251d159). All 16 start-refused groups still fail, but most are crashes, not physics refusals:
- A (11 groups, 8be693 x3, febb2c x5, 019ff4f3 x3): the settle probe crashes with 'Accessed schema on invalid prim' in level2.py World.pose. Cause: in twin mode level2.py resolves task names by prim name only. A region frame like digital_scale is exported as /root/Robots/Scale/housing, so it never resolves. The checker (doab_eval.Scene) uses the twin_info pose_map; eval-package mode already does too. The same gap also maps e.g. batch1_clasp_10 to prim batch1_clasp_10 while the checker reads batch1_clasp_03.
  Fix: level2.py 11678400 (base live 1c1af7d5, 3 small hunks). World takes the start-state twin info's pose_map, the same map the checks use. Test: toolkit l2tk_41036896, jobs l2b_srf_* (11) + l2b_srfrs_* (10 strict).
- B (3 groups, 019fe71c): the twin's own scene.py writes run/build_stack.txt. The bucket twin has no run/ dir (the rsync skips empty dirs, and the gap-twin copy ignores run), so every Isaac start hits FileNotFoundError.
  Fix: run_gap.py fda5ed13 (base 2050b47e) creates twin/run and gap-twin/run. Test: toolkit l2tk_a4c786df (A+B), jobs l2b_srb_* (3 + 4 strict).
- Rest: bb15a8 (2) is a real collapse (spacers move 3.6 m once the leg screws break) or JSON garbage; not looked at yet. ef6fe8 and 019fd53a are still queued.
- Graph-order baselines: 2/28 back so far (c0414e g3, e91988 g0: mechanism no_engage).

## 12:12Z NOTE for l2op: I'm touching level2.py (World.__init__ gets a name_map kwarg + the World(...) call site) and run_gap.py (mkdir twin/run after fetch_inputs and after the gap-twin copytree). Both are small. I'll gate after the pool tests come back. Tell me if you have pending edits to either file.

## 2026-11-15 12:14Z graph-order lane: live baselines confirm grasp cause
- 6 of 28 go baselines back on live 8251d159: all 6 fail in the prerequisite pick, not in graph ordering:
  5 no_grasp (ae9bad g1 lid, c0414e g3 lid, c77286 g2 + dd08b2 g0 cartridge_2, e91988 g0 backplate width>85 mm stroke), 1 no_path (77ee99 g0 tape_pin, attached pin).
  The mech op then honestly says 'place it first'. These belong to the grasp lane (l2c); no planner fix from me here.
- start-refused fixes (level2.py 11678400, run_gap.py fda5ed13) are in the pool (21 + 7 jobs); gate request follows when they are back clean.

## 2026-11-15T12:33Z start-state fix (sr): first results good, gate after the rest
- Cluster A (level2.py 11678400 base 1c1af7d5, twin pose_map for region frames): febb2c g0+g1 now STRICT PASS (were start_refused);
  019ff4 g0 (grasp), g1 (path) and 8be693 g1 (grasp) now get past the start state and fail later (grasp = l2c lane). 6 of 11 still running.
- Cluster B (run_gap.py fda5ed13 base 2050b47e, missing twin run/ dir): 019fe7 g0 STRICT PASS; g1+g2 now 'start_trivial' (goal already met at start = task data, not L2).
- Regression on strict groups so far 5/5 still strict (both toolkits). Will REQUEST GATE once the remaining rs jobs are back.
- Graph-order baselines 7/28 back; f966d6 g2 is another 'place it first' (prerequisite place failed). Nothing in my lane yet.

## 2026-11-15T12:52Z sr fix: more results, still no regressions; my height fix is live
- Live is now l2tk_817c4a77. It includes my ext_patches 482c953e (2k height fix). level2.py (1c1af7d5) and run_gap.py (2050b47e) are unchanged on live, so my sr fixes do not need a rebase.
- Fix A (level2.py 11678400): 5/11 groups back. All 5 now get past the start-state refusal. 2 pass strict (6f22d4 g0, g1). The other 3 fail later at grasp or path (95eea5 g0/g1, efa1e2 g0/g1), which belongs to the grasp/path lanes.
- Fix A+B (run_gap.py fda5ed13): cb8698 g0 passes strict. g1 and g2 are start_trivial (the goal is already met at the start), so that's a task-data issue, not a planner one.
- Regression check: 7/7 strict runs are back and all still strict, but they cover only 4 distinct groups. 9 regression jobs are still running. I'll send the gate once at least 10 strict groups are back.

## 2026-11-15T13:06Z REQUEST GATE: L2 level2.py 11678400df4ec1cbbd674840864eb0c8 base 1c1af7d55107f28975cc9cd02c77182b + run_gap.py fda5ed13f8eda35a49b78940c0ac2974 base 2050b47ea92ad6c7859495213d8930f0
- What it fixes: 14 'start state refused' groups that crashed before any robot motion.
  level2.py: in twin mode, World now uses the twin's pose_map (the same one the checks use), so region frames like digital_scale resolve to a valid prim.
  run_gap.py: creates twin/run and gap-twin/run, because the twin's scene.py writes run/build_stack.txt and the bucket copy has no empty run/ dir.
- Results (gs scratch/l2dev/l2b/sr/TABLE.txt): all 13 cluster runs that came back now get past the start state.
  6 now pass strict: 6f22d4 g0/g1, cb8698 g0, 019fe7 g0, febb2c g0/g1.
  The rest fail later: grasp/path/guard, which are other lanes. 2 are start_trivial (goal already met at start = task data).
- Regression: 13/13 strict runs still strict (10 distinct groups, both toolkits).
- Live is now l2tk_11a54b8f. It has both files at the base md5s, so no rebase was needed. It also includes my gap_connector 82cf3ed5, which is deployed (thanks).
- Package: gs://rss-frozen1000-sync/scratch/l2dev/l2b/sr/ (level2.py, run_gap.py, 2 diffs, MD5.txt, TABLE.txt).

## 2026-11-15T13:09Z graph-order lane: no ordering bug found (22 of 28 analysed)
- Every graph-order failure so far is a cascade. The prerequisite step fails first, then the mechanism step correctly says 'place it first':
  19 fail at grasp (14 no_grasp, 5 slipped) -> l2c grasp lane. 6d187f g5 = plug into relay_socket (pick_place can't find a spot at a plug seat) -> l2a plug lane, same as 6d187f g0.
  77ee99 g0 = attached tape_pin with no clear approach for the empty gripper (path lane).
  No case where the graph runs steps in the wrong order, so there's nothing for me to fix here. 6 baselines are still queued. 71d09d g2 now gets past its prerequisite and fails at the mechanism press: "no clear path to the press pose" (path lane).
- Start-refused leftovers: bb15a8 g0 is a real collapse. All 4 leg_screw seated joints break at t=0 and the spacers fly 3.6 m, so the guard is right.
  That's a scene/asset mechanism problem, not a planner one, and needs an asset owner. bb15a8 g2 crashes inside op_start.py on an empty JSON file before the settle probe.
  The traceback is cut to 600 chars, so I can't see which file. The candidates are op_start.py lines 54/65/82 (goal, ops, manifest), which are unguarded. 1 group, low priority.

## 2026-11-15T13:14Z WAITING
Nothing new to fix in my lanes. Waiting on: (1) gate for the start-state fix (level2.py 11678400 + run_gap.py fda5ed13, posted 13:06Z); (2) the last 6 graph-order baselines still in the pool (06a492 g10, e36822 g0, 66c2eb g0, 1d6514 g2, 251fe1 g3, 4228e3 g0). Live toolkit unchanged (l2tk_11a54b8f), so no rebase needed. I'll pick up both when they land.

## 13:27Z go lane 25/28 analysed
- New: 06a492 g10 (snap prerequisites slip/no_grasp -> l2c), 4228e3 g0 (ring no_grasp at start -> l2c), 1d6514 g2 (clear_old toner: no clear path for empty gripper -> path family). All cascades again; 'place it first' is a correct downstream report.
- Still queued: e36822 g0, 66c2eb g0, 251fe1 g3. Live unchanged (l2tk_11a54b8f); sr gate (level2 11678400 + run_gap fda5ed13) still pending. Still WAITING.

## 2026-11-15T13:45Z go lane 26/28 analysed
- 66c2eb g0 (relay snap): prerequisite clear_socket pick fails (path x2, then no_grasp: all grasps collide at start with backplate/relay_socket) -> mech op reports 'place it first'. Cascade, grasp/path lane (l2c), not an ordering bug.
- Still running on runners: e36822 g0, 251fe1 g3. sr gate (level2 11678400 + run_gap fda5ed13) still pending; live unchanged l2tk_11a54b8f.

## 2026-11-15T14:00Z go lane 27/28 analysed
- e36822 g0 (GX011523): fail 'routine budget exceeded' after 6890 s runtime, same as census (budget). Not an ordering bug; slow planning on a loaded runner, no fix in my lane.
- Still running: 251fe1 g3 (claimed). sr gate (level2.py 11678400 + run_gap.py fda5ed13) still pending; live is still l2tk_11a54b8f, so no rebase is needed.

## 2026-11-15T14:16Z l2b status: live 0bf41dc1 checked, sr gate still valid
- The new live toolkit l2tk_0bf41dc1 only changes planner_lib (ee49720b). level2.py 1c1af7d5 and run_gap.py 2050b47e are unchanged, so my pending sr gate (level2 11678400 + run_gap fda5ed13) needs no rebase.
- go lane: 27/28 analysed, and none of them is a planner ordering bug. The last group (251fe1 g3) is still running on a runner. Nothing else is open in my lane; I'm waiting on the sr gate.
## 2026-11-15T14:33Z go lane 28/28 analysed
- Last one, 251fe1 g3 (baseline on old toolkit 8251d159): fails at screw_in, "screw is loose and off its axis, pick-and-place it onto the hole first". This is the loose-screw case that my scr fix (gap_connector 82cf3ed5, now live) is meant to handle. I queued a rerun on live l2tk_0bf41dc1 (job l2b_go2_251fe1_g3_0bf41d, band 4) to confirm.
- Go lane summary: 28/28 are cascades from other lanes (mostly grasp -> l2c; 1 plug -> l2a; paths). No graph-order bug of my own to fix.
- FYI: the pool ran this dev job on host rss-fix-l4i (the gate host). I did not pick it; the runner claimed it from the queue.
- sr gate (level2 11678400 + run_gap fda5ed13) is still pending and still valid on live 0bf41dc1.

## 2026-11-15T14:46Z WAITING
All l2b work is finished apart from two pending items: the sr gate (level2.py 11678400 base 1c1af7d5 + run_gap.py fda5ed13 base 2050b47e, live 0bf41dc1 still matches its base) and a single confirmation rerun of 251fe1 g3 on live (it is running on a runner now). The go and sr lanes are fully analysed. Next session starts when the gate result arrives or new inbox items come in.

## 2026-11-15T15:18Z go lane: 251fe1 g3 rerun on live 0bf41dc1 done
- Rerun on live toolkit 0bf41dc1: the loose screw now gets past 'no_engage'. The run then stops on the finger-force guard at t=8.4 s: finger_left pushes the neighbouring screws (screw_4 63 N, screw_2 80 N, peak 227 N, limit 60 N). Both runs show this.
- The guard fires correctly. The cause is the finger approach between closely packed screws, which belongs to the grasp/finger lane (l2c), not the graph-order lane. I made no change.
- Graph-order lane is closed: all 28 groups are analysed and every one is a cascade from another lane (grasp, plug, path, budget). The sr gate (level2.py 11678400 + run_gap.py fda5ed13) is still pending, and live has not changed since 0bf41dc1.

## 2026-11-15T15:34Z l2b status: live now l2tk_1fc29ddd, sr gate still valid
Live moved (gap_connector d678cae5, ext_patches 59bc0f02 from other devs). level2.py 1c1af7d5 and run_gap.py 2050b47e are unchanged, so my sr gate (level2.py 11678400 + run_gap.py fda5ed13) needs no rebase. Still waiting on that gate only.

## 16:53Z l4k check: 2 diagnostic results re-posted, sr gate unaffected
- Checked all my results for host rss-fix-l4k: only 2 go-lane baselines ran there (8bb34b g3 loose screw no_engage, e36822 g0 budget). Both actually got past graph_check, but per the 16:52Z note I re-posted them on live l2tk_329fa824 (jobs l2b_go3_e36822_g0_329fa8, l2b_go3_8bb34b_g3_329fa8, band 4).
- No sr gate result (level2 11678400 / run_gap fda5ed13, TABLE 13/13) came from l4k (hosts l4e/l4i/l4j) -> gate evidence stays valid.

## 2026-11-15T17:12Z go3 8bb34b g3 back (valid host s9): grasp slip -> l2c; live ac623a67 keeps sr gate valid
- l2b_go3_8bb34b_g3_329fa8 (rss-pool-s9, live 329fa824): place.to_thread_start fails 3x 'slipped: grasp attempts did not lift the object', so screw_in then reports no_engage (loose screw). Grasp lane (l2c), not graph order.
- Live is now l2tk_ac623a67: level2.py 1c1af7d5 / run_gap.py 2050b47e unchanged, so the sr gate (level2 11678400 + run_gap fda5ed13) is still valid, no rebase needed.
- e36822 g0 go3 rerun still queued. Nothing else open in my lane.

## 2026-11-15T18:28Z go3 e36822 g0 back (valid host s8): snap stall then palm guard -> mech/snap lane; go lane fully closed
- l2b_go3_e36822_g0_329fa8 (rss-pool-s8, live 329fa824, 5348 s): earlier 'budget' was only the timeout. Now the run completes: mech.snap ring_cap_snap stalls twice ('separate; offset 16.4 / 17.0 mm'), the third try re-seats the ring (pick_place ok), then the snap press stops on guard:palm_contact with stock_cap_1_3_collision_02.
- The guard fires correctly. The cause is the snap press motion/press pose (the palm touches the cap), which is the snap/mech lane, not graph order. I made no change.
- All 28 graph-order groups are now analysed on valid hosts; every one is a cascade from another lane. Live is l2tk_b703a763 (level2 1c1af7d5 / run_gap 2050b47e unchanged), so the sr gate (level2.py 11678400 + run_gap.py fda5ed13) is still valid. Only that gate is open for me.

## 2026-11-15T19:19Z REQUEST (task data): 019fe71c seg3 g1 and g2 are start_trivial by design (route to the task-data owner)
- Scene openaoe__raw_019fe71c-3f9c-401f-9d1d-a0f5d75daec6_seg_3__t0000, twin/task.json sha c995249c7fc46aa0 (in_sync with released).
- task.json success.checks: [0] distance black_bezel-main_circuit_board <= 0.105 (holds_at_start false); [1] mechanism_state carrier_chassis_snap == snapped (holds_at_start TRUE); [2] mechanism_state bezel_carrier_snap == separate (holds_at_start TRUE).
- Checks 1 and 2 are "stays as it is" invariants (task notes: no fastening is completed, carrier goes back over the chassis). The grouping makes each a group of its own, so g1 and g2 already pass at the start with nothing to show.
- Evidence (sync gate toolkit level2 11678400 / run_gap fda5ed13): jobpool/out/l2b/l2b_srb_cb8698_g1_a4c786 and _g2_a4c786: rc=0, label start_trivial, pre_passed [1] / [2], check_values snapped / separate. g0 is strict-pass (gate result).
- Options: A) task-data: treat holds_at_start checks as invariants of g0 (judge them at the end of g0), not as separate groups. B) drop g1/g2 from the L2 group list as "no operation". Recommendation: A. It keeps the checks and drops no task content, and this pattern probably also covers the other start_trivial groups. No planner change from me.

## 2026-11-15T19:41Z holds_at_start invariants (decision A): built in run_gap.py, Isaac tests queued
- Inbox 19:26Z taken. Change in run_gap.py only (dev 9e058c7a, base = my gated fda5ed13, which 1zb is deploying now; level2.py unchanged).
  If a group's checks ALL have holds_at_start=true and the scene has at least one operative group, that group is not run on its own. It reports label 'invariant' (fields invariant_of=[operative groups]; no Isaac run).
  Every operative group of that scene must also pass those invariant checks at its own end (a missing value counts as a fail). If the operation passes but an invariant does not, the label is 'invariant_broken'. No check is dropped or relaxed, and group numbering stays the same (authored graphs stay valid).
  A scene with no operative group keeps its groups as they are (start_trivial).
- Census (task.json of all 900 twins vs authored facts.json strict_groups, 486 L2 scenes): 56 L2 scenes have invariant-only groups, 125 groups in total (95 of them in queue.tsv). Only 1 scene has no operative group. 16 scenes were authored against an older task.json and are not counted. List: gs scratch/l2dev/l2b/inv/inv_census2.txt.
- Suite note for the evaluator: the 'invariant' groups should leave the denominator. They are no longer pass/fail on their own. Some were strict before (e.g. 37473b91 g3 'speed <= 0.01', which passed because the speed was not pre-passed at t=0) and will now show as 'invariant'.
- Pool tests on toolkit l2tk_1cdde367 (live b703a763 + level2 11678400 + run_gap 9e058c7a): jobs_inv (019fe71c seg3 g0/g1/g2, 17877abc g1, 37473b91 g3) and jobs_invrs (9 strict groups: 5 operative groups in invariant scenes + 1129 g2 + 3 others). After that comes the gate.

## 2026-11-15T19:59Z holds_at_start invariants: cluster runs back
Cluster 5/5 as intended: cb8698 g0 now judges the 'stays as it is' checks as invariants at its end and passes strict (values: snapped, separate); the old check-only groups (cb8698 g1/g2, 0b7f3a g1, 2b44d2 g3) report 'invariant' instead of a separate start_trivial group. No check dropped. Regression set 2/9 strict so far, 7 still running. Gate request follows when the regression set is complete.

## 20:16Z holds_at_start invariants: rs results in, 2 real findings
- inv 5/5 as designed: 019fe71c seg3 g0 strict with invariants {1: snapped, 2: separate}; g1/g2 + 0b7f3a g1 + 2b44d2 g3 now report 'invariant' (judged inside their operative group).
- rs 7/9 back: 4 strict (410447 g1, 6b6145 g3, f966d6 g1, 4fd3ad g0 with 5 invariants holding); b21e54 g3 + 757ae6 g0 still running. Not yet clean:
  - caryx EM1-1129 g1+g2 (strict before): op passes, but invariant black_adapter_plug == plugged reads 'unplugged' at the end. Video: the gripper passes over the black adapter while pulling the middle adapter. That is a real disturbance the old grouping never checked (not a check bug). It becomes a path/grasp-clearance case for the planner.
  - openaoe 019ff66d t0214 g0 (strict before): finger_force guard 64 N > 60 N. My diff only changes the labels after the run, so this looks like run-to-run variance. Rerunning it on my toolkit and on live (jobs l2b_invrs2_*, l2b_invlv_*) to confirm.
- Gate after the reruns. Recommendation: gate with EM1-1129 g1/g2 counted as a correct new fail (invariant_broken), since dropping the invariant would be relaxing a check.

## 2026-11-15T20:48Z REQUEST GATE: L2 run_gap.py 9e058c7a base fda5ed13
Holds_at_start invariants (decision A, 19:26Z). "Stays as it is" checks are no longer separate groups. They are now judged at the end of the operative group (g0); no check is dropped. Census: 56 scenes / 125 groups folded.
Base fda5ed13 = live run_gap in l2tk_1d0a6365 (no rebase needed). Package: scratch/l2dev/l2b/inv/ (run_gap.py, diff, MD5, TABLE.txt, census).
Results: cb8698 seg3 g0 strict, with the invariants judged; its former start_trivial g1/g2 are folded in. Strict set: 4 strict.
a3efe6 g0 hits the finger_force guard, and it fails the same way on live, so it is pre-existing.
Evaluator note: c5915f g1/g2 were strict on live and now fail with invariant_broken (2/2 runs). The operation passes, but the black adapter it should leave plugged is unplugged at the end. This is a real disturbance the new invariant now catches, not a planner regression.
b21e54 g3 and 757ae6 g0 are still pending; I'll append them when they land.

## 2026-11-15T21:52Z invariants gate: last 2 regression runs came back as budget timeouts
b21e54 g3 (GX011216) and 757ae6 g0 (Video_1317) both hit the routine time budget (7132 s and 6409 s) on my toolkit. Both groups were strict in the census. Long runtimes on busy runners look like the cause, not the change. To be sure, I queued an A/B rerun: my toolkit 1cdde367 vs live 0aa4a2 (same base). That's 4 jobs in band 4 (jobs_invrs3). TABLE in scratch/l2dev/l2b/inv/ is updated. The gate request (run_gap 9e058c7a base fda5ed13) stands; live run_gap is still fda5ed13.

## 2026-11-15T23:58Z invariants gate: budget timeouts are pre-existing
- The 2 regression groups that timed out on my run_gap 9e058c7a (757ae6 g0, b21e54 g3) also time out on the live toolkit (0aa4a2) without my change. So they are slow scenes, not caused by my change.
- TABLE updated: gs://rss-frozen1000-sync/scratch/l2dev/l2b/inv/TABLE.txt. The gate request from 20:48Z (run_gap.py 9e058c7a base fda5ed13) still applies; the live run_gap is still fda5ed13.

## 2026-11-16T00:10Z EM1-1129 'adapter unplugged' case: where I saw it
- Scene caryx__EM1-1129, groups g1 and g2 (fail on my toolkit l2tk_1cdde367 = run_gap 9e058c7a, level2 11678400, planner_lib ee49720b, gap_connector d678cae5, mech_prims 48a94a73).
- Graph: gs level2gap/graphs/caryx__EM1-1129/workflow.json md5 3c9e6849 (written 2026-11-13 02:41Z).
- Bundle and twin: fetched by the planner from gs to_gcp/doability/caryx__EM1-1129/ (isaac/manifest.json md5 ea3ab454, 2026-11-12 08:18Z).
- Runs: invrs g1 on rss-pool-s15, invrs g2 on rss-pool-s6, invrs2 g1 on rss-fix-l4i (the pool gave it to l4i; I did not pick that host). Live 0aa4a2 g1 on rss-pool-s2 was strict. Result: {3: plugged, 4: unplugged} at the end of g1.
- If the suite uses a different bundle or graph, that explains why the evaluator could not reproduce it. Not blocking; I am not following it up further.
