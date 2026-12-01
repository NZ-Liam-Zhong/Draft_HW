# l2op CARRY TEST (path feasibility) -- s1378, 2026-11-29, coordinator decision option D (03:05Z)
fgrip.py --carry (= objchk v9 fgrip.py eab23258 + --carry flag) + carry_hook.py, appended to the fgrip routine.
Per task object (v3 CORE task, released bundle/goal, md5-verified as fgrip v9):
 1. object goal-pose fit check (object voxels vs scene at each goal variant: exact goal orientation / 180 flip / 0,1,2 cm drop / yaw-only)
 2. attach candidates: top-down over the object (4 yaws) + side poses (8 directions), pad tips 5 mm off the object;
    kept only if the gripper is clear at the start AND (assembly gripper+object) at some goal variant. Palm housing
    checked 2 mm inflated (strict palm rule), pads/object voxels 2 mm shrunk (planner convention).
 3. empty gripper -> attach pose (planner free_gripper_to, swept checks); PhysX FixedJoint palm<->object at the current
    relative pose (no grasp synthesis); lift 3 cm (checks the joint carries it; world-jointed body -> 'attached').
 4. plan_transit (straight heights / RRT-Connect) of the gripper+object swept volume to the goal; on no plan: put back,
    release, next attach pose (<= 3 tried).
 5. lower to the goal in 4 mm steps (contact watch), remove the joint (release), open/back-off/checked rise, 2 s hold
    window after all steps, then level2.py scores the CORE checks (incl. no_object_off_surface).
 Articulations: existing fgrip joint/mechanism steps. Bags: existing bag-open + insert hook (joint removed at release).
Verdicts per object: DOABLE_PATH | NOT_DOABLE (fail_class ATTACH | CARRY | PLACE_HOLD | GUARD | OPERATE + step) | NOT_RUN.
Scene table merges v9 physical-grasp DOABLE objects as DOABLE_GRASP.
Pool: carry_job.sh / carry_queue.sh (jid cry_<TAG>_<sid12>_<RV>), out jobpool/out/l2op/<jid>/ + scratch/l2op/combined_v3/<sid>/carry/.
Local smokes GX011079 (l4b): v1 2/4 DOABLE_PATH (2 palm vs neighbour shelf bottles at the goal); v2 + two-gripper handover (start-clear pose -> lift to free air -> goal-clear pose, grippers >= 1 cm apart) 3/4 placed; denser swept checks (rot 3 deg / 1 cm, seg 12 mm) after a palm graze between 12-deg samples.
Two grippers are loaded in carry mode (second = handover gripper, parked 0.5 m above the level2 park height when idle;
gripper bodies are not in the planner's collision checks).

## carry v2 (l2op s1386, 2026-11-29, coordinator 05:11Z) -- pool code jobpool/inputs/l2op/carry2/, jid cry2_<TAG>_<sid12>_<RV>, out also combined_v3/<sid>/carry2/
1. GUARD collision set (carry_hook.py, end): hits_gripper + _CCarry.clear wrapped. Palm housing >= 2.5 mm from static/kinematic
   bodies in EVERY planner check (the planner's exact-box fallback, inflation 0, and its 0.5 mm last margin allowed paths inside
   level2's 1 mm strict palm band: de811901 release-escape RRT grazed /root/Static/shelf_top with 0 mm penetration). Palm AND pads
   >= 10 mm from scene robot links (colliders under /root/Robots/<X> with arm|robot|yam|link.. in the path, dynamic, X holding no
   task object): robot links are articulation links that sag/sway after planning and were treated as loose neighbours (3 mm graze).
2. Per-object budget: env CARRY_OBJ_WALL / CARRY_OBJ_SIM (fgrip.py: max(240 s, 2 x run wall / n objects), max(90 s, 2 x sim budget /
   n objects)); on expiry the joint is removed, grippers leave, status budget_object -> object NOT_RUN 'TOOL budget', run continues.
   obj_window(t0, t1) per object.
3. Soft objects (deformable, no rigid body): attach -> NOT_RUN_SOFT (tool), not NOT_DOABLE.
4. fgrip.py summary (carry): a strict-guard trip is charged to the object being handled at the guard time and all later ones;
   objects finished before it keep their verdict. A failing count(...) check passes for an object that is in that check's own
   'passing' list (per-object attribution; the scene check value is unchanged in checks). Scene verdict: NOT_DOABLE if any object
   NOT_DOABLE, else DOABLE_PATH if all doable, else NOT_RUN_SOFT / NOT_RUN.
Local smoke 016591 (l4b): v1 NOT_DOABLE (GUARD 10: palm vs right_arm finger at t=3.3 s) -> v2 DOABLE_PATH 11/11, no palm contact, checks pass.

## s1434 (2026-11-29, inbox 17:36Z): off-surface check never creates plan steps
v3task.expand marks per-item sub checks of END_ONLY checks (no_object_off_surface) with end_only; fgrip.py keeps them
in cls (scored per object at the end, incl. count detail.passing) but creates no pick_place step and no derived goal
from them. Before: 8995 of 13629 plan steps (66%) over 863 scenes came only from that check. fgrip.py 93d85e0f, v3task.py 29b84501.

## s1436 (2026-11-29, USER RULE 17:50Z): task objects only
fgrip.py plans ONLY task objects (a of a CORE check other than no_object_off_surface, count/fraction items included; mechanisms/joints a CORE check names). no_object_off_surface is scored at the end only (v3task END_ONLY). Every fgrip_summary.json has planned_objects {rule, objects: {object -> {kind, checks}}, end_only_scored}; log line "planned_objects:".
- s1443 (2026-11-29 19:2xZ): fgrip.py 1927d2b7: carry per-scene wall budget = max(1800 s, 180 s x planned task objects), no 5400 s cap (job Timeout still bounds); unreached objects after budget expiry -> NOT_RUN 'TOOL budget: scene wall budget ...'; summary key wall_budget.

## 2026-11-29 22:05Z joint-held routing promoted (fgrip d9981de7, carry_hook f8934eb3)
CORE checks whose object is a body held by a joint (lid, door, hinge child) are operated as joint steps toward the goal pose (joint_derived target), never lifted. Tested cry2_jnt_*_254726 (7 scenes, no errors).
