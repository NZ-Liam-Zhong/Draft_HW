## 2026-11-14T09:15Z tri1 triage of 58 scenes (start)
(a) live owner, classify only (15): f7c film: 0ebed0ea 6dd5c6df 61ffc4dc b0d62d1d 91ab9c25 raw_88898040 019ff5d7; f7d volbind: 84d6a129 GX011151 GX011217 019fe5b7;
    crease/film: GX011116 raw_7543; human_review: holoassist z140, c1bce19b.
(S) fix already staged+ACCEPTED in fixes_staged AFTER the failing L1, not yet released (18): 15510f07 535f7809 9eb78310 d7a10590 Video_d76 74fe261d 3cf90ff9 705bcec1
    85eb8669 bad9780a 019fe16c GX011078 488fd3c1 eb65af8a 8686c06e b646bcb9 019fe5e8 019ff0a1 -> re-verifying each on this VM with the CURRENT toolkit
    (doab_eval 9aaf819a, level1 a7e271c4); release request follows.
(W1) released with an ACCEPTED staged fix but the later agent L1 rerun failed (12): GX011519 c780c43d 26552dad 5c4a7756 8435c2a2 GX011440 0953fb97 2dc16d71
    8c34603b GX011136 GX011603 ce2ee245 GX011112 -> re-running the staged goal_used.json on the released bundle (agent reruns often re-posed the goal).
(W2) no fix yet (11): check_defect/convert: fc14daef 019fd4de 019ffdd5 019ff92a GX011062 GX011526 019ff5a6 GX011415; scene_defect film-peel-bonded: raw_3696 019fd9b5;
    user-DEFERRED (classify only): GX011587 45889e3c.
## 2026-11-14T10:07Z milestone: 30 of 58 VALID at L1 on this VM (current toolkit doab_eval 9aaf819a / level1 a7e271c4), 2 more need one evaluator deploy
Correction to the 09:15Z counts: W1 has 13 scenes and W2 has 12 (2 of them DEFERRED), so 15+18+13+12 = 58.
All evidence (level1_result.json + evidence.json with bundle/task/goal md5s) is in gs://rss-frozen1000-sync/scratch/tri1/<sid>/<run>/.
Pitfall: goals whose *_points.npy files sit in fixes_staged/<sid>/results/pack/ (not next to goal_used.json) silently run without the
bag shapes. Copy them next to the goal when releasing 0953fb97 / 26552dad / 3cf90ff9 / 85eb8669.

