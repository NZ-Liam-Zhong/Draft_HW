# l2op object-level checks (coordinator 2026-11-20T06:11Z)
## (1) Reachability: reach.py (static, CPU, deterministic -> 1 run)
- Scene: released bundle + goal via mact_source (release index md5-checked). Task objects = level1 goal `poses` names.
  Goal world: goal-posed bodies moved to goal; deformables to goal points when the npy point count matches (else note).
- Robot: the twin's YAM bimanual robot in scene.usda. Kinematics + collision capsules/boxes from robosimstudio
  yam_bimanual_arms.xml (md5 ad183a81); MJCF->world fitted by Kabsch on the 12 usda link origins at the usda joint
  states (resid must be < 1 mm, else ROBOT_MISMATCH; 81aae fits at 0.000 mm). No robot prims -> NO_ROBOT.
- Grasps (12 per object pose): 4 top (approach -z, closing along the 2 horizontal principal axes, both signs; finger tips
  stop 0.5 mm above the object bottom) + 8 side (approach +-h1/+-h2, closing z or the other horizontal axis; up to 30 mm deep).
  Fingers pre-opened to object width + 20 mm (cap full open 95.8 mm); width > full open -> skipped (TOO_WIDE if all).
- v2 (s540, reach_pitched_on_fd6bad.diff): + pitched top grasps per arm (approach -z tilted 30/45/60/75/90 deg toward that arm's
  shoulder; closing horizontal or along the tilted near/far axis); side grasps closing along z dropped (lower finger would go
  under the support). Rows carry shoulder_dist_mm (YAM shoulder->grasp site max reach ~805 mm, sampled from the MJCF).
  Why: pilot v1 (fd6bad) gave BLOCKED by the support surface almost everywhere; on d40ab1d1 the objects are 570-1000 mm from
  the shoulders, top-down IK fails and only low side grasps solved (elbow 13-49 mm into the worktop).
- Goal pose: fingers closed on the object (width + 2 mm); top grasps are also tried 10/20/30 mm above the goal (top-down release; drop height in the grasp name).
- IK: DLS on the grasp site, full pose (5 mm / 5 deg), joint limits, 6 seeds, each arm.
- Collision: arm capsules (link_2..6, hand) vs every collision prim not on the active arm (other arm included), trimesh
  closest point + containment. Links need full clearance; hand geoms ignore the target and may graze others by 2 mm.
  Base + link_1 are not checked (they sit on the robot mount).
- Verdict per object x state: REACHABLE / BLOCKED_BY_TASK_OBJECTS (only other task objects in the way: order-dependent) / BLOCKED (blocking_body, robot geoms hit) / OUT_OF_REACH (no IK) / TOO_WIDE /
  DEFORMABLE_SKIPPED / NOT_FOUND. Name groups <prefix>_<n> with >= 10 members (e.g. bead-chain segments): first/middle/last only.
- Limits: no approach/retreat path check (pose only), no grasp stability, static start/goal snapshots.
- Pool: reach_queue.sh [-p 4] [-n 5] sids.txt -> reach_job.sh (out jobpool/out/l2op/rch_<tag>_<k>_<md5>/).

reach v3 (s545): top/pitched grasps that hit a body are retried with the site raised so the lowest hand point is TIP_CLEAR 1 mm above the
object's lowest point, keeping >= min(4 mm, h/2) of finger on the object (v2 put pitched fingertips 15-35 mm into the support: the site
height used the vertical tip extent). Grasp names get _lift<mm>; row n_lift_tried. d69e0064 start BLOCKED 8 -> 1. Diff reach_tipclear_on_0179de.diff.

