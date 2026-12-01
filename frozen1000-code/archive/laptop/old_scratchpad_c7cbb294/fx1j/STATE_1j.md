# Fixer 1j state (2026-11-13 ~23:30 UTC). Owner id ab47c14490fb64c02 (library, usd_export, mech_runtime)

## DONE
- mech_runtime ROLLED BACK to b6e9b150 on all 11 VMs (shared_deploy, base 632a0cfc, none skipped). The Level 2 agent ac7e63278b9e281c8 has been told.
  Local copies: fx1j/mech_runtime_b6e9b150.py (live) and fx1j/mech_runtime.py (632a0cfc, which has the damping restore in _Screw._set).

## Item 1 (ba0295 seated-screw weld) + item 2 (019fe5ee threaded explosion): exporter fix BUILT, comparison RUNNING, NOT deployed
Prototype: l4h and l4g ~/rss/fixes/f1j/proto/rss_isaac_export/ (FIX_PYPATH). Local: fx1j/usd_export.py (md5 2cad7708; base deployed 61ec8ea4, orig kept as usd_export.orig_61ec8ea4.py) and fx1j/roundtrip.py (md5 3f7e7c80; base 3abd92d4).
Changes in usd_export._screw:
 a) seated weld split: seated_0 = RevoluteJoint about the axis (position + bending, breakForce = pull), seated_1 = D6 Joint with only rotX locked
    (breakTorque = crack_torque, customData rss:screw_twist_lock). Frames X along the axis (q_twist from axis_b). states.seated.joints = [seated_0, seated_1].
    The MjcEqualityWeldAPI on the weld is gone.
 b) threaded_turn frame1, unless the screw starts threaded = (0, seat_q^-1 q_axis): the screw on its axis, not its loose start pose.
 c) unless the screw starts threaded: travel = 0, so the carrier and the slide frame0 sit at the SEAT. PhysX's rack-and-pinion is absolute (angle <-> slide pos).
roundtrip.py: in its session layer, a split screw weld is read back as ONE FixedJoint + MjcEqualityWeldAPI (seated_1 deactivated). Without this, Newton fails on
"orphan joints" for screws that start seated.
Evidence:
 - Confirmation probe (l4h ~/rss/fixes/egoinfinity__Video_ba0295fc0962/f1j_split*): the same bundle with the welds split (twist lock breakTorque 0.35) has 0 joint breaks and
   L1 11/11. With the fixed weld, all 4 break (rx_l1_2). fixer3c's sweep: fixed-weld breakTorque 0.7/1.5 breaks, 5/20 holds. So the TOTAL torque is 1.5-5 N m
   and the AXIAL torque is < 0.35. The spring-drive probe (f1j/weld_probe.py) was ill-conditioned: its readings scale with K, so it is not used as evidence.
 - Regression test 1: f1j/screw_crack_test.py (Isaac, mech_runtime, per screw --screws X): rest / bend 3x crack / axial 0.5x / axial 3x.
   ba0295 before (current exporter): 4/4 screws FAIL (break at rest). After: 4/4 PASS (hold at rest and under bending, hold below crack, crack above).
   Results in l4h ~/rss/fixes/f1j/ba0295/crack_{shipped,staged}_*.json. Run each screw in its own process: center_thread's crack frees the nut.
 - Regression test 2: f1j/thread_frame_test.py (usd-core, fast): turn frames agree on the axis, and the slide reads the travel. 019fe5ee old FAIL (83 mm, slide 0.143 m), new PASS.
 - 019fe5ee L1: old 0/4, unstable, carrier flies off. New 4/4 stable (l4h ~/rss/fixes/f1j/fe5ee). Its roundtrip exit 1 is the cable loop's orphan joints:
   pre-existing and not screw related.
 - Thread damping is NOT needed for 019fe5ee. But level1.apply_goal never restores rss:drive_damping when it enables threaded joints (the goal-threaded state has
   no thread friction). That is the evaluator's file: send a61367a9b91a95434 a diff later if wanted.
