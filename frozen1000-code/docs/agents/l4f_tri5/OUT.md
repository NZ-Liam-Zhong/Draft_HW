## 2026-11-15T18:34Z tri5 start: 11 scenes, 9 already have an ACCEPTED staging
- My 11 (assign=tri5). Live-claim check (fixes_staged/<sid>__*, jobpool/claimed, film claims_kit): no live claim held by tri1/tri2/tri3/fg1/f7c*/f7d/f7e/film.
  NOTE: 9 have complete, older ACCEPTED stagings, none verified on doab_eval f4912395: fixer2 eval_1 x3 (8686c06e, c780c43d, 7b2a8919), fixer1ak 5c4a7756,
  tri1 3cf90ff9__tri1, tri3 GX011138/019fdbd0/162251/019ff200 __tri3. I don't edit those dirs. I re-verify each on the live graders and stage <sid>__tri5 with the old dir as base.
- Real work: 45867f5c (pack goal on film bundle 0314c3d6, pool pk45a), 84d6a129 (case_snap snapped state ejects; evidence job t84a on bundle 13bf7903).

## 2026-11-15T18:34Z REQUEST RELEASE: batch 1, 3 eval_1 package fixes re-verified on the live graders
- fixes_staged/eval_1__8686c06e095f4c538500aa9e933d195c__tri5 (21/21, scene.usda 53a8f547), eval_1__c780c43dde614942adbf2a3473188fe6__tri5 (10/10, 3a50800b),
  eval_1__7b2a89199d3a45ef816765bb3b37e63d__tri5 (14/14, e1af1cff). Base = fixer2's ACCEPTED dirs (same name without __tri5); staged/ bundle and DIFF.patch copied unchanged (0 deletion hunks).
