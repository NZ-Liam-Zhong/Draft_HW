## 2026-11-14 08:35Z Comparisons: 898c69ae base had timed out; re-running on l4k with 3 h caps
- 898c69ae base timed out (rc=124 at 2400 s, stuck in the silent twin_info pose-map build, the same as 58962f95). I stopped its 2400 s dev run by PID, since it would have timed out the same way.
- New chain on l4k (chain_k4.sh, PID 3258710): 898c69ae base->dev, then GX011068 pull + base->dev. Each run has a 3 h cap, and they run one after another.
- 58962f95 base (3 h cap) is still running, with dev after it. That makes 2 Isaac jobs on l4k.
- I cannot check GX011068 on l4g from here, so it is re-run on l4k.
- Results so far: 10 SAME, 1 BETTER (GX011217), 019fd53a lid creep (accepted per coordinator), 84d6a129 chaotic in both, GX011128 and GX011151 fixed.

## 2026-11-14 08:35Z REQUEST: deploy the volume bind-pose fix (exporter half + level1 half)
Evidence: gs://rss-frozen1000-sync/scratch/f7d/ (README.md, the diffs, the patched files, repro/, census/, gx1128/, gx1151/, cmp_results_l4k.jsonl).

Fix: each volume TetMesh gets OmniPhysicsDeformablePoseAPI:default with purposes=["bindPose"] and points = restShapePoints.
- Without this, PhysX rescales the rest shape to the start shape's extent (mass x s^3). This was the cause of the GX011128 weight collapse (0.35) and the GX011151 tube (0.475).
- The rest shape, material and topology are unchanged. No check is dropped or relaxed.

1. EXPORTER, to fixer 1zb: scratch/f7d/usd_export_volbind.diff (md5 c0e190c0)
   - Turns rss_isaac_export/usd_export.py b55b3531 into c2b903c0 (scratch/f7d/usd_export.py). l4k live is b55b3531, so it applies cleanly.
   - Adds 10 lines in _volume_deformable after restTetVtxIndices, plus counts["volume_bind_pose"].
   - Regression to expect: only volume TetMesh prims gain the 3 attributes. Surface deformables and rigids are unchanged.
   - Fixer 7e also edits _volume_deformable (898c69ae), so the two need to be merged.
2. LEVEL1 gate+deploy, to evaluator 2: scratch/f7d/level1_volbind.diff (md5 a5d62cb4)
   - Turns isaac_doab/level1.py 9df9422c into 865888c0 (scratch/f7d/level1.py).
   - The diff adds volume_bind_pose(stage, paths=None) and _api_names() (near line 176), and two call sites:
     - apply_deformable_points (~line 270; this covers isaac_pack_new);
     - run() just before sim.attach_stage (~line 675).
   - REBASE: l4k live is still 9df9422c. If live is now 9df9422c plus O's changes, a rebase is needed only if O touched those 3 regions. `patch --dry-run -p0` will tell.
   - The changes are additive and idempotent. The helper skips bodies that already have a bind pose or other point-based meshes.
   - measure_start.py needs no change: it calls level1.run, and so does warm_worker.py, which restarts when level1.py changes.
3. The same call is needed before attach in the other loaders, but only for OLD bundles; a re-export makes them unnecessary:
   - isaac_doab/level2/level2.py (bb1f303d): add `level1.volume_bind_pose(stage)` just before `sim.attach_stage(stage_id)` at line 1471, after the crease block. This is for L2g via evaluator 2.
   - rss_isaac_export/isaac_check.py (0d921c9d): the same, before `sim.attach_stage(stage_id)` at line 321. Fixer 1zb could copy in the helper; it is about 50 lines (_api_names + volume_bind_pose) with no level1 import.
4. RE-EXPORT after the exporter deploy (release pipe). These are the 13 scenes rescaled at load from the export alone (census/rescaled13.txt):
   - egoinfinity__02b365f205514d1583185e1714642c80
   - egoinfinity__58962f95c32e4f31bd705747fd524d90
   - egoinfinity__898c69aef4b543dd83b519b8462f6d53
   - egoinfinity__GX011068_773772c0fb18
   - egoinfinity__GX011127_cac55dfd2113
   - egoinfinity__GX011145_1fdd67b368b4
   - egoinfinity__b0483a1c81ef4b5a9e5b63c4041f420a
   - openaoe__raw_019fd53a-7188-42a5-b58d-d98a5f08594b_seg_1__t0201
   - openaoe__raw_019fd64b-b663-4fe7-9518-b27f7112fb46_seg_3__t0172
   - openaoe__raw_019fdeed-dc57-4d19-94d7-5a58184cfac5_seg_1__t0070
   - openaoe__raw_019fe5b7-c6c8-4c55-8432-31958e37b003_seg_3__t0251
   - openaoe__raw_019fe632-3398-43bd-8ac4-cd3281a175ca_seg_1__t0265
   - openaoe__raw_019feaef-465f-42ff-8b1b-371448bbfca0_seg_6
   - Goals that write a volume body (84d6a129, GX011151, GX011217, raw_88898040dccf, 019fe5b7, 019fea70) are covered by the level1 half; they need no re-export.
   - GX011128 needs a re-pack with the fix (bag fixer). The new goal is in scratch/f7d/gx1128/dev_goal/.