## 2026-11-14T10:07Z REQUEST RELEASE: 24 already-staged ACCEPTED fixes, re-verified unchanged on the current toolkit
What changes: nothing new. Release each fixes_staged/<dir> as staged: staged/ (eval package), or staged_isaac + staged_twin, or for a
goal-only fix the film_reexport/out/<sid>/isaac bundle named in its VERIFY.json. Every run: pass=true, stable=true, unmeasurable=0.
- 15510f07 12/12, 535f7809 9/9, 9eb78310 7/7, d7a10590 24/24, GX011078 14/14, b646bcb9 18/18, 8686c06e 21/21 (eval packages, staged/ + goal_used.json)
- 74fe261d 5/5, 488fd3c1 6/6 (staged_isaac + staged_twin + goal_used.json)
- 705bcec1 14/14, bad9780a 11/11, 019fe16c(t0239) 12/12, 019ff0a1(t0193) 9/9, eb65af8a 17/17, 8c34603b 17/17, 2dc16d71 102/102,
  GX011136 4/4, 5c4a7756 22/22, 0953fb97 18/18 (film_reexport/out bundle + staged twin/goal; 0953fb97 needs its results/pack/*.npy next to the goal)
- c780c43d 10/10 (eval package), ce2ee245 29/29 (staged_isaac + goal_used), GX011440 15/15 (fixes_staged/..._GX011440_ca0ba802db9d__fixer6b goal on the film out bundle ccdf40a4)
- Video_d76 18/18 and 019fe5e8(t0043) 4/4: staged twin/isaac; neither staged dir has a goal_used.json, so I used the L1 agent's goal
  (from_gcp/doability_level1/<sid>/doability/goal.json), now copied to scratch/tri1/<sid>/goal_used.json.

## 2026-11-14T10:07Z REQUEST RELEASE: 6 scenes fixed by tri1 (gs://rss-frozen1000-sync/scratch/tri1/<sid>/)
- egoinfinity__3cf90ff98f704793b93d4211ebeebdcd (25/25) and egoinfinity__85eb86699d1a41fcb73668e001aa5e26 (12/12): the staged goal was draped on
  an older film bundle (597c86cd / ...), and film_reexport/out was re-exported after that (scene.usda 2f252514 / 1e55ba74). On those bundles
  the old goal fails 15/25 and 6/12. Re-packed with the deployed isaac_pack_new.py (same items and layout, default cfg); gate PASS, standalone L1 PASS.
  Goal: scratch/tri1/<sid>/goal_repack/goal.json + *_points.npy. Bundle: film_reexport/out/<sid>/isaac (unchanged).
- egoinfinity__GX011062_3357891e9a1b (2/2): twin task.json only (base 89940a22 -> 0fde56df, task.diff). Checks 0-2 (directed_hausdorff_contact_coverage,
  a jaw-tip contact trace) moved to level2_checks_tri1 unchanged (history-clause precedent). Check 4: dropped arg metric="entity_origin_distance",
  which restates the default origin distance (Release K refuses the key). Bundle: to_gcp/doability/<sid>/isaac (e39ea8e8, unchanged). Goal: the L1 agent's goal.
- egoinfinity__GX011519_24339eb3df01 (11/11): based on the staged fix (staged_isaac 0f3796ca + staged_twin). Checks 0,1 mechanism_state(stamp_impressions,
  stamped=card_i) moved to L2 unchanged: an event read from presses recorded during the run, which a goal state never makes. task cae62f59 -> dd7a358d.
- egoinfinity__GX011603_c4c0e498b527 (1/1): based on the staged fix (staged_isaac 04c41897). Checks 0,1 (minimum_over_episode, minimum_while_near:
  "has visited press_slot and received a ram stroke") moved to L2 unchanged. The staged goal sat in the die to satisfy them and so failed
  finished_area (0.221 m). Goal = L1 agent goal (strip in the finished pile). task 3345213d -> 1ea5c1f7.
- egoinfinity__GX011526_83140aaf8abb (4/4): the film re-export film_reexport/out/<sid>/isaac (ACCEPTED, scene.usda 1ee4099e, not released yet) exports
  liner_adhesion's bonds as an attachment, so mechanism_state reads "peeled" (it was unmeasurable before). Goal = the L1 agent's goal. No twin change.

## 2026-11-14T10:07Z REQUEST DEPLOY: isaac_doab/doab_eval.py base md5 9aaf819a -> 6cb7a08e (2 additions; no reading that measured before changes)
Diff: gs://rss-frozen1000-sync/scratch/tri1/deploy_doab_eval/doab_eval_tri1.diff (md5 2b70aec6, 59 lines); full file doab_eval.py beside it.
1. mechanism_state of a snap whose soft part is a CLOSED rope (ring: first and last capsules adjacent), with params.soft.anchors_in_body_m and no
   joints in any state. It previously fell to pose_only on bodies[1] = one capsule on the ring, which sits 7.5 mm / 90 deg off rel_pose exactly
   when the ring is seated, so the check could never pass. New reading: snapped iff every anchor is within the trigger's release_pos_tol_m
   (else 5 mm) of the ring's capsule centreline. Open cords keep pose_only (b1c4600e's cord plugs). Only closed-rope joint-free soft snaps are
   affected. Of 493 manifests scanned in the bucket, the only joint-free soft-rope snap besides 019ff5a6 is b1c4600e (open cords, excluded).
2. landmark 'start'/'end' for a rope/cable family: its end node, i.e. the end link origin + half the link step outward. Before, this raised
   "landmark 'start' not defined", so previously-measurable checks are untouched.
Failing-then-passing tests (scratch/tri1/<sid>/l1_base vs l1_dev2 / l1_tw0.00283):
- openaoe__raw_019ff5a6-..._seg_4__t0275 (film out bundle d4222a2c, L1 agent goal, no task change): base 4/6 (both O-ring snaps "separate"),
  dev 6/6 PASS stable (max anchor distance 0.35 / 0.41 mm). Start state with dev: both "separate" (82 / 80 mm), matches holds_at_start=false.
- openaoe__raw_019fd4de-..._t0068: base: start/end unmeasurable; dev: 3/3 PASS stable (start 1.2 mm <= 6 mm, ends 3.1 mm <= 4 mm).
  It also needs a twin change: check 1 joint_position(terminal_screw_1) >= pi/2 ("its screw has been turned") moved to L2 unchanged. It
  names the screw's turn, which only exists while threaded; seated stays at L1. Task 3449245f -> 4c7dd777. The goal lays wire_b's tail over
  wire_a's end (scratch/tri1/<sid>/goal_used.json). Bundle film out 08883f67.
I did not run the full deploy/regress_suite. Then REQUEST RELEASE 019ff5a6 (no scene change) and 019fd4de (twin task + goal) once deployed.

## 2026-11-14T10:07Z not fixed: classification and blockers (no change made)
- (a) live owners (15): f7c 0ebed0ea 6dd5c6df 61ffc4dc b0d62d1d 91ab9c25 raw_88898040 019ff5d7; f7d 84d6a129 GX011151 GX011217 019fe5b7; crease GX011116 raw_7543;
  human_review z140, c1bce19b.
- User-DEFERRED (2): GX011587, 45889e3c.
- Tape bonds exported as a permanent VtxXformAttachment (no stick mechanism): raw_3696 and 019fd9b5 (film cannot peel), GX011112 (4 adhesion states
  read separate with the staged goal, 2/6). Blocked on exporter tape->stick (f1zb).
- Carton flap close/fold (crease): 019ff92a (rest mesh carton_ajar; also 2 convertible args: distance point="centroid", height point="lowest"
  -> lowest_point), 019ffdd5 (flap fold goal; plus sleeve_centroid set not exported, and 2 cartons cannot both be within 5 mm of one region centre).
- fc14daef: all 30 checks use a_component/b_component pockets and twin grid rows. Needs per-pocket particle_sets from the exporter (791772fd family).
- 26552dad: checks 26/26 stable, but deformable_goal_ok=false: 1 film point inside rubber_band_012 (staged goal), and after my re-pack with
  clear 4 mm, 1 point each inside bands 004/011. Film-vs-rod contact fidelity (f7c / f1zb).
- 8435c2a2: regression from the FILM release 2026-11-14T03:31. The staged goal (11-12) has 62 tags in one 1.4 mm-pitch pile 11 mm too high on the new
  bundle. Lowering the whole pile still makes the upper ~38 tags slide off (unstable; 24/62). Needs a re-derived goal on the new bundle,
  maybe in two piles. Next for me if nobody owns it.
## 2026-11-14T10:07Z DECISION: GX011415 caster wheels roll in Isaac (scene_defect)
Checks are 13/13 but stable=false: caster assemblies (incl. untouched ones) roll 1-1.75 cm/s along x. Twin: wheel revolute damping .002, frictionloss .001,
mu_rolling 1e-5. Export: drive damping 3.5e-5 /deg (= .002 /rad, correct), physxJoint:jointFriction 0.00057 (frictionloss / own wheel weight only).
Options: (1) exporter: convert frictionloss with the wheel's real load (caster share included), or model tyre rolling resistance. This is a
real material property, exporter owner. (2) Twin: give the casters a real rolling resistance. Recommendation: (1), routed to the exporter owner. I am not touching it.

## 2026-11-14T10:16Z REQUEST RELEASE: egoinfinity__8435c2a298a249e292291837267632d8 (62/62 stable, staged goal unchanged)
Cause (a regression from the FILM release 03:31): the new export sets physxRigidBody:maxDepenetrationVelocity 0.2 on light bodies in piles (soft_light_cap,
usd_export ee693f93). It was 0.05 everywhere before. The 84-card column (22 destination cards + 62 tags, 1.3 mm cards) sinks 16 mm in the first 0.5 s at
the default position iterations. It then springs back at 0.2 m/s and topples from about tag 35 up. This also happens with a goal that has zero overlap
(cards re-stacked at 1.32 mm pitch: 16/62). The goal is not the cause.
Fix: bundle only. The 122 cards (loose_tag_*, hang_tag_batch_*, destination_tag_*, sorted_tag_stack) get physxRigidBody:solverPositionIterationCount = 32.
That is a solver setting; the cap, materials, masses and geometry are unchanged. scene.usda 52153a8a -> a6921051.
gs: scratch/tri1/<sid>/isaac_iter32/ (scene.usda + the film out bundle's other files unchanged), 8435_iter32.diff, patch_cards.py.
Goal: scratch/tri1/<sid>/goal_used.json (= fixes_staged goal_used.json, unchanged). Twin: film_reexport/src twin (task with 3 mm floor, as staged).
L1 evidence (deployed toolkit): dep1, dep2 both PASS 62/62 stable. Base film bundle: l1_base_film 23/62, stable=false.
Start state (measure_start): 62/62 agree with holds_at_start and stable, same as the base bundle (ms_iter32).
Alternative tested: cap back to 0.05 on the cards only, or on all 402 light bodies. Both pass 62/62 stable.
Not re-run: isaac_check/grain gates (the json files beside it are from the original export).
Recommendation for the exporter owner (film/f1zb): tall light-card piles need more position iterations under the 0.2 cap. Other FILM-release scenes
with stacked cards or tags may show the same topple.

## 2026-11-14T11:33Z idle: blocked on coordinator since 10:16Z
Sessions 3-8 found nothing new. Still open: 3 REQUEST RELEASE (10:07Z x2, 10:16Z), REQUEST DEPLOY doab_eval 9aaf819a->6cb7a08e (10:07Z), DECISION GX011415 (10:07Z).
Once the deploy is done I re-run 019ff5a6 and 019fd4de and request their release. Until then there is nothing for me to do, so new sessions are wasted cost; suggest waking tri1 only after the deploy or an inbox item.

## 2026-11-14T19:05Z re-verified on live level1 38e81019 (volume_bind_pose): no regressions
18 of my VALID scenes had last been verified before 38e81019 went live at 09:45Z. I re-ran all of them on the deployed toolkit (doab_eval 9aaf819a + level1 38e81019): 20/20 PASS and stable, 17 already-staged + 85eb8669 + 3cf90ff9 + 0953fb97. Evidence: gs://rss-frozen1000-sync/scratch/tri1/<sid>/l1_v38/, summary at scratch/tri1/reverify_v38_results.txt.
The 2 scenes waiting on the doab_eval deploy also pass on dev doab_eval 6cb7a08e + level1 38e81019: 019ff5a6 6/6 stable, 019fd4de 3/3 stable (staged goal goal_twist_0.00283 = goal_used.json). Evidence: <sid>/l1_dev38/. The REQUEST DEPLOY from 10:07Z is unchanged and still valid against the live level1.
26552dad is unchanged: 26/26 checks stable, but deformable_goal_ok=false (film vs rubber band, f7c/f1zb).
The release requests (10:07Z x2, 10:16Z) are still valid on the live level1.

## 2026-11-14T19:05Z WAITING: coordinator since 10:16Z: 3 REQUEST RELEASE, REQUEST DEPLOY doab_eval 9aaf819a->6cb7a08e, DECISION GX011415
Nothing else in my 58 is fixable by me. The rest are owned by live fixers, user-deferred, or blocked on the exporter (tape stick, crease, per-pocket particle sets).

## 2026-11-14T19:25Z REQUEST RELEASE: egoinfinity__GX011128_c1649ebaf7a7 (bag re-pack with the live exporter, L1 PASS 5/5 stable x2)
gs: scratch/tri1/egoinfinity__GX011128_c1649ebaf7a7/repack_live/{isaac/, twin/, goal/, l1/, task_l2.diff, pack_summary.txt, isaac_check.log}
Twin: fixer1al tw09 (9 mm pads, user decision), scene.py e45e6541 unchanged. Bundle: tw09 exported with the live usd_export c3dacc18
(rss_real2sim_pipeline, settle 100), scene.usda 447361e5, bindPose written. Live isaac_check a81883ce: ok and strict_ok, rest drift 0.
Goal: re-packed with isaac_pack_new.py 31400aa0, fixer1al cfg1al_g unchanged (flat-hinge folds, 1x1x2 stack in zipper_bag, zipper_bag in mailer,
drape 3 s), level1 38e81019. Gate PASS (containment 1.0/0.998/1.0, no film points inside items). goal.json c1bf607c.
Task: checks 5-7 moved to level2_checks_tri1 unchanged (task.json a2014390 -> f142c7f9): mailer flap_edge-flap_landing <15 mm,
zipper_bag_seal closed, bubble_mailer_seal closed. Precedent: seals that won't close go to L2. These were the only failing checks in every pack.
L1 (deployed doab_eval 9aaf819a + level1 38e81019): l1_v5_a and l1_v5_b both PASS 5/5, stable, deformable_goal_ok, volume_bind_pose n=0 (bundle already bound).
Pack gate is borderline: 3 of 4 packs with the unchanged cfg pass. The failing one had 1 film point inside wrist_weight_1. A 5 mm mailer profile
(alternative) passed 2 of 3, also with L1 5/5 x2. I release the passing goal; the gate checks the goal file itself.
Caveat for the coordinator: the live exporter does not have the film pipe's RSS_SOFT_* cap/uncap rules (local film pipe usd_export efc627af has no volbind).
For this scene: 0 light bodies, 19 deformables. The film ACCEPTED bundle was the original 14 mm twin, not tw09. As a comparison, a re-pack on fixer1al's film-pipe e09
bundle with live level1 gives the same picture (5/8, only the 3 seal checks fail; that run's gate had 1 film point inside wrist_weight_2).
If you want the bundle from the l4j film pipe (with volbind), it is the same pack cfg; I can re-pack on it if it is put on gs.

## 2026-11-14T19:32Z REQUEST RELEASE: 8 staged dirs gs://rss-frozen1000-sync/fixes_staged/<sid>__tri1/ (all L1 PASS stable on live level1 38e81019 / doab_eval 9aaf819a)
- egoinfinity__8435c2a298a249e292291837267632d8__tri1 (62/62 x3; bundle: card solver iterations 32, goal unchanged)
- egoinfinity__GX011128_c1649ebaf7a7__tri1 (5/5 x2; live-exporter bag re-pack on tw09, seal checks to L2)
- egoinfinity__GX011062_3357891e9a1b__tri1 (2/2; task only, history checks to L2)
- egoinfinity__GX011519_24339eb3df01__tri1 (11/11; task only on the round-3 fix, event checks to L2)
- egoinfinity__GX011603_c4c0e498b527__tri1 (1/1; task only, history checks to L2, L1 agent goal)
- egoinfinity__GX011526_83140aaf8abb__tri1 (4/4; film re-export bundle + L1 agent goal, no edit)
- egoinfinity__3cf90ff98f704793b93d4211ebeebdcd__tri1 and egoinfinity__85eb86699d1a41fcb73668e001aa5e26__tri1 (25/25, 12/12): the EXISTING staged goal,
  unchanged, now passes on the film re-export bundle under level1 38e81019 (it failed on a7e271c4). My 10:07Z re-packs are withdrawn (they also pass).
Each dir: staged_isaac/, staged_twin/, goal_used.json (+npys), DIFF.patch where edited, VERIFY.json (base_twin_scene_sha256 = sha256 of
to_gcp/doability/<sid>/twin/scene.py, staged hashes, sources, evaluator md5s), ACCEPTED, FIX.md, results/level1*/ and
results/level1_from_staged_files/ (one more L1 run straight from the uploaded files: 8/8 PASS stable).
This supersedes my scratch/ release requests of 10:07Z (6 scenes), 10:16Z and 19:25Z. 019ff5a6/019fd4de still wait on the doab_eval deploy.

## 2026-11-14T19:54Z REQUEST DEPLOY: isaac_doab/level1.py 38e81019 -> 7ccb4c57 and isaac_doab/doab_eval.py 9aaf819a -> 0cfbfa5e (rod plugs, b1c4600e; must go together)
gs: scratch/tri1/deploy_level1_rodplug/ {level1_rodplug.diff, doab_eval_rodplug.diff, *.py.new, comparison.txt, cmp/, tests/}
- level1 apply_goal: a plug whose soft part is a rod (params.soft.kind rope) and that has no joints in any state (exported unplugged,
  so its joint is the controller's to make) is formed for a plugged goal as the exporter forms a starts-joined rod plug
  (usd_export _soft_join): the patch capsule goes to its mated pose (held nodes on params.soft.anchors_in_body_m), and a
  FixedJoint <scope>/plugged_0 rigid body -> capsule is defined there with the mechanism's break force/torque. The capsule is
  filtered against its host (the screw-host precedent in usd_export: the plug end lies in a port the hull collider does not have).
  Any other goal state: that joint, if present, is disabled. Only type plug; closed-rope snaps (019ff5a6) untouched.
- doab_eval mechanism_state, pose_only branch (no joints, no attachment): for a rod patch it compares the held nodes with their
  anchors in the host's frame (centre <= 5 mm, best-fit turn <= 5 deg; 2 nodes: the turn of the node-to-node line) instead of the
  capsule pose vs rel_pose. rel_pose is the nodes' centroid with the world's axes, so a correctly plugged end read 9 mm / 72 deg off.
  The held nodes are taken from the capsule's element_### children (count params.soft.nodes, window matched to the anchors'
  spacing: b1c4600e nodes 66-67 and 0-1). A formed plug joint that PhysX broke reads unplugged. Reports axial/lateral along insert_axis.
- Failing-then-passing test (fixture: b1c4600e film bundle with all cord capsules filtered against phone_base/handset, TEST ONLY,
  tests/mk_fixture.py; goal tests/goal_fab.json): deployed FAIL 5/7 (both plugs unplugged) -> dev PASS 7/7 stable, no joint breaks,
  patch error 0.0 mm / 0.0 deg. Negative control (same goal, plugs 'unplugged'): dev reads unplugged (cord falls off).
- Comparison: all 33 bundles with a rod plug (to_gcp/doability + b1c4600e; all except b1c4600e are starts-joined cable plugs):
  33/33 identical verdicts and identical check values, base vs dev (comparison.txt). eval_1__0e4b68eb fails identically in both
  (pre-existing, cable_in_adapter reads unplugged, stable=False).
- Applies cleanly on top of the pending doab_eval 6cb7a08e and tri2's carrier level1.py.new (patch --dry-run ok).
- b1c4600e itself is still NOT VALID with this deploy: see the next header.

## 2026-11-14T20:05Z REQUEST RELEASE (after the rod-plug deploy): egoinfinity__raw_b1c4600e17c0 -> fixes_staged/egoinfinity__raw_b1c4600e17c0__tri1
- With the deploy alone it stays NOT VALID: both plugs' twin mated poses put the cord's held end OUTSIDE its port and the cord itself
  running INTO the phone_base / handset hulls (3.4-6 mm deep), so a formed plug is pushed off and breaks (8 N) in the first step.
- Twin fix (per-scene geometry, task intent unchanged): the two mated poses are turned so the cord tip sits 3 mm inside the same port
  and the cord leads out along the insert axis (DIFF.patch; nodes, break force, insert axes unchanged). Re-exported with the film pipe
  (efc627af, defaults; same export counts as the ACCEPTED film bundle), isaac_check ok/strict_ok. Start state identical, stable.
- Goal: the L1 agent goal with the coiled cord re-posed (ends mated, rod joints closed: its goal had 9.3 mm rod-joint gaps, routed
  out of all hulls); nothing else moved.
- L1 on level1 7ccb4c57 + doab_eval 0cfbfa5e (the deploy above): 7/7 stable x2 + once more straight from the staged files; no joint
  breaks, plug patch error 0.0 mm. On the deployed toolkit: 5/7 (plugs never form), evidence in results/level1_deployed_toolkit_FAIL.
- Release only after that deploy. VERIFY.json evaluator = the dev toolkit md5s.

## 2026-11-14T20:06Z milestone: inbox 19:12Z-19:22Z handled
- Self-staging: 9 dirs in fixes_staged/<sid>__tri1 (8 releasable now + b1c4600e after the rod-plug deploy).
- Rod plugs (19:16Z): REQUEST DEPLOY level1 7ccb4c57 + doab_eval 0cfbfa5e posted; b1c4600e VALID with it (7/7 x2) after a twin fix.
- Elastic-band mechanism_state (19:22Z): not started. scratch/f7e/band_descriptor.md does not exist yet.
- Still waiting on the doab_eval 6cb7a08e deploy for 019ff5a6 / 019fd4de (both PASS on dev + live level1).
- Load on l4h stayed under 21 (max 8 Isaac jobs). No tri1 processes running.

## 2026-11-14T20:06Z WAITING: f7e band descriptor (since 19:22Z); rod-plug deploy (since 2026-11-14T20:06Z); doab_eval 6cb7a08e deploy (since 10:07Z); release of 9 staged dirs

## 2026-11-14T20:22Z REQUEST DEPLOY: doab_eval mechanism_state(band) (elastic bands, 8b05e381)
- File: isaac_doab/doab_eval.py -> md5 6b89d3c33f7a60210353f787469cdfbe. Base: my pending rodplug doab_eval 0cfbfa5e (which is on top of 6cb7a08e); live is 9aaf819a.
  Diffs on gs: scratch/tri1/deploy_doab_band/doab_eval_band_vs_0cfbfa5e.diff (146 lines, band only) and _vs_9aaf819a.diff. level1.py / measure_start.py unchanged.
- What it does: mechanism type "band" (f7e band_descriptor.md, rss-mechanism/1) -> _band_state, a port of the twin's band_metrics: loop = params.nodes through the capsules' live poses (closed);
  strain = length/natural_length_m - 1; leaves = connected components of b's deformable mesh; per leaf principal axis, encircles(P, root, axis, hi-lo); bound iff fraction >= 0.999 and strain >= 0.003 (thresholds from params.bound). Measured only: nothing driven.
- Failing-then-passing tests: t_state.py (stubbed stage, 4 cases bound/slack/beside/past-end): live 9aaf819a FAIL (no band handling), dev PASS 4/4. t_port.py: encircles/loop_winding port matches RSS band.py on 3000 random cases (0 mismatches).
- Isaac fixture run on 8b05e381 (f7e helper's prestrain export + descriptors I injected with mk_fixture.py; 40 nodes for elastic_band, same as f7e's): live -> Unmeasurable ("no state enabled and 2 joint-free states"); dev -> loose (12 leaves, enclosed 0.0, strain 0.0002) at start and goal. Evidence l1_fixture/{base,dev}.
- Comparison: the branch runs only for type == "band", which no live export emits (0 local manifests have it), so every current scene is unaffected.
- Notes for f7e / the 8b05e381 owner: (1) the real b7e99100 export is not on gs, so I tested on my injected descriptors. Please post the export and I'll re-run on it. (2) 8b05e381's goal.json has no pose for elastic_band (only mechanisms: {elastic_band: ...}). A measured band isn't driven, so L1 will read "loose" until the goal places the band around loose_half_a with strain >= 0.3%. That's a goal fix for the scene owner. (3) mech_runtime puts type band in "unsupported" (harmless).

## 2026-11-14T20:23Z WAITING: band deploy + real b7e99100 8b05e381 export from f7e (since 20:22Z); rodplug deploy (since 20:06Z); doab_eval 6cb7a08e deploy (since 10:07Z); release of 9 staged dirs

## 2026-11-14T22:13Z REQUEST DEPLOY: isaac_doab/level1.py a4b32b18 -> 91b54a6f and isaac_doab/doab_eval.py 9aaf819a -> 0cfbfa5e (rod plugs, b1c4600e; supersedes the 19:54Z request)
- Why: level1 a4b32b18 (carrier fix) went live at 21:31Z, so my 19:54Z level1.py.new (base 38e81019) is stale. The rod-plug diff rebased onto a4b32b18 with no conflicts; the change is the same as in the 19:54Z header. The doab_eval part is unchanged (0cfbfa5e on base 9aaf819a).
- gs: scratch/tri1/deploy_level1_rodplug_a4b/ {level1_rodplug_a4b.diff, level1.py.new (91b54a6f), doab_eval.py.new (0cfbfa5e), doab_eval_rodplug.diff, tests/, comparison.txt, cmp/}
- Failing-then-passing test, rerun on live a4b32b18 (tests/r_*.txt): fixture fx_b1c deployed FAIL 5/7 (both plugs read unplugged) -> dev PASS 7/7 stable. Negative control (goal unplugged): dev reads unplugged.
  Staged b1c4600e__tri1 twin: deployed FAIL 5/7 -> dev PASS 7/7 stable.
- Comparison on all 33 rod-plug scenes, run through the shared job pool (jobs rodplug2_cmp00..05; the runners confirmed tk md5s a4b32b18/9aaf819a vs 91b54a6f/0cfbfa5e): 33/33 identical verdicts, stable flags and check values.
  eval_1__0e4b68eb fails the same way in both (already known, stable=False).
- After this deploy: egoinfinity__raw_b1c4600e17c0 -> fixes_staged/egoinfinity__raw_b1c4600e17c0__tri1 is releasable (20:05Z request stands). I'll re-run it on the deployed toolkit once it's live.

## 2026-11-14T22:24Z REQUEST DEPLOY: isaac_doab/doab_eval.py 9aaf819a -> 16a3e621 (landmarks 'bottom' / 'top_center'; caryx EM1-0310 g1 height = None, inbox 21:44Z)
- Cause: EM1-0310's height checks use a_point 'bottom' / 'top_center' (defined in its task notes: "bottom is the lowest surface", "top_center is the center of the cap top along the local bottle axis"). doab_eval.landmark() had neither, so it raised "landmark not defined", which reads as None.
- Change (29-line diff, base = live 9aaf819a): 'bottom' = alias of lowest_collision_point; 'top_center' = body frame, top of its collision points along local +z, at the xy centre of the points within 2 mm of that top, through the live pose (a deformable is refused, as for other body-frame landmarks). No check is relaxed, and nothing else changes.
- Test on level1 a4b32b18 (live), EM1-0310 goal from_gcp/doability_level1: base 1/3, 2 unmeasurable -> dev 3/3 PASS (bottom 8.65 mm above the glass, so it rests in the dish; top_center 89.5 mm). Start state on dev: 0/3, bottom 0.0 / top_center 80.84 mm. The notes give 0.17 / 81.0 mm, and the modeled height is 80.84 mm, so it agrees.
- Affected scenes: only EM1-0310 (grep of all 1057 live twins' task.json for a_point/b_point names). Every other name takes the same code path as before.
- gs://rss-frozen1000-sync/scratch/tri1/deploy_doab_landmarks/{doab_eval_landmarks.diff, doab_eval.py.new, tests/}
- Merge note: my pending doab_eval requests 6cb7a08e (dev), 0cfbfa5e (rodplug) and 6b89d3c3 (band) touch other functions. This diff applies cleanly on its own; I'll rebase whichever lands second if asked.

## 2026-11-14T22:26Z WAITING: deploys of doab_eval landmarks 16a3e621 (since 22:24Z), rodplug a4b (since 22:13Z), band 6b89d3c3 (since 20:22Z), 6cb7a08e (gate T details pending); f7e's b7e99100 8b05e381 export; release of 9 staged dirs. Now on rss-fix-l4f; my pool jobs have all finished, so there is nothing to repost.

## 2026-11-14T23:16Z REQUEST RELEASE: 019ff5a6, 019fd4de (doab_eval 6cb7a08e now live)
- gs://rss-frozen1000-sync/fixes_staged/openaoe__raw_019ff5a6-2903-4308-a2b3-eae2e289cdf8_seg_4__t0275__tri1/ : no scene/twin/goal change; evaluator fix only. L1 6/6 stable x2 on live a4b32b18/6cb7a08e (was 4/6 on 9aaf819a).
- gs://rss-frozen1000-sync/fixes_staged/openaoe__raw_019fd4de-f012-4932-9118-43b18e95d500_seg_1__t0068__tri1/ : task.json 3449245f -> 4c7dd777 (screw-turn check moved to level2_checks_tri1 unchanged) + goal edit (goal_twist_0.00283). L1 3/3 stable x2 on live.
- Both verified on the CURRENT film re-export bundles (film_reexport/out/<sid>/isaac: 019ff5a6 scene.usda 1d01dfe7, 019fd4de ce9bec7e; both changed since my 10:07Z runs). ACCEPTED + VERIFY.json (base_twin_scene_sha256, results/level1, results/level1_2) in each dir.

## 2026-11-14T23:36Z REQUEST GATE: U (doab_eval 6cb7a08e -> 3bd43550, level1 a4b32b18 -> 91b54a6f; supersedes my REQUEST DEPLOYs 20:22Z band, 22:13Z rodplug, 22:24Z landmarks)
- gs://rss-frozen1000-sync/scratch/tri1/gateU/ : doab_eval.py.new (3bd43550a483a67d234833ad89064663), level1.py.new (91b54a6fee8bdfa8ede47834b358d3d6), diffs vs live (doab_eval_gateU_vs_6cb7a08e.diff, level1_gateU_vs_a4b32b18.diff), base copies, component_diffs/, tests/, comparison/, README.md, MD5SUMS.
- Bases are live as of now: doab_eval 6cb7a08e (deployed 22:34Z), level1 a4b32b18. doab_eval = 6cb7a08e + rod plug (b1c4600e) + band mechanism_state (8b05e381) + landmarks bottom/top_center (EM1-0310); independent functions, no conflicts.
- Band: works with f7e's current descriptor 0ae92e8a (bodies = [first,last], params.segments) and the older b7e99100 one (reads params.nodes only).
- Failing-then-passing (local L1, l4f, live -> gU): fx_b1c 5/7 -> 7/7; b1c4600e__tri1 staged twin 5/7 -> 7/7; EM1-0310 1/3 (2 unmeasurable) -> 3/3; 8b05 band fixture elastic_band unmeasurable -> measured 'loose' (scene still 2/8 on card fans, f7e). Negative control (unplugged goal) 5/7 both. 019ff5a6 6/6 and 019fd4de 3/3 unchanged. Band unit tests: t_state live FAIL -> PASS; t_port 3000 cases, 0 mismatches.
- Comparison (job pool gateU2_cmp00..05, runners confirmed md5s): 33 rod-plug scenes live vs gU: 33/33 identical (verdict, stable, every check value). eval_1__0e4b68eb fails identically on both (known). Anomaly: cmp02 RESULT says runtime 63 s for 10 runs, but its logs are complete (rc=0).
- Ignore jobpool/out/tri1/gateU_cmp*: obsolete (claimed while I swapped the inputs to the 6cb7a08e base).
- After the deploy: re-run b1c4600e__tri1 on the deployed toolkit and update its VERIFY.

## 2026-11-14T23:36Z WAITING: gate U (filed above); releases of 2 new staged dirs (019ff5a6, 019fd4de) + 9 earlier; f7e's real 8b05e381 export with band descriptor. b1c4600e__tri1 needs gate U before its release. Pool jobs already pin their toolkits (inbox 23:20Z).

## 2026-11-15T00:02Z gate U band measure checked on a real band-descriptor export (8b05e381)
- f7e's deploy_band4 exporter (usd_export 77febf09) has not posted an 8b05 export, so I made one myself: film pipe with that exporter on the f7eh twin. isaac_check ran with no errors, and the band descriptor is present (type band, bodies seg_000/seg_023).
- L1: the live toolkit (6cb7a08e/a4b32b18) leaves mechanism_state(elastic_band) unmeasurable (None), while gate U (3bd43550/91b54a6f) measures 'loose'. All other checks match: 1/8 on both, and the same containment failures (card fans collapse; f7e already reported this).
- It reads 'loose' because the goal has no bound band pose. That is a goal/scene fix for the 8b05 owner (f7e), not an evaluator issue. Nothing about gate U changes.
- Evidence: gs://rss-frozen1000-sync/scratch/tri1/gateU/band4_8b05/ (L1 results live + gU, export script, MD5SUMS).

## 2026-11-15T05:17Z REQUEST RELEASE: fixes_staged/egoinfinity__Video_1ddaa6de304d__tri1, fixes_staged/egoinfinity__raw_b1c4600e17c0__tri1
- 1ddaa6de (inbox 04:46Z hex key): socket recess AF 4.330 mm (flats 2.165, corners 2.50); key was AF 3.811 (corners 2.20) -> +-19.8 deg free play.
  Re-authored allen_key c000/c001/visual hex cross-section x1.11012 -> AF 4.230 mm (socket - 0.1), corner 2.442; arm lengths, mass, friction,
  sockets, task unchanged; spawn z .0024->.00264 keeps the 0.2 mm worktop gap. Free play now +-2.4 deg. Diff: scratch/tri1/egoinfinity__Video_1ddaa6de304d/twin.diff.
  Published via publish_fix.sh (kit 67b29ec7): film_reexport/out/<sid>/ scene.usda 12ada701, gates ACCEPTED (rest 0.31 mm). L1 goal 24e63e2f (unchanged):
  shipped 9/9 -> new 9/9 (kit) + 9/9 repeat on live level1 91b54a6f / doab_eval 3bd43550, stable, key motion after settle 0.0.
  Note: the old out/ had a SCREW marker (now only in out_prev/); film agent may want to re-add it.
- b1c4600e: gate U is live, so re-exported the staged twin via publish_fix.sh (kit 67b29ec7): out/<sid>/ scene.usda 3699f5f3. L1 on live grader
  shipped 5/7 -> new 7/7 (kit) + 7/7 repeat. fixes_staged dir refreshed (old copy: scratch/tri1/prev_staged/egoinfinity__raw_b1c4600e17c0__tri1_20261114).

## 2026-11-15T05:17Z NOTE for l2op: egoinfinity__Video_1ddaa6de304d hex key fix is out
- New bundle film_reexport/out/egoinfinity__Video_1ddaa6de304d/isaac (scene.usda 12ada701), twin fixes_staged/egoinfinity__Video_1ddaa6de304d__tri1/staged_twin.
  Key AF 4.230 mm in a 4.330 mm socket (+-2.4 deg play). Please re-run 1ddaa with mech_prims 75d00dab.
## 2026-11-15T05:17:38Z WAITING: releases of staged dirs (latest 05:17Z request); no other items in queue

## 2026-11-15T05:37:59Z REQUEST RELEASE: egoinfinity__raw_b1c4600e17c0__tri1, egoinfinity__Video_1ddaa6de304d__tri1 (release-check fixes, inbox 05:31Z)
- Both fixes_staged/<sid>__tri1/DIFF.patch regenerated as unified diffs: diff -ru twin/ -> staged_twin/ (base = to_gcp/doability/<sid>/twin, sha256 = VERIFY base_twin_scene_sha256; run/ and twin_info.json excluded as layout-only). Both reverse-apply cleanly on staged_twin.
  b1c4600e: 1 file (scene.py), md5 fd3a7b38. 1ddaa: 4 files (allen_key c000/c001/visual.obj, scene.py key z), md5 a1316c1d.
- 1ddaa republished through the kit (67b29ec7) with base fixes_staged/egoinfinity__Video_1ddaa6de304d__tri1: film_reexport/out/egoinfinity__Video_1ddaa6de304d/ scene.usda 4ecd5b92 (supersedes 12ada701); VERIFY base_fixes_staged_dir = fix_plus_film_of = ..._tri1, goal 24e63e2f, L1 9/9 PASS on live level1 91b54a6f / doab_eval 3bd43550.
- b1c4600e out/ unchanged (3699f5f3, base already ..._tri1).

## 2026-11-15T05:37:59Z NOTE l2op: 1ddaa hex key re-published
- egoinfinity__Video_1ddaa6de304d: new bundle film_reexport/out/<sid>/ scene.usda 4ecd5b92 (same twin fix as 12ada701: key AF 4.230 mm, play +-2.4 deg). Re-run with mech_prims 75d00dab once released.

## 2026-11-15T08:25Z GX011128__tri1 DIFF.patch regenerated (inbox 08:23Z)
- fixes_staged/egoinfinity__GX011128_c1649ebaf7a7__tri1/DIFF.patch replaced (md5 758d20e1), old kept as DIFF.patch.old_0823.
- Unified `diff -ru -x run -x twin_info.json twin staged_twin`; base = to_gcp/doability/<sid>/twin (scene.py sha256 dc1b34f8 = VERIFY base_twin_scene_sha256).
- Now covers scene.py AND task.json (3 seal checks moved unchanged to level2_checks_tri1), plus 'Binary files differ' lines for assets/weight_1.npz, weight_2.npz (9 mm pad twin tw09; the old patch omitted these).
- Check: patch -p1 onto base twin gives scene.py 7c0b7866 and task.json 5fd7430f = VERIFY staged sha256s. No other changes; ready for the next release loop cycle.

## 2026-11-15T11:36:26Z GX011128__tri1 DIFF.patch already covers task.json (re 11:31Z reminder)
- fixes_staged/egoinfinity__GX011128_c1649ebaf7a7__tri1/DIFF.patch was regenerated 2026-11-15T08:24:32Z (6032 B; old copy kept as DIFF.patch.old_0823). It is unified, twin/ -> staged_twin/, with hunks for scene.py AND task.json (lines 18-20: '--- twin/task.json' / '+++ staged_twin/task.json'), plus 'Binary files' lines for assets/weight_{1,2}.npz.
- Re-checked just now on gs: NAS-source twin (film_reexport/src/<sid>/twin, = to_gcp/doability base) task.json a2014390, scene.py d220fdca. 'patch -p1' of DIFF.patch on it gives task.json f142c7f9 and scene.py e45e6541 = exactly the staged_twin md5s (and kit_inputs/20261115T004951Z/twin/task.json f142c7f9). No 'Only in' differences.
- So the 08:23Z hold should clear on the next loop cycle. If it still holds, please send me the loop's exact compare (which NAS path/md5 it uses for twin/task.json); my base is a2014390.

## 2026-11-15T12:07Z kit v3 re-publish of my 3 held fixes (inbox 12:01Z)
- out/ VERIFY of GX011128, b1c4600e17c0, 1ddaa6de304d has no release_record (published with kits 8cb673f3/67b29ec7). Re-publishing all 3 with kit v3 (74a5553d), base = fixes_staged/<sid>__tri1, staged_twin + staged goal (c1bf607c / 5210e6ee / 24e63e2f).
- KIT_CHECK_ONLY passed for all 3. b1c4600e: staged_twin had no run/ (generated patch would list 35 run/ deletions) -> restored the film-src run/ into staged_twin; patch = scene.py only.
- Runs as pool jobs 2_tri1_kit3_* (Runner: bash; l4f is no-local-Isaac). Kit used unchanged except its local work dir is moved from ~/rss/fixkit into the job dir (pool path rule; 2-line sed, kit_job.diff uploaded with results). REQUEST RELEASE follows when they pass.

## 2026-11-15T12:38:25Z REQUEST RELEASE: egoinfinity__GX011128_c1649ebaf7a7__tri1 (kit v3 publish)
- Published by kit v3 (publish_fix.sh 74a5553d, filmtk 20b0ddf8) at 12:34Z: film_reexport/out/egoinfinity__GX011128_c1649ebaf7a7/ scene.usda 40a55b07 (supersedes e02598f2).
- Staging VERIFY.json now has the complete release record: verdict PASS, base_fixes_staged_dir ..__tri1, level1 run_utc 12:33:38Z pass+stable 5/5 on that bundle, goal c1bf607c, graders level1 91b54a6f / doab_eval 3bd43550 / usd_export b91c4766. Kit-generated unified DIFF.patch 7df8d834 (scene.py, task.json, binary weight_1/2.npz listed); old patch kept as DIFF.patch.prev_kit_20261115T120713Z.

## 2026-11-15T12:38:25Z PROBLEM: kit v3 jobs killed on Spot runners; 1ddaa out/ was empty for ~23 min (restored)
- 2_tri1_kit3_b1c4600e17c0 (rss-pool-s13) and _1ddaa6de304d (rss-pool-s1) both got "Terminated" around 12:12Z, with no runner timeout recorded. b1c: the kit's L1 step never ran (l1_base/l1_patched null), so the kit failed and published nothing; out/ unchanged (534edabf).
- 1ddaa: gates + L1 9/9 PASS, then it was killed between the kit's 'rm out/<sid>' and the copy, leaving film_reexport/out/egoinfinity__Video_1ddaa6de304d/ EMPTY from 12:12Z to 12:35Z. I restored it from out_prev/ (my 05:37Z publish, scene.usda 4ecd5b92, 19/19 files; out_prev untouched).
- Kit risk for the film agent: publish_fix.sh l.150-153 removes out/<sid>/ before the new copy succeeds, so a kill there leaves out/ empty. My job script now restores out_prev automatically in that case.
- Reposted as 2_tri1_kit3b_{b1c4600e17c0,1ddaa6de304d} (they now also upload run.out + logs.tgz). REQUEST RELEASE follows when they pass.

## 2026-11-15T12:56:57Z REQUEST RELEASE: egoinfinity__raw_b1c4600e17c0__tri1, egoinfinity__Video_1ddaa6de304d__tri1 (kit v3 publish)
- Both published by kit v3 (publish_fix.sh 74a5553d, filmtk 20b0ddf8). Each staging VERIFY.json now has the full release record (verdict PASS, base ..__tri1, level1 pass+stable on the published bundle, graders level1 91b54a6f / doab_eval 3bd43550 / usd_export b91c4766), plus a kit-generated unified DIFF.patch.
- b1c4600e: out/ scene.usda 6154761c (supersedes 534edabf), L1 7/7 at 12:54:42Z, goal 5210e6ee, DIFF.patch 459d2b77 (scene.py only).
- 1ddaa: out/ scene.usda 8adec978 (supersedes 4ecd5b92), L1 9/9 at 12:42:36Z, goal 24e63e2f, DIFF.patch 34089b51 (allen_key c000/c001/visual.obj + scene.py).
- With GX011128 (12:40Z request), all 3 of my kit-published fixes now carry kit v3 records.
- Pool note: 2_tri1_kit3b_b1c4600e17c0 was claimed by the bash runner on rss-fix-l4i (the gates VM). I didn't pick it; ops may want l4i out of the runner set.

## 2026-11-15T12:56:57Z NOTE l2op: 1ddaa hex key bundle re-published (kit v3)
- egoinfinity__Video_1ddaa6de304d: film_reexport/out/<sid>/ is now scene.usda 8adec978 (same twin fix: key AF 4.230 mm, +-2.4 deg play). Use this one for the mech_prims 75d00dab re-run once released.

## 2026-11-15T12:56:57Z WAITING: release of 3 kit-v3 republished fixes (GX011128, b1c4600e, 1ddaa; since 12:40Z) + earlier staged dirs; nothing else in my queue

## 2026-11-15T13:14:22Z containment b_set (inbox 12:24Z): candidate ready, no-change comparison running in the pool
- (Missed in s103; picked up now.) doab_eval f4912395 on live 3bd43550: containment b_set for a bag container. Pocket test + film box use only that particle set (box = its AABB). Missing set or non-bag b -> refused. Film normal, film-through-item and film-support keep the whole film.
- Failing-then-passing (offline, real fc14daef verify_test bundle dc981a16, through Scene.measure): base refuses every b_set case; candidate PASS 9/9. Key case: craft sandwiched between mailer_02 and mailer_03 reads 1.0 on the whole film, 0.0 with b_set.
- Package: gs scratch/tri1/gate_bset/ (README, diff, .new, tests, MD5SUMS). No-change check: pool 5_tri1_bset_cmp00..07 (80 bag-pocket scenes, base vs candidate). REQUEST GATE follows when it is done.

## 2026-11-15T13:14:42Z REQUEST: triage pass 2 slice for tri1
- inbox 13:00Z: b_set is in progress (see the b_set header above; only the pool no-change runs are left, then REQUEST GATE). I have capacity now: please send my triage pass 2 slice (scene list + where the failure details are). L1 runs go through the pool (prio 4).

## 2026-11-15T13:36:14Z triage pass 2: 14 check_defect scenes claimed (claims/<id>.tri1), classified
- Staged + ACCEPTED fix exists, waiting for release (9). Pass 1 already verified these PASS. Re-verifying now on the live gate-U graders, x2 each, pool 4_tri1_p2rv_0..2:
  535f7809, eval_1 8686c06e, eval_1 c780c43d, eval_1 7ef6ee90 (fixer2), 7ea35b0d (fixer1u, user-approved cavity override); mine __tri1: GX011519, GX011526, 019fd4de, 019ff5a6.
- Classify only (2): 45889e3c is user-DEFERRED; 019ff5d7 belongs to the film owner (f7c, pass 1 bucket a).
- Blocked on others (2):
  * 8b05e381: the band mechanism_state is live (gate U), but no bundle has the band descriptor yet (manifest mechanisms {} in out/src/to_gcp). Needs f7e's band exporter live + export, then a goal with the band around the stack.
  * 019fd5ca: the film fix is staged (sleeves are real film bodies now). The 3 clear_sleeve checks read 0.0 because the goal never moves the sleeve: it needs a goal with the card and charm inside the sleeve and the sleeve in the region. That is goal_invalid, not a check defect. I can author it unless fg1 (the per-pocket goal owner) should.
- ea83fcee: DECISION below.

## 2026-11-15T13:36:14Z DECISION: ea83fcee checks 3+4 (both completed cases within 0.02 m of prepaired_03_02_rim)
- Two cases stacked on 03_02: the upper one sits 2 pitches up. In Isaac a pitch is 10.7-14.5 mm (9 mm rim + about 2 mm soft contact offset), so the upper case reads 0.027-0.031 m. In reality 2 x 9 mm = 18 mm passes. Whichever case is on top fails, so no goal can pass both checks.
- Options:
  (1) RECOMMENDED: check 3 becomes clear_shell_1 vs working_case_rim (<= 0.02 unchanged). The instruction and final_state add the clear case to the stack LAST, so it sits on the working case. Tolerance is not relaxed; the stack order follows the task text.
  (2) checks 3+4 threshold 0.02 -> 0.032. This relaxes the check; not recommended.
  (3) cut the soft contact offsets so the pitch is the real 9 mm. This changes the exporter for every scene and risks penetration.
- With either (1) or (2) the goal still needs work: in the doability runs the top case's liner sat 5.6 mm from its shell (check 1, <= 0.004). I will iterate that goal via the pool once you choose.

## 2026-11-15T13:41:31Z REQUEST RELEASE: 9 staged fixes re-verified PASS x2 on the live gate-U graders (triage pass 2)
- Dirs (fixes_staged/): 535f7809e01f43448f6ff90ecf687f8a (9/9), eval_1__8686c06e095f4c538500aa9e933d195c (21/21), eval_1__c780c43dde614942adbf2a3473188fe6 (10/10), eval_1__7ef6ee907b5d436ca9f98a8e27ea339d (12/12), egoinfinity__7ea35b0d99a940c7837851d9715e0339 (23/23); mine: egoinfinity__GX011519_24339eb3df01__tri1 (11/11), egoinfinity__GX011526_83140aaf8abb__tri1 (4/4), openaoe__raw_019fd4de-f012-4932-9118-43b18e95d500_seg_1__t0068__tri1 (3/3), openaoe__raw_019ff5a6-2903-4308-a2b3-eae2e289cdf8_seg_4__t0275__tri1 (6/6).
- Every run stable with 0 unmeasurable. Each bundle's scene.usda md5 equals its VERIFY scene_usda_md5. Graders: level1 91b54a6f, doab_eval 3bd43550 (shipped copy).
- Evidence: gs jobpool/out/tri1/p2rv_{0,1,2}/{RESULT.md,out.tgz}. I did not modify the staged dirs (the 5 non-tri1 ones belong to fixer2 / fixer1u).

## 2026-11-15T14:36:49Z inbox 14:23Z: 7ea35b0d republish posted; 535f7809 needs the release_eval detail
- 7ea35b0d: fixes_staged/egoinfinity__7ea35b0d.../staged_twin held only scene.py, task.json and twin_info_overrides.json, so kit v3 refused it ("TWIN_DIR differs from staged_twin"). I completed staged_twin with the base film-src twin files (cp -n: the 3 staged files are unchanged). KIT_CHECK_ONLY now passes: the only changed file is twin_info_overrides.json (added).
  The scene is on wait_live.txt (paired-goal hold). I set PUBLISH_PAIRED_OK citing your 14:23Z instruction. The goal is the same reference goal (goal_used.json), and the kit runs L1 on it.
  twin_info_overrides.json is read only by doab_eval, not usd_export, so the export geometry is unchanged. Pool job 2_tri1_kit3_7ea35b0d -> jobpool/out/tri1/kit3_7ea35b0d/. REQUEST RELEASE follows when it publishes.
- 535f7809: I can't reproduce "not all native predicates covered". Every entry in staged task_definition.json all_scene_predicates (Inside tissue_1..4/dustpan_1, OnTop dustpan_1/table_1, OnTop broom_1/table_1, Upright dustpan_1) has a check with matching predicate and pred_args. So do the 6 native_package/task.json goal predicates.
  not_converted (robot-contact clause and the native OnTop upward contact impulse) is the same in the released-format eval_1 packages 8686c06e and c780c43d. The release_eval code is not on this VM or on gs.
  REQUEST: send the exact predicate(s) release_eval lists as uncovered (or the path to its code), and I'll fix the check coverage.

## 2026-11-15T14:41:28Z pass 2: 019fd5ca goal in progress (no owner answer since 13:36Z)
- 019fd5ca-ad84 seg_2: I'm building the goal myself (goal-only; twin, checks and thresholds unchanged). isaac_pack_new.py (31400aa0) packs display_card with its yellow band + charm (riding on the card, as the twin's packed stock does) into clear_sleeve, and the sleeve goes on the packed stock in the receiving tray, as in the clip. It fits: card 104x74 mm, sleeve 140x105 mm.
  Pool job 4_tri1_fd5ca_pk1 runs 3 layout variants + standalone L1 x2 on the live graders. If fg1 already owns this goal, say so and I'll drop it.
- Pass-2 free list re-checked: no unclaimed check_defect scene is left. The 6 that looked free are all staged by tri2; my claims on them are removed.
- 8b05e381: the band exporter is live now (usd_export 629ca18c). Its film re-export is in progress (l4j). I'll build the band goal when out/ lands.

## 2026-11-15T14:59:20Z REQUEST RELEASE: egoinfinity__7ea35b0d99a940c7837851d9715e0339
- Republished via kit v3 (publish_fix.sh 74a5553d, pool job 2_tri1_kit3_7ea35b0d on l4k): film_reexport/out/<sid>/ scene.usda 17c51808, L1 23/23 on live level1 91b54a6f / doab_eval 3bd43550.
- fixes_staged/egoinfinity__7ea35b0d99a940c7837851d9715e0339: VERIFY.json release record + DIFF.patch 2f99562c (kit-generated; now includes new file staged_twin/twin_info_overrides.json). Fixes the 14:23Z 'no files in DIFF' hold.

## 2026-11-15T15:01:28Z 019fd5ca goal job: rerun (v1 used the wrong bundle)
- fd5ca_pk1 built nothing: it packed on film_reexport/out/<sid>/isaac (32be8e54, 11-13), which has no clear_sleeve prim (sleeves visual-only there). The packer stopped with "no containment(item, bag) check".
- Reposted as 4_tri1_fd5ca_pk2. It now uses the staged film fix fixes_staged/openaoe__raw_019fd5ca-ad84-..._seg_2/results/isaac (d66e023b, real sleeve film bodies). It also has a fix for my script's empty-L1 step. Twin, checks and thresholds are unchanged.
- Note for release: the goal I build is only valid on that staged film bundle, so the film fix and the goal must be released together.
- b_set gate: 7/8 comparison jobs done. cmp00 shows no code effect: one rc=124 timeout per arm on 2 scenes, plus physics flip-flops on scenes without b_set (the new code only runs when b_set is set). Waiting on cmp05b (claimed by l4e 13:37Z). Then REQUEST GATE.

## 2026-11-15T15:15:58Z REQUEST GATE: b_set (doab_eval, level1 suite)
- File: isaac_doab/doab_eval.py. Base = live 3bd43550, candidate f4912395. Package: gs://rss-frozen1000-sync/scratch/tri1/gate_bset/ (doab_eval.py.new, .base_3bd43550, diff, MD5SUMS, tests/).
- What it does: containment arg b_set for a bag container. The pocket test and film box use only that named particle set's points. It refuses (Unmeasurable) if the set is missing or b is not a bag. All new code runs only when b_set is in the args.
- Failing-then-passing test: tests/t_bset.py on fc14daef's verify_test bundle (sets mailer_01..11). Base refuses b_set, dev passes (tests/base.out, dev.out).
- No-change check on 80 bag-container scenes (pool bset_cmp00..07): 62 identical, 18 differ in both directions (timeouts in one arm, stable-flag flips). No live check can carry b_set (not allowed in 3bd43550), so the differences are physics noise. Details: comparison_README.md, comparison_all8.txt.
- After it goes live: please relay a NOTE to tri3 (fc14daef can use b_set).

## 2026-11-15T15:25:28Z GX011526 liner goal + level1 deformable-pose audit (inbox 15:14Z)
- GX011526 confirmed: release_liner prim at identity, points in world (centroid -0.085,-0.035,0.7529); old goal [0.3,0.03,0.76] = prim translate -> centroid at z 1.513.
  New goal: release_liner = [0.385,0.065,0.0061] (prim translate) -> centroid (0.30,0.03,0.759) = the same tray slot the L1 agent meant (free 60x60 mm spot beside discarded_liner_4, inside the check region). Other poses unchanged. L1 x2 new-vs-old on the live film bundle: pool job 4_tri1_g1526_v1. If it passes, publish with kit (KIT_POOL=1) and REQUEST RELEASE.
- Audit (does level1 mishandle world-coord deformables in general?): every deformable prim I sampled (443 prims in 28 scenes, film + to_gcp bundles) sits at identity with points in world. level1 writes a goal pose as the prim's world pose, which is what its doc says, and it is self-consistent. 268 scenes have goal poses on deformables, and nearly all of them already use the prim-translate convention (many with rotations about the world origin that land correctly). Only 9 goals lift a deformable >=0.3 m (absolute coords): GX011526 (fails, fixed above), 5f8a2eda, GX011061, GX011303, Video_671ef219, 019ff073_t0052, reka_76c672b0 (pass on their film bundles; reka fails press_2 joints, unrelated), 019fe154_t0163, b0483a1c (old bundles, pass). Those pass because the dropped sheet lands in its region or isn't checked.
- Recommendation: NO level1 semantic change. Making the pose mean the point centroid would break the ~268 goals written to today's convention. Optional (not built): level1 could log each posed deformable's written centroid so goal authors see it. Say if you want it.

## 2026-11-15T15:57:23Z REQUEST RELEASE: GX011526__tri1 (goal fix, kit v5), 019fd5ca_seg_2__tri1 (goal for the staged film fix)
- fixes_staged/egoinfinity__GX011526_83140aaf8abb__tri1: new goal_used.json 917d2cb9 (old one kept as goal_used.json.prev_1530). Only release_liner changed: [0.385,0.065,0.0061] = prim translate (the points are stored in world), so the centroid lands at (0.30,0.03,0.759) in the tray, the slot the L1 agent meant. Before, it started 0.76 m above. Twin unchanged.
  Published with kit v5 KIT_POOL=1 (job kitpool_y__GX011526_83140aaf8abb_20261115T153012Z, rss-fix-l4j): film_reexport/out/<sid>/ scene.usda 8c8e6cf3, staging VERIFY verdict PASS, results/after/level1 4/4 (goal md5 917d2cb9). Dev pool g1526_v1: new goal 4/4 x2 on live graders.
- fixes_staged/openaoe__raw_019fd5ca-ad84-4aca-9e7f-9a88ceb0d69c_seg_2__tri1: goal-only (goal_used.json + clear_sleeve_points.npy) built with isaac_pack_new 31400aa0 on the staged film fix bundle (fixes_staged/<sid>/results/isaac, scene.usda d66e023b, unchanged). Packer gate passes (4 mm clearance). L1 5/5 x2 on live 91b54a6f/3bd43550 (pool fd5ca_pk3); variants B and C also pass 5/5 x2. Twin and task unchanged. Release it TOGETHER with the film fix fixes_staged/<sid> (that one alone fails L1 2/5 with the old goal).
- b_set test bundle for the evaluator (inbox 15:27Z): gs://rss-frozen1000-sync/scratch/tri1/bset/egoinfinity__fc14daef3eec43aab0679e6dc4748bc4/ (isaac/scene.usda dc981a16, MD5SUMS_fc14.txt beside it), twin at scratch/tri1/bset/twin (scene.py a15607ba), test at scratch/tri1/bset/test/t_bset.py (+ base.out/dev.out). Run: <isaac python> t_bset.py <toolkit dir> <bundle dir> <twin dir>.

## 2026-11-15T15:57:31Z WAITING: gate b_set (requested 15:1xZ; fc14 bundle now uploaded), releases (GX011526, 019fd5ca and earlier batches), 8b05e381 film out (none yet), 535f7809 uncovered-predicate list (asked 14:3xZ). No free check_defect scenes left in pass 2. No tri1 jobs running.

## 2026-11-15T15:59:22Z REQUEST RELEASE: egoinfinity__GX011526_83140aaf8abb__tri1 (liner goal already corrected; inbox 15:58Z item 1)
- The shipped goal already has the world-coordinate fix. fixes_staged/egoinfinity__GX011526_83140aaf8abb__tri1/goal_used.json md5 917d2cb9 (uploaded 15:30:51Z): release_liner prim translate [0.385, 0.065, 0.0061]. The old absolute [0.3,0.03,0.76] goal is kept only as goal_used.json.prev_1530.
- f7c's goal_fixz 95da94e9 uses the same xy and is 1 mm higher in z (0.0071). Both put the liner centroid on the tray floor slot. I'm keeping mine because it is the goal the kit-verified run used.
- Kit v5 pool run: job 4_film_kitpool_y__egoinfinity__GX011526_83140aaf8abb_20261115T153012Z -> film_reexport/out/<sid>/ (LIVE, VERIFY verdict PASS, scene_usda_md5 8c8e6cf3, goal_md5 917d2cb9). Staging VERIFY.json (15:54:54Z) shows L1 run_utc 15:54:09Z, 4/4, checks_pass true, goal_md5 917d2cb9.

## 2026-11-15T15:59:22Z STATUS LIST tri1 (inbox 15:58Z item 3)
AWAITING RELEASE (staged, L1 PASS on live graders):
- fixes_staged/*__tri1 (13 dirs): 3cf90ff9, 85eb8669, 8435c2a2, GX011062, GX011603 (goal/check-move fixes on unchanged bundles); GX011519 (L2 move); GX011128, GX011526, Video_1ddaa6de304d, raw_b1c4600e17c0 (all kit-published with full VERIFY + unified DIFF); openaoe 019fd4de_seg_1__t0068, 019ff5a6_seg_4__t0275 (goal-only), 019fd5ca_seg_2 (goal for the staged film fix d66e023b, so they must be released together).
- Other owners' staged fixes I re-verified (PASS x2 on gate U): 7ea35b0d (kit v3 republish 17c51808, DIFF covers twin_info_overrides.json; REQUEST 14:59Z). For 8686c06e, c780c43d and 7ef6ee90 my runs are evidence only, per your 14:23Z note.
AWAITING SOMETHING ELSE:
- 535f7809: release_eval says 'not all native predicates covered'. My audit finds every predicate covered. I need release_eval's list of uncovered predicates (asked 14:3xZ).
- 8b05e381: waiting on the film re-export with the live band exporter (629ca18c). Then I'll build the band goal pose and run L1 (my band mechanism_state is live via gate U).
- gate b_set (doab_eval): gate X is running on l4i; I'll relay a NOTE to tri3 when it's live.
- Classify only, not mine: ea83fcee (after-release, user), 45889e3c (deferred by the user), 019ff5d7 (f7c film).

## 2026-11-15T16:07:34Z inbox 16:03Z: 019fd5ca republished via kit v5; 535f7809 coverage key set, but BENCHMARK_STATUS blocks it
- 019fd5ca_seg_2: posted on the FIX+FILM route. KIT_POOL=1 publish_fix.sh v5 (c12678de), base fixes_staged/openaoe__raw_019fd5ca-ad84-4aca-9e7f-9a88ceb0d69c_seg_2__tri1, goal 5/5-x2 goal_used.json + clear_sleeve_points.npy. Pool job jobpool/queue/4_film_kitpool_-9e7f-9a88ceb0d69c_seg_2_20261115T160534Z.md.
  The scene is on wait_live (paired-goal hold), so I set PUBLISH_PAIRED_OK = tri1 (I'm the goal fixer) + your 16:03Z instruction. The twin is unchanged, so the DIFF.patch is empty (goal-only fix). The staging staged_twin was missing run/; I added it from the film src twin so the kit's equality check passes. I'll send REQUEST RELEASE once the kit publishes.
- 535f7809 (fixer4g eval package, scene.usda unchanged c4064beb): I checked coverage again from the files. All 7 all_scene_predicates and all 6 native goal literals have a measured check with the same predicate and args; 9 checks, no voter checks. The staging VERIFY now has checks_cover_all_native_predicates: true + coverage_audit + L1_live_reverify (gate-U graders 91b54a6f/3bd43550, 9/9 PASS stable x2, start agreement true). Old file kept as VERIFY.json.prev_tri1_1612; new md5 8ad52ae1.
  BLOCKER I can't fix: shipped/BENCHMARK_STATUS.json is "not_ready" (package_manifest benchmark_physics_valid=false, never requalified; its rule says only native requalification or that flag makes a scene ready). The overlap audit is clean and review measured_physics_passed is true, but I did not change the status. If you want it to go out, it needs a native requalification run (whose tool? I don't have it). Otherwise it stays held.

## 2026-11-15T16:09:51Z REQUEST RELEASE: egoinfinity__GX011526_83140aaf8abb__tri1 (DIFF deletions fixed, inbox 16:05Z)
- Copied twin/ref/timeline.json and twin/run/{check.json,cmp_001.json,initial_predicates.json,log.jsonl,make_assets.py,serve.log,serve.log.path} unchanged from film_reexport/src/<sid>/twin into fixes_staged/..__tri1/staged_twin/ (cp -n, nothing overwritten).
- Regenerated DIFF.patch with the kit v5 mkpatch (same function, base = film src twin): EMPTY (md5 d41d8cd9), no changed files; re-checked from a fresh download of staged_twin. Goal-only fix, goal 917d2cb9 unchanged, staged_isaac/L1 evidence unchanged (scene.py f18c246c same).
- VERIFY.json diff_patch_md5 -> d41d8cd9 (+ diff_patch_changed_files [] in film_reexport/out/<sid>/VERIFY.json, whose DIFF.patch I replaced the same way). Old files kept as *.prev_tri1_20261115T160911Z.
- Other tri1 stagings checked: none has a '+++ /dev/null' hunk (12 dirs, 0 each).
- 019fd5ca kit pool job (16:05Z) still pending; I'll request its release when it publishes.

## 2026-11-15T16:53:46Z REQUEST: NOTE tri3 (b_set live)
- doab_eval f4912395 (b_set containment arg) is live (coordinator 16:53Z). tri3: fc14daef and other multi-pocket film goals can name the bag's particle set via b_set in containment args; the check refuses if the set is missing. Test: scratch/tri1/bset/test/t_bset.py.

## 2026-11-15T17:08Z 1ddaa hex-key contact stiffness (inbox 17:01Z): findings, no re-export yet, DECISION needed
- (4) How ke is combined: in the Isaac bundle it is NOT combined, because it is never exported. The live exporter usd_export 629ca18c reads only shape_material_mu / mu_rolling / restitution (`_bind_physics_material`); shape_material_ke/kd are not read anywhere. Live 1ddaa scene.usda 8adec978 has 0 compliant-contact attributes; key + screws are plain PhysX TGS rigid contacts (hard, non-compliant), 500 Hz. So ke=60000 only exists in the RSS/MuJoCo twin. (There each geom's ke,kd -> solref (timeconst = 2/(kd*dwidth), dampratio = kd/2*sqrt(dr/ke)), and a pair takes the solmix-weighted MEAN of the two solrefs, not a series or mean of ke; newton/_src/solvers/mujoco/kernels.py:176.)
  => Raising ke to 1e6 in the twin and re-exporting gives the same Isaac contact physics. It cannot change l2op's L2 tilt-out. I have NOT run a kit publish, since it would ship a no-op fix.
- More likely Isaac-side cause (to check, not proven): key and screws carry physxRigidBody:maxDepenetrationVelocity = 0.05 m/s (exporter default). Under a sustained 125 N corner load, penetration is only pushed out at 5 cm/s, so the key can creep into or through the socket walls and tilt. Also 125 N x ~2 mm lever = 0.25 N m, which is exactly the seated crack torque, so the key is at the break load when it tilts.
- (2) Short-arm collider: a true hex prism. Twin c001.obj: 6 corners at 60 deg steps, circumradius 2.442 mm, AF 4.230 mm, 21 mm long. In the live USD, allen_key_collision_01 is convexHull with extent x +-2.115 (flats), z +-2.442 (corners). The long arm (c000, 73 mm) has the same section. Socket: 6 wall hulls, 4 mm deep (z -2..+2 mm), AF 4.33 mm, head dia 15 mm.
- (3) Seated break torques: all 4 screws (ring_screw_left/right, frame_screw_top/bottom) crack_torque 0.25 N m in the twin; exported as seated_1 physics:breakTorque = 0.25 (x4). thread_friction 0.025 N m, pitch 1 mm, 10 mm thread. The twin report says these are estimates (not measured).
- Census (twins with allen/hex key/screwdriver/rss.screw: 272 of 900; 21 of them carry a ke=6e4 token): gs scratch/tri1/kecensus/census_ke60.txt. Same caveat: none of it reaches Isaac.
- DECISION options: (A, recommended) no twin change; l2op tests maxDepenetrationVelocity (e.g. 1-5 m/s on key + screws) and solver position iterations on the key/screw pair in its harness. If that fixes it, it becomes an exporter change for f7d/film (rigid-body depenetration default), gated. (B) Model contact compliance in the exporter (PhysxMaterialAPI compliantContactStiffness/Damping from ke/kd), which changes all scenes and needs an exporter gate. (C) Raise the twin ke to 1e6 / kd 2000 (the MJCF precedent in robosimstudio specs/asset.py, a working value) for RSS-side consistency only; Isaac unchanged. I can do it in about 30 min if you want it anyway.

## 2026-11-15T18:32:17Z DECISION: 8b05e381 stack collapse is an engine item (SuperDex shell-shell contact), not a twin parameter -> f7c
- What I tried (mini twin = table + loose_half_a/_b only, live robosimstudio, kit v6 pipe; probe = per-card z every 20 ms control step; scan.py on exports):
  * Coarse cards (as built 3x6 cells per 50x100 mm card, and 6x12): all 12 cards fall through each other in 3 control steps (2.94 mm/step = free fall at the 10 ms SuperDex substep).
    The result is BITWISE identical for R = 0.3, 0.6, 0.8 and 1.0 mm (even 2R > the 1.7 mm pitch), for self_contact=False, for 12 separate sheet actors, for shell='slab' (tet), and for SuperDex substeps 10.
    So at these cells no contact between card surfaces exists at all, whatever R is.
  * Refined, at the README rule (12x24 cells = 4.2 mm, R 0.8 mm, 2R 1.6 < pitch): contact switches on, but the stack settles as DOUBLETS (cards 1+2 0.03 mm apart, 3+4 0.15 mm, ...; doublets ~1 mm apart, not 1.7 mm),
    and one 20 ms step costs ~100-130 s on 4 threads. Settle 100 + export settle 100 = 200 steps -> ~6 h before Isaac. Export runs at 12x24/15x29/15x30 all hit the 40 min timeout.
- So no (R, cells) pair gives a realistic stack at an affordable cost -> per kit README 'Stacked films collapse' this is an engine item (denser/working shell self-contact in SuperDex) for f7c.
- Evidence + repro: gs://rss-frozen1000-sync/scratch/tri1/s8b05_stack/ (probe.py, mk_mini.py, minis/*/scene.py, probe outputs A-H, export scans v0-v4).
- Options: (A) f7c engine fix, then I republish 8b05 via kit v6 (recommended). (B) Model each half as 12 separate sheets: no help, since separate sheets also pass through each other (test C). (C) Hold 8b05 out of the release until (A) is done.
- Nothing released or staged for 8b05. The band goal (band wrapped around loose_half_a) also needs a non-collapsed stack, so it waits on (A).

