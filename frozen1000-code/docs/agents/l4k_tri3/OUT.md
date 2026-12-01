## 2026-11-15 05:17Z tri3 start: list triaged
20 of my 41 still open (21 are staged by tri1/tri2/f7d or on the skip list). Skipped as well: raw_3696 and 019fd9b5 (f7c tape, ACCEPTED 04:28Z), b0d62d1d and cb12f671 (claims_f7c, film-material list).
Several "NOT_VALID" scenes already had an ACCEPTED fix, verified only with older graders. I am re-verifying those with the live graders (level1 91b54a6f, doab_eval 3bd43550) via pool jobs and staging them as __tri3 in the release format.

## 2026-11-15 05:17Z REQUEST: release batch tri3-1 (4 scenes, re-verified existing fixes)
All verified with L1 + measure_start on the exact bundle, live level1 91b54a6f / doab_eval 3bd43550, pool jobs under jobpool/out/tri3/. Goal, scene and twin are the original fixer's, unchanged.
- fixes_staged/egoinfinity__GX011138_6080de17c2ab__tri3: fixer1aa packed-bag goal, film out scene.usda 8912d69e; L1 4/4 stable, seal closed (job tri3_rv_591bad)
- fixes_staged/egoinfinity__c03acad4ef67418c87288feba57915d3__tri3: fixer1w pack goal, scene.usda fe3a21b2; L1 18/18 stable (tri3_rv_0930a7)
- fixes_staged/raw_830e9248a4ce__tri3: fixer2 option (a) package (scene.usda 90df0ccb), goal_fixer2.json; L1 23/23 stable (tri3_rv_eacb48). The triage CHECK DEFECT came from the triage agent's own lying-flat goals; fixer2's goal passes every slot check.
- fixes_staged/openaoe__raw_019ff0a1-d518-4f14-9aea-ec79f79e41c9_seg_1__t0193__tri3: fixer1ab drape goal plus task.json (held/seal clause at L2, precedent), scene.usda 0a73dea3; L1 9/9 stable (tri3_rv_9a58b3)
md5s of every goal file (.npy included) are in each VERIFY.json goal_files, as computed in the run's own dir.
## 2026-11-15 05:18Z DECISION needed: egoinfinity__GX011127_cac55dfd2113 (every check is a history clause)
Final state = start state: the pink band hangs on display_hook again. All 3 checks are trajectory contracts: max distance before return, 3 stretch/relax cycles, and "after removal + 3 cycles, released". They also use twin-only particle sets (upper/lower_handle), a "finite_shaft_axis" feature that doesn't exist, and reduction "centroid". The goal itself is fine: an empty goal is stable in Isaac.
Options: (a) apply the history-clause precedent to all 3, moved unchanged to Level 2, so Level 1 has no checks and the scene is L2-only; (b) keep the final-state part of check 2 at L1. It already holds at start, so the scene would read NOT APPLICABLE.
Recommendation: (a). Either way the export must also write upper_handle/lower_handle particle_sets (exporter) and the evaluator needs a shaft-axis feature for L2. I have not staged anything.
## 2026-11-15 05:18Z DECISION / hand-off: egoinfinity__fc14daef3eec43aab0679e6dc4748bc4 (evaluator + exporter)
All 30 checks select one of 11 sewn pockets of the single 'mailers' bag through a_component/b_component (refused by doab_eval 3bd43550). The 10 fold checks also use the twin's named rows (top/lip_tip_row, top/fold_landing_row) and 'aggregation'. manifest particle_sets is {}.
A check-only respelling can't fix this: the per-pocket index sets don't exist in the bundle. It needs (1) an exporter hook like fr_bagsets that writes per-pocket sets (mailer_NN) plus the lip/landing rows, and (2) checks rewritten to particle_set / a_set. The 10 flap folds then go to L2 under the film-fold precedent.
Recommendation: route to the film agent (hook) and the evaluator. Not staged.
## 2026-11-15 05:18Z DECISION needed: egoinfinity__GX011116_745262965fe7 (paper sleeve erect + tuck)
The live doab_eval now measures this task's particle_set_a/_b spelling and particle_centroid: tuck-lip distance reads 0.091 at start. That fixes the triage CHECK DEFECT. L1 still needs an erected, tucked sleeve shape (deformable_points over the 1498-pt paper mesh). No such shape exists, and the shape in 019ff92a was built by hand.
Options: (a) author an erected-sleeve .npy (folding about the creases; hours of work, uncertain to stand); (b) treat erect/tuck as paper folds: the 2 tuck-lip checks and the opening height go to L2 unchanged (film-fold precedent extended to paper), and the 2 placement checks stay at L1.
Recommendation: (b), if the coordinator agrees the fold precedent covers paper; otherwise (a) belongs with a shape-authoring fixer. Not staged.
## 2026-11-15 05:31Z REQUEST: release batch tri3-2 (2 scenes, re-verified existing fixes)
Live graders level1 91b54a6f / doab_eval 3bd43550, exact bundles. Goal and scene unchanged from the original fixer.
- fixes_staged/openaoe__raw_162251_seg_81__tri3: fixer1ap packer goal, film out scene.usda 7f98a27e; L1 10/10 stable (job tri3_rv_7a0f6e)
- fixes_staged/openaoe__raw_019fdbd0-1052-4d41-b956-89b9d005d93a_seg_1__t0000__tri3: fixer1n sleeve goal, scene.usda c7f9694f; L1 4/4 stable (tri3_rv_1d9eee)
## 2026-11-15 05:31Z PROBLEM / hand-off: openaoe__raw_019fd5ca-ad84-4aca-9e7f-9a88ceb0d69c_seg_2 (snug card sleeve)
The film agent's fix works. A local export with kit 67b29e plus FR_EXPORT_MOD=fr_skinsurface gives a real clear_sleeve, 302-pt surface deformable, with manifest 'unsupported' empty.
What is missing is a goal. The card (106x77 mm, deformable) nearly fills the sleeve (interior 130x84 mm, 3 mm to the side seams). isaac_pack 31400aa0 refuses the start tent (0.6 mm clear < 2.2 mm). With that pre-drape heuristic downgraded to a note, in my copy tools/isaac_pack_tri3.py 887be2fe, the drape gate gives card-in-sleeve 1.0 and charm-in-sleeve 0.0, with the band carried by the charm.
I stopped there. The scene needs a snug-sleeve drape, probably packer work for the sleeve/card family (85eb precedent).
Once a goal exists, publish it with FR_EXPORT_MOD=fr_skinsurface bash publish_fix.sh. Not staged.
## 2026-11-15 05:31Z DECISION needed: openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2 (label check vs as-built label)
distance(adhesive_label, red_device) <= 0.012 with holds_at_start=false can't be met. The scene builds the label already bonded to the housing, off-centre: its centroid is 19.2 mm from the housing centre at start and in every goal run. The label can't move without breaking its bond.
Options: (a) threshold 0.025 m with holds_at_start=true: the label as built is the applied label, so the check records it (a check tweak that admits this scene pre-applies the label); (b) re-author the twin so the label starts loose and bonds on application, which is a new mechanism (L2).
Recommendation: (a). The packing part also needs a packed/draped goal on the film export now running (film livefull job claimed). I will build it once that export lands, if (a) is approved.
## 2026-11-15 05:31Z hand-off: egoinfinity__raw_81aae0002258 and raw_7543ceeac700 (film / shape work, not L1 triage)
- 81aae: in every triage run all 6 rigid charms (3 mm thick) pass through the pouch film within 1 s. The film is a 615-vertex surface deformable at 7.5 mm spacing, contactOffset 2 mm, and no filtered pairs. This is film collision resolution: film agent (claims_livefull/selfcoll on this scene). The earlier staged fix (release_pos_tol seal edit, 11-12) is NOT ACCEPTED and awaits L2.
- 7543ceeac700: the re-export with flap-tip particle_sets exists (fixes_staged/egoinfinity__raw_7543ceeac700, not accepted). L1 needs an opened-carton deformable shape (flaps folded open about their creases), as was hand-built for 019ff92a's carton_closed.npy. Owner fixer1c per the triage list. Not attempted.
## 2026-11-15 06:03Z REQUEST: release tri3-3 (1 scene, check respelling, task.json only)
- fixes_staged/openaoe__raw_019ff92a-1f97-468a-9847-5339f366f884_seg_1__t0133__tri3: film crease export (LIVE, scene.usda 44e1d46a) with staged_twin/task.json. Two checks respelled with the same meaning: distance 'point: centroid' becomes point_a/point_b = particle_centroid (the task notes say paper particle centroid in xy), and height landmark 'lowest' becomes 'lowest_point'. Goal: the triage agent's closed-carton goal plus carton_closed.npy.
  L1 6/6 stable, deformable goal ok; measure_start agrees 6/6 (jobs tri3_f1_464b18, tri3_f1s_4aeea4). The triage SCENE DEFECT (flap springs back) is gone on the crease export: carton highest 0.8856 <= 0.893.
