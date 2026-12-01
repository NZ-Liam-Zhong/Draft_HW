# Fixer 1r state (2026-11-14 ~00:20 UTC). Owner id ae5435e94efc10fa4 (OWNERS.md names it; a successor updates OWNERS.md)
Helper: scratchpad/vm.sh <l4h|l4g|l4e|...> '<cmd>' (ssh with the right zone). NEVER pkill or pgrep -f in a remote ssh command
(it matches the ssh command itself and other agents' processes). Kill by PID from a ps listing filtered to your own lane paths
(the coordinator's rule after the incident below). scratchpad/fx1r/kill_thr.sh kills only f1r thr runs.
Re-exported scene IDs after each deploy go to scratchpad/fx1r/reexported_scenes.txt as "<utc> <file> <sid>". The L1 re-score
service (a0224b132542d5117) reads that file, so tell it after each deploy.

## A. Screw exporter + carrier fix (item 1, merged with the coordinator's carrier-drift requests). APPROVED: deploy if nothing is worse
Candidate = scratchpad/fx1r/usd_export.py (md5 01271686) = 1j's screw fix (fx1j/usd_export.py: split weld, thread frames on the axis,
travel 0) + a carrier slide velocity hold: threaded_slide gets a linear DriveAPI (force, stiffness 0, damping mass/SCREW_SLIDE_HOLD_S
= 0.05 s), on unless the screw starts threaded, plus customData rss:slide_hold_damping. Paired with 1j's roundtrip.py (fx1j/roundtrip.py,
md5 3f7e7c80; it reads the split weld back as one weld for Newton).
Proto: ~/rss/fixes/f1r/proto2 on l4g and l4h (a copy of f1j/proto with the new usd_export).
Comparison:
 - f1j/cmp (old = deployed vs new = 1j only; 1j's lanes cmp_lane.sh): l4h 3 lanes (18 done of 28 at 00:15), l4g lane s_g.txt done 6/6,
   plus an l4g reverse lane s_g2.txt (v74b66 + the unclaimed s_h scenes). Gives old.out per scene.
   So far: BETTER ba0295, 019fe5ee, 51e5b95167c5; everything else same; 019ff576 seg_3 "gates differ" (roundtrip None: run
   ./rt_rerun.sh first).
 - f1j/cmp2 (new2 = proto2; cmp2_lane.sh LIST; summary python3 cmp2_sum.py; it reuses cmp/<sid>/old.out, else runs old itself):
   l4g s_c2a.txt = 019fe4c6 (done: same, 6/6 stable both) + Video_74b66f021ad0 (new2 running at 00:15; old = 8/8, stable False).
 TODO: when the f1j/cmp lanes finish (scratchpad/fx1r/cmp_wait.sh), run cmp2_lane.sh on ALL 34 + 74b66 + 019fe4c6 + z140 gladom
 (coordinator: its shipped bundle has carriers moving 214 mm; find its sid in l4g ~/drift_inv/results.txt). Also read
 ~/drift_inv/results.txt (23 results). 019fe4c6 fails only with BOTH the screw-host filter (11-06) and the light-screw stiffening
 (11-07); our run shows it 6/6 with both old and new2, so confirm with the investigator's setup if needed.
 Deploy (if nothing is WORSE in cmp2): shared_deploy.py deploy --file rss_real2sim_pipeline/rss_isaac_export/usd_export.py --src
 fx1r/usd_export.py --base 61ec8ea4 --owner ae5435e94efc10fa4 --vms all; the same for roundtrip.py (src fx1j/roundtrip.py, base 3abd92d4).
 Then: the user summary paragraph; tell the coordinator; re-run L1 on ba0295fc0962 and 019fe5ee and tell fixer 3d (a649562ab8ab8016a)
 to stage them; tell fixer 2n about 74b66; write reexported_scenes.txt.
 Tests: 1j's l4h f1j/screw_crack_test.py + thread_frame_test.py (pass with 1j's exporter); carrier drift = L1 stable on 74b66 (False with
 the deployed exporter).

## B. mech_runtime v2 (item 2). APPROVED: deploy only when the 6 L2 ops x3 are clean
Candidate scratchpad/fx1r/mech_runtime_v2.py (md5 c8f0aad7, base b6e9b150 live). Changes in _Screw:
 (1) Coulomb thread friction: threaded_turn's angular drive = damping f/2 deg/s with maxForce = params.thread_friction_nm (fallback
     360*rss:drive_damping), on while the thread is on (synced at init too). RoboSimStudio uses frictionloss = Coulomb.
 (2) _reframe_thread re-points the threaded_slide too (the carrier reads x=0), because PhysX's rack-and-pinion is absolute. It is
     called on loose->thread AND on a crack when the thread was off.
 (3) The slide hold (rss:slide_hold_damping) is on while the thread is off, off while on.