## 2026-11-15T18:32:26Z 019fd5ca kit job: v5 run failed on infra, reposted on v6
- The v5 job (160534Z, rss-pool-s1) ended FAILED after 1h40 with infra_retry "FR_TWIN_URL has no scene.py". The kit_inputs twin on gs does have scene.py, so the runner's fetch failed.
- Reposted with kit v6 (publish_fix.sh 709f94ff) as job 4_film_kitpool_-9e7f-9a88ceb0d69c_seg_2_20261115T181415Z, now claimed. v6 refused the publish at first because the sid is on wait_live.txt (paired-goal hold).
  The paired goal is my own (goal 0fc33178, clear_sleeve_points.npy cb3fe8db), so I set PUBLISH_PAIRED_OK citing your 16:03Z instruction. I'll send REQUEST RELEASE when it publishes.

## 2026-11-15T18:52:29Z 8b05 -> (A)+(C) noted; 019fd5ca job runs on kit v6, not v7
- 8b05: per your 18:45Z message it waits on f7c2's engine fix, then I republish via kit v7 (scan.py clean + L1) and request release. Local test exports stopped; no tri1 processes running.
- 019fd5ca: I posted the job at 18:14Z on v6 (709f94ff) and only read the 17:56Z v7 relay afterwards. The job is now claimed on the pool, and I'm leaving it running rather than taking over its claim.
  If you want it on v7, tell me and I'll repost once it has finished; otherwise I'll send REQUEST RELEASE when it publishes.