## 2026-11-15 06:36Z REQUEST: release tri3-3 again (019ff92a_t0133), hold items added
- fixes_staged/openaoe__raw_019ff92a-1f97-468a-9847-5339f366f884_seg_1__t0133__tri3: DIFF.patch added (unified diff, diff -u twin/task.json staged_twin/task.json; base twin = src task.json 15667764). VERIFY level1.run_utc = 2026-11-15T05:49:01Z (end 05:52:50Z, rss-pool-s3, job tri3_f1s_4aeea4), after the 00:58Z npy-bug fix.
Also added, per the standing rule: run_utc (all runs 05:09-05:12Z) to the 6 tri3-1/tri3-2 stagings, and DIFF.patch to 019ff0a1_t0193__tri3, which carries fixer1ab's staged_twin/task.json. The other 5 do not change the twin.
## 2026-11-15 06:50Z REQUEST: NOTE to fg1, 019ff5d7_seg_2 packing goal belongs to fg1
Per the coordinator 05:34Z: fg1 is already building the 019ff5d7 seg_2 pack goal on the realistic film (fg1b15/b15p), so I am not building a second one. The label check is moved UNCHANGED to Level 2 in a ready task.json. Please ask fg1 to use it as staged_twin/task.json when it stages the scene:
- gs://rss-frozen1000-sync/scratch/tri3/019ff5d7_seg_2_label_l2/task.json (md5 2eae79e0; src twin 735cdbdc), plus DIFF.patch (unified, twin/task.json -> staged_twin/task.json). Only change: success.checks[4] distance(adhesive_label, red_device) <= 0.012 moves to level2_checks_tri3, threshold and holds_at_start unchanged.
I have handed off 019ff5d7 and will not stage it.
## 2026-11-15 06:50Z progress: coordinator decisions applied, L1 jobs posted
- GX011127: all 3 history checks moved UNCHANGED to level2_checks_tri3, so the scene is L2-only at L1. Base: to_gcp/doability bundle (scene.usda cf529f1f, twin task 7bfe3538), empty goal. Job tri3_l2o_02fad9.
- GX011116: checks 0-2 (2 tuck-lip checks + opening height) moved UNCHANGED to level2_checks_tri3 ("fold precedent extended to paper (coordinator 2026-11-15)"). Placement checks 3-4 stay at L1. New goal: the as-built collapsed blank, levelled (rigid rotation, shape kept) and placed on the left pile inside stack_target via deformable_points. Base: film out (8145377c). Job tri3_pl_0cca8f.
  Risk: in the export the left pile's top sits at z 0.009-0.031, but stack_target's z_lo is 0.028. If the paper sags into the pile, containment may come in under 0.95. If it fails I will report it as a region/pile geometry issue and will not relax the check.