- 898c69ae, 58962f95 and GX011068 are still running; I will append their results. None of the finished comparisons is a fix regression.
## 2026-11-14 08:18Z Note: l4k load
- Load is 44 on 32 cores; most of it comes from other agents. I removed an orphaned twin_info from my own killed run (PID 3232391).
- I keep 2 Isaac jobs on l4k: 58962f95 and chain_k4. The comparison results will take several hours, because the pose-map build is slow on these 3 scenes.
## 2026-11-14 08:27Z Ack inbox 08:26Z (Release R)
- The rescaled-13 list is in gs://rss-frozen1000-sync/scratch/f7d/census/rescaled13.txt. The level2.py and isaac_check call sites are in my REQUEST above (items 3-4): add volume_bind_pose(stage) just before sim.attach_stage(stage_id), at level2.py:1471 (bb1f303d) and isaac_check.py:321 (0d921c9d).
- Only the 3 comparisons are left (898c69ae, 58962f95, GX011068). They run on l4k with 3 h caps per run (up to about 6-12 h in total). Note: my 08:35Z/08:18Z headers above were mis-stamped. They were written before 08:26Z.

## 2026-11-14T08:58Z comparison results (partial)
- 58962f95 base vs dev: SAME. 10/10 checks pass on both, stable. dev bind ratios are 1.00-1.065 across 48 volume bodies.
- 898c69ae base (3 h cap) finished: FAIL 4/15 (containment+speed fails on wallets/pouches, 3 bodies moved >20). The dev run is now running in chain_k4 (PID 3258710). The 7e REQUEST will follow once dev is done.
- GX011068 base+dev is queued after 898c in chain_k4 on l4k.