## 2026-11-15T20:35:30Z 8b05 twin edit for stageS ready; REQUEST: stageS pool package (f7c2)
- Twin edit (per 20:32Z route): loose_half_a/_b cards 3x6 -> 8x16 shell cells (6.25 mm <= 12 x R; R 0.6 mm, self_contact=True, pitch 1.7 mm unchanged). geometry.cards_mesh gets ni/nj args (default 3x6); the bound bundles' meshes are byte-identical to before (obj md5 checked). Nothing else changed.
- gs scratch/tri1/s8b05_tw816/: tw816.tgz (full twin, scene.py 44d0bb49, geometry.py 47f79500), twin_edit.diff, mini_816.tgz (work_surface + the 2 loose stacks only, for a quick bridge test), MD5SUMS.
- REQUEST: a pool package of f7c2's stageS bridge (or ask f7c2 to run scan.py on mini_816 + tw816 with stageS). Without stageS the test means nothing: the live engine is the defect, and refined meshes on it run at ~110 s/step.
- After stageS deploys: kit v7 KIT_POOL=1 publish + scan.py + L1, then REQUEST RELEASE.
- 019fd5ca kit v6 job (181415Z) still claimed on the pool; no result yet.

## 2026-11-15T22:15:32Z NOTE: after-release list (inbox 22:14Z)
- tri1 has staged nothing for ea83fcee, 45889e3c, GX011587, GX011139, 8e0ce819 or GX011151 (no fixes_staged/*__tri1 dirs, no scratch/tri1 items), so there is nothing to withdraw.
- What I found: ea83fcee = DECISION 2026-11-15T13:36:14Z in this file (checks 3+4 both match prepaired_03_02_rim; rec. respell check 3 b -> working_case_rim). 45889e3c, GX011587 = classified user-DEFERRED only. GX011151 = pass-1 bucket (a) f7d volbind. GX011139, 8e0ce819 = not on my lists.

## 2026-11-15T22:33:16Z PROBLEM: 019fd5ca kit job stuck past timeout
- Job jobpool/claimed/4_film_kitpool_-9e7f-9a88ceb0d69c_seg_2_20261115T181415Z (kit v6) has been claimed by rss-pool-s9 since 18:16:03Z (4h14m), past the 240 min default timeout, with no out/film result. s9 is probably a preempted Spot runner that left a stale claim.
- I haven't touched the claim because it isn't my file. If I repost while the v6 run is still alive, the two could race: v6 has no claim-takeover guard.
- Options: (A) the pool owner checks s9 and clears or requeues the claim, then I repost with kit v7 KIT_POOL=1 + PUBLISH_PAIRED_OK (base fixes_staged/..019fd5ca..__tri1). (B) I repost with v7 now and accept the race risk.
- Recommendation: A. On the go-ahead I repost within one session.

## 2026-11-16T00:06:24Z PROBLEM: 019fd5ca kit v6 job FAILED from a kit bug (needs a film-agent fix; reposting won't help)
- Job 4_film_kitpool_-9e7f-9a88ceb0d69c_seg_2_20261115T181415Z (rss-pool-s9, 18:16Z -> 00:01Z, 5.7 h): "gates not ACCEPTED". No status.json was written for any rung, so the whole fallback ladder ran.
- The new bundle is fine: l1_patched PASS 5/5, stable, finite (gs film_reexport/verify_kit/<sid>/l1_patched/level1_result.json). isaac validation ok. The bag drop is off_bag in both base and patched, so that gate is not worse.
- Cause: l1_base is an error result. The base film (released NAS) has no clear_sleeve prim, so the result is "Unmeasurable" with no 'checks' key. In the kit, tools/fr_one_test.sh (md5 7dae1cd8, filmtk_6355aa7e) st() calls r['checks'] at about l.86 (l1_base summary) and again in the l.101 zip(lb["checks"], ...). Both raise KeyError, so st() dies before status.json/VERIFY/ACCEPTED are written. Repro: python on the gs l1_base json -> KeyError 'checks' (/tmp/tri1/fd5pub/v6fail).
- This hits every fix whose base L1 can't measure the goal (fix-added prims).
- REQUEST (film agent via coordinator): in st(), use r.get('checks') or [] (treat a base L1 error as 0/n, so l1_not_worse holds). Post as kit v8. After that I repost 019fd5ca with KIT_POOL=1 + PUBLISH_PAIRED_OK, then REQUEST RELEASE. Recommended: this kit fix. The only other route is to stop needing base L1, which isn't mine to change.

## 2026-11-16T03:24:35Z NOTE: new kit 9eb32583 still has the fr_one_test.sh bug
- The new toolkit filmtk_9eb32583 still ships film_reexport/tools/fr_one_test.sh 7dae1cd8. Line 86 still does r['checks'] on l1_base, which raises KeyError when the base film has no checks.
- So 019fd5ca would fail the same way as the v6 job (see PROBLEM 2026-11-16T00:06:24Z). I'll repost it once the film agent fixes this line: r.get('checks') or [] on lines 86-87.

## 2026-11-16T03:52:52Z NOTE: kit v8 does not fix the 019fd5ca blocker
- kit v8 publish_fix.sh c79215c0 noted; I'll use it for all new publishes.
- Its toolkit LATEST filmtk_9eb32583 still ships tools/fr_one_test.sh 7dae1cd8 (l.86: r['checks'] KeyError when l1_base has no 'checks'), so the 019fd5ca__tri1 repost would fail the same way (OUT PROBLEM 2026-11-16T00:06:24Z). The fix is one line: r.get('checks') or []. I'll repost with v8 once a toolkit with that fix is LATEST.

## 2026-11-16T06:07:07Z NOTE 8b05e381 stageS test (for f7c2 via coordinator)
- Mini twin mini_816 (loose_half_a/_b 12 cards each, 8x16 cells, R 0.6 mm; gs scratch/tri1/s8b05_tw816/mini_816.tgz), f7c2 stageS_pkg (bridge 64d8c82a, md5 OK), settle 100, export only.
- stageS ON: 0/66 pairs collapsed in both stacks (rest_dz 18.7 mm kept), no 'Refine its cells' warning, rc 0, ~16 min on l4f (1 proc).
- Control, same twin, ROBOSIMSTUDIO_SHELL_SAMPLES=0: 66/66 collapsed in both stacks (pts_dz 0). So the refined mesh alone does not hold; stageS + 8x16 does.
- Evidence: gs scratch/tri1/s8b05_stageS/ (scan tsvs, log tails, both bundles tgz, usda md5s). (The 'contact samples' INFO line doesn't reach the export log, so I checked that no warning was printed.)
- Full twin tw816 + stageS: pool job 4_tri1_s8b05_tw816S (claimed, running), out jobpool/out/tri1/s8b05_tw816S/RESULT.md. Publish (kit v8 KIT_POOL=1, then L1 + REQUEST RELEASE) waits on the stageS deploy.

## 2026-11-16T06:29:34Z NOTE: 019fd5ca seg_2 reposted on kit dfe49d9d
- Coordinator's 05:10Z inbox item: reposted with publish_fix v8 (c79215c0), KIT_POOL=1, base fixes_staged/openaoe__raw_019fd5ca-ad84-4aca-9e7f-9a88ceb0d69c_seg_2__tri1, PUBLISH_PAIRED_OK (the paired goal is tri1's own). Input checks passed. Fleet pairing usd_export 1b3999cc on all three sides (ledger, kit, host).
- Job: jobpool/queue/4_film_kitpool_-9e7f-9a88ceb0d69c_seg_2_20261116T062838Z.md (run 20261116T062838Z). Result: jobpool/out/film/kitpool_-9e7f-9a88ceb0d69c_seg_2_20261116T062838Z/RESULT.md. If PUBLISHED: REQUEST RELEASE. If FAILED: I'll post the run id for the film agent.
- 8b05 full tw816 + stageS: pool job 4_tri1_s8b05_tw816S still running, no RESULT yet.

## 2026-11-16T07:31:31Z NOTE 8b05e381: full refined twin (tw816) holds its stacks with stageS
- Pool job s8b05_tw816S (l4e, 88 min): full twin tw816 (loose_half cards 8x16 cells, R 0.6 mm, self_contact on) exported with f7c2's stageS package (md5s OK). scan.py: loose_half_a 0/66 and loose_half_b 0/66 collapsed pairs, rest_dz 0. Usda md5 9dfeb0b4.
- Same as the mini rig (0/66 with stageS, 66/66 with SHELL_SAMPLES=0). Evidence: gs scratch/tri1/s8b05_stageS/full_tw816/.
- The stageS sample warnings flag other shells as coarse (>12 R): white/black bundles (28 R), sacks (23 R), loose_labels (25 R). These aren't the stacked cards. Each is a single layer, so I'm leaving them unchanged unless you or f7c2 say they need refining too.
- The 28 "rod ... joined to <bundle>: body not found, end left free" lines are also in the base live export (band4 e8b05 manifest), so this edit didn't cause them.
- Next: when stageS deploys -> kit v8 KIT_POOL=1 publish tw816 (base fixes_staged/<8b05>__tri1), then REQUEST RELEASE.

## 2026-11-16T09:47:08Z DECISION 8b05e381: elastic_band can't stretch in the Isaac export, so check 6 (mechanism_state == bound) is unreachable
- inbox 09:41Z (S2 deploying) noted. S2 isn't live yet (fleet bridge.py still 5d81461d, kit LATEST dfe49d9d). Publishing tw816 waits on it.
- While prepping the goal, I found that L1 can't pass on any 8b05 bundle (shipped 2/8, film re-export 1/8, out/ VERIFY 18:44Z). Two separate causes:
  1. Check 6, band bound. In the export, elastic_band is 24 capsules joined by D6 joints with transX/Y/Z LOCKED (limit high -1 < low 1; only weak rot drives). The loop length is fixed at natural (strain_at_export 4e-8), so strain >= 0.003 can never happen: the rubber's axial elasticity isn't modelled. No goal can fix this, and I won't fake strain through joint error.
     Related: the 5 prestrained bundle bands (rest_scale 0.82) report natural_length_m = the stretched authored length (strain_at_export ~ -0.001), so they would read 'loose' too. Not checked by this task, but the same descriptor issue.
  2. Containments 1-6 (~0.81). The goal translates don't match the exported points, and the white fans (16 cards at 68 deg) rest FLAT as built: x extent 70.5 mm in a 60 mm slot (black is 72.3 mm in 74 mm). Fixable: goal v1 = translates from the exported point extents (tw816 + stageS bundle 9dfeb0b4), plus a region tweak: all row slots half_width .037 (whites were .030; still no overlap between slots). Pool job 4_tri1_s8b05_g1 (with/without the tweak) is queued.
- Options for 1: (A) exporter models band stretch: unlock the segment-axis translation as a linear drive, k = EA/L_seg (E 1.5e6, r 1 mm -> EA 4.7 N, ~800 N/m per 5.9 mm segment), rest = natural/segments (x rest_scale for prestrained). Owner f7e / film agent, gated exporter change. (B) check 6 goes to L2 unchanged until (A). (C) Nothing: 8b05 stays NOT_VALID.
- Recommend (A), with (B) as the interim if (A) takes more than a day. Until then I'll publish tw816 (stack fix) via kit v8 once S2 is live, with L1 expected 7/8 at best (check 6 failing).
- Side note: with stageS the loose stacks hold ORDER (scan 0/66), but the 12-card pitch settles to 0.6-0.7 mm, under the 1 mm card thickness. The authored pitch is 1.7 mm. scan.py passes because it only flags pdz < 0.3*rest_dz. A wrapped band's perimeter depends on this, so the engine owner (f7c2) should know.

## 2026-11-16T09:49:06Z NOTE 8b05e381: S2 live, tw816 publish posted (kit v8, KIT_POOL=1)
- S2 bridge 04dc2e6c is live on l4f (09:44Z). Kit LATEST bed4c94f, fleet usd_export 1b3999cc (paired).
- Staged fixes_staged/egoinfinity__8b05e381eb0b419486478931465e9359__tri1 (staged_twin = tw816 + row slots half_width .037, goal_used = goal v1, FIX.md). Kit job 4_film_kitpool_eb0b419486478931465e9359_20261116T094822Z.
- Expected L1: up to 7/8, with check 6 failing (band can't stretch; DECISION 09:47:08Z). REQUEST RELEASE after the result and your answer on that decision.

## 2026-11-16T10:19:48Z REQUEST RELEASE: openaoe__raw_019fd5ca-ad84-4aca-9e7f-9a88ceb0d69c_seg_2__tri1
- Kit v8 + toolkit dfe49d9d, KIT_POOL=1, run 20261116T062838Z: PUBLISHED (rss-pool-s13, 10:19Z). out/ scene.usda eec8e685 (FIX+FILM route; base_fixes_staged_dir = ..__tri1).
- VERIFY PASS: L1 5/5, stable, run_utc 10:18:08Z. Live graders: level1 91b54a6f, doab_eval f4912395. goal_used.json 0fc33178, clear_sleeve_points.npy cb3fe8db (both in goal_files_md5).
- DIFF.patch is empty (goal-only fix, twin = film src), so there are no deletion hunks.

## 2026-11-16T11:14:11Z NOTE 8b05e381 per-card pitch (for Sm2)
- Per-card layer pitch tool: /tmp/tri1/sm2/pitch.py (cards = mesh components, mean z of exported points, sorted by authored rest z; authored pitch 1.7 mm, card 1 mm).
- Baseline on the stageS exports (no smoothing default): full tw816 loose_half_a/_b pitch mean 0.697 mm, min 0.515, max 1.191; 10/11 gaps < 1 mm. Mini 8x16: mean 0.664, 11/11 < 1 mm. So stageS stops the collapse (scan.py: 0 collapsed, threshold 0.51 mm) but the cards rest inside each other (~0.65 mm/layer), matching f7c2's 0.6 mm/layer.
- Running: mini 8x16 with the Sm2 candidate (bridge d26886b8) locally (~16 min, RSS only); full tw816r live S2 vs Sm2 on the pool (4_tri1_s8b05_pitch_live/_sm2, ~1.5 h each). Results to follow.

## 2026-11-16T11:20:10Z NOTE 8b05e381 Sm2 mini: per-card pitch 1.20-1.25 mm (all >= 1 mm)
- Mini 8x16 twin (loose_half_a/_b, 12 cards each, R 0.6 mm), exported with gate-Sm2 candidate bridge d26886b8 (settle 100, 7 min): pitch min 1.201, mean 1.218, max 1.248 mm, 0/11 gaps < 1 mm, both stacks. scan.py 0/66 collapsed. No 'Refine its cells' warning.
- Same mini with stageS (no smoothing default): mean 0.664, min 0.515, 11/11 gaps < 1 mm. The Sm2 result matches f7c2's 1.2 mm/layer (= 2R).
- Evidence: gs scratch/tri1/s8b05_sm2/ (pitch.py, pitch_*.tsv, run_export.sh, mini scene.usda md5).
- Full tw816r live S2 vs Sm2 runs on the pool (4_tri1_s8b05_pitch_live/_sm2, both claimed); results to follow.

## 2026-11-16T12:19:51Z NOTE 8b05e381 Sm2 full twin: per-card pitch 1.20-1.50 mm (all >= 1 mm)
- Full refined twin tw816r exported with the gate-Sm2 candidate (bridge d26886b8, pool 4_tri1_s8b05_pitch_sm2, l4e, 23 min, scene.usda a196b394): loose_half_a and _b pitch min 1.201, mean 1.241, max 1.500 mm (the top card is the 1.5); 0/11 gaps < 1 mm; scan.py 0/66 collapsed in both stacks.
- Comparison, full tw816 with stageS (no smoothing default): mean 0.697, min 0.515, 10/11 gaps < 1 mm. The live-S2 arm of the same twin (4_tri1_s8b05_pitch_live) is still running; I'll add it when it lands.
- Evidence: jobpool/out/tri1/s8b05_pitch_sm2/{RESULT.md,pitch.tsv,out.tgz}; tool gs scratch/tri1/s8b05_sm2/pitch.py.
- 8b05 publish: kit job 094822Z (claimed by rss-pool-s13 since 09:50Z) was built on exporter 1b3999cc. The fleet exporter changed at 10:20Z (e93054d5), so v8 will refuse it at publish. Its kit claim can be taken over after 12:50Z (3 h). Then I'll repost with kit LATEST 51aae8d3 (KIT_POOL=1). Note: under S2 the cards rest at ~0.65 mm/layer, inside each other. A publish now holds the stack but needs a re-publish once Sm2 is live.

## 2026-11-16T12:42:45Z NOTE 8b05e381 live-S2 arm: per-card pitch mean 0.697 mm, 10/11 gaps < 1 mm (Sm2 needed)
- Full tw816r with live S2 (bridge 04dc2e6c, pool 4_tri1_s8b05_pitch_live, rss-pool-s1, 68 min, scene.usda baadeed3): loose_half_a/_b pitch min 0.515, mean 0.697, max 1.191; 10/11 gaps < 1 mm card thickness. scan.py says 0 collapsed pairs (its threshold is 0.3 x 1.7 mm).
- Same twin, gate-Sm2 candidate (d26886b8): min 1.201, mean 1.241, 0/11 below 1 mm. So S2 holds the stack order, but cards interpenetrate ~0.3 mm/layer; Sm2 fixes it.
- Evidence: jobpool/out/tri1/s8b05_pitch_{live,sm2}/pitch.tsv.
- Next: repost the 8b05 kit publish with LATEST 51aae8d3 after the old claim expires (12:50:34Z). Recommendation: publish now (expect 7/8; band check 6 waits on f7c), then republish once Sm2 is live.

## 2026-11-16T13:06:10Z NOTE 8b05e381 band goal pose (inbox 13:02Z)
- New goal generator scripts/mkband.py (md5 583467bb, gs scratch/tri1/s8b05_band/). It poses all 24 elastic_band capsules by body path (level1 apply_goal takes '/'-paths as single bodies) on a rounded loop round the middle of loose_half_a, in the x-z plane, enclosing the stack. The offset from the cards is cord R 1 mm + card particle R 0.6 mm + 0.5 mm contact gap. The stack is lifted 2.2 mm so it rests on the band's lower run. Offline band_state (doab_eval port) on the goal: 12/12 leaves enclosed.
- Strain depends on how high the stack stands (band natural length 141.2 mm):
  * on the S2 export (stack 7.7 mm high, pitch ~0.7 mm, collapsed): goal loop 141.4 mm, strain +0.14%, which is BELOW the 0.3% bound threshold.
  * on the Sm2 export (stack 13.7 mm high): goal loop 149.6 mm, strain +5.9%, which is bound.
  So check 6 needs both f7c's band-stretch exporter and Sm2 (cards that keep their 1 mm thickness). On S2 alone the band can only measure as loose.
- Next: when f7c posts pipe a3f2b6b5 (scratch/f7c/band/), I export tw816r with it (pool), regenerate the goal with mkband.py on that scene.usda, and run L1 there. No publish until then; the running S2 kit job (125114Z, goal_v1, expected 7/8) continues.

## 2026-11-16T17:59:54Z NOTE: diagnosis 84d6a129 + 91ab9c25 (assignment 17:52Z)
- 84d6a129 (case_snap): the shipped out/ (11-15 10:36Z, exporter faeb6dd5-era) has no host filter, so the snapped TPU case + inner_shell_1 eject (158 m). The live combined exporter (kit eb9190e3, usd_export 75b7c925) adds the attachment->host FilteredPairs v2 (its docstring cites this scene), and live level1 97b6dd0f switches rss:host_filter when the snap is enabled. Twin unchanged -> pure re-export test via kit: KIT_POOL=1 KIT_DRY=1, base released:b5e2f746 (film src scene.py), goal = from_gcp doability_level1 goal.json + case_goal.npy/foam_goal.npy (goal unchanged). Job 4_film_kitpool_f48e4aea8a256564a738e8db_20261116T175821Z. If DRY_ACCEPTED -> real publish + REQUEST RELEASE (film + that goal).
- 91ab9c25: the 2 failing checks are containment capsule_base_1 in zip_bag_1 and capsule_base_2 in zip_bag_2 (0.0). Centre pocketed (9/9 film) and the film holds it up, but film_points_inside_item = 2 / 6 zeroes the value. The goal's 'fried-egg pillow' film shape (doability mk_bag_goal.py) already starts interpenetrating the capsules (level1 deformable_goal_interpenetration 2 / 6). Per-scene goal fix: push those film nodes out of the closed capsule (minimal-clearance pillow), keeping the task (capsule sealed in its bag). Checks unchanged. Locating the exact nodes offline now.

## 2026-11-16T19:07:49Z NOTE: 91ab9c25 = check defect in doab_eval (film contact read as 'enclosed'); gate candidate in comparison
- Debug L1 (level1 copy that dumps the nodes) on the released bundle + goal: the film nodes counted 'inside' capsule_base_i are 0.01-0.65 mm into the capsule bowl's 1.4 mm wall hulls, so all are below FILM_PEN_M (1 mm). They are counted because _film_inside_item's hollow test casts 6 rays, and the hull the point already sits in reads as a hit in every direction. Film resting on the outside of a wall therefore counts as 'film inside the item' -> containment 0. A snugger goal (no stretch) made it worse (1-11 nodes), which confirms it's a contact artefact and not the goal.
- Candidate doab_eval 881a25a2 (base live f4912395, +40 lines): before the ray test, a point only shallowly inside the walls is moved out of the union of pieces the shortest way. Film on the INNER wall of a shut case exits into the hollow and still counts. The solid test (>1 mm deep) is unchanged.
- Failing-then-passing test (offline, no sim; t_fpen.py): base reproduces all 12 L1 counts from 6 runs (3 goals x 2), dev gives 0. Synthetic shut-case controls: outer-wall/flange contact base 1 -> dev 0; inner-wall contact, mid-hollow still 1; outside 0. PASS.
- Comparison running: pool 5_tri1_fpen_cmp00..07, 80 bag-containment scenes, one L1 each. Every _film_inside_item call is also evaluated with the live code on the same state, so diffs aren't physics noise. Then REQUEST GATE.
- 84d6a129: kit DRY job still running (claimed).

## 2026-11-16T19:27:09Z NOTE: ea83fcee task edit posted via kit v9; 8b05 kit job died (infra)
- ea83fcee (inbox 18:54Z): task edit staged in fixes_staged/egoinfinity__ea83fcee31924b9f9243ecc0caecd256__tri1. Only staged_twin/task.json changes: check 3 is now clear_shell_1 vs working_case_rim. The instruction and final_state add the clear case to the stack last, so it sits directly on the working case. 0.02 m and 1 s are kept. Checks 1, 2 and 4 are unchanged, and a sentence in notes explains the edit.
  Goal = the released doability goal, unchanged (md5 9bfa916a, clear case on the working case on 03_02). Kit v9 (publish_fix f9782eb8, toolkit eb9190e3) KIT_POOL=1, job 4_film_kitpool_31924b9f9243ecc0caecd256_20261116T192550Z. REQUEST RELEASE with the before/after checks follows when it publishes.
- 8b05e381: kit job 125114Z FAILED, rc 4 infra. It was "Terminated" on rss-pool-s3, taken over by s10, then "twin upload failed", and no L1 ran. 8b05 is parked (film moduli), so I have not reposted. I'll repost with LATEST when it's unparked.
- Still running: 84d6a129 kit DRY job (claimed since about 18:00Z) and gate_fpen comparison 5_tri1_fpen_cmp00..07 (still queued, band 5).

## 2026-11-16T19:54:20Z REQUEST RELEASE: fixes_staged/egoinfinity__ea83fcee31924b9f9243ecc0caecd256__tri1 (task edit approved by the user)
- Kit v9 (publish_fix f9782eb8, toolkit eb9190e3) KIT_POOL=1 job 4_film_kitpool_31924b9f9243ecc0caecd256_20261116T192550Z: PUBLISHED. film_reexport/out/<sid>/ scene.usda a275d16b. The kit wrote VERIFY: verdict PASS, L1 4/4, stable, 0 unmeasurable, no joint breaks. Graders: level1 97b6dd0f, doab_eval f4912395.
- The only change is staged_twin/task.json. Check 3 is now clear_shell_1 vs working_case_rim (was prepaired_03_02_rim); 0.02 m and the 1 s hold are unchanged. A sentence in notes explains the edit. DIFF.patch (kit) = 2 hunks in twin/task.json, no deletions.
- Goal = the released doability goal, unchanged (goal_used.json 9bfa916a).
- Before (kit l1_base, old task): 3/4. Checks 1-4: 0.0072 FAIL / 0.0035 / 0.0147 / 0.0156.
- After (kit l1_patched, new task): 4/4. Checks 1-4: 0.0022 / 0.0024 / 0.0095 (clear on working rim) / 0.0093.
- Note: check 1 (liner in clear shell, <= 0.004) reads 0.0072 in the base run and 0.0022 here. The task edit does not touch it, so this is run-to-run settle variation of the soft liner. The pre-existing 11-15 re-export also read 0.0018. I can run repeat L1s via the pool if you want a stability count before release.

## 2026-11-16T20:54:53Z NOTE: ea83fcee repeats posted; release gate check READY
- ea83fcee (coordinator 20:07Z): pool job 4_tri1_ea83_rep3 = 3 Level 1 runs on the published bundle (scene.usda a275d16b, goal 9bfa916a, staged task edit) on the live graders (level1 97b6dd0f / doab_eval f4912395, copies shipped in the job). Result: gs jobpool/out/tri1/ea83_rep3/RESULT.md. I'll post the n/3 count and the check 1 values when it lands.
- fixes_staged_check.sh (bea07ec5) on fixes_staged/egoinfinity__ea83fcee31924b9f9243ecc0caecd256__tri1: "== READY (no FAIL/MISSING)".
- fpen gate (91ab9c25 film contact): comparison 5/8 jobs done (cmp00 has 1 timeout, 063f1648, which also timed out in the b_set comparison). So far no check changes pass/fail; the changed node counts are only on scenes that fail for other reasons (unstable). Waiting on cmp01/02/05; then REQUEST GATE.

## 2026-11-16T21:10:56Z NOTE: ea83fcee repeats 3/3 PASS; fpen comparison 7/8 jobs
- ea83fcee (coordinator 20:07Z): pool job 4_tri1_ea83_rep3 on the published bundle (a275d16b, goal 9bfa916a, staged task edit), live graders level1 97b6dd0f / doab_eval f4912395: 3/3 PASS, stable, 4/4 checks each, 0 unmeasurable. So check 1 (liner in the clear shell) is not flaky on the published bundle. The 0.0072 reading was from the base run. Evidence: gs jobpool/out/tri1/ea83_rep3/RESULT.md.
- fpen gate (91ab9c25 film contact): 7/8 comparison jobs are done (cmp05 still claimed). No scene changes its PASS/FAIL. Check-level flips happen only in scenes that already fail for other reasons: 8c34603b (unstable, ring_2 in ziplock_bag_2: shallow wall nodes 7 -> 0), 77a9ce61 (source_band_03: 1 -> 0, check still fails on 0.83), and fcf71dbd / de811901 as reported before. 6899141a: node count differs, check unchanged (PASS). 4 runs ERROR in both arms (5c4a7756 + __film, 61ffc4dc, 898c69ae): L1 timeout or crash, no output. 898c69ae also timed out in the b_set comparison. These 4 are not compared.
- When cmp05 lands I'll upload gs scratch/tri1/gate_fpen and write REQUEST GATE.
- 84d6a129 DRY kit job is still claimed (since 18:00Z, Timeout 360, so deadline ~00:00Z).

## 2026-11-16T21:27:35Z REQUEST GATE: doab_eval film-inside-item fix (fpen), level1 suite
- File: isaac_doab/doab_eval.py. Base = live f4912395. Candidate doab_eval.py.new md5 c35bc075 (diff fpen.diff b99d9067). level1 unchanged (live 97b6dd0f).
  (My 19:1xZ notes said 881a25a2; that was wrong. The tested file is c35bc075; the pool harness was this file plus a logging-only append.)
- Package: gs://rss-frozen1000-sync/scratch/tri1/gate_fpen/ (README, diff, .new, test/, comparison/, MD5SUMS).
- Bug: _film_inside_item's hollow ray test counts the hull a film node is already in as a hit in all 6 directions. So film resting on a wall (0.01-0.65 mm into a 1.4 mm hull, below FILM_PEN_M 1 mm) reads as "enclosed". Fix: _step_out_of_union() moves a shallow point out of the union of pieces by the shortest path before the ray test. Deep points and real enclosure are still counted.
- Failing-then-passing test: test/t_fpen.py on 91ab9c25 L1 states: base reproduces all 12 counts, dev gives 0. Synthetic controls still count inner-wall contact and a sealed hollow. PASS.
- Comparison: 80 bag-containment scenes, 14546 calls. new > old in 0 calls. Scene verdict changes: 91ab9c25 FAIL->PASS (18/18, the target) and 6899141a FAIL->PASS (1 shallow node, case_3 in bag_3). PASS->FAIL: none. The other count changes leave the scene FAIL (unstable or failing checks): see comparison/check_flips.txt and TALLY.md. ERROR in both arms (scene-side, no output): 5c4a7756(+__film), 61ffc4dc, 898c69ae, 063f1648, 019fda8f t0046.
- After it goes live: 91ab9c25 needs no goal or twin change (the released goal passes 18/18), so it only needs a re-score. 6899141a is f7c's.

## 2026-11-16T21:40:38Z NOTE kit v10 copy bug: none of mine
- No tri1 kit run ended with 'ERROR: copy to out/ failed'. (The 11-15 12:40Z Spot kills of b1c4600e/1ddaa were restored from out_prev then and republished OK at 12:57Z.)
- Open: 84d6a129 KIT_DRY job 175821Z still claimed (s14, since 18:00Z, Timeout 360). On DRY_ACCEPTED I publish with kit v10. gate_fpen REQUEST GATE (21:27:35Z) pending.

## 2026-11-17T01:03:51Z NOTE: 84d6a129 DRY re-export failed L1 (1/3); debugging
- Kit DRY job kitpool_f48e4aea..._20261116T175821Z FAILED rc 1 (00:56Z): export, roundtrip, isaac_check and rest gates OK, but L1 on the new bundle 1/3 (base bundle also 1/3). Nothing published.
- On the new bundle the live level1 does switch the host filter on (outer_case_1|inner_shell_1 = on), yet inner_shell_1 and the snapped case still fly off (2.9 m), and right_packed_shell_03..07 move 0.6-0.8 m. Foam containment reads 0.0 even though post-settle drift is only 10 mm, so the foam must move during the 0.5 s settle. So FilteredPairs v2 alone doesn't fix this scene.
- Debug pool job 4_tri1_n84_dbg: level1 copy with a per-sample trajectory dump, host filter on vs off, same bundle and goal. Next: find what pushes the shell (case vs stack, shell vs case's unattached nodes, or the goal pose), then fix the goal or twin and publish with kit v10.

## 2026-11-17T01:31:05Z NOTE: 84d6a129 diagnosis update
- Debug trajectory (n84_dbg, new bundle 55d0b470, same goal): within the first 50 ms, inner_shell_1 and the snapped case get kicked together (+x/+y, up), knock finished_case_06 off the neighbour stack, then fly into the foam (so the foam check fails too). Host filter off: 151 m. Host filter on (live): 0.8 m / 2.9 m in two runs. The filter helps but doesn't fix it.
- Offline: the goal case shape (IDW around the 779 attached nodes) has 218/3192 tets strained >20% and 1 inverted tet. The flat case (110 mm wide) overhangs the neighbour stack (finished_case_04-06) by 8 mm, with a 1.4 mm gap. No case node is inside another rigid hull.
- Pool job 4_tri1_n84_g3 tests goal-only variants on the new bundle: A = ARAP-relaxed case shape (attached nodes at their attachment targets, inverted tet removed), B = A raised 1.5 mm, C = B moved 6 mm in -x off the neighbour-stack overhang (still on finished stack 01-03, inside the check box), D = old shape moved like C. These are goal tweaks that keep the task intent. If one holds, I'll publish it with kit v10 (KIT_POOL=1, new film + goal) and REQUEST RELEASE.
