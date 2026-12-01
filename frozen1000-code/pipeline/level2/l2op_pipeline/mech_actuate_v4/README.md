# mech_actuate v4 (l2op, 2026-11-18): hand-speed screw twist + seal drag servo (f7c diagnosis 22:08Z)
Routine mech_actuate_routine.py = triage routine d8046df0 (base_d8046df0.py: = d67b883f latch fix + MACT_FORCE_X/TIME_X/PREPOSE_M)
plus three test fixes adopted from f7c (gs scratch/f7c/pipeline/l2op_mech_diag/, MD5SUMS 897da52f):
1. screw_threaded_loose: unthread / seat / reseat turn at HAND speed (MACT_HAND_REV_S, default 2 rev/s; 0 = old free torque):
   thread-friction feed-forward + velocity servo on the bolt's TRUE axial inertia (MassAPI diagonalInertia + principalAxes about
   the world screw axis; fallback solid cylinder from bbox, logged axial_inertia.source), gain 0.5 I/dt, capped at the same torque
   ramp. Crack (stalled twist) unchanged. Phases log wmax_rev_s. Why: an exported thread follows only ~18 deg/step (25 rev/s at
   500 Hz); the free torque spun bolts at ~155 rev/s and the gear ran backwards -> false DOESNT_HOLD.
   Direction rule: + twist about the manifest (out-of-hole) axis loosens: crack/unthread try +1 first, seat tries -1 first;
   the other sign is still tried, and a pass only on the other sign is flagged sign_against_rule.