Regression test: scratchpad/fx1r/thread_friction_test.py (l4h ~/rss/fixes/f1r, runner run_tf.sh with TAG/RTS env; l4e run_fd5fb.sh).
 The screw is cracked by breaking its twist lock, then hold / +-0.5 x friction / +-2 x friction. Optional --rethread case (unthread,
 put it back at the entry, no jump), not run yet.
 Results: ba0295 center_thread: b6e9b150 FAIL (flies 1e1-1e6 m one step after the crack, spins), 632a0cfc FAIL, Coulomb-only FAIL
 (the explosion comes from the stale frames), v2 PASS (hold 0, below <0.6 deg, above 256 deg). 019fd5fb screw_08 (wind-out case):
 b6 FAIL (21583 deg at 0.5 x friction), v2 PASS. ba0295 seat_thread_1 under v2 holds but doesn't turn at 2 x friction either way;
 probably head/clamp contact friction (it's a mount screw). Check before calling it.
L2 comparison: l4e ~/rss/fixes/f1r/thr_v2.sh (6 ops from dev/thr632/set.txt x3 x {b6, v2}, 2 at a time). v2 runs under the shadow HOME
 ~/rss/fixes/f1r/h2, whose isaac_doab copy has v2 (rebuild h2's isaac_doab if the fleet level2 code changes). Results in
 ~/rss/fixes/f1r/thr/root_<var>_r<rep>/<sid>__g<K>/result.json and the thr_v2.out lines. After THRDONE: delete results with
 failure_label start_refused (the v2 r1 601d783c was killed by the L2 agent's orphan sweep and is already deleted) and re-run
 thr_v2.sh (it skips finished ones). The 632a0cfc "threaded end states" (L2 agent): 601d g0 checks 0/1 seated->threaded; fe08 g14 c26
 loose->threaded, c27 seated->loose; 019fd5fb g2 c14/15 loose->threaded, c19 loose->seated; 458b g0 c0,2,3 loose->threaded; 1ddaa g0 c0.
 Compare per-check end states too, not just pass. Coordinate with the Level 2 agent abbcda84c5377e4b5 (it's fine with runs on l4e).
 Also: level1.py (evaluator a61367a9b91a95434) restores viscous rss:drive_damping for goal-threaded screws and re-frames turns. Once v2
 lands, send the evaluator a diff to make L1 consistent (Coulomb cap + slide reframe), or have L1 use the runtime.

## INCIDENT (reported to the coordinator and L2 agent; L2 re-queued the 5 ops): my `pkill -f run_gap.py` on l4e killed the L2 agent's run_gap parents.

## C. Queue after A and B (coordinator order)
 1. CREASE / plastic fold in the export (user decision, build NOW after the screw deploy and runtime v2): a fold past yield sets its rest
    angle (RSS material params). Test: a flap folded past yield stays, a small bend springs back. Count the carton/creased-cardboard
    goal scenes first; compare all (<=30) or >=30. Then tell fixer 4h (a74f77dfb67eae37c, raw_7543ceeac700) and the 5c4a7756 pouch
    fixer. Evidence: scratchpad/fx1s/STATE_1s.md, l4g ~/rss/fixes/f1s/dyn.out.
 2. Total-load breaking (item 3): GX011112 adhesion snaps = FixedJoints from articulation links (Robots/frame/bottom_near, bottom_far)
    to a 6 g tape backing, 12 N x32 iteration scaling = 384 N. One snap alone (diagC) still breaks. RSS's rigid snap break is the total
    weld force/torque magnitude, like PhysX, so a split isn't obviously the fix; read the joint force in Isaac. Data: l4g
    ~/rss/fixes1c/egoinfinity__GX011112_7a6367ded0f4/{ref1g,acc_goal,ref_doab/diag*}. t0239 seals: l4h ~/rss/fixes1h/t0239/corrected_run
    breaks closed_0/1; RSS seal force = 0.5*hold*sum(pair stretch), squeeze excluded, while PhysX counts the whole joint force. Reply to
    fixer1q (a5e95b51d33dc028f).
 3. rss.tape -> stick (approved): 15 scenes in l4h ~/rss/fixes/f1j/tape_scenes.txt. Today tape bonds are OmniPhysicsVtxXformAttachment
    jobs "bonded_<body>" in usd_export (~line 3178, no strength). Then fixer 3d re-runs raw_3696cdb0f993 and 019fd9b5 seg_2.
 4. Elastic band pre-tension (8b05e381, ElasticLoopSpec rest_scale 0.82): export the true rest length; compare the band family + 8752272.
 5. MPM grains vs a free dynamic tray (GX011574): probe l4g ~/rss/fixes/f1s/tray; 22 MPM scenes.
 6. Soft-on-soft volume settling (898c69ae): l4m ~/rss/fixes/egoinfinity__898c69aef4b543dd83b519b8462f6d53/ (diag_start, diag1).
 7. 84d6a129 soft-snap blow-up; cloth self-collision (04e8f42b, dde3410a); mjc stiffness/springref/mimic (GX011063; count first);
    019fe40d MuJoCo arena-size option (low).