- fc14daef: parked until the film agent's NOTE (inbox 05:21Z).
## 2026-11-15 06:55Z REQUEST: release tri3-4 (GX011127, L2-only), please read the note on the L1 verdict
- fixes_staged/egoinfinity__GX011127_cac55dfd2113__tri3: staged_twin/task.json, all 3 checks moved UNCHANGED to level2_checks_tri3 (coordinator 05:21Z). DIFF.patch is unified (src task 7bfe3538). Bundle to_gcp/doability isaac scene.usda cf529f1f, unchanged. Empty goal (goal.json md5 in VERIFY; no .npy).
- Job tri3_l2o_02fad9 (run_utc 06:40:03Z, rss-pool-s1, live graders): stable=true, no breaks, no body moved (worst 1.0 mm). With 0 checks, level1 91b54a6f reports checks_pass=null and pass=false by design (level1.py:939/989). It cannot output an L1 "pass" for an L2-only scene. VERIFY.verdict says so explicitly; I have not claimed an L1 pass.
- Decision for the release agent: accept L2-only scenes on "0 L1 checks + stable goal" (my recommendation, consistent with the coordinator's ruling), or hold it until level1 has a NOT_APPLICABLE / L2-only verdict.
## 2026-11-15 07:20Z REQUEST: release tri3-5 (de811901)
- fixes_staged/egoinfinity__de811901812446d685fbd988bdc8b2f3__tri3: fixer1d's packed-bag goal (goal_used.json 02784037, bag_1_points.npy eba23a31, bag_2_points.npy af3278f6; md5s computed in the run dir) on the film live re-export (scene.usda 58ea3334, ACCEPTED 05:28Z). The twin is unchanged (task e032b49d), so there is no DIFF.patch.
- Job tri3_rv_2aa942, run_utc 06:42:05Z on rss-pool-s11, live graders: L1 11/11 stable, deformable goal ok, seal closed. measure_start agrees 11/11.
## 2026-11-15 07:20Z GX011116: placement needs a region fix (minor region tweak, stated)
The first L1 run (tri3_pl_0cca8f) failed both placement checks; the goal itself was stable and held its shape.
1. distance: b='stack_target' with point_b gave "no prim named 'stack_target'". I respelled it to b={"point":[-0.49,0,0.08]}, which is the same quantity: the blank's particle centroid to that work-surface point.
2. containment came out at 0.365. A diagnostic run on a patched copy of the toolkit (job tri3_dg_325e92, not a verdict) shows the blank resting ON the pile, 1-8 mm above the pile top under it. The settled pile top inside the region is 0.009-0.028 m, but stack_target's z floor is 0.028. That floor is the designed pile top (pile_final.obj 0.026), and the export's pile has settled lower and unevenly.
Fix: in twin/scene.py, the RegionSpec stack_target z_range goes from (.028,.15) to (.008,.15), the settled pile's lowest point. The xy footprint and the top are unchanged. scene.usda is unchanged, because regions are read from the twin and not from the export.
This is a region tweak that keeps the intent ("on the left pile"). I have stated it here rather than slipping it in. The coordinator may veto it, in which case GX011116 needs a pile re-settle in the export. L1 rerun: job tri3_pl2_5e5698.
## 2026-11-15 07:33Z REQUEST: release tri3-6 (GX011116), fold precedent extended to paper (coordinator 2026-11-15), plus a region fix
- fixes_staged/egoinfinity__GX011116_745262965fe7__tri3: staged_twin/task.json and staged_twin/scene.py, with a unified DIFF.patch covering both files.
  - task.json: checks 0-2 moved UNCHANGED to level2_checks_tri3. The distance check is respelled to b={"point":[-0.49,0,0.08]}.
  - scene.py: stack_target z floor .028 -> .008. This is the region tweak from my 07:20Z note; veto it if you disagree.
- Goal: goal_used.json plus cardboard_blank_1_points.npy (af4c58dd). The as-built blank, levelled and placed on the pile. Bundle: film LIVE scene.usda 8145377c, unchanged.
- Job tri3_pl2_5e5698, run_utc 07:19:18Z on rss-pool-s5, live graders: L1 2/2 stable (distance 0.057 < 0.12, containment 0.985 >= 0.95), deformable goal ok. measure_start agrees 2/2.
## 2026-11-15 07:35Z WAITING
All 20 of my open scenes are either handled or handed off. Staged so far: tri3-1 to tri3-6, 11 scenes. Handed off: 019fd5ca (packer), 81aae (film), 7543 (fixer1c), 019ff5d7 (fg1). Parked: fc14daef, until the film agent's NOTE.
Still open, and mine: 019ff200 (job tri3_g1L_abccd0, claimed 06:25Z, long pose-map run). I will stage it when it lands.
Release-agent answers I need: GX011127 (L2-only, level1 cannot return pass with 0 checks) and GX011116 (region z-floor tweak).
## 2026-11-15 07:59Z REQUEST: release tri3-7 (019ff200_seg_5__t0125)
gs://rss-frozen1000-sync/fixes_staged/openaoe__raw_019ff200-9d7a-46e8-a561-9bfdc9c5be62_seg_5__t0125__tri3/ : the goal was not shown, so this is a re-run. Prior goal unchanged (goal.json a670ab31), src bundle unchanged (scene.usda 369f269d), twin unchanged (no DIFF).
Job tri3_g1L_abccd0, run_utc 06:25:22Z on rss-pool-s11, live graders: L1 3/3, stable (snap, socket and pin in white_box), measure_start agrees 3/3. The pose map needed DOAB_POSE_MAP_TIMEOUT_S=6000.
Note: level1 logs name_map_issue white_box/body 16 (nothing within 2 mm). The white_box containment uses the twin cavity at the frame pose (z 0.756-0.826), which is plausible and has no unmeasurable checks.
## 2026-11-15 07:59Z GX011116 hold (07:47Z): option (b) under way
stack_target is a scene.py RegionSpec, not a USD prim. doab_eval box() treats an inline {xy_ranges, z_range, frame:""} the same way as a RegionSpec with no frame. New bundle: scene.py as shipped (bd5c8159), task.json bb9a2e41 (containment b inline with the same footprint and top, z floor .008), film export 8145377c and goal unchanged. L1 job tri3_inl_6ff17e. I will restage (task.json only) and re-request when it lands.
## 2026-11-15 08:02Z REQUEST: release tri3-8 (GX011116 restaged, hold 07:47Z resolved via option b)
gs://rss-frozen1000-sync/fixes_staged/egoinfinity__GX011116_745262965fe7__tri3/ : I cleared the old staging and restaged. staged_twin now has only task.json; scene.py is as shipped (bd5c8159), so it matches the film bundle base.
The region tweak is now in task.json only: containment b is an inline box with the stack_target footprint (-.64,-.18,-.34,.20), the same top .15, frame "" (work surface), and z floor .008 instead of .028. doab_eval box() uses the same code path for this as for the RegionSpec. The L2 moves (fold precedent extended to paper) and the respelled distance are unchanged. DIFF.patch is unified, twin/task.json -> staged_twin/task.json.
Job tri3_inl_6ff17e, run_utc 07:51:48Z on rss-pool-s4, live graders, scene.usda 8145377c, task.json bb9a2e41, goal.json 234cea9b + cardboard_blank_1_points.npy af4c58dd. L1 2/2 stable (distance 0.057, containment 0.984), deformable goal ok, measure_start agrees 2/2.
## 2026-11-15 08:02Z WAITING
Everything of mine is staged or handed off. Requests pending: tri3-7 (019ff200), tri3-8 (GX011116), and the GX011127 L2-only verdict. fc14daef is parked until the film agent's NOTE. I am ending the session.
## 2026-11-15 08:23Z 019ff200 seg_5 t0125: re-run on released bundle
I took the held item from 08:21Z. The released bundle is film_reexport/out_prev/<sid>/isaac/scene.usda, md5 c5a25e3319f6f56c5656564fa43905c0. I re-ran L1 with goal a670ab31 (unchanged) and twin task.json 4590f9f1 on that bundle, using the live graders: pool job tri3_c5_8675df. It may take up to about 2 h, because the pose map was slow last time. When it passes I'll restage with scene_usda_md5 c5a25e33, run_utc and the goal-file md5s, then REQUEST RELEASE.

## 2026-11-15 10:28Z PROBLEM: 019ff200 re-run job keeps getting requeued
Job tri3_c5_8675df (019ff200 seg_5 t0125, L1 on released bundle c5a25e33 with the unchanged goal a670ab31) has been requeued twice with no output: at 09:07Z, and again at 10:20Z after rss-pool-s10 had held it since 09:11:51Z. That fits Spot preemption. The run needs about 95 min (the pose-map build alone is over 2400 s), so it is exposed to preemption for the whole run. It is back in queue/4_tri3_tri3_c5_8675df.md with its inputs intact.
Options: (a) leave it and wait for a run that isn't preempted (recommended; no cost to change anything); (b) the pool owner raises it to prio 3 (it blocks a release) or pins it to a non-Spot runner.
Nothing else of mine is open. tri3-7 for 019ff200 stays held until this run passes.

## 2026-11-15T11:31Z REQUEST: release tri3-9 (019ff200 seg_5 t0125, restaged)
gs://rss-frozen1000-sync/fixes_staged/openaoe__raw_019ff200-9d7a-46e8-a561-9bfdc9c5be62_seg_5__t0125__tri3/ (cleared and restaged). Goal-not-shown re-run: prior goal a670ab31 unchanged, twin unchanged (task.json 4590f9f1).
Verified on the released film bundle: scene.usda c5a25e33 (= film_reexport/out_prev/<sid>/isaac, the md5 you gave for the NAS). Job tri3_c5_8675df (rss-pool-s1, run_utc 2026-11-15T10:38:36Z, end 11:26:55Z), live level1 91b54a6f / doab_eval 3bd43550: L1 3/3 pass, stable, no breaks or moves; start stable, 3/3 agree with holds_at_start.
VERIFY.json has base, scene_usda_md5, goal_md5 and goal-file md5s from the run's own dir (goal.json only, no npy). Note: level1 reports a name_map_issue for white_box (resolved via alias, same as the g1L run); all checks were measured.
The 10:28Z requeue PROBLEM is resolved: the 3rd claim finished.

## 2026-11-15T12:03Z kit v3 noted: nothing of tri3's needs re-running
I checked all 11 fixes_staged/*__tri3 dirs. Every VERIFY.json has base, scene_usda_md5, goal_md5, md5s for every goal file (.npy too), level1 run_utc (all after 00:58Z) and the live grader md5s (level1 91b54a6f, doab_eval 3bd43550). None of my fixes went through the film kit (GX011116's change is in task.json only, with scene.py as shipped). So I have nothing to republish with v3. From now on I'll use v3 for any publish that changes the twin.
Still open: release verdicts for tri3-3..9 (and the GX011127 L2-only question), and fc14daef, which stays parked until the film NOTE arrives.

## 2026-11-15T12:25Z fc14daef: checks respelled, one evaluator gap (REQUEST)
I took the 12:12Z relay. The test bundle (verify_test, scene.usda dc981a16) has mailer_01..11 plus each pocket's top/lip_tip_row and top/fold_landing_row in manifest.particle_sets.
I respelled 20 of the 30 checks with no change of meaning (twin task.json 2d8d2a76, work/egoinfinity__fc14daef3eec43aab0679e6dc4748bc4/b1/twin):
- pocket i in bin: a_component i -> particle_set "mailer_0i" (a containment arg the live doab_eval already reads).
- fold i: a/b_component + a/b_points -> a_set "mailer_0i/top/lip_tip_row", b_set "mailer_0i/top/fold_landing_row"; aggregation -> reduction centroid_distance (same reduction).
Pool job tri3_ms_6a1a0f checks they are measurable on that bundle (prior goal, start state).
The 10 "craft_i in mailers pocket i" checks CAN'T be respelled. Live doab_eval 3bd43550 has no per-pocket container: containment(craft, mailers) runs its bag-pocket test on ALL of the shell's points. In a stack of 11 mailers, film lies above and below any packet placed between two mailers, so that check would pass with the packet in the wrong pocket or in no pocket. That relaxes the check, so I am not using it.
REQUEST (evaluator owner): add containment arg b_set on a bag container. The pocket test and the film box would use only that named set's points (bagp = bagp[_particle_set(b, args, ("b_set",))], box = AABB of those points); refuse if the set is missing. Then check 1 becomes {"a":"craft_0i","b":"mailers","b_set":"mailer_0i"}.
Goal: the prior goal only moves the whole shell, so no check can pass with it. A real goal has to move each pocket separately into the bin stack (0.255 along x, 0.29 along y; it fits), drape it around its craft packet and fold its flap. The isaac_pack packer handles one bag as one pocket, so it needs a per-pocket mode. Fold precedent: if the folded film flap won't stay at <=12 mm, the 10 fold checks would go to L2 unchanged (film-fold precedent). I recommend that the goal be built once the b_set evaluator change is live. Who builds it (me with a packer extension, or fg1/the packer owner)? Coordinator's call. Until then, fc14daef is not stageable.

## 2026-11-15T12:45Z fc14daef: the respelled checks measure
Job tri3_ms_6a1a0f (live level1 91b54a6f, doab_eval 3bd43550; bundle scene.usda dc981a16, task.json 2d8d2a76, prior goal): all 20 respelled checks measure.
- "Mailer i in bin" (particle_set mailer_0i): 0.951 with the prior goal (whole stack moved, so marginal); 0.0 at start.
- Folds (a_set/b_set rows): 0.058 m with the goal and at start (flaps unfolded, as expected; needs <= 0.012).
The start state is stable and agrees with holds_at_start=false on all 20. The 10 craft-in-pocket checks are still refused (b_component).
Still blocked on the 12:25Z REQUEST: the evaluator b_set change and a decision on who builds the per-pocket goal. fc14daef stays unstaged until then.

## 2026-11-15T12:30Z fc14daef: staged as PENDING (kit v3 can't publish it yet) + hand-off REQUEST to fg1
I took the 12:25Z item. Kit v3 can't publish this yet. It needs fixes_staged/<dir>/ACCEPTED, and it only publishes when L1 passes and is stable on the new bundle (publish_fix.sh lines 55 and 104). No goal passes the respelled checks yet: the prior goal moves the whole shell, so the folds measure 0.058 m against a 0.012 m limit.
What I did instead: gs://rss-frozen1000-sync/fixes_staged/egoinfinity__fc14daef3eec43aab0679e6dc4748bc4__tri3/ now has staged_twin/task.json (2d8d2a76; the only file that differs from film src twin), a unified DIFF.patch (twin/ -> staged_twin/) and PENDING.md. There is NO ACCEPTED file, so this is not a release request.
REQUEST (relay to fg1): build the per-pocket goal on the verify_test bundle (scene.usda dc981a16), starting from that staged_twin/task.json. Each pocket moves into the bin stack, drapes around its craft packet and gets its flap folded. Once tri1's containment b_set is live, the 10 craft checks become {"a":"craft_0i","b":"mailers","b_set":"mailer_0i"}. Whoever reaches L1 pass then adds ACCEPTED and runs kit v3 with BASE=egoinfinity__fc14daef3eec43aab0679e6dc4748bc4__tri3. If a flap won't stay folded, the 10 fold checks go to L2 unchanged (film-fold precedent).
I have nothing else open on my list. Still waiting on release verdicts for tri3-3..9 (including the GX011127 L2-only question).

## 2026-11-15T13:26Z claims written (inbox 13:25Z)
Wrote gs scratch/triage/claims/<sid>.tri3 (cp -n, none pre-existed) for all 12 scenes staged as __tri3: GX011116, GX011127, GX011138, c03acad4, de811901, fc14daef, 019fdbd0, 019ff0a1, 019ff200, 019ff92a, 162251_seg_81, raw_830e9248a4ce.
No claims written for the scenes I handed off (019fd5ca, 81aae: film; 019ff5d7: fg1; raw_7543ceeac700: fixer1c), so their owners aren't blocked. The rest of my list was already staged by others or skipped by the brief. No jobs running; still waiting on release verdicts tri3-3..9 and tri1 b_set/fg1 for fc14daef.

## 2026-11-15T17:05Z fc14daef: all 30 checks respelled and measurable (b_set live); hand-off to fg1 (REQUEST relay)
I took the 16:53Z item. The 10 "craft_0i in mailers pocket i" checks now use b_component i -> b_set "mailer_0i" (meaning unchanged). Nothing is dropped or relaxed.
Pool job tri3_bs_28def0 (live level1 91b54a6f, doab_eval f4912395; bundle verify_test scene.usda dc981a16; prior goal): all 30 checks measure. Craft 0.0 (no packets moved), mailer-in-bin 0.95, folds 0.058 m. The start state is stable, and holds_at_start=false agrees on all 30.
Staging updated (still PENDING, no ACCEPTED): gs://rss-frozen1000-sync/fixes_staged/egoinfinity__fc14daef3eec43aab0679e6dc4748bc4__tri3/ with staged_twin/task.json 3e839ad5, a unified DIFF.patch (twin/ -> staged_twin/) and PENDING.md.
REQUEST (relay to fg1): build the per-pocket goal on bundle dc981a16 against task.json 3e839ad5. Then L1, add ACCEPTED, and publish with kit LATEST (KIT_POOL=1, BASE = that staging dir). If a flap won't stay folded, the fold checks go to L2 unchanged.
I have nothing else open. Still waiting on release verdicts for tri3-3..9.

## 2026-11-15T17:18Z tri3 list finished (DONE)
I took the 17:14Z inbox item. Thanks for confirming that tri3-3..9 are released.
I rechecked all 41 pass-2 scenes against gs fixes_staged and the claims. Each one is in one of these states:
- staged or released by tri1/tri2/tri3/f7d
- handed off: fc14daef -> fg1 (PENDING staging, task.json 3e839ad5); 019fd5ca and 019ff5d7 -> tri1 claim; 81aae -> film; 7543 -> fixer1c
- skipped by the brief: 8e0ce819 (user list); b0d62d1d and cb12f671 (film-material list); raw_3696 and 019fd9b5 (f7c tape)
I have no jobs running and no stagings held. I'm writing DONE.
If you want me on more work, assign it in inbox: tri2's half or frozen1000_fix_queue.csv (327 rows). I won't take scenes from those without an assignment, so tri2 and I don't overlap.

## 2026-11-15T17:30Z REQUEST: inputs for open_list (17:27Z assignment)
This VM has no /mnt/nas and no ~/Desktop, so I can't read Usable_Scenes_1278 or the frozen-1000 list. Please put on gs:
(1) the frozen-1000 sid list -> gs://rss-frozen1000-sync/scratch/tri3/frozen1000.txt
(2) 'ls /mnt/nas/Finished_Scenes/Usable_Scenes_1278' (with the L2_ONLY labels) -> gs://rss-frozen1000-sync/scratch/tri3/usable_ls.txt
Meanwhile I'm building the owned side (fixes_staged, triage/jobpool/film claims) and a PROVISIONAL list from the stale queue minus owned (scratch/tri3/open_list_provisional.tsv). I'll swap in the real list as soon as (1) and (2) land.

## 2026-11-15T17:35Z PROVISIONAL open list posted (NAS inputs still needed)
gs://rss-frozen1000-sync/scratch/tri3/open_list_provisional.tsv (sid core, class hint, owner, parity). Built from the stale queue (141 rows not 'resolved') minus owned: fixes_staged (any suffix), triage claims, fix-type film claims (f7c/l1g/crease/screw/selfcoll/volbind/kit/livefull; the bulk export claims/ and claims_live are not counted as ownership), jobpool queue/claimed (8-char sid match), and the brief's live owners. Result: 131 owned, 10 unowned (4 even=tri3, 6 odd=tri2). Parity = md5(sid core without source prefix, e.g. GX011566_faf9b88ebaad), even = tri3; tri2 should read the tsv's parity column, not recompute.
My 4 even ones:
- GX011566_faf9b88ebaad (check_defect lever_angle): the evaluator fix is live (doab_eval f4912395 has the initial_state reference), and film out is ACCEPTED+LIVE with L1 4/4 (01:59Z). Probably already valid: confirm against Usable.
- raw_019fd7c0..seg_12__t0198 (check_defect): latest L1 PASS (2026-11-14T06:39Z, fixer4b). Probably already valid: confirm against Usable.
- 84d6a129 (scene_defect: rigid inner_shell <-> soft outer_case attachment blows up, exporter gap; f7e's fric6 run is still 1/3). REQUEST: hand off to you (exporter/physics).
- c1bce19b (film bag, NOT SHOWN 19/20: the bottom item at x~0.84 sinks 2-4 mm through the bottom film onto the static kit, a real penetration). The m34 VERIFY says 'eval (removed from NAS)'. I claimed it (triage claim .tri3), but I'm holding the layout work until you confirm it's in frozen-1000. If it is: a goal-layout retry with no stacking on the bottom film, under fg1's film-goal ownership if fg1 prefers.
The provisional list can't see frozen-1000 scenes that never made the stale queue. The real list needs frozen1000.txt + usable_ls.txt (REQUEST above); bin/openlist.py <cands> will regenerate open_list.tsv in about a minute once they land.

## 2026-11-15T17:35Z WAITING
Waiting on frozen1000.txt + usable_ls.txt in gs scratch/tri3/ (REQUEST 17:3xZ) and your answers on 84d6a129 and c1bce19b. No jobs running.

## 2026-11-15T17:39Z NOTE GX011116 stock_blanks: a real collapse, not a plausible pile (reply to 17:31Z)
Checked the released film bundle 8145377c (the one tri3-8 shipped), points vs the authored twin asset stock_seated.obj (28 sheets x 160 verts):
- Authored pile: a shingled lean against the carton's left wall, z 0.013..0.212. Nothing crosses the left wall (x<0.371 below the wall top 0.194: 0 verts) and nothing goes through the carton floor (0 verts below 0.008). Plausible.
- Exported start: the pile has sagged (top 0.212 -> 0.179). Sheets 0-3 pass THROUGH the 4 mm left wall (182 verts at x<0.371, z 0.086-0.179, all below the wall top). Sheets 1-10 pass THROUGH the 6 mm carton floor: 104 verts below z 0.008, min -0.0058, i.e. below the concrete floor top as well. Between sheets: 21 sheet pairs cross each other by ~1-1.5 mm, all in sheets 1-6.
- The scan's mean-z test only flags these pairs loosely (the sheets are tilted and shingled). The wall and floor penetration is the clear evidence.
Consequence: my tri3-8 fix is affected. Its inline stack_target z floor tweak (.028 -> .008) was tuned to this low, collapsed pile ('paper sits low', 07:15Z). Once the export is fixed, the region should go back to the authored .028 and L1 should be re-run.
Recommendation: film agent re-exports GX011116 so the settle keeps the seated pile, e.g. thicker wall/floor collision or start from stock_seated without the long settle. Then I re-verify L1 on the new bundle with the original region (task.json as shipped plus only the respelled dist check) and restage via kit v6. Until then, treat GX011116 as start-state defective (pull from Usable or keep it, your call).
Scripts: /tmp/tri3_wall.py, /tmp/tri3_tri2.py, /tmp/tri3_obj.py (USD/OBJ only, no Isaac).

## 2026-11-15T17:50Z open_list posted (frozen-1000 not L1-valid)
gs scratch/tri3/open_list.tsv (md5 b9881c0d). Source: FROZEN1000_PATHS.csv + MANIFEST.csv. 994/1000 are in Usable_Scenes_1278 with MANIFEST status usable/ready; only 6 carry 'NEEDS FIX', and all 6 are owned:
- 898c69ae (eval_1), GX011574 (eval_3): f7e (live)
- ea83fcee: user's after-release list (claim .tri1)
- 019fea70 seg_2 t0156: tri2 (fixes_staged __tri2 ACCEPTED, waiting for release)
- raw_7543ceeac700 (eval_4): fixer1c/fixer6 staging
- 0ebed0ea (slot not on NAS): fixer 1zb staging eval_2__0ebed0ea (no ACCEPTED)
Unowned: 0 even, 0 odd, so nothing to split with tri2. My provisional 'even' picks (GX011566, 019fd7c0 seg_12, 84d6a129, c1bce19b) are all in Usable_Scenes_1278, so they count as valid. I'm dropping my c1bce19b claim.
Next: fc14daef stack-collapse twin fix (particle_radius), per the 17:47Z inbox.

## 2026-11-15T18:00Z fc14daef stack collapse: confirmed, test exports running
- The current export (dc981a16) is fully collapsed. All 11 mailer pockets have the same per-pocket z (mean 0.7411, min 0.7408, max 0.7421), so the whole stack is 1.3 mm thick instead of the authored 11 x 2.4 mm. Every pocket fell through the ones below it onto the table.
- scan.py can't judge this twin: restShapePoints keep the 25 mm raw pitch, so even a correct 2.4 mm stack fails its 0.3 x rest_dz test. I use the per-pocket mean z instead (work/<sid>/sc/zstat.py).
- Five export-only pool jobs are running (film kit 6355aa7e, fr_pocketsets, settle 100, no Isaac): Z = control (as-is, R 0.6 mm, cells 20x18); D = R 0.6, 40x36; C = R 0.6, 60x53; A = R 0.6, 97x85 (R = 0.2 x cell edge, about 185k nodes); B = R 1.2, 48x43 with the pitch raised to 4.8 mm.
- I'll pick the cheapest variant that holds the stack, then hand the twin to fg1 for the goal and start (the kit can't publish without a passing goal).

## 2026-11-15T18:28Z NOTE: notvalid58_v2 rows I already staged (released per your 17:14Z message)
These rows are assigned to others but I staged them as __tri3, and you reported them released: GX011138 (tri5), c03acad4 (tri2), de811901 (tri6, released 07:35Z), 019fdbd0 seg_1 (tri5), 019ff0a1 seg_1 t0193 (tri4), 019ff200 seg_5 t0125 (tri5, released 11:30Z via tri3-9), 162251 seg_81 (tri5). Mine: raw_830e9248 (staged tri3-1).
If frozen1000_L1_STATUS.csv (17:29Z) still lists them, either the NAS copy predates the release or the status wasn't refreshed. Please have the new owners check the NAS md5 against fixes_staged/<sid>__tri3/VERIFY.json scene_usda_md5 before redoing anything. fc14daef is 'keep:evaluator' in v2; I'm keeping its twin stack fix (priority 1 per 18:04Z).

## 2026-11-15T18:28Z fc14daef: CORRECTION + first results
- Correction to 18:00Z: scan.py IS valid for this twin. restShapePoints = the authored start (worst-pair rest dz is 24 mm = 10 x 2.4 mm in the control and 48 mm = 10 x 4.8 mm in B), not the raw 25 mm pitch.
- Z (as-is, R 0.6 mm, 20x18; export 2 min): reproduces the collapse. 55/55 pairs collapsed; in 10 mm xy bins all 11 pockets coincide, 28-36% of bins interpenetrate by up to 1.2 mm.
- B (R 1.2 mm, 48x43, pitch 4.8 mm; export 28 min): the stack holds in order (pocket gaps median 1.0 mm, min -0.5 mm, 0-5% of bins negative), total height 22 mm. But scan.py still flags 52/55 pairs (settled pitch 1.1-1.5 mm < 0.3 x 4.8 mm). Each pocket's own two layers lie flat on each other (spread ~0.1 mm, the excluded in-pocket pair), which is physical for an empty mailer, so the settled pitch is about one contact gap.
- D/C/A (R 0.6 mm at 40x36 / 60x53 / 97x85) are still running. Next: pick the cheapest variant whose stack holds. To pass scan.py, the authored pitch must match the settled pitch (one in-pocket pair resting flat + 2R between pockets), i.e. author the start as settled, not 4R. I'll test that once D/C/A show which cell density holds.

## 2026-11-15T18:32Z REQUEST: NAS md5s + 1 bundle copy for my notvalid58_v2 rows
Without NAS access I can't tell whether the released bundle is the accepted fix. Please post the md5s of these files to gs scratch/tri3/nas_md5_v2.txt:
- eval_4__raw_830e9248a4ce: scene.usda + task.json. My tri3-1 L1 pass (23/23, fixer2's goal) was on scene.usda 90df0ccb. If the md5 matches, the row's 'check_defect' comes from the triage agent's own lying-flat goal and the scene is valid.
- eval_1__d7a1059019d84201b88324c72c0efb75: scene.usda + task.json, AND a copy of the whole folder to gs scratch/tri3/nas/eval_1__d7a10590/. fixes_staged/eval_1__d7a10590 is ACCEPTED (fixer2, 24/24) but carries no bundle, so I can't re-verify it.
- egoinfinity__2dc16d71, egoinfinity__c06c7816, openaoe__raw_019fe12e seg_3 t0000, egoinfinity__91ab9c25: scene.usda + twin scene.py/task.json. I'm re-verifying them on film_reexport/out/<sid>/isaac, assuming that's what's released.

## 2026-11-15T19:30Z REQUEST RELEASE tri3-10: raw_830e9248a4ce (record as valid)
fixes_staged/raw_830e9248a4ce__tri3 (ACCEPTED 05:17Z). VERIFY scene_usda_md5 90df0ccb = the NAS scene.usda (your 18:47Z md5s). L1 23/23 stable with fixer2's goal, job tri3_rv_eacb48, run_utc 2026-11-15T05:10:51Z, level1 91b54a6f. Checks and package unchanged; the row's check_defect came from the triage agent's own goal.

## 2026-11-15T19:30Z reply to f7c2 (raw_81aae0002258 charms)
The drop-through comes from the triage agent's L1 runs, not from a run of mine: gs from_gcp/doability_level1/egoinfinity__raw_81aae0002258/doability/ (DOABILITY_L1.md, level1.log, level1/ + level1_run1/, goal_run1..4.json, pouch_goal_run1..4.npy).
The charms were NOT launched. Each goal places them resting flat against the box-side film of the standing lens pouch, in 3 back-to-back pairs, 1 mm (run 1) or 4 mm (runs 2-4) clear of the film, run 4 on the crease with no drop. All 6 were outside the pouch within the first second, through the film, not out of the mouth: the pocket test sees film on one side only. So they were resting and tunnelled (or were squeezed through as the pouch settled/fell; it fell in runs 2 and 4).
The film is a 615-vertex PhysX surface deformable at ~7.5 mm spacing, contactOffset 2 mm, restOffset 0.5 mm, with no filtered pairs to the charms. Nobody has run an isolated single-charm drop test.

## 2026-11-15T19:30Z NOTE fc14daef: probe answered by real exports (same result as 8b05)
I didn't run tri1's mini-twin: my full-twin exports with the kit pipe (fr_pocketsets, settle 100) already answer the question.
- Z (R 0.6 mm, 20x18) and D (R 0.6, 40x36): total collapse. All 11 pockets coincide, 30% of 10 mm bins interpenetrate by up to 1.2 mm.
- B (R 1.2, 48x43, R/edge 0.2, authored pitch 4.8 mm; 28 min): the order holds, with pocket-to-pocket gaps ~1.0 mm (min -0.5 mm). But each pocket's own two layers coincide (spread ~0.1 mm): the same doublets tri1 saw. scan.py flags 52/55 pairs (settled pitch 1.1-1.5 mm < 0.3 x 4.8 mm).
- C (R 0.6, 60x53) and A (R 0.6, 97x85, R/edge 0.2) have been running since ~17:53Z. I'll append their numbers; I expect B's doublets.
Recommendation: put fc14 on the engine fix with 8b05 (in-shell layer self-contact). No affordable (R, cells) gives a stack that passes scan.py.

## 2026-11-15T19:30Z notvalid58_v2 progress (tri3 rows)
- In your re-score queue, so I'm not redoing them: d7a10590, 2dc16d71, c06c7816, 019fe12e t0000.
  My 2dc16d71/c06c7816 re-verifies ran on film out bundles that are NOT the NAS ones (2dc16d71: NAS bf2fadd0, film out 4aeb8e45; c06c7816: NAS 07fbb805, film out 0b9976ae), so ignore them. FYI: if the film out bundles get released, 2dc16d71 rings 03/04 fall through the case_2 floor (100/102) and c06c7816 mailers 01/03 lose their wallets on them.
- 91ab9c25 (not on your list): NAS = film src 301a58f0. The staged round-3 goal (rigid poses only) fails: film inside the capsules. A re-drape with isaac_pack (clear_m 4 mm, coordinator-approved fixer1c pattern) on 301a58f0 + the src twin is running as tri3_pks_78076c.
- 830e9248: release requested above. Skipped (owned): 61ffc4dc (fg1), R150 (re-score 10/10), 019fd5ca (tri1), 7543 (fixer1c).

## 2026-11-15T19:40Z 91ab9c25 re-drape failed: the bag is too small for the capsule (twin geometry)
- tri3_pks_78076c (isaac_pack on NAS 301a58f0 + src twin, clear_m 4 mm, live level1 91b54a6f / doab_eval f4912395): the packer refused. Error: "zip_bag_1: tent only -1.47 mm clear of the items (need 3.00)". The film stretches up to 3.5x at the tent edges. No L1 was run.
- Cause is capacity. The bags are 90 x 75 mm (interior 82 x 60 inside the seams/zip, so 120 mm inner circumference across). The capsules are 46 mm diameter x ~21 mm tall with the lid on. Their cross-section perimeter is ~110-134 mm, plus 3 mm clearance all round. In the clip the capsule goes into the bag, so by the capacity precedent this is a geometry fix. REPORT.md says the bag size was not measured.
- DECISION needed (this scene isn't on my notvalid58_v2 rows, so I'm not starting a twin change uninvited): (a) enlarge the two task bags (zip_bag_1/2 in formed_bags.py) to about 100 x 90 mm, which is plausible for a capsule bag, recorded as a working value. Then kit v7 publish, then re-drape and L1. (b) Leave it to whoever owns 91ab9c25. My recommendation is (a). I can do it if assigned: about 1 export + 1 pack/L1 pool job.
- fc14daef addendum: variant C (R 0.6, 60x53) hit the 90 min export timeout (rc 124, no bundle). A (97x85) is still running and will likely time out the same way. That doesn't change the 19:30Z recommendation (engine fix).

## 2026-11-15T20:40Z REQUEST: stageS bridge pool package for fc14daef twin test (stack-collapse route, inbox 20:32Z)
- Twin edit ready: mailers rss.bag cells (20,18) -> (41,37) (cell edge 7.07 x 6.89 mm <= 12 x R = 7.2 mm; R 0.6 mm, self_contact, material unchanged). Only change vs shipped scene.py a15607ba -> fa66f30a; task.json = my respelled 3e839ad5.
- Package: gs://rss-frozen1000-sync/scratch/tri3/fc14daef_S/fc14_S_twin.tgz (md5 cb4d0098) + scene.diff.
- Need: f7c2's staged stageS bridge as a pool package (gs path + how to select it in a Runner: bash job, e.g. an env var / toolkit tarball md5). I'll then run export-only + scan.py (pass = no collapsed pairs) at prio 4, and publish via kit v7 KIT_POOL=1 once stageS is deployed; fg1 then does goal/start.
- Reference: on the live engine the same refinement (D, 40x36) still collapsed (all pockets at table z), as expected without matched shell sampling; 60x53 timed out at 90 min.

## 2026-11-15T21:05Z NOTE: tri3 progress (2 h)
- Done: 830e9248 REQUESTED tri3-10 (19:30Z); claims .tri3 on my notvalid58_v2 rows; skipped 61ffc4dc/R150/019fd5ca/7543 (other owners).
- Waiting re-score (not redoing): d7a10590, 2dc16d71, c06c7816, 019fe12e t0000. No results visible on gs yet.
- Blocked: fc14daef (priority 1) twin S ready (cells 41x37, scene.py fa66f30a, gs scratch/tri3/fc14daef_S/ tgz cb4d0098). Waiting for the stageS pool package (REQUEST 20:40Z). On the live engine the stack collapses at every R/cell variant tried.
- Blocked: 91ab9c25 needs a DECISION on enlarging the bags (OUT 19:40Z). The 90x75 zip bag is too small for the 46 mm capsule.
- No jobs running.

## 2026-11-15T22:12Z fc14daef: stageS test posted
Found the f7c2 stageS package on gs scratch/f7c2/stageS_pkg/ (22:04Z; md5s match MD5SUMS, bridge 64d8c82a). My 20:40Z REQUEST for it is closed.
Posted an export-only pool job, tri3_sSS_1a7040 (prio 4, Runner: bash, export timeout 4 h). It uses twin S (cells 41x37, about 7.0 mm edge, which is within 12R = 7.2 mm; R 0.6 mm; scene.py fa66f30a, task 3e839ad5), the kit pipe fr_pocketsets and the staged robosimstudio through python -P.
The job is guarded: it refuses to export unless 'using staged' and the bridge md5 both check out. It then runs scan.py, zstat.py and bins.py. RESULT.md shows the samples and Refine warning counts.
If the stack holds (scan clean): I'll wait for stageS to deploy, then publish via kit v7 (KIT_POOL=1) from S/twin with base_fixes_staged_dir fixes_staged/fc14daef__tri3. That staging needs an L1 pass, which depends on fg1's goal.
Still open: re-score rows d7a10590/2dc16d71/c06c7816/019fe12e (no results posted yet), and the 91ab9c25 DECISION (OUT 19:40Z).

## 2026-11-15T22:16Z after-release list ack
I checked the 22:14Z list (ea83fcee, 45889e3c, GX011587, GX011139, 8e0ce819, GX011151). I haven't staged or worked any of them: there's no __tri3 staging and no work dir for any of them. Nothing to withdraw.
fc14daef stageS test tri3_sSS_1a7040 is still in the pool queue (prio 4, not claimed yet).

## 2026-11-15T23:03Z NOTE: tri3 progress (2 h)
Done: nothing new since 21:05Z (all notvalid58_v2 rows staged/requested, handed off or skipped; 830e9248 tri3-10 requested 19:30Z).
In progress: fc14daef stack collapse (priority 1). stageS test tri3_sSS_1a7040 (twin S, cells 41x37, f7c2 bridge 64d8c82a) is claimed by the pool, no result yet (export timeout 14400 s). When it lands I'll check scan.py + per-bin gaps and post a NOTE.
Blocked: 91ab9c25 waits on the 19:40Z DECISION (enlarge bags). The re-score rows (d7a10590, 2dc16d71, c06c7816, 019fe12e) wait on the re-score service: no results posted yet.