2. seal_never_arms: seal close servo / hold-out PD drive the tab with drag mass max(m, cap/(KP*PRE_M)) (the force reaches its cap
   at the 2 cm pre-pose distance; 2 g tab used to get 6 mN); damping bounded by 0.5 m/dt (stable for the tab's own mass).
   Seal only (type == "seal"); other types unchanged.
3. breaks_at_load: run each such mechanism alone (one --only mechanism per job = its own fresh scene per state and repeat).
Jobs: mact4_queue.sh [-p 4] [-R 3] [-t tk] <sid>:<mech[,mech]>:<variant>:<states> (variant base = plain v4; the triage variants
force_x/time_x/prepose_/break_x/iters_x/filter/neighbour_away still work on v4; iters_x<K> (s458) = solver pos/vel iterations x K on the mechanism bodies, test tests/test_iters_variant.py <triage_pre.py> with a pxr python). jid m4_<sid>_<mechhash6>_<variant>_<tk6>_<routine6>_R<R>; iters_x<K> also scales the per-mechanism wall budget (MACT_MECH_WALL_S = 1200*K) and the job Timeout by K (s472; x4 at 1200 s timed out on 2e7a69/019fe5ee).
the job fails if the fetched routine md5 differs from the one in its jid. Code dir gs jobpool/inputs/l2op/mact4/ (+ bag/level2_bag.py).
Collect: python3 mact_collect.py --prefix m4_ --toolkit <tk> --out x.tsv ; then mact_cause.py.
Tests: bash tests/test_static.sh (compile, vote/collect/source tests, tests/test_v4.py = 1-DOF bolt + tab models of the new laws).

## v4.1 (routine 25fdacb7, 2026-11-18 23:2xZ): multi-unit close fix
Multi-unit mechanisms (seal strips, multi-point snaps; len(movs) > 1) read 'joined' as soon as ONE unit forms. The close
servo stopped on that global state, so units 2..n were never pulled to the pre-pose nor driven home (GX011136 smoke on
f65e72: top_1/top_2 moved 0 mm, then BREAKS in 0.08 s at 0.5x = artefact). Now each unit stops on its own pose
(pre-pose: within 3 mm/4 deg; mated: within 1 mm/3 deg). Single-unit path unchanged (byte-identical behaviour).
mact4_job.sh: if the current routine differs from the pinned md5, it fetches routines/mech_actuate_routine.<md5>.py,
so queued jobs survive a routine upload. Diff: multi_unit_on_f65e72.diff. Test: python3 -I tests/test_v4.py .

## v4.2 (routine 8ce047cc, 2026-11-19 00:4xZ): seal drag servo force ramp + speed governor, blow-up guard
v4.1 seal results showed the drag servo (PD on m_drag = cap/(KP*PRE_M), damping bounded by own mass) putting the full
cap (up to 15-102 N on the firm retry) on a 2 g tab in one step: strips + film flung 100-700 m (45867f bag_seal_3 3/3,
de811901 seal_1 2/3; residual 10-12 mm / 28-124 deg; units re-armed but never driven home), verdict NO_CHANGE with a
stale 'never arms' text. Now, for drag-servoed parts only: the drive force builds up at MACT_DRAG_SLEW (20 N/s) up to
the cap; whenever the 50 ms low-passed tab speed exceeds MACT_DRAG_VMAX (0.05 m/s) the drive is cut (own-mass damping
brake) and the build-up shrinks x0.8; angular drive cut above 6 rad/s. Any servoed part > 0.5 m from its servo start
stops the servo and is recorded in the close phase 'blowups' -> why 'TOOL: servo blow-up'. The 'why' now reports
'pulled out + re-armed, not driven home' when all units armed after the close. Non-seal paths unchanged.
Diff: drag_gov_on_25fdac.diff. Test: python3 -I tests/test_v4.py . (1-D tab: speed bounded, reaches pre-pose on soft film).

## v4.3 (routine c7916dba, 2026-11-19 01:1xZ): seal close holds the anchor
v4.2 smoke (de811901 seal_1 R3) showed the drag servo pulling the 2 g top strip dragged its bottom strip and the whole bag
along 350-570 mm (stuck_diag anchor_moved_mm = mov_moved_mm): the pre-pose target is relative to the anchor, so the bag
walked and the strips never came out -> units never armed (close resid 0 mm but units_armed all False).
Fix: in the seal close servos the dynamic anchor gets the equal and opposite drive force (a second hand holding the bottom
strip; the part's own weight is not reflected). New close-phase fields: anchor_drift_mm (per unit), anchor_held.
Other mechanism types unchanged. Diff: anchor_hold_on_8ce047.diff. Test: tests/test_v4.py (anchor hold).

## v4.5 (routine 095b3c1f, 2026-11-19 16:4xZ): seal zipper-sweep close + orientation PD on the dragged inertia
s436 seal v4.3: re-closes of multi-unit seals ended "re-armed, not home": the per-unit servo pulled out / re-seated one
unit at a time and broke the neighbour it had just formed (dp 30 mm), and the strips stayed 13-59 deg off (the rotational
PD acted on the 2 g strip's own inertia only). v4.5: multi-unit seals (MACT_SEAL_SWEEP=1, default) close by sweep_close():
all units to the 2 cm pre-pose together (one hand per unit; firm retry as before), then home one by one along the strip
while closed units stay held on their mated pose, 0.5 s all held, then let go; close ok = runtime joined AND units_joined ==
all units. Orientation PD uses inertia I*m_drag/m clamped to dt*w_n <= 1. Single-unit seals/snaps/screws unchanged.
Diff seal_sweep_on_823132.diff. Test: python3 -I tests/test_v4.py .
Screw twist governor (v4.4) unchanged here: tri4 showed it does not stop runaway (see OUT 2026-11-19 ~16:45Z).

## v4.6 (routine f8d8fa34, 2026-11-19 18:3xZ): slerp-ramped orientation target in the seal sweep close
s484 seal45 (v4.5): start closes WORKS 6/9 (00be8c5b seal_1 now closes), but goal-state re-closes stayed NO_CHANGE 5/6:
in the goal (open bag) the strip units start flipped 85-180 deg from mated, and the PD on the full rotation error stalled
20-174 deg off (positions 1-6 mm). v4.6: in sweep_close every drive moves the orientation target from the unit's current
pose to the goal along one fixed shortest arc at MACT_ROT_RATE rad/s (default 1.5; 0 = v4.5 behaviour), like a hand turning
the strip over; the drive budget grows by angle/rate. Caps, position targets, zipper order unchanged. Phase logs
pre_pose_dr_deg + rot_rate. Diff rot_ramp_on_095b3c.diff. Test: python3 -I tests/test_slerp.py . (in tests/test_static.sh).

## v4.7 (routine e746ac3c, 2026-11-19 22:0xZ): implicit velocity drive for screw twists (user DECISION A 21:45Z)
s476: the v4.4 explicit-torque governor could not stop stick-slip runaways (bolt axial I 1e-9..2e-7 kg m2: one step of held
torque after a slip = ~3000 rev/s). v4.7: the non-crack twist phases (unthread, reseat, seat) turn the bolt through an
implicit PhysX velocity drive = class HandDrive: a generic UsdPhysics.Joint anchor->bolt (world if the anchor is not a rigid
body) with NO limits (all 6 DOFs free; the thread alone sets the bolt's path), DriveAPI rotX (twist about the screw axis):
stiffness 0, targetVelocity +-MACT_HAND_REV_S (2 rev/s), maxForce = the same 1 s torque-cap ramp as before, damping =
cap / (10 % of target speed); collisionEnabled True (contacts of the pair kept), excludeFromArticulation True, jointEnabled
only during the phase (off in a finally). The crack phase stays the explicit stalled twist (weld holds the bolt). Phase logs
action 'implicit velocity drive', wmax_rev_s, turn_rev (net turn); result hand_drive {joint, body0}. MACT_TWIST_DRIVE=0 =
v4.4 governor. Diff twist_drive_on_f8d8fa.diff. Test: tests/test_drive.py (in tests/test_static.sh).

## Variant clip (seal DECISION A 21:45Z): diagnostic render, no physics change
mact4_job.sh variant `clip` = triage_pre.py MACT_SCENE_VARIANT=clip (pre-attach, after --start-state: defines camera
/World/Doab/mact_clip framed on the mechanism's bodies, from above-front, span = bbox diagonal >= 8 cm) + mech_actuate.py
--record-camera mact_clip (level2 --record --camera mact_clip, 15 fps 640x480). Uploads out/l2op/<jid>/clip_<state>.mp4.
Wall budget x3 (rendering).

## v4.8 (routine ac726e9d, 2026-11-19 23:5xZ): HandDrive velocity sign
s506 drv47 (v4.7 smoke): the implicit drive held hand speed (wmax 1.2-2.7 rev/s on 4/5; was 241-248 on 019fe5ee/019fe636), but
every drive phase turned the bolt AGAINST the commanded sign (turn_rev sign opposite to the phase sign 9/9; 019fe5ee/019fe636
seat sign -1 unthreaded and ejected the screw within 1-4 s; 2e7a69/f6fe37 reseat unthreaded). PhysX D6 drive targetVelocity
is body0 relative to body1. v4.8: targetVelocity = MACT_DRIVE_SIGN (default -1) * sign * hand speed; phases log turn_dir_ok
(sign * turn > 0; None if < 0.2 rev or no drive). Nothing else changed. Diff drive_sign_on_e746ac.diff; tests/test_drive.py.

## v4.9 (routine cb54821a, 2026-11-20 06:2xZ): unthread overspeed/stall fix (coordinator GO 06:02Z)
drv49: c795c9 leg_thread_1 turned 6.3 of the 15 rev it needs in 60 s (spike 86 rev/s), still threaded; leg_thread_2 timed out.
Cause: the exporter models thread friction as a damping drive on threaded_turn (turn_damping = tf per rev/s), so at 2 rev/s
the thread alone resists ~3 tf; the v4 cap max(1.5 tf, 0.3 tc) = 0.36 N m left no margin on c795c9.
(a) twist_cap() = max(1.5 tf, 0.3 tc, 1.5 (tf + c_turn w_hand)) for unthread/reseat/seat (c795c9 0.54, 019fe636 0.135); MACT_TWIST_CAP_DAMP=0 = old cap.
(b) grip: during a drive phase the bolt's physxRigidBody:maxAngularVelocity = MACT_GRIP_W_X (2) x hand speed, restored after (0 = off).
(c) phase log: overspeed_steps (> 2x hand speed), overspeed_t0, grip_w_rev_s, trace every 0.5 s [t, w rev/s, turn rev, cap, axial_m, tilt_deg, state];
    mechanism twist_cap_nm. Crack unchanged. Diff grip_cap_on_ac726e.diff; tests/test_drive.py.