## (2) ROBUSTNESS (s537, v1)
robust_job.sh <jobid> <sid> <toolkit md5> [trials] -> robust.py (driver, mact_source released bundle + released L1 goal, md5-verified)
-> one toolkit level2.py run per trial (checks ON, --start-state goal, routine robust_routine.py):
b0 control (settle only), n<k> nudge every rigid task object 2-5 mm + 2-5 deg (seed k; direct-wrench servo, |F| <= m(g+20), 0.2 s ramp + 0.2 s hold,
released; never teleported), s<k> table shake = gravity tilted by 0.5 m/s^2 horizontal for 0.5 s (acts on deformables too), S<k> diagnostic 5 m/s^2 (not counted).
Settle 1 s -> instant checks -> perturb -> settle 2 s -> level2.py judges the L1 checks. History checks a static goal cannot show (pass None) = unscored.
Verdict: GOAL_FAILS_L1 (control fails) | ROBUST (>=0.9 pass) | SENSITIVE | KNIFE_EDGE (<0.7) | NO_TASK_OBJECTS | NOT_RUN.
v1.1 (s545, robust.py 873034d9, robust_routine.py 10239767): goal copy level1_goal_dir.json carries _dir = work dir (film .npy were
resolved against the cwd -> 81aae pouch stayed at its start shape, control failed at t=0); NOT_RUN if a goal film is missing;
shake wakes every task object first (gravity change does not wake sleeping PhysX actors).
Default trials b0,n1..n8,s1,s2 (each trial is its own fresh load = its own repeat). Queue: robust_queue.sh [-p 4] [-t tk] [-r trials] <sid file>.