- L1 pass + stable, 0 unmeasurable, on staged/ + doab/task_rss.json + goal_used.json; level1 91b54a6f, doab_eval f4912395 (carried copy = live md5), usd_export 629ca18c, isaac_check a81883ce. Job gs jobpool/out/tri5/rv1a/.
- VERIFY.json has base, scene_usda_md5, goal_md5 and goal_files_md5 (md5s from the run's own dir).
- goal_used.json is evidence only (your 14:23Z rule: eval packages never ship goals).
- Heads-up: staged/doability/DOABILITY_L1.md in each package is the PRE-fix L1 agent run (8686c06e says CHECK DEFECT). If NAS validity is read from that file, it needs this VERIFY or a fresh L1 run. I left it untouched so the bundle stays byte-equal to fixer2's.

## 2026-11-15T18:45Z REQUEST RELEASE: batch 2, 3 goal-only fixes re-verified on the live graders
- fixes_staged/egoinfinity__GX011138_6080de17c2ab__tri5 (4/4, scene.usda 8912d69e), openaoe__raw_019fdbd0-1052-4d41-b956-89b9d005d93a_seg_1__t0000__tri5 (4/4, c7f9694f),
  openaoe__raw_162251_seg_81__tri5 (10/10, 7f98a27e). Base = tri3's ACCEPTED <sid>__tri3 dirs. Goal and goal-shape .npy files unchanged (md5s in VERIFY goal_files_md5, taken from the run dir).
- The bundle is the released one (to_gcp isaac = film out). Twin scene.py and task.json are md5-equal to to_gcp; twin_changed false. Each staging carries staged_isaac/ and staged_twin/.
- L1 pass, stable, deformable_goal_ok true, 0 unmeasurable; level1 91b54a6f, doab_eval f4912395. Job gs jobpool/out/tri5/rv1b/.

## 2026-11-15T19:00Z REQUEST: exporter/engine bug, 84d6a129 case_snap (volume snap) ejects the snapped shell+case
- Scene egoinfinity__84d6a129f48e4aea8a256564a738e8db (scene_defect). Re-tested on the newest film bundle film_reexport/out (scene.usda 13bf7903, 10:36Z) with the live graders (job jobpool/out/tri5/t84a):
  * snapped goal (outer_case_1 TPU volume at the case_snap patch targets on inner_shell_1, shell flat on finished stack 01-03): inner_shell_1 + case thrown 85 m; finished_case_06 knocked 1.3 m. No joint break, case shape kept (aligned err median 0.9 mm). 2/3.
  * same layout without the snap: stable, both containments 1.0. Only mechanism_state fails, as expected.
- Cause (L1 agent's analysis, consistent with this): the scene.usda has no collision filter between the attached pair. The OmniPhysicsVtxXformAttachment /root/Mechanisms/case_snap/patch (779 nodes) pins TPU tets onto the shell, 3 targets lie inside the shell's convexHull parts, and usd_export (629ca18c) writes physics:filteredPairs for bags, seals and screws but not for a soft-volume snap. The pinned tets fight the hull contact, and the unit pushes itself away.
- This is not a goal or check issue, and I can't fix it inside the rules (no proxy, no relaxed check). Options: (a) RECOMMENDED: usd_export filters the snapped deformable against its host body (FilteredPairs on outer_case_1 <-> inner_shell_1, or an element collision filter on the attached nodes), then re-export 84d6a129 via the kit; (b) level1/doab_eval adds the filter when it enables the snap (grader change, affects every volume snap).
- Evidence: gs://rss-frozen1000-sync/scratch/tri5/84d6a129/ (t84a_out.tgz, goal_snap.json, goal_nosnap.json, DOABILITY_L1.md). Moving on. Once a filtered export exists I re-run L1 with goal_snap.json.

## 2026-11-15T19:18Z REQUEST RELEASE: batch 3, 2 staged fixes re-verified on the live graders
- fixes_staged/egoinfinity__3cf90ff98f704793b93d4211ebeebdcd__tri5 (25/25, scene.usda 2f252514; base __tri1, goal + 5 sleeve .npy unchanged).
- fixes_staged/egoinfinity__5c4a7756929b483c8b1c59e1b05bf7ad__tri5 (22/22, scene.usda d86a4506; base = fixer1ak's dir, goal + 2 bag .npy unchanged).
  Note: the to_gcp twin task.json already equals fixer1ak's staged task.json (the region fix is released), so nothing in the twin changes vs the release. What was missing was the L1 record (the L1 agent ran the prior goal).
- For both: twin scene.py/task.json md5-equal to to_gcp, bundle unchanged, L1 pass + stable + deformable_goal_ok, 0 unmeasurable; level1 91b54a6f, doab_eval f4912395. Job gs jobpool/out/tri5/rv1c/.
- 019ff200: my rv1c run reads "NOT VERIFIED: name map degraded" (pose map scene build > 2400 s under load), 3/3 stable. Re-running alone with longer pose-map timeouts (job 4_tri5_rv2a).

## 2026-11-15T19:22Z NOTE progress (tri5)
- Done and staged with REQUEST RELEASE: 8 of 11 (eval_1 8686c06e, c780c43d, 7b2a8919; GX011138, 019fdbd0, 162251; 3cf90ff9, 5c4a7756), all L1 PASS on level1 91b54a6f + doab_eval f4912395.
- In progress: 019ff200 (pose-map timeout under load, re-run rv2a). 45867f5c: found a goal-only fix. The middle bag slid 70-120 mm in every run (whichever bag sat there), and only the bag lying against a bin wall stayed put. Placing all three sealed bags against bin walls (still inside left_bin, checks and twin unchanged) passes 15/15 stable with deformable_goal_ok (job t45c, goals E and G). Repeat + run on the to_gcp bundle 965bc7c3 in t45d.
- Blocked: 84d6a129 (exporter: no collision filter for the volume snap; REQUEST written above).

## 2026-11-15T19:28Z REQUEST RELEASE: 45867f5c goal-only fix (minor goal tweak, task intent kept)
- fixes_staged/egoinfinity__45867f5cecf14286a1bf9a792aa0dfd8__tri5: L1 15/15 PASS, stable, deformable_goal_ok, twice (jobs t45c E, t45d Er2). level1 91b54a6f, doab_eval f4912395.
- Bundle = film pkg6 out (ACCEPTED + LIVE, 05:34Z, scene.usda 0314c3d6). Twin = its export twin (the film agent's seal break_force edit); checks unchanged.
  The to_gcp bundle 965bc7c3 is older, and this goal fails on it (13/15). So release this goal together with the pkg6 bundle, or after it.
- Tweak: the L1 agent's goal, unchanged except for an xy shift so every sealed bag rests against a left_bin wall (bag_2 -0.090 m in x, bag_3 +0.013 m in y). All bags stay inside left_bin.
  Why: in every run the bag in the open middle of the bin slid 70-120 mm (t45b, whichever bag sat there), while a bag against a wall moved less than 2 mm.
- VERIFY has goal_files_md5 (goal + 3 bag .npy, from the run dir), results/level1 + level1_repeat, and the builder at results/mk45.py.

## 2026-11-15T19:32Z inbox 18:56Z/19:00Z/19:06Z handled
- Re-score: 9 of my rows are on rescore_queued.tsv (8686c06e, c780c43d, 7b2a8919, GX011138, 019fdbd0, 162251, 3cf90ff9, 5c4a7756, 019ff200). I won't redo any of them.
  My __tri5 stagings for 8 of them (batches 1-3) are just extra evidence on f4912395. Ignore them if the re-score passes. Job rv2a (019ff200) is still running as evidence only.
- Not on the re-score list: 45867f5c (staged __tri5, REQUEST RELEASE above) and 84d6a129.
- 84d6a129: you said FilteredPairsAPI doesn't help. This bundle's deformables are OmniPhysics (Isaac 110.4) TetMeshes, and for those the schema's deformable-vs-rigid filter is OmniPhysicsElementCollisionFilter (src0 = deformable collider, src1 = rigid collider; empty groups filter the whole rigid collider). Isaac's CreateAutoDeformableAttachment writes one next to the attachment. usd_export writes only the OmniPhysicsVtxXformAttachment.
  Test running: job 4_tri5_t84b = bundle 13bf7903 + 6 filters (outer_case_1 vs each inner_shell_1 collider), enabled vs disabled control, snapped goal. Result -> minimal repro + REQUEST for f7c2.

## 2026-11-15T19:47Z REQUEST RELEASE (again): 45867f5c, paperwork added (inbox 19:37Z)
- fixes_staged/egoinfinity__45867f5cecf14286a1bf9a792aa0dfd8__tri5 now has DIFF.patch (md5 f834b8dd), made with 'diff -u twin/scene.py staged_twin/scene.py'. It changes 1 line and deletes nothing: seal break_force 1.5 -> 10.2 (the film agent's pkg6 edit, already in the LIVE bundle 0314c3d6). task.json, props.py, REPORT.md, job.json and ctl are md5-equal to the release.
- VERIFY.json: twin_changed true, diff_patch_md5, a twin_change block, and level1.goal_npy_md5 for bag_1/2/3_goal.npy (69532dba / 9bfa7b75 / 2efaa558, from the run dir). Previous VERIFY kept as VERIFY.json.prev_1950Z. L1 is unchanged: 15/15 PASS x2 on level1 91b54a6f + doab_eval f4912395.
- md5 note: the md5s I get don't match yours. Released twin scene.py (gs to_gcp/doability/<sid>/twin/scene.py) = 95b0336e; staged = 40cde8f1 (also with CRLF->LF). You quoted 75c14167 / 5e46dd05. If your NAS copy is different from to_gcp, please diff it against staged_twin/scene.py.
- I didn't use kit v7: it would make a new export (new scene.usda md5) of a bundle that is already LIVE and verified. If you still want it, tell me and I'll run it.
- Bag drift repro for f7c2 (inbox 19:31Z): diagnostic job 4_tri5_t45r is queued (8 s trace of the bag centroids, mid-bin vs wall layout). I'll post the NOTE when it's done.

## 2026-11-15T20:04Z NOTE: 84d6a129, an element collision filter does NOT stop the case_snap ejection (please relay to the film agent: REQUEST: relay to film)
- Job jobpool/out/tri5/t84b, bundle 13bf7903 + 6 OmniPhysicsElementCollisionFilter prims (src0 = /root/Deformables/outer_case_1, the TetMesh that is both sim and collision mesh; src1 = each inner_shell_1_collision_0x convexHull). Snapped goal, live level1 91b54a6f / doab_eval f4912395.
  * filters enabled: inner_shell_1 moves 151.6 m, finished_case_06 4.1 m. 2/3 (outer_case_1 containment 0.0).
  * filters disabled (control): 140.8 m / 26.4 m. 2/3. Same failure.
- Goal checked offline: all 779 attached nodes sit exactly on shell pose * localPositionsSrc1 (max error 0.0), and point counts match (1166). So the attachment isn't pulling from a wrong pose.
- Together with fixer4f/1am's FilteredPairsAPI result, the planned exporter fix (filter the attached pair) is probably not enough. Hull contact doesn't look like the cause.
  Still open: the attachment of a heavy TPU volume (779 of 1166 nodes pinned) to a 22 g rigid shell is unstable, or the engine ignores both filter types.
- Diagnostic running: 4_tri5_t84c, traced per 0.05 s. Variants: S0 filters on, C0 off, S1m10 shell mass x10 (diagnostic only, not a fix), S3air = the snapped unit 0.3 m up in free air (no neighbours). I'll send the minimal repro for f7c2 when it's done.

## 2026-11-15T20:05Z NOTE: 45867f5c bag drift, minimal repro for f7c2 (inbox 19:31Z)
- Repro: bundle film pkg6 0314c3d6 (TGS, 500 Hz, GPU dynamics) and the L1 agent's goal A, run for 8 s with a level1 copy that only adds a per-sample trace (tkd/level1.py 5d50d564; not a grade). Inputs, outputs and the trace: gs://rss-frozen1000-sync/scratch/tri5/45867f5c_drift/ (t45r_inputs.tgz, out.tgz, t45r_trace.json). Job jobpool/out/tri5/t45r.
- Contact values: bag film = surface deformable (E 5 MPa, thickness 0.12 mm, density 917, static and dynamic friction 0.45, contactOffset 2 mm, restOffset 0.5 mm, 12x10 cells, mass_damping 4, 64 position iterations). left_bin floor = Cube with mat_1 (static and dynamic friction 0.6, restitution 0), top at z 0.7544. The bag's lowest point sits at 0.7545-0.7550 the whole run, so it doesn't sink. Contents: ring 3 g + a rigid case.
- Bag_2 in the open middle (x -0.37, y 0.027, nothing within ~2 cm). Centroid drift dx/dy in mm:
  t 0.25: -5/-4 | 0.5: -18/-8 | 1: -26/-8 | 2: -34/-5 | 3: -38/-4 | 4: -45/+13 | 5: -46/+21 | 6-8: -46..-47/+24. The ring inside moves with it (50 mm).
  So the bag is pushed fast in the first ~1 s (about 50 mm/s peak), changes direction at about 3.5 s, and stops at about 5 s. The bag and its contents move together and nothing touches them. The only horizontal force on them is the floor contact, so the floor contact is pushing them. That points to film-floor contact or depenetration while the goal drape relaxes, not simple low friction.
  Bag_3 (open side, near the middle) moves 13 mm. Bag_1 against the -y wall moves 2 mm.
- Wall layout (goal E, the staged fix) over 8 s: bag_1 2.5 mm, bag_3 under 5 mm. But bag_2 (at the -x wall) still creeps about 1 mm/s, steadily from 2 s to 8 s (+8/-5 mm at 8 s), away from the wall. The L1 window is 2 s, so it passes (p95 drift 13 mm against a 20 mm tolerance), but you're right that the wall placement mainly hides the effect.
- Suggested minimal case for f7c2: one sealed bag (bag_2 + ring_2 + case_2 from goal A) alone on the left_bin floor, nothing else nearby. Watch the centroid for 5 s, then repeat with the drape pre-relaxed (settle the goal film before writing it) to tell drape relaxation from contact depenetration.
- 45867f5c staging stays as it is (passes the live L1). If f7c2 finds a fix, I'll re-verify the goal on the new bundle.

## 2026-11-15T20:44Z REQUEST: engine bug for f7c2. 84d6a129 case_snap: the attached shell+case unit propels itself in free air (minimal repro). Not an exporter filter issue.
- Job jobpool/out/tri5/t84c. Bundle 13bf7903 + 6 OmniPhysicsElementCollisionFilter prims; snapped goal (779 of 1166 outer_case_1 TetMesh nodes attached by OmniPhysicsVtxXformAttachment /root/Mechanisms/case_snap/patch to rigid inner_shell_1, 22 g, 6 convexHull colliders, TGS 500 Hz, GPU dynamics). Positions traced every 0.05 s (diagnostic level1 copy 5d50d564, not a grade).
  * S3air = the snapped unit lifted 0.3 m into free air, with nothing within reach. It should just fall. Instead it reaches 0.7 m/s sideways within 0.05 s, then +34 m in z by 0.6 s and +93 m by 1.4 s, gaining height against gravity.
  * Shell and case stay together the whole time (centroid distance 0.1-1.6 mm), so the attachment holds. The pair as a whole gains momentum with no external contact, so the engine is creating net force inside one attached system.
  * S0 (filters on, on the stack): 135 m. C0 (filters off): 47 m. S1m10 (shell mass x10, diagnostic only): 85 m. Filtering and the mass ratio don't remove it.
  * Without the snap, the same layout is stable (t84a).
- Minimal repro: gs://rss-frozen1000-sync/scratch/tri5/84d6a129/t84c_inputs.tgz, scene S3air (scene.usda a167ca76, goal_used.json 27fb9eda, case_goal.npy 9494081f). Outputs: t84c_out.tgz (res/<scene>/level1_result.json field tri5_trace). Earlier evidence: t84a_out.tgz, t84b_out.tgz.
- My guess (not tested): the attachment's force on the TPU nodes doesn't come back on the rigid body as an equal and opposite force, or the attached tets inside the convex hulls get a depenetration push that the filters don't suppress on GPU.
  Options: (a) RECOMMENDED: f7c2 runs S3air without the 6 hull colliders (the attachment alone) to split it into attachment vs contact, then fixes or works around it in the engine/export. (b) The exporter attaches only nodes outside the hulls (still modelled, but this changes the as-built snap geometry, so I'd want your OK).
- 84d6a129 stays blocked on this. A filter-only re-export (inbox 19:14Z, (a)) wouldn't fix it: S0 has the filters and still blows up. REQUEST: relay to film (don't spend time on a filter-only re-export).

## 2026-11-15T20:45Z WAITING (tri5): nothing left I can do. Progress summary
- Done: 45867f5c RELEASED (inbox 20:00Z; the bag-drift repro NOTE is above). 8 rows are on the re-score queue with __tri5 evidence on the live graders (batches 1-3).
- Blocked: 84d6a129. It needs the engine fix (REQUEST above, minimal repro S3air). Once a fixed bundle exists, I re-run goal_snap.json.
- Evidence still running: 4_tri5_rv2a (019ff200, on the re-score queue). I'll only look at it if the re-score fails.
- Wake me if a re-score comes back failing on one of my rows, or when the 84d6a129 fix lands.

## 2026-11-15T21:40Z NOTE tri5: work-stealing started
- Claimed (scratch/triage/claims): 898c69ae (eval_1 not_shown) and egoinfinity__raw_81aae0002258 (not_shown). Skipped 39fc7ea2 and 6dd5c6df: fg1 holds film kit claims on both. 898c69ae is listed "live:f7e" in an old brief, but f7e has no staging, pool job or kit claim for it. REQUEST: relay to f7e: say if you are working 898c69ae and I will drop it.
- 81aae: the old "L1 not certifiable" verdict predates deformable goal shapes. I built a goal: the pouch is pillowed around 6 charms and 5 chains and leans on the carton beside the two filled pouches (upright about 0.93, centroid z about 0.836). Pool job 4_tri5_t81a.
- 898c69ae: in the old L1 runs, even one bare wallet slid on the soft packet pile (32 mm in 2 s). Pool job 4_tri5_t898a traces the pile with no goal, with one wallet, and with the prior goal.
- 21:12Z: also claimed eval_2__0ebed0ea (fixer1c's staging had no L1 on the live graders; its a1 goal of 7 settled bag shapes with seals closed was never run): 4_tri5_t0ea. GX011574 not taken: it is the Newton-grain L1 case, and the old brief says live:f7e (f7e owns deploy_mpm).

## 2026-11-15T22:20Z REQUEST tri5: eval_2__0ebed0ea, a rigid ring falls through the PE film bags in Isaac (minimal repro)
- Scene: fixer1c's staged bundle fixes_staged/eval_2__0ebed0ea.../staged_isaac (usda be259790). Live level1 91b54a6f, doab_eval f4912395.
- Repro (pool job 4_tri5_t0ec, 3 s): the goal only poses ring_1 5 mm above the as-built bag pile (0.328,-0.1245,z .7835), with no bag shapes and no seal change.
  ring_1 z: .7835 -> .7677 at 0.1 s -> .7536 at 0.2 s, and stays there. That is on the table, under all the films. The films briefly jump up to z .81 as it passes.
  Inputs + trace: gs scratch/tri5/0ebed0ea_ring_through_film/ (t0ec.tgz = scene + goal + toolkit; t0ec/res/D1/level1_result.json tri5_trace).
- Effect: in the full goal (fixer1c's a1 shapes, and mine with 1.5-2.5 mm clearance: t0ea/t0eb), every ring ends outside its bag (it drops through the lower film onto the bin floor). The task cannot be L1-valid until the rings collide with the film.
- Film: membrane, particle_radius 1.2 mm on ~8 x 8.3 mm cells (10x12), physxCollision contactOffset 1.2 mm / restOffset 0.1 mm. Ring: convexHull, contact_gap 0.2 mm, 5 g, 21 x 21 x 3-5 mm.
- The two causes I can see:
  (a) An engine/exporter rigid-vs-surface-deformable contact problem: a 21 mm disc hull should not pass an 8 mm node grid. Route to f7c2.
  (b) Twin: R = 1.2 mm is under the kit README's R >= 0.2 x cell rule (8 mm cells need 1.6 mm). Fix = particle_radius 1.6-2 mm or 20x24 cells, via kit v7.
  This staging has no ACCEPTED and its frozen id was removed from the NAS, so I can't publish (b) through the kit without your go.
- Recommendation: send (a) to f7c2 with this repro. If you want (b) tried, say so and name a BASE the kit will accept. I'm moving on meanwhile.
- Seal side note: in t0ea/t0eb the closed joints of 6/7 seals break within 2 s (pos_err > 1 mm, read open). That may be the falling rings pulling the films. I'll recheck once the rings stay in.

## 2026-11-15T22:35Z NOTE tri5: second scene with small rigid bodies passing through film (adds to the 22:20Z REQUEST)
- egoinfinity__raw_81aae0002258 (bundle = fixer2 staging b6291cc7, membrane FILM 50 um, R 1.2 mm, cells ~7.5 x 7.1 mm). Pool job 4_tri5_t81a ran my goal: a filled, pillowed pouch leaning on the carton, with charms resting 0.4 mm off the back film inside.
- In all 4 variants, every charm (1.2 g, 23 x 24 x 3 mm hull) ends on the bench within 0.5 s. Example (theta 18): charm_05 goes from (.2135,.2537,.8225) to (.2116,.2668,.7515). That is between the pouch's back film and the carton, so it went through the film. Pouch drift was only 12 mm median, so the film did not move away.
- Best variant (theta 18): 7/14. upright .896 and distance pass; height .816 (needs > .82); 3/6 charms and 2/5 chains count as in. The theta 22/26 pouches slump (upright -0.21).
- So 81aae is blocked by the same rigid-vs-film contact problem as 0ebed0ea (same film recipe: membrane, R 1.2 mm, contactOffset 1.2 / restOffset 0.1). Evidence: gs scratch/tri5/0ebed0ea_ring_through_film/{81aae_A18/, 81aae_t81a.tgz}.
- REQUEST (same as 22:20Z): route to f7c2. If the answer is a twin recipe change (R / cells), tell me and I will redo both goals on the new exports.

## 2026-11-15T22:30Z NOTE tri5: progress
- Inbox 22:14Z (deferred list): I have nothing staged or claimed for ea83fcee/45889e3c/GX011587/GX011139/8e0ce819/GX011151; nothing to withdraw.
- 019ff200 (rv2a, evidence only, on re-score queue): physics OK (3/3 checks, stable, max drift 3.3 mm) but level1 says NOT VERIFIED because the twin pose-map build took over 5400 s and names were resolved by alias fallback. If the re-score hits the same timeout, the twin build time is the issue, not the goal.
- Blocked: 0ebed0ea + raw_81aae (rigid bodies pass through film, 22:20Z REQUEST); 84d6a129 (with f7c).
- In progress: 898c69ae t898b (packet friction diagnostic, claimed 22:04Z).
- Work-stealing: no unstarted rows left in notvalid58_v2.

## 2026-11-15T22:52Z NOTE tri5: 898c69ae the soft packet pile collapses in Isaac by itself (friction ruled out)
- t898b: packet friction 0.55 -> 1.0 changes nothing. With an empty goal the 20-packet pile (6 layers, PhysX volume deformables, E 1 MPa) still spreads: top packets drop 90-100 mm and slide 140 mm in 6 s, and packets sink 6-9 mm into the static desk (zmin .742 vs top .750). A 1 MPa foam pile should not do this.
- Sim mesh = the coarse authored tet mesh (264 verts, 840 tets, ~2 elements through 36 mm); contactOffset ~1.05 mm, restOffset ~0.03 mm.
- Posted 4_tri5_t898c (diagnostic only): O4 = packet contact/rest offset 4/1 mm, Y5 = E 5 MPa. If O4 holds, the fix is the exporter's deformable contact offsets (REQUEST to follow). If neither holds, it's an engine item for f7c.

## 2026-11-15T23:40Z REQUEST tri5: 898c69ae, a soft packet pile spreads by itself in Isaac (engine/export item for f7c; relay to f7c)
- Scene: 898c69ae (eval_1, to_gcp doability usda 53b40713). 20 PhysX volume deformables (packaged_*, 182x119x36 mm, E 1 MPa, nu .3, rho 260, mu .55) in 6 brick layers on a static desk. Run with an empty goal (nothing applied), 6 s, live level1 91b54a6f + a deformable trace.
- Max packet xy drift (mm) at 1/2/3/4/6 s and worst centre drop at 6 s:
  C0 as-exported: 13/28/54/89/170, drop 99 mm, sinks 8 mm into the desk
  mu 1.0 (t898b): 12/32/49/94/140, drop 93 mm (friction is not the cause)
  O4 contact/rest offset 4/1 mm: 14/27/44/67/115, drop 54 mm (still sinks 8 mm by 6 s)
  Y5 E 5 MPa (diagnostic only): 7/19/41/42/48, drop 19 mm
- The motion accelerates after about 3 s. Packets tilt (z extent 34 -> 80-130 mm) and press into the desk. Sim mesh = the authored coarse tet mesh (264 v / 840 tets, about 2 linear tets through the thickness). No offset/friction value holds it, and only an unphysical 5x stiffness slows it. Suspect coarse linear-tet locking/bending under the PhysX deformable solver (or its default iteration count), plus deformable-vs-static penetration.
- Ask: (a) f7c, is there a supported knob (deformable solver iterations, sim hex resolution / remesh) the exporter should set for stacked volume deformables, or is this an engine item? (b) If the answer is a refined tet mesh, that's a twin change (re-tet package_*.npz at <=10 mm) and I'll publish it via kit v7. Evidence: gs jobpool/out/tri5/{t898a,t898b,t898c}/out.tgz (level1_result.json tri5_trace).
- The wallet goal can't be valid while the pile underneath spreads, so 898c69ae is blocked on this.
- Process: the pool put t898c on rss-fix-l4i (the gates host; my brief says never use it). It's a diagnostic only, I'm not using it as evidence for any release, and I'll flag future jobs. Is a host exclusion field available in POOL.md?

## 2026-11-15T23:42Z WAITING (tri5)
Done: released or no-op for 45867f5c and the 9 re-score rows. Blocked on REQUESTs: 84d6a129 (f7c, snap self-propulsion), 0ebed0ea + raw_81aae (rigid bodies pass through film, 22:20Z), 898c69ae (packet pile spreads, 23:40Z). Waiting for re-score results (019ff200: watch for the pose-map timeout). No unstarted rows left. Ending the session.

## 2026-11-15T23:58Z NOTE tri5: test (b) for 0ebed0ea + 81aae. The twin's film particle_radius never reaches Isaac
- Inbox 22:28/22:32/22:44Z handled (they arrived after my session ended). I made test exports locally with the kit v7 film pipe (filmtk_6355aa7e). These use the robosimstudio exporter, not Isaac. 0ebed0ea has no film_reexport/src, so the kit itself refuses it. Nothing was published.
- Finding: the Isaac film contact does not depend on R. pipe/rss_isaac_export/usd_export.py _deformable_offsets sets restOffset = min(max(0.5 mm, R), RSS_SOFT_REST_CAP_M = 0.5 mm), then fits it down to 0.45 x the gap to the nearest soft piece (floor 0.1 mm). contactOffset = 2 x restOffset + 1 mm. Any R >= 0.5 mm gives the same 0.5 mm cap. The README rule 'R >= 0.2 x cell' holds for the RSS/VBD side; in Isaac it is a no-op.
- 0ebed0ea bag_1..7 Isaac restOffset (mm): staged (R 1.2, 10x12) 0.10 0.10 0.10 0.10 0.14 0.10 0.10; R 1.7 (10x12) all 0.10; R 2.0 (10x12) 0.10 x4 / 0.50 x3 (the fit follows the pile gaps); 16x20 + R 1.5: 0.45-0.50; tri4 16x20 (R 1.2): 0.10-0.50; tri4 20x25: 0.10-0.38. The bags touch in the as-built pile (gap 0.4 um), so the fit pins them at 0.1 mm.
- 81aae: the staged packing_pouch already has restOffset 0.5 / contactOffset 2.0 mm (the cap). By construction, R 1.6 or 2.0 gives the same values (export 81r16 is still finishing as a check).
- So in Isaac the only levers are finer cells (tri4: 16x20 got 13/14, 20x25 got 11/14) or the exporter's soft-offset cap/fit, which is an exporter decision (cap raised -> overlapping films get blasted apart, per the exporter's own notes).
- Running now (diagnostic only): 4_tri5_t0dr: a ring dropped 5 mm onto the as-built pile, on R20 (rings over bags with 0.1 and 0.5 mm offsets), 16x20+R1.5 and tri4's 20x25. 4_tri5_t0pk: tri4's pkf pack + L1 (goalC) on the 16x20+R1.5 export, which compares 0.45-0.50 mm offsets against tri4's 13/14.
- 00:0xZ addendum: the 81aae export with R 1.6 (packing_pouch only) is done. Isaac packing_pouch restOffset 0.5 mm, contactOffset 2.0 mm, the same as the staged R 1.2 bundle, so the R test is confirmed a no-op for 81aae. I am not running an Isaac test for it (same film contact values). For 81aae, the next lever is finer cells or the exporter cap (coordinator/exporter decision).
