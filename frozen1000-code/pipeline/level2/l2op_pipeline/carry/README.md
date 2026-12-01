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