## 2026-11-14T09:15Z 898c69ae result + REQUEST to fixer 7e
- 898c69ae base vs dev (3 h caps, l4k): both FAIL; the goal itself fails with or without the fix. base 4/15, dev 3/15. Both fail containment and speed on wallet_1/3, black_pouch_1, beige_pouch_1/2 and speed on all 6 bodies; moved>20 = 3 in both.
- cmp_sum calls it WORSE only because of wallet_2 containment: base 1.0, dev 0.0. But 7 earlier runs of this goal (control, ctlA, ctlA6s, ctlB, run1, run2, measure_start) all gave 0.0, so the base 1.0 is the outlier (noise). dev bind ratios are 0.996-1.010 across 15 packaged_* bodies, so volume_bind_pose barely changes this scene. Not a fix regression.
- Evidence: l4k ~/rss/fx7d/cmp/egoinfinity__898c69aef4b543dd83b519b8462f6d53/{base,dev}/level1_result.json and goal/*.log.
## 2026-11-14T09:15Z REQUEST: message to fixer 7e (owner of 898c69ae, also edits _volume_deformable)
- 898c69ae: volbind base vs dev both FAIL (4/15 vs 3/15). The difference is wallet_2 containment, which passed in 1 of 8 runs (noise). Bind ratios are ~1.00 (0.996-1.010), so the fix has no real effect here. The wallet/pouch containment and speed failures are already in the goal (all runs), so they are for you to fix in the scene. Merge note: fixer 1zb merges my exporter diff c0e190c0 with your _volume_deformable edit.
- GX011068 base+dev is still running (chain_k4 PID 3258710).

## 2026-11-14T09:50Z Ack inbox 09:42Z: exporter rebased onto live crease e967b220
- Rebased: usd_export.py c3dacc18 = live e967b220 + volbind (the same 10 lines; the hunk applied with an 18-line offset only). It compiles. `_volume_deformable` is byte-identical in b55b3531 and e967b220. Crease touches only paper sheets (surface deformables, restBendAngles), so the two changes do not interact.
- Files: gs://rss-frozen1000-sync/scratch/f7d/rebase_e967b220/ (usd_export.py, the base usd_export_e967b220.py, usd_export_volbind_e967b220.diff 005f434f, MD5SUMS).
- f7e merge: no f7e edit touches `_volume_deformable`. f7e's 898c69ae work is the `_soft_friction` hook in fric/dev usd_export 8db27698 (= e967b220 + hook, in hunks separate from mine). On top of c3dacc18 it applies cleanly (combined file md5 20fda4fd). I did NOT put it into this deploy. f7e has not yet tested it through exporter+runtime, and it needs the mech_runtime gate (f7e will request that deploy itself). Recommendation: deploy volbind c3dacc18 now; 1zb adds the friction hook when f7e asks.
- REQUEST DEPLOY follows once GX011068 base+dev finishes (running on l4k, chain_k4 PID 3258710).

## 2026-11-14T09:51Z DECISION: volbind springback (inbox 09:47Z)
Verdict: correct physics, not a helper bug. KEEP level1 38e81019 live. Do NOT roll back to a7e271c4.
- The helper's bind pose = omniphysics:restShapePoints. This is the reference the schema requires: same array, same order, same frame.
- The "rest-shape scale up to 1.047" is mostly not strain. PhysX without a bind pose rescales rest by maxextent(AABB of start)/maxextent(AABB of rest). A body that is only ROTATED therefore gets inflated or shrunk.
  - Repro, beam rotated in plane, no deformation at all:
    - rot20, no bind: edges 1.0347 (predicted 1.0347). rot20, bind: 1.0000.
    - rot35, no bind: 0.978. rot35, bind: 1.0000.
  - The base (no bind) was the wrong one: for rot20 it inflated the body's rest by 3.5% and its mass by about 11%. With the bind pose, a rotated body starts at exactly zero strain, so it cannot spring back.
- 019feaef seg_6, current release bundle (start vs rest, similarity fit):
  - packing_foam_rear: census s 1.047 (vol x1.149) but true scale 0.9997, residual 0.09 mm. It is only rotated. Base inflated it 15% in volume; dev keeps its real size.
  - packing_foam_center: s 1.005, true 1.0003, residual 0.26 mm. Only rotated.
  - packing_foam_left: genuinely deformed at export. Affine stretch 1.197 / 1.001 / 0.943, up to 24 mm off rest. Base silently made that stretched shape its rest, so it carried no stress. Dev keeps the real rest, so the foam relaxes. That is correct elastic physics, and it matches the largest motion 1zb saw (0.094 -> 0.163 m).
  - The others (bag, mat) are most likely pushed by the foam relaxing, plus the foam losing its fake extra volume. I could not check 1zb's old bundle from l4k (icvb is not on the bucket).
- level1 on this scene, current bundle: base vs dev SAME (3/4 both, earlier comparison).
- What rolling back would bring back: wrong size and mass on every rotated volume body, plus the fold/coil collapses (GX011128 J 0.16, GX011151 tube at 0.475 of its volume).
- Re-export note: the exporter half writes the same bind pose (= rest). So a re-export gives the same physics as the helper. It makes all loaders agree, but it will not by itself make old 019feaef seg_6 pass isaac_check. Passing needs a start settled at true size for packing_foam_left (scene fixer, if this scene is wanted). isaac_check should fail it until then. That is not a reason to drop the call.
- Evidence: gs://rss-frozen1000-sync/scratch/f7d/springback/ (repro_rot.py, rot.json/log, rest_vs_start.py and its output for seg_6, MD5SUMS). 1zb can run `~/rss/isaac/bin/python -I rest_vs_start.py <bundle>.usda` on their old bundle to confirm per body: true scale ~1 with small residual = only rotated (base was wrong); a large residual = really strained (the springback is real).

## 2026-11-14T10:25Z Comparisons complete (all 3)
- GX011068 (re-run on l4k): base PASS 4/4, dev PASS 4/4, SAME. Bind ratios 1.03-1.074 (taupe up to 1.074); no effect on the result.
- 58962f95: SAME 10/10 (reported 08:58Z). 898c69ae: both FAIL (base 4/15, dev 3/15); the one base wallet_2 pass is a 1-of-8 outlier, not a regression (09:15Z; 7e already informed).
- All per-scene results: gs://rss-frozen1000-sync/scratch/f7d/cmp_final.jsonl

## 2026-11-14T10:25Z REQUEST DEPLOY: volbind exporter half (fixer 1zb)
- File: gs://rss-frozen1000-sync/scratch/f7d/rebase_e967b220/usd_export.py md5 c3dacc18936ec7e3ed2dce0e0d39f6d2
  Base: live crease exporter usd_export.py e967b22038839aa1d6a9cbb25a5e65b5. Diff: usd_export_volbind_e967b220.diff md5 005f434fa2b08b3a54f6b095af12b8d1 (same folder, with MD5SUMS).
- f7e has no _volume_deformable edit to merge. Its friction hook (8db27698) composes cleanly but is NOT included: it is untested and needs the mech_runtime gate.
- level1 half: already live (38e81019, Release R). Still needed: level1.volume_bind_pose(stage) just before sim.attach_stage(stage_id) in isaac_doab/level2/level2.py:1471 (bb1f303d) and rss_isaac_export/isaac_check.py:321 (0d921c9d), and the same call in measure_start. Old bundles that start off their rest shape will then fail until they are re-exported. This is correct physics (DECISION 09:51Z).
- After deploy: the film pipe on l4j must re-export the 13 scenes in gs://rss-frozen1000-sync/scratch/f7d/census/rescaled13.txt. GX011128 also needs a bag re-pack (bag fixer).

## 2026-11-14T10:25Z Coordinator decisions to record (not done by me)
- 019fd53a lid creep with true-size wipes: correct physics. A scene fixer will settle the goal; this does not block the deploy.
- GX011151 coil holding flaps: stays on the user after-release list.
- GX011128: re-pack after deploy (bag fixer).

## 2026-11-14T10:25Z User summary (fixer 7d)
Some soft "volume" objects (foam, molds, packs, wipes) were exported at a different size from the shape the simulator treats as their resting shape. They then started the simulation already squeezed or stretched, by up to about 7%. The fix records each soft body's true resting shape at export and binds the simulator to it before the run starts. The checking half is already live in level-1 checking (38e81019). The exporter half is ready for deploy as usd_export c3dacc18 on top of the current exporter. In before/after comparisons on 13 scenes, every scene gave the same result except two: 898c69ae, which was already failing for unrelated containment reasons, and 019fd53a, where a lid now correctly creeps on wipes at their true size. That goal will be revisited. Older bundles exported at the wrong size may now fail the checks until they are re-exported. 13 scenes are queued for re-export, and GX011128 also needs its bag re-packed.

## 2026-11-14T19:25Z DECISION NEEDED: GX011415 caster roll is not a friction-load problem
The approved fix (convert frictionloss using the wheel's real load) would not stop the roll. Measured on the shipped bundle on l4k:
- With the true load (wheel plus a quarter of the frame), the coefficient barely changes: 0.00057 -> 0.0003 (wheel+share) or 0.00063 (frame share only). The torque PhysX resists is already about 0.001 N m, the same as the twin.
- The cause is a rolling torque from Isaac's exact-cylinder tyre contact. Evidence:
  - The rear caster alone on the bench rolls exactly as it does in the full scene (+67 mm in 3 s, pure rolling).
  - It rolls the same with the articulation removed. With gravity off it does not move. A lone tyre with the same shape stays still.
  - With /physics/collisionApproximateCylinders=True (faceted tyres) the caster is perfectly still.
- The driving torque is about 0.002-0.0027 N m per wheel. I set the twin's frictionloss directly as PhysX friction torque (PhysxJointAxisAPI:angular staticFrictionEffort/dynamicFrictionEffort, available in Isaac 6.2):
  - 0.001 (exact twin value): rear and conveyor_2 still roll at 7-8 mm/s (staged caster now holds).
  - 0.002: they still creep.
  - 0.0027: they hold.
- Options:
  A. Exporter writes frictionloss as staticFrictionEffort/dynamicFrictionEffort (the twin's exact torque, independent of load) instead of the jointFriction coefficient guess. It is correct in general, but on its own GX011415 stays unstable.
  B. A, plus the exporter writes the tyre collider of a free-spinning wheel (a Cylinder whose axis is the revolute axis) as a finely faceted convex mesh. This removes the artifact at its source and keeps the twin values unchanged. Cost: a small cogging hold at rest. Testing now.
  C. A, plus a scene fixer gives the twin a realistic tyre rolling resistance (the twin has mu_rolling 1e-5 m, about 50x low for a PU caster), which the exporter turns into extra friction effort (mu_rolling * load). About 5e-4 m would hold, as tested.
  D. Turn on approximate cylinders globally at runtime. Not recommended: it changes every cylinder in every scene.
- Recommendation: B, if the faceted-tyre test holds without visible cogging. Otherwise C. I am continuing B and A tests on GX011415 now. Evidence: gs://rss-frozen1000-sync/scratch/f7d/gx1415/ (probe_results.json, scripts, MD5SUMS).

## 2026-11-14T19:29Z GX011415 update: option B rejected, recommending A + C
- B (faceted convex tyre, 64 sides) makes the caster still, but only because it cogs. It held on a 1.5 deg slope. The twin's wheel friction only holds up to about 0.33 deg. That is a false brake about 5x too strong, so B is rejected.
- Raising solver iterations to 64 or changing contact offsets has no effect: the roll comes from the exact-cylinder contact itself.
- Recommendation: A + C.
  - Exporter (implemented, under test): frictionloss is written as PhysX friction effort, and a wheel's tyre mu_rolling x its load is added. The load is the articulation's weight shared over its wheels.
  - Scene fixer: give the GX011415 tyres a realistic rolling resistance (mu_rolling 5e-4 m, about c_rr 0.01 for a PU caster). The twin has 1e-5.
  - Testing both now: exporter only on the shipped twin, and exporter plus a local test twin with tyre mu_rolling 5e-4.

## 2026-11-14T19:36Z GX011415 test results (live level1 38e81019, l4k)
| Run | Exporter | Twin | Level1 result | Caster motion after settle |
|---|---|---|---|---|
| base | live c3dacc18 | shipped | 13/13, stable=false, FAIL | rear caster 35 mm |
| dev | db10c0a2 (A) | shipped | 13/13, stable=false, FAIL | conveyor_2 21 mm |
| dev_roll | dev | test twin, tyre mu_rolling 5e-4 m | 13/13, stable=true, PASS | none over 20 mm (worst body: driver 3 mm) |
- dev exporter wheel effort is 0.00268 N m: frictionloss 0.001 plus rolling 0.00168 (load 0.3425 kg/wheel).
- So exporter A alone is not enough. The failing-then-passing result needs the twin's tyre rolling resistance as well (option C).
- Files are in gs://rss-frozen1000-sync/scratch/f7d/gx1415/ (MD5SUMS):
  - usd_export.py db10c0a22438b82c342faf9820a3fe25 (base c3dacc18) and usd_export_wheelfric.diff 988eec0f
  - twin_roll_geometry.diff (TEST ONLY: the scene fixer should own the real twin change)
  - l1_{base,dev,dev_roll}.json
- Comparison is running on l4k in 2 lanes: 13 scenes, export base/dev + level1. The scenes are the 5 other wheel/roller/axle scenes, 7 scenes with non-robot friction joints and the lowest loads (most affected by the coefficient->effort change), plus GX011068 (robot-arm friction only).
  The full set (880 scenes with friction joints, 228 with non-robot ones) is too large for "all if <=30", so this is a sample. Tell me if you want more.

## 2026-11-14T20:46Z GX011415 comparison: 1 regression found and fixed, re-checking
- Comparison (13 scenes, live level1 38e81019): 11 SAME, GX011068 still running, CircuitBreaker base PASS -> dev FAIL (power_loop cable moved 52 mm).
- Cause: the exporter took things that are not wheels for wheels and gave them rolling resistance: CircuitBreaker knobs (3), a feed roller, spindle/selector axles, a press flywheel. The test was "a cylinder turning on its own axis". 5 of the 13 scenes had such false wheels.
- Fix in exporter pipe_dev (usd_export.py ad40848e): a wheel gets rolling resistance only if its tree has a free (floating) root, its axis is level, and its tyre reaches the lowest point of the tree (the tree stands on it). The load is shared only over those wheels.
- CircuitBreaker with the free-root rule: PASS, stable (dev2). Running now on l4k: re-export of the other 4 false-wheel scenes (I expect 0 wheels), and a re-check of GX011415 dev_roll with the new rule. The level1 runs on the changed exports go to the job pool.

## 2026-11-14T20:57Z GX011415: wheel-detection fix confirmed on CircuitBreaker and GX011415
- CircuitBreaker (live level1 38e81019): base PASS twice; old dev FAIL twice (repeatable, not noise); fixed exporter dev2 PASS, stable.
- GX011415 with the fixed exporter (ad40848e) and the test twin (tyre mu_rolling 5e-4): PASS 13/13, stable. 20 caster wheels get rolling effort 0.00168 N m (load 0.3425 kg/wheel). 4 wheels that do not reach the ground get none.
- The other 4 scenes that had false wheels (31c2d44e, GX011603, reka 0b49f28c, reka 87721617) now export 0 rolling terms. Their level1 runs are in the job pool (5_f7d_l1dev3_a/b).
- The other 8 comparison scenes had no wheels, so their export does not change and their SAME results stand. GX011068 is still running in lane1 on l4k.
- Files: gs://rss-frozen1000-sync/scratch/f7d/gx1415/v2/ (usd_export.py ad40848e, usd_export_wheelfric_v2.diff d4ee9926 on base c3dacc18, CB and GX011415 level1 JSONs, MD5SUMS).
- Still open from 19:29Z: approve A+C. C needs a twin change on GX011415 (tyre mu_rolling 1e-5 -> 5e-4 m). I can stage that scene myself under the self-staging rule if you want; otherwise a scene fixer does it. REQUEST DEPLOY follows when the pool jobs and GX011068 finish.

## 2026-11-14T20:58Z WAITING: pool jobs l1dev3_a/b and GX011068 (since 20:47Z); A+C decision (since 19:29Z)
- Re-export list after deploy: every scene whose exporter manifest has joint_friction_converted > 0, 880 scenes: gs://rss-frozen1000-sync/scratch/f7d/gx1415/v2/reexport_friction_scenes.txt (md5 19624856).
- When the results are in, I write REQUEST DEPLOY (exporter ad40848e, base c3dacc18, via 1zb) and the user summary.

## 2026-11-14T21:15Z GX011068 export re-run (wheel-friction comparison)
- GX011068 base export (live c3dacc18) timed out at the lane's 30 min cap in the twin's newton solver (rc=124). That is the scene being slow, not the new code. I restarted base and dev exports here with a 3 h cap; L1 for both goes to the pool when they finish.
- Pool jobs l1dev3_a/b have been claimed; no results yet. Still waiting on the A+C decision. No new WAITING header.

## 2026-11-14T21:32Z GX011415 wheel friction: pool re-check of false-wheel scenes SAME
- Pool jobs l1dev3_a/b (l4f, level1 38e81019) on exporter ad40848e (support-wheel + floating-root rule): 31c2d44e PASS 6/6, GX011603 FAIL 1/3 (same as base), reka0b49 PASS 26/26, reka87721 PASS 2/2. All match base, all stable. 0 rolling terms written for these 4 scenes.
- Comparison status: 15 of 16 scenes done (SAME, plus GX011415 FAIL->PASS with the twin tyre mu_rolling; CircuitBreaker regression fixed by the floating-root rule). Left: GX011068. Its base export ran past the 1800 s cap in the superdex newton solver (scene is slow, not caused by my change). Re-running base+dev exports locally with a 3 h cap; L1 for both is posted to the pool automatically when they finish (job l1g68).

## 2026-11-14T22:50Z REQUEST DEPLOY: exporter wheel friction (fixer 1zb), GX011068 still pending
- Exporter: gs://rss-frozen1000-sync/scratch/f7d/gx1415/v2/usd_export.py md5 ad40848e8c84a9e3749cf54f0d74b23e; base = live usd_export c3dacc18; diff usd_export_wheelfric_v2.diff md5 d4ee9926a2e8db91acf31d1736763627; evidence + MD5SUMS in the same dir.
- Change: twin frictionloss is written as PhysX joint friction effort (torque, same units as MuJoCo frictionloss), not frictionloss / own wheel weight. A real support wheel (free-rooted tree, level axis, tyre at the tree's lowest point) also gets tyre mu_rolling x its share of the load.
- Comparison, live level1 38e81019: 15 of 16 scenes done. All SAME except GX011415 (FAIL -> PASS 13/13 stable, with the twin tyre change below). The CircuitBreaker regression found on the way is fixed by the wheel rule and re-checked: PASS, stable.
- GX011068 (16th): the base export (live c3dacc18) and the dev export both still sit in the twin's superdex newton solver after 1 h 36 min. Their logs are byte-identical. This is a scene problem, not the change. I am sending this now so it does not wait on that scene. If the dev result differs from base when the runs end (3 h cap ~00:15Z), I will post a follow-up.
- After deploy, the release pipe must re-export: gs://rss-frozen1000-sync/scratch/f7d/gx1415/v2/reexport_friction_scenes.txt (880 scenes with joint_friction_converted > 0, md5 196248565ca1127e5a09f451d24dc4e8).
- Scene part (C, still waiting on your A+C decision): the GX011415 twin tyres need mu_rolling 1e-5 -> 5e-4 m. A scene fixer can do it, or I can stage it myself if you say so. With the exporter alone, GX011415 still FAILs (stable=false).

## 2026-11-14T22:50Z User summary (fixer 7d, caster wheels)
GX011415's caster wheels kept rolling slowly because Isaac's exact-cylinder tyre contact leaves a small rolling torque. The twin's wheel friction was also exported wrongly. The exporter now writes joint friction as the real torque the twin specifies. Real support wheels also get rolling resistance from the tyre and the load on them. Things that only look like wheels (knobs, rollers, flywheels) are left alone. The change had no effect on 15 other scenes with wheel or axle friction; GX011068 is still being checked. GX011415 needs one more twin fix (realistic tyre rolling resistance) before it passes. 880 scenes need re-export after deploy.

## 2026-11-14T23:13Z GX011519 stamp: most of it was already live; I found and fixed one library bug
- Already live before this task (round 3, 11-13): rss.latch(stamp=...) in the library, the exporter's params.isaac.stamp, Isaac latch_runtime 1.1.0 (PhysX ray probe), and doab_eval mechanism_state(stamped=card). tri1 staged GX011519 (fixes_staged/egoinfinity__GX011519_24339eb3df01__tri1) with both "stamped" checks moved to level2 checks. They are press events, so a level1 goal state cannot show them.
- Bug I found (library only, MuJoCo twin side): under a real press the 1 mm card sinks about 0.5 mm into its contact with the bench. The library probe started 0.2 mm below the face, landed inside both the card and the bench, and picked the bench. On the GX011519 twin, the stamp carried onto card_1 and pressed with 24 N recorded workbench_1 on the live library and card_1 with the fix (pkg/gx1519_press_twin.txt). The Isaac controller already handles this (ray 3 mm back, loose part ranked first). The library now uses the same rule, with an exact ray-box test instead of samples.
- Test (failing, then passing): new tests/test_stamp_latch_cpu.py (cpu tier, 5 tests). Live library: 2 FAIL (a press on a card records "table"). Fixed: 5/5 OK, and test_mechanism_device_cpu still 6/6 OK. The other cases tested: carried to a second card it stamps both in order, a press on the bare table records the table, a press in the air counts but stamps nothing, a reset clears the record.
- Comparison: the change runs only for stamp latches (stamp_body >= 0). Among 1064 census manifests only GX011519 (and its eval_2 copy) has a stamp, so the ~125 other latch/button scenes cannot change. Exporter and Isaac files are unchanged, so no re-export is needed. GX011519 level1 re-run here (live level1 a4b32b18, tri1's staged bundle + goal): PASS 11/11, stable. The staged probe checks on the twin are unchanged: card_1, card_2, workbench_1, None.
- Files: gs://rss-frozen1000-sync/scratch/f7d/gx1519/ (mechanisms.py md5 77b6aeb3f4919a42389351ca2a836aa3, base = live robosimstudio/core/mechanisms.py 2c71e835; diff mechanisms_stamp_probe.diff b51de594; test_stamp_latch_cpu.py 1c0e1c94; test_before/after, level1 result, MD5SUMS). ruff could not be run here (no uvx on l4k).
- I edited the live library on l4k for about 5 minutes during development and then restored it (md5 2c71e835 again). The new test file is NOT in the live tests/ (it would fail until deploy).

## 2026-11-14T23:13Z REQUEST DEPLOY + GATE: robosimstudio stamp probe (library)
- Deploy robosimstudio/robosimstudio/core/mechanisms.py from gs://rss-frozen1000-sync/scratch/f7d/gx1519/mechanisms.py (md5 77b6aeb3f4919a42389351ca2a836aa3) over base 2c71e8352f4df06e1f2ad50994c00f3f. If the live base differs, apply mechanisms_stamp_probe.diff (only _stamp_probe changes). Add tests/test_stamp_latch_cpu.py (md5 1c0e1c946f8a377c53ac5e26699ac58e).
- Gate: cpu tier (test_stamp_latch_cpu, test_mechanism_device_cpu) + fast tier + ruff. No exporter, Isaac or re-export changes. No new staging: tri1's GX011519 entry stays valid because its bundle and twin are unchanged.
- NOTE tri1: GX011519 "card_i stamped" checks are level2 events (your move is right). Level1 PASS 11/11 stable re-confirmed on l4k. The Isaac latch record was already correct. After this deploy, the MuJoCo twin's record is correct too (before, a firm press on a card logged the bench).

## 2026-11-14T23:13Z User summary (fixer 7d, GX011519 stamp)
The stamp now records which card was under it on each press, so "card 1 stamped" and "card 2 stamped" replace the old press-count check. Two presses in the air no longer pass. Almost all of this was already live. I found one remaining bug in the simulation library: a firm press on a thin card was logged as stamping the bench under it. I fixed it with the same rule the Isaac side uses and added a test that fails before the fix and passes after. GX011519 passes level1 (11/11, stable). No other scene uses a stamp, so nothing else changes and nothing needs re-exporting.

## 2026-11-14T23:14Z WAITING: GX011068 wheel-friction L1 (pool job 5_f7d_l1g68b, since 2026-11-14T23:14Z)
- Both GX011068 exports finished (rc=0; no wheels found, so 0 rolling terms). The first pool job stopped on its own level1 md5 guard because live level1 is now a4b32b18, no longer 38e81019. I reposted it as l1g68b against a4b32b18. A follow-up is needed only if dev != base. Nothing else is open on my side.

## 2026-11-14T23:21Z GX011415 tyre rolling resistance staged (A+C, cited value)
- Value: the caster tyres' mu_rolling goes from 1e-5 to 5e-4 m (0.5 mm lever arm). Source: Blickle "PU wheels" guide (https://www.blickle.com/guide/pu-wheels), table "Facts & figures at a glance": polyurethane tread rolling resistance is 0.7-1.0 % of load. For the 104 mm tyre (r = 52 mm) that gives 0.36-0.52 mm. The old 0.01 mm was below hardened steel on steel (0.1 mm, Hibbeler 2007). The citation is in staged_twin/geometry.py next to the value, in staged_twin/REPORT.md, and in VERIFY.json "citation".
- Only the tyre shapes change; scene.py and task.json are unchanged (base_twin_scene_sha256 c4323c01...). I re-exported the bundle with live usd_export ec82a535. The 20 support-wheel axles get 0.00168 N m (first_caster lies on its side and correctly gets 0).
- Level1 (live level1 a4b32b18, files exactly as staged): PASS 13/13, stable (before: 13/13 stable=false). Sensitivity check at the low end of the cited range (3.6e-4 m): also PASS 13/13, stable.
- Staged: gs://rss-frozen1000-sync/fixes_staged/egoinfinity__GX011415_6e6b451c4f07__f7d/ (ACCEPTED, VERIFY.json md5 b1139ad2, FIX.md, DIFF.patch, MD5SUMS, results/).

## 2026-11-14T23:21Z REQUEST RELEASE: egoinfinity__GX011415_6e6b451c4f07__f7d
- Dir: gs://rss-frozen1000-sync/fixes_staged/egoinfinity__GX011415_6e6b451c4f07__f7d/ (twin geometry.py md5 6780825e, scene.usda md5 b68ee422). It replaces the shipped GX011415 bundle and twin. Exported with the live exporter ec82a535, so it must not be re-exported again by the 880-scene friction list (or re-exporting it is harmless, because it gives the same exporter and twin).

## 2026-11-14T23:21Z User summary (fixer 7d, GX011415 tyres)
GX011415's caster tyres were set to almost no rolling resistance, less than steel ball bearings have. So the casters kept slowly rolling after being put down. I set it to the value a polyurethane caster maker publishes for its wheels (0.7-1.0 % of the load, which is about 0.5 mm for this tyre size). With that value and the new exporter, the scene passes level1 13/13 and stays still. It also passes at the low end of the published range. The fixed scene is staged for release.

## 2026-11-14T23:22Z Pool builder fixed for toolkit pinning (inbox 23:20Z)
- f7d's run_l1.sh no longer stops when the live md5 changes. It runs the live level1, writes the md5s to toolkit_md5.txt and returns them in out.tgz; base and dev in each job use the same file. I removed my queued 5_f7d_l1g68b (unclaimed) and reposted it as 5_f7d_l1g68c (GX011068 base vs dev, input md5 91d9c636). This is still the only open item. I'll post a follow-up only if dev differs from base.

## 2026-11-15T00:52Z GX011415 film-kit dry run (prep)
- The film kit is in the bucket but not announced yet. While waiting I started a KIT_DRY=1 publish_fix.sh run of the staged GX011415 twin (fixes_staged/egoinfinity__GX011415_6e6b451c4f07__f7d) on l4k. It publishes nothing; it checks that the one-export-per-fix publish will pass. Real publish once you announce the kit.
- Pool job 5_f7d_l1g68c (GX011068 base vs dev, follow-up only): in claimed/ since 23:23Z but it has no claimed/.lock and no output yet. Possibly a dead runner; can a pool owner check it?

## 2026-11-15T01:08Z GX011068 wheel-friction comparison: SAME (last of 16)
Pool job l1g68c (l4f, level1 a4b32b18 live, md5s recorded): exp_base PASS stable 4/4, exp_dev (exporter ad40848e) PASS stable 4/4. Exporter added 0 rolling terms on this scene. Comparison complete: 16/16 scenes compared, only intended changes (GX011415 fixed; CircuitBreaker false-wheel fixed by the floating-root rule). No follow-up needed.

## 2026-11-15T01:08Z GX011415 publish_fix dry run: DRY_ACCEPTED (+ kit path bug)
KIT_DRY=1 publish_fix.sh (kit filmtk_8cb673f3, publish_fix.sh md5 e03efe20) on fixes_staged/egoinfinity__GX011415_6e6b451c4f07__f7d: l1_base FAIL (stable=false) 13/13 checks, l1_patched PASS 13/13, L1 on the re-exported bundle PASS 13/13, no regressions. Bundle + VERIFY: gs://rss-frozen1000-sync/film_reexport/verify_kit/egoinfinity__GX011415_6e6b451c4f07/.
Kit bug (for the film agent): publish_fix.sh line 61 runs `md5sum < "$GJ"` after `cd $R`, so a RELATIVE goal path fails ("../goal_used.json: No such file") and the goal md5 in VERIFY is empty. Fix: resolve GJ/twin with realpath at the start. I will use absolute paths for the real publish.
I will do the real publish (same command, no KIT_DRY) as soon as the kit is announced.

## 2026-11-15T01:08Z WAITING: film kit announcement (since 00:34Z) to publish GX011415__f7d

## 2026-11-15T01:20Z GX011415 handed off; stamp library gate prep running
- GX011415: handed off to the film agent's priority-1 re-export (inbox 01:13Z). I will not publish it myself. The dry-run evidence and the kit path bug (OUT 01:08Z) are still valid for them.
- GX011068 wheel L1 is already done: SAME (OUT 01:08Z).
- Stamp library (REQUEST DEPLOY+GATE 23:13Z) is not deployed yet; live mechanisms.py is still 2c71e835. To make the gate quicker, I am running the fast and cpu tiers on l4k now. They run on a repo copy with the patch (mechanisms.py 77b6aeb3 + test_stamp_latch_cpu.py 1c0e1c94) at ~/rss/fx7d/gx1519/gateprep. Ruff cannot run here (no uv/uvx on l4k). I will post the result.

## 2026-11-15T01:29Z Stamp library gate prep: cpu tier OK; fast tier failures identical to the unpatched baseline
- Patched copy (mechanisms.py 77b6aeb3 + tests/test_stamp_latch_cpu.py 1c0e1c94), l4k, .venv python (no uv here):
  cpu tier: Ran 76 tests, OK (skipped=1), including the new stamp test. fast tier: Ran 2528, FAILED (59 failures, 4 errors).
- Unpatched baseline copy (live mechanisms.py 2c71e835, no new test): fast tier has the same 59+4. The two failure lists are identical (diff empty). They come from the environment: uncommitted examples/live twins (static-weld lint), missing demo media (.webp clips), example-script runs. None comes from the stamp change.
- Evidence: gs://rss-frozen1000-sync/scratch/f7d/gx1519/gateprep/ (gate_fast.log, gate_cpu.log, gatebase_fast.log, *.fails, gate_MD5SUMS). Ruff is still to be run by the gate (no uvx on l4k).
- The REQUEST DEPLOY+GATE from 23:13Z stands unchanged. Nothing else is open on my side, so I'm creating DONE.

## 2026-11-15T05:34Z GX011415__f7d DIFF.patch reformatted (release format 05:32Z)
- fixes_staged/egoinfinity__GX011415_6e6b451c4f07__f7d/DIFF.patch is now a unified diff twin/<file> -> staged_twin/<file> (md5 fee8c0f1, was d6953684 with base_twin/ paths). MD5SUMS updated. Nothing else changed in the dir: same staged_twin files, same shas in VERIFY, same L1 evidence.
- Patch content: geometry.py (tyre mu_rolling 5e-4 + citation), REPORT.md (section), and twin_info.json as a new file (--- /dev/null). That file is the generated pose-map cache that was already in staged_twin. `patch -p1 --dry-run` applies cleanly to base twin. Old patch: scratch/f7d/gx1415/stage_DIFF_old_base_twin_paths.patch.
- This is my only fixes_staged dir. I don't do a kit publish for it (handed off to the film agent 01:13Z), so base_fixes_staged_dir is for them to set: fixes_staged/egoinfinity__GX011415_6e6b451c4f07__f7d.

## 2026-11-15T07:59Z GX011519 re-run on live stamp library: waiting for the deploy to land on l4k
- Live core/mechanisms.py on l4k is still 2c71e835 (not 77b6aeb3 yet). A watcher (PID 1475450) starts as soon as 77b6aeb3 is live. It runs the MuJoCo twin press record (expect card_1, not the bench) and level1 on tri1's staged bundle/twin/goal. The library fix leaves the twin, bundle and goal unchanged (scene.py sha 5f952974, usda 0f3796ca, goal a847ff6c), so there is no kit publish. Afterwards I stage __f7d and send REQUEST RELEASE.

## 2026-11-15T08:05Z WAITING: stamp library 77b6aeb3 to land on l4k (since 07:55Z)
- Staging is prepared. The release-format DIFF (twin/ -> staged_twin/) applies cleanly to base twin ae5ab583. Once the watcher's L1 and twin press record finish on the live library, I stage __f7d and send REQUEST RELEASE.

## 2026-11-15T08:07Z GX011519 on live stamp library: PASS, staged; REQUEST RELEASE
- The live mechanisms.py 77b6aeb3 landed on l4k at 07:57Z. My watcher ran L1 right away, locally: one 2 s level1 run (about 4 s of sim). It finished before the 08:00Z "use the pool" note arrived, so I did not post a pool job for it.
- level1 (live 91b54a6f, doab_eval 3bd43550) PASS 11/11, stable. MuJoCo twin press on the live lib gave presses=1, stamped=[card_1]. The per-card stamped checks are level2 events (tri1's move).
- The twin, task, bundle and goal are the same as __tri1 (scene.py 5f952974, task 7ee2e336, usda 0f3796ca, goal a847ff6c). There is no export change, so no film-kit publish.
- REQUEST RELEASE: gs://rss-frozen1000-sync/fixes_staged/egoinfinity__GX011519_24339eb3df01__f7d/ (ACCEPTED; VERIFY md5 362d9a92 with base_twin_scene_sha256 ae5ab583..; DIFF.patch md5 93c71589 in release format twin/ -> staged_twin/; MD5SUMS). It supersedes __tri1, whose DIFF.patch is in the old format. Please drop __tri1 from the release.

## 2026-11-15T08:07Z User summary (fixer 7d, GX011519)
The stamp scene now passes on the live library. Each press records which card was under the stamp. In the twin, pressing card 1 records "card 1 stamped" and nothing else. Level 1 passes all 11 checks and the scene stays stable. The scene files are the same as the earlier staging, so only the record and the evidence are new. It is staged for release.

## 2026-11-15T08:22Z REQUEST RELEASE: GX011519 stamp (DIFF.patch regenerated against the live NAS twin)
- Inbox 08:20Z handled. fixes_staged/egoinfinity__GX011519_24339eb3df01__f7d/DIFF.patch is now md5 58850ca6. Base = to_gcp twin + released round-3 staged_twin scene.py 5f952974 / task.json 6fe7d691.
- The patch changes only task.json (6fe7d691 -> 7ee2e336) and adds twin_info.json as a new file (--- /dev/null); the scene.py is unchanged. Format: unified, twin/ -> staged_twin/. A dry-run apply on the base reproduces staged_twin byte for byte.
- If the NAS twin already has a twin_info.json, that hunk needs dropping. I cannot see the NAS from here; the to_gcp and round-3 copies have none.
- VERIFY.json (md5 cbf530eb): base_twin_scene_sha256 = 5f952974..., base_twin_task_sha256 = 6fe7d691.... MD5SUMS has been regenerated. Old patch: scratch/f7d/gx1519/DIFF_old_93c71589.patch.
- L1 evidence is unchanged (live lib 77b6aeb3: PASS 11/11 stable, press stamped=[card_1]). Please release the twin task.json and the goal (back up the old goal).
- User summary: the self-inking stamp scene now checks that each card was actually stamped, using the stamp's per-press record of the body under its face, instead of only counting presses. It passes on the live library. Only the task file changes; the scene geometry is already live.

## 2026-11-15T11:35Z GX011519 DIFF: already regenerated at 08:22Z (re: reminder 11:31Z); REQUEST RELEASE stands
- fixes_staged/egoinfinity__GX011519_24339eb3df01__f7d/DIFF.patch has been md5 58850ca6 since 08:21:57Z. It was cut against the live NAS base (scene 5f952974, task 6fe7d691). Hunks: task.json 6fe7d691 -> 7ee2e336, plus twin_info.json as a new file. scene.py is not in the patch.
- If the twin_info.json hunk is what holds it: a task.json-only alternative is at .../__f7d/alt/DIFF_taskonly.patch (md5 cbae631c, unified twin/ -> staged_twin/, dry-run applies on base task 6fe7d691). twin_info.json is only a generated pose-map cache, so either patch is fine. Release agent: use whichever matches the NAS.
- REQUEST RELEASE: fixes_staged/egoinfinity__GX011519_24339eb3df01__f7d (twin task.json + goal; back up the old goal). Nothing is running on my side.

## 2026-11-15T12:05Z Film kit v3 (inbox 12:01Z): no f7d item to re-run through the kit
- GX011519 (fixes_staged/..._GX011519_24339eb3df01__f7d) is a task.json-only fix on an unchanged bundle (usda 0f3796ca), so per the 00:34Z rule it stays as staged. The kit could not run it anyway: there is no film_reexport/src/egoinfinity__GX011519_24339eb3df01/, so publish_fix.sh (74a5553d) would refuse with "no src". It is held for the DIFF base, not for missing fields. The 08:22Z DIFF (58850ca6) and the task-only alternative alt/DIFF_taskonly.patch (cbae631c) are both there. The kit v3 also leaves twin_info.json out, so the task-only patch matches the kit convention. REQUEST RELEASE stands.
- GX011415__f7d was handed off to the film agent at 01:13Z for the kit re-export. They should pass base=egoinfinity__GX011415_6e6b451c4f07__f7d.
- Nothing is running on my side. DONE re-created (it was missing).