Comparison (old = deployed exporter vs new = proto, same twin, re-export + measure_start + L1 with the benchmark goal from
 gs://rss-frozen1000-sync/from_gcp/doability_level1/<sid>/doability/goal.json). 183 frozen scenes have screws (658 screws: 517 seated, 118 loose, 23 threaded),
 list in l4h ~/rss/fixes/f1j/screw_scenes.txt. Sample of 34 in cmp_sample.txt (seed 1113 + ba0295, 8e0ce819, 1b4829c7, 019fe5ee).
 Lanes: l4h 3 lanes on s_h.txt (28 scenes; dropped from 4 when load hit 46), l4g 1 lane on s_g.txt (6 scenes). Script f1j/cmp_lane.sh, output ~/rss/fixes/f1j/cmp/<sid>/{old,new}.out.
 WHEN DONE: on both VMs run `cd ~/rss/fixes/f1j; ./rt_rerun.sh; python3 cmp_sum.py`. rt_rerun re-runs the roundtrip with the patched roundtrip.py on new exports
 finished before that patch. cmp_sum prints the same/BETTER/WORSE/gates-differ verdict per scene.
 Interim (10 done): BETTER ba0295 (7/11 -> 11/11) and 019fe5ee (0/4 -> 4/4). Same: caryx EM1-0746, 8e0ce819 (4/8 both, unrelated), raw_264c2e8c, raw_48e72efe,
   reka bc821fc8. Gates differed on 3 l4g scenes (roundtrip True->fail); the roundtrip patch fixed it on 1d279fb8 (ok=true). Re-check after rt_rerun.
 Then: if no scene is WORSE, deploy BOTH files via shared_deploy (rel paths rss_real2sim_pipeline/rss_isaac_export/usd_export.py base 61ec8ea4,
 .../roundtrip.py base 3abd92d4; run from the laptop: python3 scratchpad/deploy/shared_deploy.py deploy ... --owner ab47c14490fb64c02 --vms all).
 Status rows + user summary. Note: L2 runtime engagement (loose->thread at the entry) re-creates the absolute rack-and-pinion with slide x != 0.
 _reframe_thread re-points only the turn and not the slide (its docstring says the controller re-anchors the slide). Check with the Level 2 agent.

## Coordinator priority (NEW, before other items): mech_runtime 632a0cfc follow-up
 2. Re-run the 6 L2 ops x3 on b6e9b150 vs 632a0cfc (l4e ~/rss/doab_level2gap/dev/thr632/root/<sid>__g<K>/; ops: 458b8c41 g0, 601d783c g0, 019fd5fb t0083 g2,
    1ddaa6de g0 + the other two in that dir).
 3. Explain the "threaded" end states. Hypothesis: _set restores the damping on EVERY enable, including the seat (the threaded joints stay enabled while seated)
    and re-thread, so the damped screws stop mid-travel. Candidate fix: restore it only on the crack -> threaded and thread transitions, with a regression case for
    the wind-out (019fd5fb screw_08).
 4. Redeploy only when clean. Tell ac7e63278b9e281c8.

## Queue after that (unstarted unless noted)
 3. 019fe16c t0239 seal closed-joint breaks: data l4h ~/rss/fixes1h/t0239, survey scratchpad/seal/survey.txt. fixer1q (a5e95b51d33dc028f) asks for the same
    diagnosis on GX011112 tape-snap flaps (all 4 snaps break even at a 0.15 mm offset; l4g ~/rss/fixes1c/<sid>/nosnap). Compare the break force/torque with the
    film forces. Same "PhysX break = total" class as item 1? Reply to fixer1q when diagnosed.
 4. 8b05e381: the evaluator answered. Band check verbatim:
    {"measure":"encircles","args":{"a":"rubber_band_1","b":"gathered_stack","axis":"auto"},"op":">=","value":0.9,"hold_s":1.0,"holds_at_start":false}
    (args only a, b, axis; b is a region over the full stack height). Then per-card containment as in 8752272, L1, FIX.md (record the MuJoCo cross-check failure), stage.
 5. raw_7543ceea opened-carton goal. 6. GX011574 (pins under the tray, feeder heap, pour goal for a14f22e5519c4ca8a).
 Exporter items from the coordinator:
  - rss.tape -> stick mechanism (approved): 15 rss.tape scenes in l4h ~/rss/fixes/f1j/tape_scenes.txt. Then tell fixer 3d (a649562ab8ab8016a) to re-export
    3696cdb0 and 019fd9b5 seg_2. Priority right after the screw item.
  - cloth self-collision (04e8f42b; dde3410a). fixer4f (ae1ea107674245508) was told it is queued, no ETA.
  - mjc:stiffness/springref/mimic dropped (GX011063): count the affected scenes first.
  - 84d6a129 soft-snap attachment explodes (l4m; scratchpad/fx4f/STATE_4f.md).
  - 019fe40d roundtrip mj arena option (low priority).
  - A drift investigator will report culprits. Don't act on its account until it does.

## Drift investigator (a630b567f8c794939), first culprit (arrived after handback)
Light-screw stiffening (SCREW_LIGHT_INERTIA 1e-7 -> carrier inertia floor SCREW_CARRIER_MIN_INERTIA 1e-6 + solverPositionIterationCount 64 on screw+carrier,
from 2026-11-07) regresses 019fe4c6 seg_2 t0126:
- shipped: L1 6/6
- today's exporter: 2/6 (seated screws' carriers drift ~32 mm along the slide -> read "loose", unstable)
- today's exporter + SCREW_LIGHT_INERTIA=0: 6/6
It has not been bisected between the inertia floor and the 64 iterations. Its private configs are on l4g ~/drift_inv/cfg/*; results in ~/drift_inv/results.txt.
Relevance to the f1j proto: the proto does NOT change the stiffening. While seated, the carrier is still a free body (gravity off, no collider) on the
threaded_slide alone, and the enabled turn+gear tie it to the screw. Fold a fix into the same screw deploy (e.g. disable/hold the slide while seated, or drop the
inertia floor / iterations) and add 019fe4c6 to the comparison. Also check the other light screws (manifest workarounds.screw_light_stiffening).
Its other leads (Video_02f8502001d5/b83845b5 drift after 11-09; 019ff426 nondeterministic RSS settle; gladom/019ff39f wrong baseline) are still running on its side.