## level2.py start-reference fix (s549, 2026-11-20)
level2.py 56585f70 with --start-state builds its doab_eval Scene AFTER the goal is applied, so Scene.deform_ref
(the deformables' START shape) is the goal shape. level1.py:843 keeps the pre-goal shape. Bag 'upright'
(sewn bottom -> mouth bands taken from deform_ref) then reads the wrong ends: 81aae control upright -0.90 although L1 VALID.
level2_5d4c0e669706d622d469a4da6a6f00bf.py = 56585f70 + startref_on_56585f70.diff (copies pre0.deform_ref / goal_shape_written / deform_ref_pose,
as level1). robust_job.sh arg 5 / robust_queue.sh -L <md5> overlays it (md5-pinned, recorded in RESULT header).
Live fix needs an L2 gate (REQUEST GATE: L2 level2.py).
v1.2 (s550, robust.py 32fe05fb): goal film .npy fetch falls back to gsutil and logs stderr (rob_ovl 81aae on rss-pool-s16: gcloud storage cp failed silently -> NOT_RUN).

## s551 (2026-11-20) eval-package sources
mact_source.py 0c65e4a5 (objchk copy; mact4 copy b4703d7d unchanged, robust still uses mact4): eval_1..4__* scenes are released
FLAT (to_gcp/doability/<sid>/scene.usda + original/ usdz sublayer, no isaac/ or twin/). New eval_candidate(): same md5 check
vs the NAS release index; goal = from_gcp/doability_level1/<sid>/doab/<result.json requalify.goal>. Diff eval_package_on_b4703d.diff.
reach_job.sh 0906258d: mact_source from objchk; twin dir falls back to the bundle; no goal -> GOAL_MISSING row.
These scenes carry no YAM robot -> reach verdict NO_ROBOT (eval_1 fe0df598 smoke); eval_3 GX011574 has no L1 goal in the bucket.

## Robot placement (s586, 2026-11-20; user-approved 19:12Z)
place.py (imports reach.py v3 54e04ee5 unchanged, patches its robot fit + robot geoms by a planar transform in memory;
no scene file is written). Moves the whole YAM bimanual robot (both arms + exported robot_mount/robot_pedestal/arm_geom
prims) in x/y/yaw at the same height. Grid: 16 yaws about the task centroid x 5 radial (-0.3..+0.1 m) x 5 lateral
(-0.2..+0.2 m). Gate: robot at home (released joints, else all-zero joints) + support column under a pedestal-less
mount must not touch any non-robot collision prim deeper than at the released pose (+2 mm). Pre-score: sum of
w(min shoulder distance) per task-object state (1 <= 0.55 m, 0 >= 0.75 m). Top K=4 distinct candidates -> full
reach v3 runs; best (#REACHABLE, #in-order) wins only if strictly better than the released-pose control run.
Job: place_job.sh <jobid> <sid,...>; queue: place_queue.sh [-p 4] [-n 4] <sid file> (jid plc_<tag>_<k>_<md5 6>).
Out: place_<sid>.json (before/after, tried candidates, placement_delta), reach_<sid>_base.json, reach_<sid>_c<i>.json.
v2 e47f35f2 (s621, 2026-11-21): K fix = K 6 (was 4) and no early stop at the released pre-score (pilot: 5 scenes had only 1-3 full-reach candidates although 127-326 passed the collision gate); --max-check 150 caps collision checks.

## (4) FLOATING-GRIPPER doability per core outcome (fgrip, s645, 2026-11-21) - main Level 2 doability proof
fgrip.py <sid> --work DIR [--reps 3] [--plan-only]; pool: fgrip_job.sh / fgrip_queue.sh (band 4 smoke, 1 scene per job).
- Released bundle + twin + Level 1 goal via mact_source (md5-verified, source.json). Start = released scene start.
- level2.py (toolkit) + planner_lib (toolkit, unchanged) with a generated PLAN: one pick_place per task object with a released
  goal pose (objects already within 5 mm / 5 deg are 'at_goal', not moved; containers/supports first, then by goal height),
  then one mechanism step per rigid mechanism_state check (toolkit primitives.py: screws, snaps, press). Checks ON.
- Core outcomes: place / put_into (containment in a bag/deformable) / articulation; NOT_MODELLED (seal/zipper/tape/stick/
  adhesion mechanisms, coverage, wiped_with, contact_trace, count_over_episode, deformable task objects) are listed, never failures.
  joint_position checks: no joint primitive yet (reported NOT_RUN).
- Jaw (embodiment-agnostic): gripper overlay gripper_1fb4fd72...py = toolkit gripper.py 475e19ab with STROKE from env L2_STROKE
  (stroke_env_on_475e19ab.diff). stroke = max narrow (min horizontal AABB) width of the moved task objects + 24 mm, in [85, 250] mm,
  from jaw_widths.tsv (built from the reach-all jsons); recorded per scene.
- Per object, majority of reps: DOABLE / GRASP_FAIL (no_grasp, need_two, attached) / CARRY_FAIL (no_path, slipped) / PLACE_FAIL
  (placed, own L1 checks fail) / OPERATE_FAIL (mechanism) / GUARD_FAIL (worked but run invalid: palm contact etc.) / NOT_RUN.
  Scene: DOABLE / NOT_DOABLE(first object:verdict:step) / NOT_RUN. eval_* -> NOT_RUN until the flat-package adapter exists.

### fgrip v2 (s653, fgrip.py d63b5b38)
Smoke 1 (982745): 7af68b sized the jaw to the 405 mm organizer (250 mm stroke) -> every small part 'no clear path for an
empty gripper'. Now objects with narrow width + 24 mm > 250 mm are GRASP_FAIL(jaw_too_wide) and do not size the jaw.
Old copy: /tmp/l2op_s653/fgrip.9217a62e.py.

### fgrip v3 (s654): bag OPEN step for put_into
put_into = containment check whose container is a bag/pouch/deformable. Per item: bag_spec.py (bag test v2.9 inputs/l2op/bag:
mouth lips, normal n, inward axis, in-pocket target, item half sizes); refused items (not rigid / covered / second bag) keep
the plain planner place and are listed in fgrip_summary.json 'bag'. level2 runs with --pre-attach bag_pins.py (kinematic
top/bottom lip pins + body pin at the sealed end, no colliders, gripper layer) = level2 overlay
level2_19428b661af4889ca01cff5b23a52d71.py (live 56585f70 + level2_bag_on_56585f70.diff; queue with -L 19428b66...).
fgrip_bag_hook.py (spliced into the routine): open once (bottom lip +6 mm if the bag lies flat, top lip
max(40 mm, 2*item half-thickness + 30 mm), <= 80 mm); planner pick + transit to an entry point 30 mm in front of the mouth
(goal = bag_spec target); held insert along the inward axis until the pads are 15 mm past the mouth (the 70x140 mm palm
cannot enter a pouch) or the target; open the jaw, withdraw; if the item is > 5 mm short: fingertip push with the empty
closed jaw from behind its trailing edge (stall: 15 mm of tip travel without item motion); after the bag's last item:
lips home at 10 mm/s, settle 1 s, release lips, 2 s, release body pin, 1 s; level2 then scores the scene's L1 checks.
Events (PLANNER status): bag_pins, bag_open (lip gap), placed (bag_insert, held_steps, short_after_release_mm, push{}),
bag_closed. No in-run retarget (v2.7) yet: target = bag_spec interior point. Old copy /tmp/l2op_s654/fgrip.d63b5b38.py.

### fgrip v4 (s658, 2026-11-21): rigid articulation (joint) step + label fix
- joint_position checks (flaps, lids, doors, drawers) become 'joint' steps (fgrip_joint_hook.py spliced into the routine; the
  planner_lib main loop gets a 'joint' branch). The joint = check args.joint (child body1) under the check object; driven by
  fingertip push: mech_prims.hinge_arc (toolkit level2gap), fallback primitives.hinge; prismatic -> primitives.slide. Target =
  check value +-0.05 rad (+-3 mm prismatic) past the threshold; collisions on, contact only.
- Order: joint 'pre' (before all picks) runs only OPENING moves (child centroid moves >5 mm away from the parent body
  horizontally) so closed flaps/lids no longer block approaches (7af68b fgr2); closing moves are deferred (joint_deferred).
  Joint 'post' (after picks + mechanisms) drives every joint check that does not hold yet. Events: joint_held/start/done/failed/deferred.
- Verdict per joint check (key joint:<name>): DOABLE when the scene's check passes at the end, else OPERATE_FAIL with the
  last joint event. pick_place objects no longer count articulation checks of the same object.
- Label fix: planner no_path for an EMPTY gripper ('no clear path for an empty gripper to the grasp') -> GRASP_FAIL
  approach_blocked; 'no Level 1 goal pose' -> NOT_RUN; CARRY_FAIL only for slipped / carried no_path.
Old copies /tmp/l2op_s658/{fgrip.97fc0901.py, fgrip_job.prev.sh, fgrip_queue.prev.sh}.

### fgrip v5 (s664, fgrip.py 8114ffd1)
- goal fallback: kit releases whose VERIFY.json has no fr_l1_goal (de811901) -> from_gcp/doability_level1/<sid>/doability/goal.json (same rule as bag_job.sh v2.4); recorded as source.json goal_from.
- goal film files (deformable_points[*].file) fetched next to the goal (gcloud, gsutil fallback) -> bag_spec Kabsch target works (81aae fgr3: packing_pouch_goal.npy missing -> no bag open step). Missing files listed in source.json goal_film_missing.

fgrip v6 (s666, 2026-11-21): fgrip.py adds a grasp_diag PLANNER status after every failed pick (zbot, extent, support top under the part and gap_mm, final margins, grasp_candidates reject counts and kinds) to separate thin-part-vs-support TOOL rejects from real neighbour blocks; the level2 sim budget scales with the step count (max(400, min(1500, 25 s x steps))) so many-object scenes (d40ab1d1, 84 checks, budget hit at 400 s) reach their post-phase joint steps; fgrip_queue.sh Timeout = reps x 65 + 30 min.

### fgrip v7 (s695, 2026-11-21)
- Deferred retry: a pick that fails with nothing moved (no_grasp "all collide", or no_path "empty gripper" = approach blocked) is retried after the main loop, up to 3 passes, but only once another object has since been placed / a mechanism or joint step finished. Collision checks are unchanged (blockers are NOT ignored); only the order changes. PLANNER status retry_deferred{retry_pass, placed_since}; a successful retry gives DOABLE (placed wins over the earlier no_grasp).
- Wall budget per level2 run scales with steps: max(--max-wall 2400, min(--wall-cap 5400, --wall-per-step 300 x steps)) (d69 18 obj / 81aae 11 obj hit 2400 s in pilot1). --deadline-s (from the pool Timeout via fgrip_job.sh arg 7) shrinks later reps or skips them (summary reps_cut) instead of the runner killing the job. Summary adds wall_per_rep_s, per-rep max_wall_s.
- fgrip_queue.sh Timeout = reps x 100 + 30 min; passes OVL quoted + Timeout to fgrip_job.sh.

### fgrip v8 (s769, 2026-11-22)
- Rider filter: planner_lib marks every loose body still touching the lifted object as a 'rider' and leaves it out of the carry/descend collision checks. In d40 (fgv7) a pencil already PLACED at its goal next to the next pencil's start was ignored that way, and later carries/places disturbed placed pencils (containment 0). v8 splices `rid = _fg_riders(...)` at the riders call: a touching body stays a rider only if it rose with the held object (>= half of the object's lift since the step started; positions snapshotted per pick) and is not a task object already placed / at_goal; the rest stay obstacles. PLANNER status riders_filtered{kept, dropped[[path, why]]}. Nothing else changed (no ignored blockers added; reorient step and d69 budget are not in v8).

## s1346 (2026-11-28) COMBINED v3 job (coordinator 19:39Z speed push)
combo_job.sh <jid> <sid> <tk> <gripper md5> [reps=1] [timeout min] [level2 overlay]: fgrip_job.sh (<jid>/fgrip) then robust_job.sh (<jid>/robust); RESULT.md DONE when both wrote a verdict. combo_queue.sh queues it (TAG, -p, -n, -T).
v3task.py: v3 CORE task from scratch/rewrite_v3/v3/<sid>/task.json (NEEDS_* checks stripped, listed unscored), v3 goal rewrite_v3/goals/<sid>/goal.json when present; install() writes it as the twin task.json (released one kept as task_released.json); expand() splits count/fraction into per-item sub checks for planning.
fgrip.py v9: --task v3 (default); LEVEL2_ONLY when no measurable CORE check; eval_* flat packages get the v3 task as their twin task; NOT_RUN instead of a crash when the deadline leaves no repeat.
robust.py v2: --task v3 (default); scenes with no rigid task object whose goal shapes deformables get soft nudges d1-d4 (all goal points of each deformable shifted 2-5 mm, random direction, no downward part) instead of n1-n8; shakes unchanged.
level2_cca4582e = live level2 5d4c0e66 + the --pre-attach hook (bag pins) (diff level2_preattach_on_5d4c0e66.diff); fgrip only.

## s1347 (2026-11-28 ~20:10Z): Level 1 evidence in the combined job (coordinator 19:45Z)
- robust.py v3: before the trials, runs the live grader level1.py on the untouched goal (v3 task installed in the twin) ->
  out/l1_control/level1_result.json (full) + grader_md5.json (level1.py, doab_eval.py, level2.py, task.json, goal md5s).
  Level 1 pass = level1.py control pass AND >= 80% of perturbation trials hold; in robust_summary.json["level1"] and the verdict line ("L1 PASS/FAIL").
  Cost ~20 s per scene.
- robust_job.sh uploads l1_control/ + level1_control.log.
- combo_job.sh mirrors the whole job out dir (minus usd/mp4/npz) to gs://rss-frozen1000-sync/scratch/l2op/combined_v3/<sid>/ (rsync -d; JOB file names the job).
- eval_* flat packages (s1347): fgrip.py + robust.py (+ level1 control) call level1.py/level2.py in the Isaac-native eval mode
  (--task <v3 task> --info doab_info.json from from_gcp/doability_level1/<sid>/doab/) via v3task.bundle_args(); fgrip fills a
  3-value goal pose ([x,y,z] = keeps orientation) with the object's start orientation; robust_routine reads --task when given.
  Local test eval_1 fe0df598: fgrip DOABLE (containment 1.0, upright 1.0), robust ROBUST, L1 PASS.
- robust.py: a trial whose routine crashed (no robust.json) is now NOT judged (it used to count as a pass of the unperturbed goal).

## s1349 (2026-11-28 20:3xZ, coordinator 20:11Z)
- robust.py: EARLY STOP of the perturbation trials once the 80% rule is decided (N planned, need=ceil(0.8N): stop at
  passes>=need -> PASS, fails>N-need -> FAIL; identical L1 decision to running all N). Default order now
  b0,s1,n1,n2,n3,s2,n4..n8 so the shakes always run. --no-early-stop runs all. When trials were skipped the band verdict
  gets an _EARLY suffix (ROBUST_EARLY etc.: ROBUST/SENSITIVE/KNIFE_EDGE band edge not resolved; L1 pass exact).
  Summary: early_stop {stopped_after, skipped, need, passes, fails, decided}.
- MARGINS (v3task.margins/min_margins): per check slack to threshold in the check's own units, > 0 = passing side
  (>=: value-thr, <=: thr-value; value = grader's judged / hold-window-worst value). robust: level1.margins (L1 control),
  trials[].margins, margin_control, margin_min_trials (worst over judged perturbation trials). fgrip: reps[].margins,
  reps[].objects[].margins, per_object[].margin_min, margin_min.
- robust_job.sh default TRIALS reordered to match.

## s1350 (2026-11-28 20:3xZ) PRECISION REQUIRED (recorded, never gating; coordinator 20:19Z)
robust.py 8c2fbd05 + robust_routine.py 9bfd52f4: after the trials (also after an early stop), if the control b0 passed and the
scene has >= 1 rigid task object, ONE extra level2.py run p0 from the same goal (not counted in the 80% rule, no verdict effect).
After the 1 s settle, each rigid task object is set to its settled goal pose shifted by 2/5/10/20 mm along +x,-x,+y,-y,+z (world)
and by 2/5/10/20 deg about +z,-z,+x,+y (omni.physics.tensors rigid-body view set_transforms, velocities zeroed, NO physics
step, PhysX->USD transform sync), the scene's checks are read at that pose, then the pose is restored. Pass at an offset = every
check that passed at the settled goal still passes. Per object and direction: ladder + largest_pass (largest magnitude with all
smaller ones passing), min_trans_mm / min_rot_deg, pass_at_10mm_all_dirs / pass_at_10deg_all_dirs; readback_dp_mm /
readback_drot_deg prove the pose write took effect; restored_pass checks the restore. Stored in robust_summary.json 'precision'
(next to margin_control / margin_min_trials) and p0/robust.json. --no-precision skips it. Cost ~20-30 s (one extra launch).
Local test eval_1 (b0 + p0, 73 s job): gum_bottle passes 20 mm in x/y and 20 deg on all axes, +z lift fails at 20 mm (on-check)
-> min_trans 10 mm.

## s1364 (2026-11-28 23:5xZ, coordinator 23:36Z): goal fallback + robust-only re-run
- robust.py c5ffb68c: when neither the v3 goal nor the release source has a goal (older kit releases, VERIFY.json without fr_l1_goal),
  use (1) scratch/rewrite_v3/goal_map_v3.tsv (path, md5-checked when the map has an md5; records goal_map_bundle_md5/match/note), else
  (2) from_gcp/doability_level1/<sid>/doability/goal.json (same rule fgrip.py has used since v5). source.json goal_from names which.
- rgoal_job.sh / rgoal_queue.sh: robust part only; replaces combined_v3/<sid>/robust/ and the '## robust' section of combined_v3/<sid>/RESULT.md;
  fgrip/ untouched; JOB_robust names the job.

## s1436 (2026-11-29, USER RULE 17:50Z): task objects only
fgrip.py plans ONLY task objects (a of a CORE check other than no_object_off_surface, count/fraction items included; mechanisms/joints a CORE check names). no_object_off_surface is scored at the end only (v3task END_ONLY). Every fgrip_summary.json has planned_objects {rule, objects: {object -> {kind, checks}}, end_only_scored}; log line "planned_objects:".
