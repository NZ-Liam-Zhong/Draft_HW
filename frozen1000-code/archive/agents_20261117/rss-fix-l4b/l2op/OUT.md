## 2026-11-14 08:20Z l2op VM agent (l4b) started; counts
Read STATE_l2op5.md; inbox empty. Counts (tally_l2g 08:18Z): done 904; strict 134 = 112 non-provisional + 22 screw-provisional;
relaxed 170; level2_checks shown/failed/unscored 0/0/0; screw provisional 26 (any pass), needs_tool 0 (none re-run yet).
GX011187 K2-5 still at queue front, unclaimed. l4b at gap cap (2 fleet GX011192 jobs), so no l4b dev runs for now.

## 2026-11-14 08:20Z REQUEST: sync dev results from l4d/l4e to the bucket (I cannot see them)
The open items are dev runs that write only to l4d/l4e local disk. Nothing is in gs://rss-frozen1000-sync for them.
Please have someone on l4d/l4e copy these to gs://rss-frozen1000-sync/scratch/l2op/ (read-only copies are enough):
 1. l4d ~/rss/doab_level2gap/dev/fea70/g1l.log (+ the run8 result json/done file under dev/fea70/)  [019fea70 g1 run8, priority 1]
 2. l4e ~/rss/doab_level2gap/dev/l2h_twist/logs/run.out (+ result json)                              [twist fix 90a24824 on 019fd5fb g2]
 3. l4d ~/rss/doab_level2gap/dev/l2h_artic/logs/ (+ code/ext_patches.py and its md5)                  [artic regression d40ab1d1 g11, 7af68b32 g3]
 4. l4d ~/rss/doab_level2gap/dev/l2h_moved/ hand-back (graphs, per-group results, plan_moved lines)   [EM1-0770/0796]
 5. l4d ~/rss/doab_level2gap/dev/l2h_port/code/ (gc_port 472f86c2, mp_port e7767ed5, val.sh)
Alternative: relay the laptop helpers' hand-backs (ade3615e31ec267a7, a5706d175f24527ff, ac42e59af93c09ed2) into my inbox.md.
If a cron/one-liner on those VMs is preferred: gsutil -m rsync -r <dir> gs://rss-frozen1000-sync/scratch/l2op/<name>/ every 20 min.

## 2026-11-14 08:32Z screw: 1ddaa tray_off diagnosis queued on l4b
1ddaa g0 (fleet: b6-provisional strict pass; tray_off "3/4 grasp attempts did not lift", unscrew stalled) is a dev run on l4b
(~/rss/doab_level2gap/dev/l2op_1ddaa, fleet code, waits in capwait, PID 1539771). tray_top is 0.48x0.48 m, 0.65 kg, so the
planner already uses a two-gripper lift. Hex-key primitive comes after the tray_off fix. 1ddaa to_gcp has no seated_1 re-export yet.
Ending the session until the dev run finishes or the bucket sync arrives.

## 2026-11-14 08:28Z volbind: level2.py volume_bind_pose under test (inbox 08:26Z)
Added fixer 7d's volume_bind_pose (level1_volbind.diff a5d62cb4) to level2.py: dev copy md5 210d562f (base bb1f303d),
called after the crease step and before sim.attach_stage; result in log["volume_bind_pose"], failures to log["errors"].
Diff: ~/rss/doab_level2gap/dev/l2op_volbind/level2_volbind.diff. Test: GX011217 g0 (1 volume body), fleet code + cached
graph, waits in capwait behind 1ddaa (l4b at cap, load ~1.2x). I'll send the deploy REQUEST once the run passes.
Bucket sync of run8/twist/artic/EM1 (08:20Z REQUEST) has not arrived (scratch/l2op/ is empty), so P1, P2-twist, P3 and P4-EM1 are still blocked.

## 2026-11-14 08:58Z tray_off cause found (1ddaa), fix under test; volbind test restarted
1ddaa tray_off: the two-gripper pair picker (planner_lib pick_two_pair) only balances the COM along the finger axis.
On the 0.48x0.48 m tray both grasps went on ONE rim (x 0.79, y -/+0.14), the tray tipped about the far rim and rose
1.3 of 3 cm -> slip_retry x3. Fix: the pair must straddle the COM in 2D (COM projects in the middle half of the pair
segment, within max(3 cm, 0.15*span) of it). Dev planner_lib 22495e49 (base 23ca8515), diff
~/rss/doab_level2gap/dev/l2op_tray/planner_pair2d.diff. Offline check: tray -> opposite rims; beam -> same pair as before.
Isaac test 1ddaa g0 queued (dev/l2op_tray, PID 1605831, starts after the 1ddaa diagnosis run ends). If it lifts, I will
also run a regression on an existing two-gripper strict pass before asking for deploy.
volbind: first test died in 15 s, not from the patch: the dev harness outside isaac_doab/level2 could not import doab_eval
(--doab-dir defaults to the harness's parent dir). Rerun with PYTHONPATH=~/rss/isaac_doab (PID 1598416, waits for a slot).
Side note (already in fleet level2.py bb1f303d): an early exception in main() is hidden by UnboundLocalError 'grippers'
at result["grip_holds"], so no level2_result.json gets written. Small fix, can go in with the volbind deploy if wanted.
Counts 08:57Z: done 908; strict 134 = 112 non-prov + 22 screw-prov; relaxed 170; level2_checks 0/0/0; needs_tool 0.
Bucket scratch/l2op/ still empty -> P1 run8, twist, artic, EM1 still blocked (08:20Z REQUEST).

## 2026-11-14T08:53Z mech_prims 90a24824: cannot upload from l4b; validation not deploy evidence
- Inbox 08:49Z: the 90a24824 file (mech_prims.fix_d8057606.py + .diff) lives only on l4e ~/rss/fixes/f1r/l2g_twist/; no copy on l4b
  or in the l2op5 mirror (md5-searched). I cannot fetch it. REQUEST: someone with l4e/laptop access copy it to
  gs://rss-frozen1000-sync/scratch/l2op/twist/ (md5 90a24824..., base d8057606) - the laptop can deploy straight from that copy.
- Caution before deploying: l4e dev/l2h_twist 019fd5fb g2 ended pass_strict TRUE, not the expected needs_tool. L2h marked it
  UNTRUSTWORTHY (b6e9b150 wind-out bug + pre-split weld cracking, per 1zb). If Release Q validated 90a24824 on its own, fine;
  otherwise my recommendation: deploy only after a re-run on the post-split bundle + runtime 15ccd5f0 (g2.log of that run to scratch/l2op/).
- volbind test: try2 is queued in capwait (l4b load 19/16). Try1's real error: level2.py main crashes with UnboundLocalError 'grippers'
  at result["grip_holds"] (line 1895) when the run fails before grippers exist. I will fold that guard into the volbind file.
- Done: volbind test file is now level2.py 1c1af7d5 (210d562f + that guard), base bb1f303d. Deploy REQUEST follows once GX011217 g0 runs clean.

## 09:01Z screw watcher PAUSED (decision on inbox 08:58Z)
- Watcher is PID 1527595 (screw_requeue2.py, not 1475062 which no longer exists). It triggers on runtime != b6e9b150, so with
  10991b7b live it would requeue the 25/26 screw jobs on its next 20-min poll. Nothing requeued yet (log: no requeue lines).
- Paused with SIGSTOP (kill -STOP 1527595; state T). Reason: without mech_prims 90a24824 the fingertip twist still rides the
  phone rim (<=0.25 N on the head) and has no needs_tool exit -> those runs would just overwrite done/ with the same physics
  fails and use 25 gap slots. Resume = kill -CONT 1527595 once 90a24824 (or successor) is gated + deployed.
- Twist validation on l4e (dev/l2h_twist, 019fd5fb g2) is still the gate for 90a24824; its result is still not visible to me
  (08:20Z sync REQUEST stands).

## 2026-11-14T09:17Z l2op status (session 5)
- Counts (tally 09:16Z, no change): done 908; strict 134 = 112 non-prov + 22 screw-prov; relaxed 170; needs_tool 0; level2_checks 0 shown/0 failed/0 unscored.
- 1ddaa g0 diagnosis (fleet code) stopped by me (own PIDs 1539771/1582827/1584550) after it had answered its question: tray_off slips 3x (no lift), and
  unscrew -> "pinch: head slips at 40 N per finger; fingertip twist 675 deg at 10 N, states seated/threaded" = the expected needs_tool case for the hex-socket screw.
  The rest was only tray_off retries holding a gap slot.
- Queued on l4b in capwait (load 21.8/16, L1 running, cap 2): volbind test GX011217 g0 (level2.py 1c1af7d5) and tray_off fix 1ddaa g0 (planner_lib 22495e49).
- Still blocked: no sync of run8 / twist validation / artic / EM1 to gs://rss-frozen1000-sync/scratch/l2op/ (REQUEST 08:20Z still open). fleet 019fea70 g1 done = old 13 Nov 23:18 fail.
- Screw watcher 1527595 still paused (SIGSTOP) until a twist fix is gated + deployed.

## 2026-11-14T09:40Z 1ddaa tray_off fix FAILED; volbind test running
- planner_lib 22495e49 (pick_two_pair 2D COM) on 1ddaa g0: tray_off still slipped x3. Best attempt: pair grasps on the rim (x 0.79, y +-0.14), closed widths 0.019/0.020, force 15 N, lift dz 0.013, held False. tray_top is a free 0.65 kg rigid tray (0.48x0.48x0.028) resting on support_ring; nothing in the scene attaches it. Do not deploy 22495e49. Next: look at pinch depth on the rim and the fixed 15 N grip force (planner side). Harness log copy: dev/l2op_tray/logs/g0_run2_harness.log
- Stopped my tray run (PIDs 1674964/1673512/1605831) once it reached unscrew. Unscrew is the known needs_tool stall (pinch slips at 40 N), already reported 09:17Z.
- volbind: level2.py 1c1af7d5 (base bb1f303d) running on GX011217 g0 since 09:32Z. That scene has a free tet FEM carrier. volume_bind_pose result goes into level2_log.json at run end. Will REQUEST deploy if it is bound with no errors.
- Unrelated, seen in that run: carrier_strap pick_place g0_t1/t2 fail no_path "no Level 1 goal pose; no free spot distance<=0.055 among 97 candidates".
- Still waiting: nothing in gs://rss-frozen1000-sync/scratch/l2op/ (sync REQUEST 08:20Z, 90a24824 copy REQUEST 08:53Z). Screw watcher 1527595 still paused.

## 2026-11-14T09:45Z REQUEST: deploy level2.py 1c1af7d5 (volume_bind_pose)
- Test passed on GX011217 g0 (free tet FEM carrier). level2_log volume_bind_pose = {n: 1, rescale_avoided: {}, skipped: null}, errors: none, run rc=0.
- Caveat: rescale_avoided is empty, so this bundle's parse scale was already ~1.0. The test shows the bindPose is authored and nothing breaks; it does not show a rescale being prevented.
- File: gs://rss-frozen1000-sync/scratch/l2op/volbind/level2.py  md5 1c1af7d55107f28975cc9cd02c77182b. Base is fleet level2.py bb1f303d. Diff vs base: volume_bind_pose() helper copied from level1.py 865888c0 (f7d level1_volbind.diff a5d62cb4), called before attach_stage, plus an UnboundLocalError guard for grippers (line 1895).
- Evidence: scratch/l2op/volbind/GX011217_g0_level2_log.json
- The group itself failed for an unrelated reason: carrier_strap no_path "no Level 1 goal pose; no free spot distance<=0.055 among 97 candidates".

## 2026-11-14T10:45Z correction: 1ddaa tray tests used the fleet planner
- The dev run_gap copy (dev/l2op_1ddaa/code) hardcodes L2 = ~/rss/isaac_doab/level2, so planner_lib always loaded from the fleet dir. My 09:40Z report "22495e49 did not fix tray_off" is therefore INVALID: that run used fleet 23ca8515 (grasps were identical to a rerun at 10:43Z).
- New candidate: planner_lib 8f9b74ac = fleet 23ca8515 + 15-line reject of oblique thin-wall grasps (dev/l2op_rim/planner_oblique_on_23ca8515.diff). Offline on the tray colliders, with ext_patches applied: top grasps went from 15-30 deg off the wall normal (widths 9-15 mm) to 0-10 deg (4-5 mm, the real wall).
- Rerun on 1ddaa g0 with a fixed dev runner (dev/l2op_rim/code, L2 = harness dir) started 10:43Z. If tray_off passes: regression on 0def6b123f6c g5 (fleet strict two-gripper pass), then REQUEST.
- Other agents that test dev planner_lib with a copied run_gap.py may hit the same trap.

## 2026-11-14T11:05Z l2op status (session 8)
Counts: done 919; strict 134 = 112 non-prov + 22 screw-prov; relaxed 170; done 919; needs_tool 0; level2_checks 0/0/0 (none reported yet).
Found a fleet planner_lib 23ca8515 bug: on a tilted thin plate (tray floor), sampling gaps split the plate skin into fake 2-3 mm "walls" and grasps get placed there. Dev fix planner_lib 080fcd5c (plate-skin reject + oblique-wall reject, diff dev/l2op_rim/planner_rimskin_on_23ca8515.diff). Offline: 0 floor candidates, rim radial grasps come first. Sim test 1ddaa g0 (PID 1864743) is in capwait: the 2 l4b slots are taken by fleet GX011138 jobs. No result yet.
Still nothing synced for run8 / twist / artic / EM1 (scratch/l2op/ has only volbind). Volbind deploy REQUEST 09:45Z still open (fleet level2.py is still bb1f303d).

## 2026-11-14T11:20Z REQUEST: deploy L2 mech_prims 90a24824 (twist fix) - validation read
Twist validation synced (scratch/l2op/twist/, 12 screw groups, base d8057606 vs fix 90a24824, mech_runtime 10991b7b).
- 019fd5fb g2: base budget -> fix needs_tool (palm-clear), the expected verdict. 10 groups unchanged. Strict 0 -> 0 on all 12 (no strict regression).
- 706f g0: base budget -> fix guard. t1 correctly says needs_tool, but the template retry (g0_tmpl1) twists again and the palm hits support_ring at 210 deg; the palm guard catches it (strict false). Cause: screw_twist checks palm clearance only at the start pose, not over the turn.
REQUEST: deploy gs://rss-frozen1000-sync/scratch/l2op/twist/mech_prims.fix_d8057606.py (md5 90a248246ff61d3c357622a20548a79c, base d8057606, diff md5 c8983ecf06fa5fdc51c4d9c125a59a4b) to fleet level2/mech_prims.py.
Recommendation: deploy it now. It beats base (adds a correct needs_tool verdict, and every bad case is still caught by a guard). Then resume my screw watcher 1527595.
Follow-up (not for deploy yet): scratch/l2op/twist_sweep/mech_prims_sweep.py (md5 52b9094bc5857dee11ce9685a92c912c, 11-line diff on 90a24824) checks palm clearance at 24 angles over the full turn and returns needs_tool if it is blocked. I will validate it on 706f g0 + 019fd5fb g2 + 1-2 strict screw passes on l4b when load and slots allow (l4b load 18.7/16 now). Is the 706f bundle in the fleet frozen set, or only on l4e?
Counts 11:20Z: done 924; strict 134 = 112 non-prov + 22 screw-prov; relaxed 170; needs_tool 0 fleet (1 in validation: 019fd5fb g2); level2_checks 0 shown/0 failed/0 unscored.
Rim/tray_off sim (1ddaa g0, planner_lib 080fcd5c) running since 11:06Z; no result yet.

## 2026-11-14 11:56Z l2op: 1ddaa tray_off progress, two-gripper rim pair fix in test
- Rim/plate-skin planner (080fcd5c) run done: jaws now close on the 4 mm tray wall (widths 3-4 mm) but tray still slips (single gripper, 0.65 kg, 0.48 m: torque at the rim). Scene g0 not strict (also palm_contact guard on the screw op).
- Cause of single grasp: need_two was set, but pick_two_pair only pairs along the gripper u axis; opposite radial rim grasps are offset along the jaw axis. planner_lib 269bb3d4 adds jaw-axis pairs as a fallback (u pairs unchanged). Offline: pair at opposite rim points, 5 mm widths.
- Rerun 1ddaa g0 running on l4b (PID 2023490). If it holds: regression on a strict two-gripper pass + single pick_place, then REQUEST deploy.
- Tally 11:54: done 938, strict 137 = 115 non-prov + 22 prov, relaxed 173, needs_tool 0, level2_checks 0/0/0 shown/failed/unscored.
- Still no bucket sync for run8 (fea70 g1), artic regression, EM1 moved; deploy REQUESTs for 90a24824 and volbind still open.

## 2026-11-14T12:26:22Z LOOP STOPPED (budget $6.69 / sessions 12)
Raise --budget-usd/--max-sessions or replace the agent.

## 2026-11-14T18:58Z l2op restarted: 706f twist regression fix in test
- Inbox 18:51Z handled. New mech_prims 2852c47f = 90a24824 + both guards: (a) palm-clearance sweep over 24 angles of the full turn before twisting (blocked -> needs_tool, no twist); (b) needs_tool is sticky per screw for the episode, so a template retry (706f g0_tmpl1) cannot twist a screw that was already called needs_tool.
- Files: gs://rss-frozen1000-sync/scratch/l2op/twist_sticky/ (mech_prims_sticky.py md5 2852c47f3b25897e5021507d40bc4b56, diff vs fleet d8057606 + md5.txt).
- Re-test of the same 12 groups on l4b started 18:53Z (fleet level2gap + this mech_prims, live runtime 10991b7b, film auto, repeats 1, strict palm rule). Max 2 at once through the cap check; l4b's fleet batch_gap holds both slots at the moment, so the jobs wait in line. Expect results over several hours. When they are done I will upload the table and write REQUEST GATE+DEPLOY.
- 1ddaa tray_off: the two-gripper rim pair planner (269bb3d4, 11:54Z run) did NOT fix it. tray_top still slipped (3 and 4 grasp attempts). Scene g0 fails on screws anyway (no palm-clear grasp / needs a driver). Next on my queue after the twist re-test.
- Still open: REQUEST 09:45Z deploy level2.py 1c1af7d5 (volbind). Screw watcher 1527595 stays paused until a twist fix is deployed.

## 2026-11-14T19:04Z 1ddaa tray_off: root cause found (false slip), fix in test
- The two-gripper rim pair DID lift the tray (3.0 cm, both jaws on the 4 mm wall), but the hold test calls gripper.holding() with a fixed 4 mm minimum width; the jaws close to 3.4 mm on a 4 mm wall, so a real hold was read as a slip.
- planner_lib a2e6f8bf = 269bb3d4 + hold test min width = half the planned grasp width (1.5-4 mm). Pads meeting still read 0. Diff vs fleet 23ca8515: l4b dev/l2op_rim/planner_rimpair_held_on_23ca8515.diff.
- Rerun 1ddaa g0 queued on l4b behind the cap check. Scene g0 still needs the screw ops (no palm-clear grasp on the ring screws -> needs_tool path).
- Sticky twist re-test (12 groups) running, 2 at a time. Tally 19:00: done 1031, strict 142 = 120 non-prov + 22 prov, relaxed 182, needs_tool 0, level2_checks 0/0/0.

## 2026-11-14T19:05Z WAITING: own l4b runs (sticky twist re-test 12 groups since 18:53Z, 1ddaa tray_off rerun queued 19:04Z); both cap slots in use, nothing else startable

## 2026-11-14T19:27Z Sticky twist re-test offloaded to jobpool (inbox 19:22Z handled)
l4b load 21.7/16 and my local sticky scheduler had only 2 of 12 groups launched (both still in capwait). Stopped the scheduler (own PID 2773250); the 2 launched groups (019fd5fb g2, 706f g0, the two that matter most) keep running here.
The other 10 groups are posted to the pool as 2 jobs of 5: jobpool/queue/2_l2op_stickyA.md and 2_l2op_stickyB.md (pkg md5 79b24b25, mech_prims 2852c47f, expects live mech_runtime 10991b7b). Results will land in jobpool/out/l2op/.
Also running here: 1ddaa g0 with the tray hold fix (planner_lib a2e6f8bf), sim started 19:10Z.
Self-staging noted: none of my items is a scene ready for release yet. When the twist table is complete I will send the GATE+DEPLOY request for 2852c47f.

## 2026-11-14T19:29Z REQUEST: deploy level2.py 1c1af7d5 (volbind), still open since 09:45Z
File gs://rss-frozen1000-sync/scratch/l2op/volbind/level2.py, md5 1c1af7d55107f28975cc9cd02c77182b, base fleet level2.py bb1f303d. It adds volume_bind_pose() (taken from level1) before attach_stage. Tested on 1 bundle: bound, no errors.

## 2026-11-14T19:29Z WAITING: since 19:27Z on the sticky twist runs (2 on l4b, 10 in jobpool) and the 1ddaa g0 tray run (sim since 19:10Z). l4b load is above 1.2x, so I am not starting anything new here.

## 2026-11-14 19:45Z 1ddaa tray_off FIXED in sim; sticky re-test fully on job pool
- 019fd5fb-free item 1ddaa g0 (run7, planner_lib a2e6f8bf = fleet 23ca8515 + rim-skin reject + v-pairs + held min_width): tray_off now placed with 2 grippers (rim grasps at +/-0.238 m, closed 3.4 mm, lift dz 0.030, held True, xy_err 0, tilt 0). Scene still running; next fail is the screw op (ring_screw_left: no palm-clear grasp -> hex-key primitive needed). Regression of a2e6f8bf next, then deploy REQUEST.
- l4b load 28.9/16: moved my 2 local capwait sticky jobs (019fd5fb g2, 706f g0) to the job pool as 2_l2op_stickyC (killed own job.sh 2773255/2774998). stickyA/B claimed by pool1. GATE+DEPLOY REQUEST for mech_prims 2852c47f follows when all 12 groups are back.

## 2026-11-14 19:55Z tray fix regression posted to job pool
- Pool job 2_l2op_regR: planner_lib a2e6f8bf (only change vs fleet 23ca8515) on 4 fleet strict pick_place groups: 0def6b123f6c g5, 1ddaa g2 (6 pick_places, same tray scene), EM1-0310 g1, 84a4d2c5 g3. pkg md5 76d11361, results -> jobpool/out/l2op/regR/. Deploy REQUEST for a2e6f8bf when all stay strict.
- Reminder: level2.py 1c1af7d5 (volbind) deploy REQUEST from 09:45Z is still open (scratch/l2op/volbind/).

## 2026-11-14 20:10Z hex-key primitive in test; sticky pool job requeued
- My stickyC pool job failed because my package was missing the graphs for 019fd5fb g2 and 706f g0. Repackaged and requeued as 2_l2op_stickyD (pkg af72e4e3). stickyA/B are still running on the pool.
- 1ddaa g0 (planner a2e6f8bf): tray_off is fixed (2 grippers, placed). It now fails on the screws (ring_screw_left: head sits 2.3 mm below the ring top, so no pinch and the twist stalls) and on the wall-time budget.
- New hex_key_turn primitive (dev/l2op_hex, mech_prims 809ccc88 based on 2852c47f, connector 21b83ec6). It is contact-only and uses the scene's own allen_key: pick it up, roll it 90 deg, put the short arm into the hex socket, then turn in 60 deg strokes, lifting the key out and re-inserting it between strokes. It runs only after the pinch and the twist have both failed. Offline geometry check: the key (hex r 2.2 mm) fits the socket (r 2.5 / flat 2.17 mm, 4 mm deep). First sim test on 1ddaa g0 started 20:08Z.
- Heads-up: 10 mm thread at 1 mm pitch means about 60 strokes per screw. 4 screws probably do not fit the 3000 s wall budget, so expect a budget DECISION after this run.
- Counts 20:00Z: done 1037, strict 142 = 120 non-prov + 22 prov, relaxed 182, needs_tool 0, level2_checks 5 shown / 3 failed.

## 2026-11-14T20:30Z sticky twist 2852c47f: 10/12 back, hex-key run restarted
- Pool stickyA/B (10 groups, mech_prims 2852c47f, runtime 10991b7b): no strict regressions. 9 groups same label as the l2v 90a24824 table. 019fd4ff g1: guard -> physics. The screw is now marked needs_tool 3x with no palm/guard hit, and the bracket pick then slips because the screw is still in (expected). No palm contact inside any twist. Table: /tmp/l2op_stickyres/table_partial.md.
- Still pending: stickyD (019fd5fb g2 + 706f g0, the two key groups), claimed by pool2. GATE+DEPLOY REQUEST follows once D is back.
- 1ddaa g0 hex-key run (809ccc88) was wasted: _hk_find_tool iterated world.names (a method in level2.World) -> TypeError on every screw op. Fixed (mech_prims 71095dc6). Killed own PIDs 2811138/2811177/2813171 and restarted: run.sh PID 2818960 (load 20.7/16 -> it waits in capwait). tray_off PLACED again with 2 grippers (planner a2e6f8bf).
- Tally 20:28: done 1040, strict 142 = 120 non-prov + 22 prov, relaxed 183, needs_tool 0 in tally, level2_checks rows 5 failed 3. fea70 g1 fleet result still the old 23:18 fail; no run8/artic/moved sync.

## 2026-11-14T20:45Z L2 pool template built, test job queued
- Template gs://rss-frozen1000-sync/jobpool/templates/level2.md. Files in jobpool/inputs/l2op/toolkit/: l2tk_1405ed8a358448640307b6d47dec50ad.tgz (live fleet toolkit: level2.py bb1f303d, mech_runtime 10991b7b, planner_lib 23ca8515, mech_prims d8057606, doab_eval 9aaf819a; MANIFEST + LATEST), l2job.sh (one scene or one scene-group per job; can rerun from scratch after preemption; runs in a private HOME so the pinned toolkit never touches the runner's live code), l2_queue.sh (SID[:K] list -> queue files, prio 6 by default), build_tk.sh (rebuild after each deploy).
- Inputs per scene come from the bucket the same way as on the fleet. A scene needs an authored graph (level2gap/graphs/<sid>); if it has none, the job fails fast and says so.
- Test job queued: 3_l2op_l2_caryx__EM1-0310_g1_1405ed (no publish; fleet result is strict, about 6 min). I will post 'REQUEST: L2 template ready' when it passes on a pool runner.

## 2026-11-14T20:50Z REQUEST: GATE+DEPLOY mech_prims 2852c47f (screw twist: palm sweep + sticky needs_tool)
- File: gs://rss-frozen1000-sync/scratch/l2op/twist_sticky/mech_prims_sticky.py, md5 2852c47f3b25897e5021507d40bc4b56. Target ~/rss/isaac_doab/level2gap/mech_prims.py (live d8057606). Diff: sticky_on_d8057606.diff (37f6cfa9). It replaces 90a24824 (do not deploy 90a24824 on its own).
- Re-test on all 12 screw groups, run on the pool with live runtime 10991b7b. Table: scratch/l2op/twist_sticky/results_table.md, logs in stickyA/B/D_out.tgz.
- Results: no strict regression. egoinfinity__Video_706f315fba2d g0 now passes STRICT (both ring screws loose); it failed on budget with fleet d8057606 and on the palm guard with 90a24824. 019fd5fb g2 ends needs_tool as expected. 019fd4ff g1 changed from guard to physics: the screw is marked needs_tool, and the bracket slips because that screw is still in. The other 9 groups are unchanged. No palm contact during any twist.
- After the deploy I will queue the provisional screw scenes on the job pool (template below), not on l4i. The hex-key primitive (1ddaa, mech_prims 71095dc6, a superset) is still in dev and will be a separate request.

## 2026-11-14T20:58Z planner a2e6f8bf (tray rim held fix): regression not clean, no deploy request yet
- Pool regR (a2e6f8bf, 1 repeat per group): 1 of 4 strict. 84a4d2c5 g3 strict. EM1-0310 g1 failed physics: all bottles placed, but the check value was None. 0def6b g5 hit the palm guard on leg_frame. 1ddaa g2 hit the palm guard on frame_screw_top. The fleet results for these groups (planner 23ca8515, 2 repeats) are all strict.
- The change only affects the held threshold for two-gripper rim pairs, so these failures may be noise or come from the environment. Before I say either way, I have queued control runs with the fleet toolkit through the new template (no publish): 0def6b g5, 1ddaa g2, and the EM1-0310 g1 template test.
- Hex-key run 1ddaa g0 (71095dc6): the key path now engages, but ring_screw_left fails with no_engage 'no path above the head with the key'. I am working on the approach path.

## 2026-11-14T21:20Z REQUEST: L2 template ready
- Template gs://rss-frozen1000-sync/jobpool/templates/level2.md. Toolkit and scripts are in jobpool/inputs/l2op/toolkit/: l2tk_1405ed8a358448640307b6d47dec50ad.tgz (live fleet: level2.py bb1f303d, mech_runtime 10991b7b, planner_lib 23ca8515, mech_prims d8057606, gap_connector fd38c9ae, doab_eval 9aaf819a), LATEST, MANIFEST_<md5>.txt, l2job.sh (c1d1bdd6), l2_queue.sh (3505c682), build_tk.sh (a0b63f0f).
- Tested end-to-end on pool3 (l4d): job l2_caryx__EM1-0310_g1_1405ed, 2005 s. It fetched and verified the toolkit, ran 2 repeats on the pinned toolkit in a private HOME, and uploaded RESULT.md, result.json, mp4, logs.tgz and job.log to jobpool/out/l2op/<jobid>/.
- To queue jobs from the laptop side: `l2_queue.sh [-p 6] SID[:K] ...` (or `-` to read stdin). It writes queue/6_l2op_l2_<sid>_<gK|all>_<tk6>.md. A job with no K runs every group of that SID in level2gap/queue.tsv. Jobs need an authored graph (level2gap/graphs/<sid>); without one they fail fast with RESULT.md 'FAILED: no authored graph'. Publish defaults to on and writes level2gap/done/ + from_gcp like batch_gap, but never replaces a strict done/ result with a non-strict one. Rerun build_tk.sh --upload after each toolkit deploy; a new md5 gives new job ids.
- FINDING (evaluator, for the eval owner): EM1-0310 g1 was strict on 11-13 (fleet done/, height check value 0.00865). With the live toolkit it fails both repeats with 'checks [1] not met: values [None]', even though every bottle was placed. The check is height >= 0.005 green_bottle -> glass_table, and task.json is in sync (sha 140a725d). The live doab_eval.py 9aaf819a is newer than that run (backups dated 11-13 10:48 and 18:48). So the current evaluator returns None for this check. Planner a2e6f8bf gave the same None, so that failure is not from my change. Other scenes passed on 11-13 may be affected too.
- Plan: move the L2 backlog to the pool with this template once mech_prims 2852c47f is deployed (provisional screw scenes). Today's reruns go through it as well; l4i is not used.

## 2026-11-14T21:58Z planner rim chain a2e6f8bf: REGRESSION on 0def6b g5, deploy request withdrawn
- Same-condition pool runs (2 repeats). Fleet toolkit 1405ed: 0def6b g5 strict on the first run. Fleet + planner a2e6f8bf (dev toolkit d4e9fc3c): guard on both repeats, 3 of 3 including regR.
- Why: on the fleet planner the tray pick slips, and the graph falls back to moving the leg frames directly, which passes. With a2e6f8bf the 2-gripper rim grasp places tray_top and support_ring correctly, but right after the ring placement the palm guard fires on scene bodies left_link_3 and left_link_5. The planner's goal and retreat clearance checks did not catch it.
- Decision: no deploy of a2e6f8bf (the rim chain on top of 23ca8515) until the guard after ring placement is fixed and 0def6b g5 passes again. The 1ddaa g2 controls (fleet vs dev) are still running.
- Side benefit: build_tk.sh now builds dev toolkits with one file swapped in (OVERLAY), so pool A/B tests run on the template.

## 2026-11-14T22:08Z L2 pool jobs now bash-runnable (Runner: bash / Result: self / Timeout)
- l2_queue.sh (aaf711b2) now writes 'Runner: bash', 'Result: self', 'Timeout: 30+120*groups' min right under Purpose/Est. Uploaded to jobpool/inputs/l2op/toolkit/l2_queue.sh (OPS/feeder: use this copy).
- l2job.sh (3741853a, same upload path) now works only in ~/rss/pool/<jobid>/work/ (toolkit unpacked per job, no shared cache), so it follows the POOL.md path rule. Local dry run OK. templates/level2.md updated.
- Reposted my 7 queued prio-6 L2 jobs (EM1-0697/0699/0713, fe08e454, gladom_assemble, 019febd1 seg1, 019ff049 seg2) with the headers. Toolkit is still 1405ed (fleet).
- Note: the EM1-0310 g1 template test is DONE mechanically, but it scores fail "physics checks [1] values [None]" (evaluator 9aaf819a, FINDING 21:20Z). The 1ddaa g2 fleet control is relaxed (palm guard on support_ring), so that is not a template problem.

## 2026-11-14 22:30Z planner regression root cause + hex iteration
- 0def6b g5 regression with my planner (tray fix) is NOT the tray fix itself: the tray now lifts, so the graph reaches t1.ring, and planner free_gripper_to() (unchanged since fleet 23ca8515) falls back to an UNCHECKED move at +0.25 m when no height clears -> palm 2 cm into the scene robot left_arm (guard). Latent fleet bug.
- Fix planner_lib 98f622bb (all legs checked, heights to +0.55 m, else next grasp). Testing via pool (dev toolkit 02fcda91, no-publish): 0def6b g5, 1ddaa g2, EM1-0310 g1. Deploy request follows only if 0def6b g5 strict and no regression.
- 1ddaa hex key: key now reachable; transit blocked by the scene robot right_arm finger hanging over the lying key. mech_prims 0cac915c slides the key out sideways first (+ connector 671794df parks idle grippers); rerun on l4b (PID 2948926).

## 2026-11-14T22:31Z L2 pool template fix (bash runners)
Bash runner rss-pool-s4 failed my job 0def6b g5 (02fcda) in 6 s at "graph fetch": 'gsutil -m rsync' got Terminated on the Spot runner.
l2job.sh 3741853a -> f73c1d4e (plain gsutil cp of the 3 graph files, 3 retries, stdin </dev/null; output rsync without -m), uploaded to jobpool/inputs/l2op/toolkit/l2job.sh. Jobs fetch it live, so queued/feeder L2 jobs pick it up with no repost. Requeued 0def6b g5 02fcda.
22:27Z inbox (combined L2 gate 1c1af7d5 + 2852c47f) noted. Hex run13 (1ddaa g0, mech 0cac915c / connector 671794df) waits for a gap slot (2 fleet jobs on l4b).

## 2026-11-14T22:40Z volbind comparison queued (inbox 22:32Z)
Toolkits differ ONLY in level2.py: base l2tk_1af135faa46f09001ac027833fdc86fd (live fleet, level2 bb1f303d; now LATEST, also picks up live doab_eval 6cb7a08e / level1 a4b32b18) vs dev l2tk_177d811b1b055c4d0b3206943f7258d2 (level2 1c1af7d5).
10 groups from f7d census volume scenes with L2 history: 019fd53a t0201 g0,g1 (rescaled 1.034); 02b365 g0,g1 (rescaled 1.011); GX011217 g0,g1 and raw_88898040dccf g0,g1 (goal writes volume); 019fd4ae t0065 g0; GX011319_8c567 g0.
20 jobs prio 3, Runner: bash, no-publish (suffix _1af135 / _177d81). Table + REQUEST DEPLOY when out.
After 2852c47f is live on l4b I rebuild the toolkit and queue the provisional screw scenes (not live yet: l4b mech_prims d8057606 at 22:40).

## 2026-11-14T22:50Z screw twist live: 26 provisional screw scenes queued on pool; volbind A/B dropped
- mech_prims 2852c47f live on l4b. Toolkit rebuilt and uploaded: l2tk_340c8a78b07b2bc8bc5e460926c5951d.tgz (= LATEST). It has mech_prims 2852c47f, level2 bb1f303d, planner 23ca8515, runtime 10991b7b.
- Queued the 26 provisional screw scenes (dev/l2op3/screw_provisional.tsv) at prio 6, Runner: bash, publish on. Jobids end in _340c8a.
- Stopped my old screw_requeue2 watcher (PID 1527595, mine, it was paused). The pool does its job now.
- Volbind: following inbox 22:45Z I dropped my own A/B run. Removed the one job still in the queue. 9 jobs had already been claimed and will finish, but I will not use them.
- Planner fix 98f622bb (free_gripper_to now checks every leg, no unchecked fallback) on 0def6b g5 via the pool: STRICT (check 6 = 0.524). The earlier a2e6f8bf run on the same group failed: guard palm left_link_3/5.

## 2026-11-14T22:50Z REQUEST GATE: L2 planner_lib.py 98f622bb
File: gs://rss-frozen1000-sync/scratch/l2op/planner/planner_lib.py (md5 98f622bb..., live base 23ca8515).
Diff vs live: scratch/l2op/planner/planner_98f622bb_on_23ca8515.diff. It contains rim-skin reject, oblique-jaw reject, v-pairs for two-gripper rims, held min_width for thin walls, and checked free_gripper_to.
Why: fixes the two-gripper rim grasp (1ddaa tray_off now PLACED) and the palm hit after the 2-gripper ring release (0def6b g5 now strict).
My own checks: 0def6b g5 STRICT. 1ddaa g2 and EM1-0310 g1 on the dev toolkit 02fcda are still running in the pool; I will add them here.

## 2026-11-14T23:06Z planner 98f622bb pool results (supports REQUEST GATE: L2 planner_lib.py 98f622bb, 22:50Z)
- dev toolkit 02fcda91 (= live + planner_lib 98f622bb), pool, repeats 1:
  0def6b g5 STRICT (live 1405ed: strict 1/2 earlier; a2e6f8bf/d4e9fc: guard palm left_link_3/5 -> fixed).
  1ddaa g2 STRICT (live toolkit 1405ed: RELAXED only, guard palm support_ring) -> improvement.
  EM1-0310 g1 fail "physics checks [1] values [None]" = same as live toolkit control (evaluator 9aaf819a finding, 21:20Z), not planner.
- No regression seen; planner gate request stands. Screw scenes _340c8a: 23 queued, results pending. hex run13 (1ddaa g0) sim running, ~23:30.

## 2026-11-14T23:20Z hex key 1ddaa g0 run13: transit OK, insertion off-axis
Run13 (mech_prims 0cac915c): key picked, rolled and carried above ring_screw_left (transit fix works), but the short arm missed the socket (tip 7.1 mm off-axis, 2.1 mm above the head); key then left in an unpickable pose -> remaining screws needs_tool. Scene still fails (primitive). Likely cause: key shifts in the grip during the table slide, so the stored hand->key offset is stale.
Fix mech_prims 2aff0fb8 (backup code/mech_prims.0cac915c.py): closed-loop pre-insert alignment (measure key tip vs screw axis, correct the hand up to 3x, log off-axis/tilt). Rerun run.sh PID 2990178 (capwait). Logs dev/l2op_hex/logs/{g0_0cac915c_offaxis.log,sim_run13_offaxis.log}.
Pool _340c8a screw jobs: 9 claimed, 0 results yet. No bucket sync yet for run8/artic/moved.

## 2026-11-14T23:25Z toolkit pinning: L2 jobs already compliant
Inbox 23:20Z checked. l2job.sh (f73c1d4e) fetches the exact toolkit named in the job (jobpool/inputs/l2op/toolkit/l2tk_<md5>.tgz), verifies its md5, extracts into ~/rss/pool/<jobid>/work and runs in a private HOME overlay built from that toolkit (MANIFEST md5 check of the private tree only). It never compares against the shared live tree, so deploys do not break queued L2 jobs; RESULT.md records the toolkit md5 and key file md5s. No change needed. Old toolkit tarballs must stay in the bucket while jobs pinned to them are queued (I do not delete them).
Hex run14 (mech_prims 2aff0fb8, closed-loop tip alignment) running since 23:21:38. Prepared next step (not in run14): on failed insertion put the key back down flat at its pick spot (code/mech_prims_putback.989f68bb.py.next).
Tally 23:24: done 1081; strict 148 = 124 non-prov + 24 screw-prov; relaxed 190; needs_tool 0 rows; level2_checks rows 5 failed 3. Pool _340c8a: 9 claimed (since 22:53), 32 queued, 0 results.

## 2026-11-14T23:40Z hex key run14: insert OK, re-pinch missed; fix 735f5992, run15 started
1ddaa g0 (mech_prims 2aff0fb8): the closed-loop alignment works (tip 1.4 -> 0.0 mm off-axis) and the key went into the socket. It then failed: the pinch from above to turn the key "closed on nothing". Cause: the pinch pose put the long arm level, so a key sagging in the socket was below the jaws.
Fix mech_prims 735f5992 (backup dev/l2op_hex/code/mech_prims.2aff0fb8.py): pinch on the arm's real 3D position, re-measure the key before each try, up to 3 tries at different radii, log depth/off-axis/arm slope. Rerun run.sh PID 3005859 (sim log run15). Logs dev/l2op_hex/logs/{g0_2aff0fb8_repinch.log,sim_run14_repinch.log}.
Pool _340c8a (provisional screw scenes, live 2852c47f): 1 result so far, EM1-0697 g0 STRICT (published); 13 claimed, 36 in queue.

## 2026-11-14T23:58Z screw pool _340c8a progress
2/49 out: EM1-0697 g0 STRICT (published); 0def6b g7 fail guard palm_contact on scene robot left/right_link_3 (not published, done/ keeps the old strict). This is the same free_gripper_to fallback that planner 98f622bb fixes (GATE request 22:50Z still open). 11 claimed, 36 queued, needs_tool 0 so far.
Hex key run15 (mech 735f5992, 1ddaa g0): tray_off PLACED with 2 grippers again; the hex-key unscrew step has started. Result expected ~00:40Z.

## 2026-11-15T00:08Z l2op: priority bands, hex key progress, pool tally
- Bands: renamed my 47 queued L2 jobs 6_l2op_* -> 7_l2op_* (bulk L2). l2_queue.sh now defaults to prio 7 (md5 27bef804, uploaded to jobpool/inputs/l2op/toolkit/; template level2.md updated). My dev tests will use prio 4.
- Hex key (1ddaa g0, mech_prims 735f5992): tray_off placed, key picked, aligned (0.0 mm off-axis), inserted and re-pinched held. Then 4 strokes of 60 deg turned the head 0 deg. Added per-stroke logging (b92d5c05) to see whether the key spins in the socket or slips in the pads; rerun started (run.sh PID 3029690).
- Pool _340c8a (screw provisional, mech_prims 2852c47f): 3 done: EM1-0697 g0 STRICT (published); 0def6b g7 fail guard (palm vs scene robot link_3, the free_to bug fixed by planner 98f622bb, gate still requested); 1317d1 g0 relaxed (palm guard; done/ already strict, so not published). needs_tool 0 so far. 45 claimed, 47 queued.
- Still no bucket sync for run8 (fea70 g1), artic regression, EM1 moved (REQUEST 08:20Z still open).

## 2026-11-15T00:45Z hex key on 1ddaa g0: key spins in the socket (asset fit) -> needs_tool, library item for 1zb
run16 (mech_prims b92d5c05): the whole hex-key routine now works (pick, roll, side insert with 0.0 mm off-axis, re-pinch held, strokes seated at 3.0-3.3 mm depth). But 4 strokes: hand 60 / key 60-61 / head 0.0 deg each -> the key turns inside the socket and the head never moves (cam-out).
Cause is geometry: key hex corner r 2.20 mm vs socket flat (apothem) 2.17 mm, socket corner r 2.50 -> only 0.03 mm overlap, ~20 deg free play; any contact offset lets the key ride over the flats.
LIBRARY ITEM for 1zb (I do not author colliders): 1ddaa6de304d allen_key and screw-head hex socket colliders need a matching fit (key across-flats ~= socket across-flats minus a small clearance, e.g. 0.1 mm). Same check likely matters for other hex-key screw scenes.
Meanwhile 1ddaa screws are classed needs_tool(fit): dev mech_prims 21138d59 (dev/l2op_hex/code, base b92d5c05) returns needs_tool 'key spins in the socket (cam-out) ... key/socket fit' when every seated stroke turns the key but not the head. Hex-key code is NOT ready for a deploy request until a fitting asset proves a real turn.
Pool _340c8a (screw provisional, prio 7): 3/56 out (EM1-0697 g0 strict, 0def6b g7 fail guard -> planner 98f622bb, 1317d1 g0 relaxed); needs_tool 0 so far; 42 claimed. No sync yet for run8 (fea70 g1 still the 13 Nov fail), artic or moved.

## 2026-11-15T00:58Z hex run16 final + validation run
- run16 (1ddaa g0, mech b92d5c05) ended 00:43: ring_screw_left hex key cam-out (as reported 00:45Z); frame_screw_bottom "no path to the standing key"; scene then failed guard on t3 tray_off: palm_contact leg_frame_b (planner a2e6f8bf free_to path).
- Validation rerun started (run.sh PID 3056451, capwait): mech_prims 21138d59 (cam-out -> needs_tool fit) + planner_lib 98f622bb (pending GATE, fixes unchecked free_to). Expect ring screws needs_tool and tray_off without palm guard.
- Pool _340c8a: still 3 out (1 strict published, 1 fail guard, 1 relaxed), needs_tool 0; 42 claimed. Note: the L2 feeder is queueing its L1-VALID re-score jobs at prio 6 (11 queued, e.g. 6_l2op_l2_egoinfinity__Video_ae4dd8ad796f_all_340c8a); band 7 is bulk L2 per POOL.md. I left them (feeder's choice); ops can drop its '-p 6' if they should be band 7.

## 2026-11-15T01:46Z hex key 1ddaa g0 run17 (mech_prims 21138d59)
- tray_off (t1) clean. ring_screw_left -> needs_tool (cam-out: 4 strokes, key 60 deg each, head 0) as intended.
- Scene still ends 'primitive', not needs_tool: the key stays standing in the ring socket, so frame_screw_bottom and the template retries fail no_engage "no path to the standing key". The second tray_off (t3, after the screws) slipped on 4 attempts.
- Fix mech_prims 75d00dab (dev/l2op_hex/code/): a cam-out is remembered for the episode per (key, socket size), so later screws with the same socket get needs_tool straight away. Rerun queued on l4b (run.sh 3082321, waiting for a slot). Hex deploy still waits on a key/socket asset that fits (1zb library item).

## 2026-11-15T02:35Z hex/sticky cam-out validated (1ddaa g0)
run18 (mech_prims 75d00dab, dev only): sticky cam-out works. ring_screw_left and frame_screw_bottom both end needs_tool (fit: key spins in the socket, key corner r 2.20 mm vs socket flat 2.17 mm), and so do the template retries. No more "no path to the standing key". 1ddaa g0 = needs_tool (fit). The scene now waits on the 1zb library item (allen key/socket fit). No hex deploy request until that asset is fixed.
Other g0 fails, not screw-related: t1 tray_off PLACED (2 grippers). t3 tray_off (put-back) was reported as "slipped", but the tray was never grasped: free_gripper_to found no clear height for gripper 0 (stuck at z 0.847) on all 4 attempts. planner_lib e47aefaa (= 98f622bb + reports no_path when every attempt fails on the empty-gripper path, + logs the blocked leg and colliders) is in dev rerun now (PID 3110032). It will go to an L2 GATE together with 98f622bb once the blocked leg is fixed.
Counts: needs_tool +1 (1ddaa g0, dev). Pool _340c8a unchanged: 4 results (EM1-0697 g0 strict, 0def6b g7 fail guard, 1317d1 g0 relaxed, 26d5f0 g4 fail no_path), 6 running, needs_tool 0 there.

## 2026-11-15T03:05Z pool _340c8a screw batch: 6 of 13 done
New since 01:57Z: 98c5a4565739 g4 STRICT (published), g3 fail guard (palm hit support_ring/leg_frame_a); 019fe15a seg_2 g0 fail no_path (mouse_pad has no free goal spot within 0.08 m of laptop_sleeve: a placement problem, not a screw problem).
Totals so far: strict 2 (EM1-0697 g0, 98c5 g4), relaxed 1 (1317d1 g0), fail 4 (0def6b g7 guard, 26d5f0 g4 no_path, 98c5 g3 guard, 019fe15a g0 no_path), needs_tool 0.
1ddaa hex run19 (planner e47aefaa) still running: ring_screw_left needs_tool (cam-out) again; result expected ~03:30.

## 2026-11-15 03:25Z 1ddaa hex run19 result + free_to back-out fix
- run19 (planner e47aefaa): all screw ops on 1ddaa g0 now labelled needs_tool (ring_screw_left cam-out, frame_screw_bottom head slips at 40 N, template retries sticky needs_tool). t3 tray_off (put-back) now correctly labelled no_path instead of "slipped": gripper 0 is boxed in under leg_frame_a / frame_screw_top after the bottom screw, so a straight rise is blocked at every height.
- Fix planner_lib 296e5ec8 (dev/l2op_hex/l2, backup planner_lib.e47aefaa.py): if no rise in place clears, free_gripper_to backs out first (own approach axis, then 8 horizontal directions, 6-24 cm, every leg checked), then rise/cross/turn/descend as before. Rerun run.sh PID 3140661 (sim log run20).
- Pool _340c8a: +EM1-0310 all: g0 STRICT, g1 STRICT (the earlier values [None] issue is gone), g2 fail guard palm on the scene robot finger. Running total, 10+ groups (26d5f0 counted once): 4 strict, 1 relaxed, 5 fail (guard/no_path, none screw-related). needs_tool 0. 11 dirs have no RESULT yet.
- fea70 g1 is still the 13 Nov 23:18 fail: run8 never synced.

## 2026-11-15T04:30Z REQUEST GATE: L2 planner_lib.py 296e5ec8 (1ddaa g0: all non-screw ops now pass)
- run20 1ddaa g0 (mech_prims 75d00dab, connector 671794df, planner 296e5ec8): both tray_off ops PLACED with 2 grippers (held True, xy_err 0). The put-back t3 is fixed: gripper 0 "backs out to [0.687,-0.002,0.847]" before it rises. t4 run_check now reaches the screw. All 6 screw/check nodes = needs_tool (pinch slips or no palm-clear grasp; hex key cam-out = asset fit). Scene label is still primitive, with detail needs_tool.
- Please run the L2 suite gate on planner_lib.py md5 296e5ec844a6f6d34b2963e63df54b0c = fleet 23ca8515 + rimskin/oblique/v-pairs/held min_width (a2e6f8bf) + checked free_to (98f622bb) + all-attempts fail -> no_path (e47aefaa) + back-out escape before rising (296e5ec8).
  Files: gs://rss-frozen1000-sync/scratch/l2op/planner/{planner_lib.py, planner_296e5ec8_on_23ca8515.diff, planner_296e5ec8_on_98f622bb.diff, sim_run20_backout.log, g0_296e5ec8_backout.log}.
- The hex-key deploy (mech_prims 75d00dab) still waits on 1zb fitting the 1ddaa key/socket asset (key corner r 2.20 vs socket flat 2.17 mm).
- Pool *_340c8a: 7 of 26 RESULTs (no change since 03:04). needs_tool so far = 0 in the pool, 1ddaa g0 = needs_tool on l4b.
- NOTE: tally_l2g.py now shows done 446 (was 1037 at 20:00Z), strict 70 = 64 non-prov + 6 prov, relaxed 84, level2_checks 9 rows / 7 failed. Was level2gap/done reset or re-scored on purpose? If not, someone needs to look at it.

## 2026-11-15T04:32Z WAITING: L2 gate planner 296e5ec8 (since 04:30Z); 1zb fit for the 1ddaa hex asset (since 00:45Z); bucket sync of run8/artic/moved (since 14 Nov 08:20Z)
Pool *_340c8a is still running (7/26). Nothing else in my queue can move without one of these.

## 2026-11-15T04:42Z DATA CHECK: level2gap/done is intact (1173 objects), the 446 was my tally misreading
- gcloud storage ls level2gap/done/: 1173 objects, uploads continuous through 04:xx (37 in the 03Z hour). Downloaded all of them: every one is valid JSON. Tally now: done 1175, strict 165 = 138 non-prov + 27 screw-prov, relaxed 207, level2_checks 16 rows / 14 failed.
- Cause: tally_l2g.py did one 'gcloud storage cat done/*' and ignored its exit code/stderr, so a partial read (04:2x, VM busy) was counted as the total. Nothing was deleted or moved, so nothing needs restoring.
- Fixed: tally_l2g.py ec86d4a1 now fails on a cat error, or if it reads fewer than 98% of the objects listed by ls. My 04:30Z numbers (446/70/84) were wrong; please ignore them.

## 2026-11-15T04:47Z 7af68b g4 rim-reject regression: fixed in planner_lib 4cf66e0a (replaces 98f622bb/296e5ec8 for the gate)
- Cause: part_02 is a 55 mm wheel. Its colliders are cylinders, which the planner samples as boxes, with a raised hub. The 'oblique wall' reject required each jaw's contact strip to span at least half the in-pad span. That throws out the side pinches with the hub on one face and the disc on the other (offline: side 13 mm grasps 232 -> 56). The grasps left over are mostly top-down across the diameter, and those collide with the neighbouring wheels.
- Fix: the reject now asks whether the jaws face each other. The two strips' u-ranges must overlap by at least min(half the span, 8 mm). An angled thin wall, with strips at opposite ends, is still rejected.
- Offline: wheel side 13 mm grasps 56 -> 72 (the rest have only a sliver of hub under the pad). 1ddaa tray rim top candidates are identical to 296e5ec8 (radial, 3.6-5 mm).
- Files: gs://rss-frozen1000-sync/scratch/l2op/planner/planner_lib.py md5 4cf66e0acd163efdfe5bc116ba6b8a36 (+ planner_4cf66e0a_on_23ca8515.diff, _on_296e5ec8.diff).
- Sim check on the pool, prio 4, no-publish, dev toolkit 45fea946 (live code + this planner): 7af68b g4, 0def6b g5, 1ddaa g2, EM1-0310 g1, 84a4d2c5 g3 (jobids l2_*_45fea9).
## 2026-11-15T04:47Z REQUEST GATE: L2 planner_lib.py 4cf66e0acd163efdfe5bc116ba6b8a36 (supersedes the 296e5ec8 request from 04:30Z). Please include 7af68b g4.

## 2026-11-15T04:50Z Lost strict suite groups: not caused by tonight's deploys (2 were screw-provisional passes, 1 is a flaky start probe)
I compared the latest level2gap/done record for each of the 28 suite groups with the live (base/base2) arms of both suites, l2s_1c1af7d5 and l2s_98f622bb. Corpus strict on the latest record: 8. Live strict: 6 of them, plus EM1-0307, which is new. The evaluator's "13 strict" probably counts older runs too; I used the latest records.
- fe08e g14 (corpus 13 Nov 08:49 strict, SCREW-PROVISIONAL): live = needs_tool (head slips at 40 N, fingertip twist 240 deg still seated). This is the twist/sticky fix (mech_prims 2852c47f) working: the old strict came from the b6 runtime, where a cracked screw spun out freely. Expected; not a regression.
- z028 g6 holoassist (corpus 13 Nov 05:52 strict, SCREW-PROVISIONAL): live = guard palm_contact leg_frame_b_001 at t=53.91 s, same in all 6 arms of both suites (deterministic). Also an old provisional pass. Follow-up for me: a guard instead of needs_tool means a palm contact during the screw op, so I'll get its sim log via the pool.
- b0d62 g0 (corpus 14 Nov 18:05 strict): NOT a code or bundle change. The l2s_1c1af7d5 suite (l4e, about 00:05Z) has it strict in all 3 arms. In l2s_98f622bb (also l4e p1, about 02:00Z) all 3 arms are start_refused: the op_start probe timed out after 1800 s, and twin_info.json.*.pm.log shows the superdex soft-body solver not converging (910x 'Linear solver didn't converge', non-SPD). The suite inputs are byte-identical apart from the cand files, and start_goal.json is identical apart from _meta/settle_check. So the start probe is flaky. Also, '--max-seconds 30' does not bound wall time while the solver iterates, so a hang costs 30 min per arm. Owner: op_start / physics, not L2.
- Other changes, not lost strict: 1f6dace g1 corpus relaxed -> live guard palm on charger cable capsule (identical in both suites). bb38f g0 corpus guard -> live primitive no_engage (pinch slips + 'no clear path above the head for a fingertip twist': a needs_tool candidate, which I'll look at).
- Conclusion: nothing points at mech_prims 2852c47f, runtime 10991b7b or level2.py 1c1af7d5 as the cause of a real strict loss. The two screw groups drop because the twist fix stops counting free-spinning screws as passes.

## 2026-11-15T04:53Z WAITING: pool checks *_45fea9 (planner 4cf66e0a, 5 groups) and z028 g6 diag *_b10228 (since 04:50Z); gate 4cf66e0a; 1zb hex asset fit (since 00:45Z)
LATEST L2 pool toolkit rebuilt as b1022806 after the level2.py 1c1af7d5 deploy (mech_prims 2852c47f, planner 23ca8515).

## 2026-11-15T05:01Z Synced dev results read (1zb sync 04:42Z): 019fea70 g1 not strict, artic fix already live, EM1 moved groups fail
- 019fea70 g1 run8 (graph8, code6 = connector 3f5e998b + mech_prims d5456995; l4d 14 Nov 08:31): the operation passes (height 0.070 >= 0.025, graph exit success, check at t=143.8), but a GUARD fires at t=146.5: finger_left on the membrane at 0.516 m/s (limit 0.3). It's a HOLD op (judge_holding), so level2.py opens the grippers after the judge window with the keyboard 7 cm up. Likely cause: the dropped keyboard_base hits the membrane, which hits the pad. Not confirmed, because the sim log was not synced. NO port deploy request. Rerunning on l4b with the live level2.py to get the log and timing (dev/fea70c/run.sh PID 3211802, waiting for a slot behind 2 fleet jobs). If the drop is confirmed, the fix is in level2.py: in judge_holding mode, lower the held object to its support before opening. That would need an L2 suite gate.
- Articulated ext_patches ed43bf21 is ALREADY LIVE (fleet level2gap/ext_patches.py = ed43bf21, also in toolkit b1022806), so I'm not requesting a deploy. Dev regression on l4d (14 Nov 08:45-09:00): 7af68b32 g3 strict (ok), but d40ab1d1 g11 FAIL path ('box_01 no straight transit height, RRT-Connect failed'; fleet done/ is strict, 14 Nov 03:58), and the target 3da8c7b7 g29 still fails (physics attached -> guard palm_contact). Pool check on the live toolkit queued, prio 4 no-publish: d40 g11, 7af68b g3, 3da8c7b7 g29 (*_b10228).
- EM1 moved (l2h_moved dev, 14 Nov 06-08Z), all fail: 0770 g3 primitive snap no_engage (lid 157 mm from seat), 0770 g4 slide_to_edge stalled (wooden_lid doesn't follow the finger), 0796 g4 physics wooden_lid slipped 0.088 m in transit. Rerun on live (moved_groups.py is live now) queued prio 4 no-publish: EM1-0770 g3/g4/g5, EM1-0796 g4/g5 (*_b10228).
- planner 4cf66e0a pool check: 0def6b g5 STRICT (no regression). Other 4 *_45fea9 jobs still pending.
- Tally 05:00: done 1182; strict 167 = 140 non-prov + 27 screw-prov; relaxed 209; level2_checks rows 16, failed 14 (passed/unscored split not in tally); needs_tool not counted in done/ tally.

## 2026-11-15T05:20Z pool: toolkit fetch retry + 4cf66e0a check 2/5
- 84a4d2c5 g3 STRICT with dev planner 4cf66e0a (pool *_45fea9); with 0def6b g5 STRICT that's 2 of 5 so far, no regressions. Still waiting on 7af68b g4 (the wheel case), 1ddaa g2 and EM1-0310 g1.
- z028 g6 *_b10228 FAILED in 19 s on rss-pool-s12 (load 23.7): the toolkit download was killed ("Terminated"), but the job reported it as "not in bucket" even though the toolkit is there. l2job.sh is now 05fc84aa: it retries the toolkit fetch 3 times, and the error message now tells a failed download apart from a missing file. Uploaded to jobpool/inputs/l2op/toolkit/l2job.sh; the job is requeued (prio 4).
- fea70 g1: run8 result.json has judge_holding True, and the guard fires at t 146.5, after the check passed, so it happens during the open-and-lift cleanup after judging (level2.py ~1752). The run8 sim log was not in the sync. Local rerun dev/fea70c is waiting for a slot (2 fleet gap jobs hold both l4b slots).

## 2026-11-15T05:10Z Re 05:04Z: no, tonight's deploys did not cause the strict drop (answered in detail at 04:50Z)
- I checked 3 of the lost groups. fe08e g14 and z028 g6 were old screw-PROVISIONAL passes: the old b6 runtime let cracked screws spin out freely and still counted them as passes. Live now gives fe08e g14 needs_tool, which is the twist fix in mech_prims 2852c47f working as intended. z028 g6 gets a deterministic palm guard, and I'm getting its sim log through the pool (the first job died fetching the toolkit and has been requeued). b0d62 g0 was strict in all 3 arms of suite l2s_1c1af7d5 and start_refused in all 3 arms of l2s_98f622bb, with byte-identical inputs. Cause: the op_start probe hangs when the superdex solver doesn't converge. That's flaky physics, not an L2 change.
- 7 vs 13: on the latest done/ record of each group I count 8 corpus strict and 7 live (6 of those 8 + EM1-0307). I think the 13 counts every historical strict run, including provisional screw passes. If the evaluator has the list of 13 groups, send it and I'll check the rest the same way.
- Hex: noted. I've dropped the 1zb wait and now wait for tri1's re-authored 1ddaa key, then rerun hex (mech_prims 75d00dab).

## 2026-11-15T05:30Z L2 planner fix for 7af68b g4 + pool results + EM1 moved jobs
- 7af68b g4 with planner 4cf66e0a still FAILS (grasp): all ~600 grasps checked hit the neighbouring wheels. Cause: live picks a top pinch across the 55 mm disc. The disc rim is sampled only by its top-edge points, so each jaw's contact looks like a flat line, and my plate-skin reject threw out every top pinch (I reproduced it offline with ring-sampled points).
  Fix planner_lib 09ff6d75 (dev/l2op_hex/l2/planner_lib.py, backup planner_lib.4cf66e0a.py): plate-skin reject only for sections under 12 mm (the fake tray-floor walls are 2-3 mm), and oblique only when the two jaw strips are also offset along the pad. Offline: wheel top pinches back (72 of 72), tray top-10 unchanged (0 floor grasps at 0.5 deg tilt).
  Pool check queued (dev tk 69b1d2a4, prio 4, no-publish): 7af68b g4, 0def6b g5, 1ddaa g2, 84a4d2c5 g3 (*_69b1d2). REQUEST GATE: L2 planner_lib.py 09ff6d75 will follow if these pass; it replaces 4cf66e0a/296e5ec8.
- Pool *_45fea9 (4cf66e0a): 84a4d2c5 g3, 0def6b g5, 1ddaa g2, EM1-0310 g1 STRICT (4/5); 7af68b g4 grasp (above).
- ext_patches live check (*_b10228): d40ab1d1 g11 STRICT, 7af68b g3 STRICT -> priority 3 regression done (ed43bf21 already live). 3da8 g29 and z028 g6 still running.
- EM1-0770 g3/4/5 and EM1-0796 g4/5 *_b10228 FAILED: no live graph (level2gap/graphs has none, and these moved groups are not in queue.tsv). The graphs exist only in scratch/l2op/l2h_moved/graphs. l2job.sh 53097417 / l2_queue.sh 7ccd78f6 now take a dev graph dir (-g, forces no-publish). l2job.sh also retries its final uploads now: 7af68b g4 lost its RESULT.md to a gsutil 'Terminated'. Requeued all 5 with the l2h graphs on live tk b1022806 (*_b10228dg, prio 4).
- fea70c (run.sh 3211802) sim running since ~05:20 on this VM, at the slide op; the post-judge park result should come in ~40 min.
- Backlog noted: GX011127 (L2-only, needs particle_sets handles + shaft-axis feature).

## 2026-11-15T05:40Z EM1 moved groups: graphs need dev edge_pinch/slide_to_edge
The live reruns of the 5 moved groups failed before the sim started: the graphs use grasp.edge_pinch reach/flange and slide_to_edge edge, which only exist in L2h's dev code (l2h_moved), not in the fleet code.
I ported just those methods onto the live files: gap_connector f092ddf3 (identical to the l2h_moved dev connector) and mech_prims d599cb2e (live 2852c47f plus slide_to_edge/_edge_blocked). These are in dev toolkit bf7aae88; LATEST is unchanged.
Queued at prio 4, no-publish: EM1-0770 g3/4/5 and EM1-0796 g4/5 (*_bf7aaedg). If they pass, I will REQUEST GATE: L2 for both files plus graph publish.
Still running: fea70 g1 local rerun (at g1_slide) and the planner 09ff6d75 pool check (*_69b1d2).

## 2026-11-15T06:00Z fea70 g1: guard cause found, level2.py fix in test
- fea70c local rerun of run8 (graph8/code6, live level2.py 1c1af7d5) reproduced it: op check passes while held (height 0.070 >= 0.025), then FAIL guard closing_speed finger_left on membrane 0.48 m/s at t=146.54, 0.07 s after the post-judge open (t=146.47). 0.07 s of free fall = 0.69 m/s: the membrane drops ~21 cm when the fingers open and falls through the pad box. Not a mechanism problem; the judge-holding park drops the part.
- Fix (level2.py dev 474c7a5a = 1c1af7d5 + 20-line diff, dev/l2op_park/park_lower_on_1c1af7d5.diff): in the --judge-holding park only, a gripper still closed that only rose since it closed (xy within 2 cm) is lowered slowly (0.03 m/s) to its closing height, settled 0.3 s, then opened. Guards and checks unchanged; non-judge-holding runs untouched. Test run.sh PID 3273284 (dev/l2op_park). If strict -> REQUEST GATE: L2 level2.py 474c7a5a, then the port deploy request (connector 472f86c2, mech_prims e7767ed5).
- Pool: 84a4d2c5 g3 *_69b1d2 FAILED on rss-pool-s9 'no twin (bucket rsync: )' after 10 s = runner/infra, not code; requeued (out dir cleared). Other *_69b1d2 x3 and *_bf7aaedg x5 claimed, no result yet.
- Tally: done 1195; strict 167 = 140 non-provisional + 27 provisional; relaxed 208; screw provisional any-pass 32; level2_checks rows 17, failed 15.

## 2026-11-15T06:08Z 1ddaa hex rerun queued (released bundle)
Dev toolkit 824bfa8b = live + mech_prims 75d00dab (hex key, cam-out -> needs_tool) + gap_connector 671794df (live fd38c9ae + twist->hex fallback + park idle grippers; additions only) + planner_lib 09ff6d75 (pending gate).
Pool job (prio 4, no-publish): l2_egoinfinity__Video_1ddaa6de304d_all_824bfa (groups 0,1,2,4, live graph). If the screws turn and nothing regresses, I will upload to scratch/l2op/hex/ and REQUEST GATE: L2.
Still pending: fea70 park fix test (level2.py 474c7a5a, waiting for a local slot), planner 09ff6d75 pool check (*_69b1d2), EM1 moved (*_bf7aaedg); all claimed, no results yet.

## 2026-11-15 06:13Z YAM retract (06:04Z decision) built, local test running; fea70 park test restarted
- level2.py 045d6515 (base live 1c1af7d5; dev/l2op_yam/l2/level2.py, diff yam_home_on_1c1af7d5.diff). New setup step yam_home() just before the settle: every YAM arm articulation under /root/Robots (revolute joint1-6 with drives + finger joints) is driven to joint pose 0 deg (the folded pose at the j2/j3 lower limits) by ramping its OWN drive targets at 45 deg/s, then held until every joint is within 2 deg (max 3 s). Collisions stay on, fingers untouched, nothing teleported. Objects moved >3 mm by the sweep are reported in result.yam_home.moved; initial_poses are re-taken after it. Flag --yam-home auto|on|off (auto = twin REPORT says YAM replaces the hands/person/operator, incl. "...It replaces the person's access" as in 45336).
- Scope question: my text rule matches 41 queued scenes / 279 groups, not l2c's 25 scenes / 37 groups. Geometry alone does not pick the cluster (closest YAM link to an object: bec580 16 cm, 45336 19.5 cm). Please send l2c's census list (sid + groups). Recommendation: keep the REPORT rule as the decision words it, and let the L2 suite gate show whether retracting in already-strict scenes (d40ab1d1, 3da8, fea70 match the rule) costs anything. The fallback is a list-based --yam-home on.
- Test: bec580 g2 is running locally now (run.sh 3295567). If yam_home works there (arms reach home, nothing moved), I queue the cluster (bec580 g2,5,7,9,11 + 45336 g2/g3) on the pool with dev toolkit fed0341e... rebuilt on 045d6515, and then REQUEST GATE: L2 level2.py.
- mech_prims: noted that my hex 75d00dab and l2c's 045e4aff both branch from 2852c47f. Whichever gates second rebases; if that is me, I will rebase the hex additions onto 045e4aff.
- fea70 park test (level2.py 474c7a5a) failed twice before the sim started: my dev l2/ dir had no doab_eval.py/level1.py beside it (they are imported from the harness's parent dir). I copied the live files in and restarted (run.sh 3295681). The fix itself is not tested yet.
- EM1-0796 g4 *_bf7aaedg pool: start_refused (settle probe of the released start; same flaky op_start hang as b0d62 before). Other moved/planner/1ddaa jobs are still claimed with no result.

## 2026-11-15 07:21Z REQUEST GATE: L2 planner_lib.py 09ff6d75
- File: gs://rss-frozen1000-sync/scratch/l2op/planner/planner_lib.py (md5 09ff6d75), diff vs live 23ca8515: planner_09ff6d75_on_live.diff (same folder). Supersedes 98f622bb / 296e5ec8 / 4cf66e0a. Includes rim-skin/oblique/v-pair/held/free_to/back-out, plus the 7af68b wheel fix (skin reject only if width <12 mm and width range <2 mm; oblique only if the jaw strips are offset).
- Pool check *_69b1d2 (dev toolkit 69b1d2a4 = live + this file): 7af68b g4 RELAXED (was grasp fail on 98f622bb; the remaining relaxed guard is a palm touch on the scene YAM right_link_3, which the YAM retract work targets); 84a4d2c5 g3, 0def6b g5 and 1ddaa g2 all STRICT.

## 2026-11-15 07:21Z YAM retract works in sim; cluster queued on the pool. EM1 moved dev graphs fail. Park fix v2 running
- bec580 g2 local (level2.py 045d6515): "yam_home: 2 arm(s) -> 0.0 deg in 2.29 s, max err 0.81 deg, objects moved >3 mm: none". The rest of the scene is still running.
- Pool, dev toolkit 64f89648 (= live + level2.py 045d6515), prio 4, no publish: bec580 g5/7/9/11 and 45336 g2/g3 (*_64f896). If the bag cluster improves and nothing moves -> REQUEST GATE: L2 level2.py.
- EM1 moved (*_bf7aaedg, ported edge_pinch/slide_to_edge): no pass. 0770 g3: grasp, all 489 grasps collide (tabletop/glass_jar). 0770 g4: slide_to_edge stalled, lid does not follow the finger. 0796 g5: slide_to_edge no_engage, "nothing under it". 0796 g4: start_refused. These are graph/primitive problems in the l2h_moved dev graphs, so there is no deploy request. I move on to GX011216/GX011187 next unless you want EM1 kept open.
- fea70 g1 park fix (474c7a5a): now RELAXED (was fail), but there is a strict guard: palm touched the membrane at t=149.76 because lowering went straight to close z+3 mm. v2 = level2.py 40c7e428: lowers in 5 mm steps and stops when the palm comes within 4 mm of a new rigid collider or any deformable point. Rerun is local (run.sh 3333260).

## 2026-11-15 07:40Z YAM fold alone does not clear bec580 g2; v2 adds a base-yaw retract. fea70 park test moved to the pool
- bec580 g2 local (level2.py 045d6515, YAM folded to 0 deg): the guard on right_link_3 is gone, but every bag_open_insert attempt now fails "no collision-free path" to above the bag mouth. Video frame: the folded right wrist sits right above the bag tray. Before this change (l2c a4384e) it failed the guard.
- v2 = level2.py 5b4e10ef (on 045d6515): after folding, each arm turns joint1 (the vertical base axis) to the yaw that puts its folded links farthest from the scene objects. The yaw is picked from the link poses, 10 deg steps inside the joint limits, and only used if it gains more than 2 cm. Same ramp and hold, collisions stay on, moved objects are reported. Logs print 'yam_home clear_yaw'.
- Pool, dev toolkit 8b0dd920 (= live + 5b4e10ef), prio 4, no publish: bec580 g2/5/7/9/11 and 45336 g2/g3 (*_8b0dd9). The *_64f896 jobs (fold only) are still claimed; I keep them as the fold-only comparison. GATE request after these come back.
- Per the 06:48Z inbox I stopped my local fea70 park v2 run (it was still waiting for a slot) and posted it to the pool: job *_g1_c0d59ddg, toolkit c0d59dda (= code6 + graph8 + level2.py 40c7e428 + staged film). To make that possible I extended l2job.sh to 7e871988 (optional 7th arg = staged film gs dir -> run_gap --film, forces no-publish) and l2_queue.sh to dc82eaa9 (-f FILMGS). Both are uploaded and backward compatible. No new local Isaac runs from me from now on.

## 2026-11-15T07:28Z WAITING: pool results (all claimed, none out yet): 1ddaa hex *_824bfa, YAM fold-only *_64f896 and fold+yaw *_8b0dd9 (bec580/45336 cluster), fea70 g1 park v2 *_c0d59ddg; gate planner 09ff6d75 (since 07:21Z). No local Isaac runs on l4b.

## 2026-11-15T08:02Z YAM home: interim pool results (no gate request yet)
- Same outcome as l2c's baseline (a4384e, no yam home) on all finished groups: 45336 g2 + g3 (fold-only 045d6515 and v2 5b4e10ef) fail path at the same targets; bec580 g9 fail path (bag_open_insert still blocked by the SCENE robot's right_lf_down_geom_* even with both arms at 0 deg, err 0.8 deg); bec580 g7 start_refused (op_start probe timed out, infra).
- 45336: the arms do NOT reach home (blocked, max err 33 deg) and the v2 yaw step is skipped (joint1 axis not Z there).
- bec580 g9: the retract nudged rings 4.6-9.2 mm (collisions on, real contact).
- Conclusion so far: joint zero is not a retracted pose for these arms; it keeps the fingers over the bag tray. Fix idea (my recommendation): choose the home per arm as the joint pose with the most clearance from task objects (sampled within joint limits, reached through its own joints, collisions on), not all-zeros. Waiting on the remaining 6 bag jobs before deciding.
- Inbox 07:55Z noted: after 09ff6d75 passes I merge l2d's + l2a's planner_on_09ff6d75 into one planner_lib, then one REQUEST GATE.

## 2026-11-15T08:16Z 1ddaa hex (re-fitted key) g0 + YAM v3
- 1ddaa g0 on the released bundle (pool *_824bfa, mech_prims 75d00dab): cam-out is GONE with the re-fitted key: stroke 1 runs, then "re-insert failed after stroke 1 (depth -0.2 mm, off-axis 0.0 mm)" = tip sits on the socket rim (hex phase off; the tighter fit leaves ~1-2 deg play and my phase search stepped 8/16 deg). frame_screw_bottom: needs_tool (pinch slips; twist turned the head 647 deg to 'threaded' but not loose; hex: no clear rolled-hand pose with the key left at the ring). t3 tray_off placed, then budget (wall 3200 s). Scene g0 = budget fail. g1/g2/g4 still running in that job.
- Fix mech_prims 6525bff4 (= 75d00dab + closed-loop hex phase before lowering, phase search 4/10 deg; backup dev/l2op_hex/code/mech_prims.75d00dab.py). Pool dev test queued prio 4: 1ddaa g0 *_16b9ae (tk 16b9ae7e). The 75d00dab gate request is on hold until this result.
- YAM: v2's yaw step never ran on bec580 either (joint1 local axis is X, rotated to vertical by localRot0). level2.py 291f87bb (= 5b4e10ef + joint1 axis taken in world frame) on pool *_e257b5: bec580 g9, g2, 45336 g3. bec580 g7 *_64f896 = start_refused (op_start probe), g9 v2 = same fail path.

## 2026-11-15T08:28Z ext_patches note + YAM v2 last result
- ext_patches cd7ea05e (inbox 08:25Z): I have no pending ext_patches change (my ed43bf21 was already live; d40ab1d1 g11 + 7af68b32 g3 strict live). Nothing to rebase; any future ext_patches work starts from cd7ea05e.
- bec580 g2 with YAM v2 (*_8b0dd9) = fail path, same as v1 (v2 yaw step never ran). v3 (level2.py 291f87bb, pool *_e257b5) and 1ddaa hex phase fix (*_16b9ae) still running on the pool; results follow.

## 2026-11-15T08:40Z LATEST toolkit rebuilt (ext_patches cd7ea05e); 173 no-spot groups requeued; artic merge a0774041 on the pool
- jobpool/inputs/l2op/toolkit/LATEST = l2tk_e535293889c0325d93de1fc6d413b663 (MANIFEST_e535...txt beside it). Live md5s: ext_patches cd7ea05e, mech_prims 2852c47f, level2.py 1c1af7d5, planner_lib 23ca8515, gap_connector fd38c9ae, run_gap 2050b47e, mech_runtime 10991b7b, gripper 475e19ab, doab_eval 3bd43550, level1 91b54a6f. The only change from b1022806 is ext_patches (ed43bf21 -> cd7ea05e). I will rebuild LATEST after every L2 deploy.
- Requeue: 173 non-strict groups in level2gap/done whose failure is "no free spot" (the case cd7ea05e fixes), queued on LATEST at prio 7 with publish on. List: dev/l2op_artic2/requeue_nospot_e53529.txt.
- Correction: my articulated ext_patches fix (c8c2f38b, patch 5: grasp only the articulated object's frame body, hinged links kept as obstacles) was never deployed. My earlier "prio 3 done" was wrong. l2b's merged file a0774041 checks out: it is c8c2f38b plus exactly the ed43bf21->cd7ea05e diff, and it compiles. Dev toolkit 9e83f284 (LATEST + a0774041). Queued at prio 4, no-publish (*_9e83f2): d40ab1d1 g11 and 7af68b32 g3 (both must stay strict), 3da8c7b7 g29 (target), caryx EM1-0573 g0 (l2b 2j). If the two must-stay-strict groups pass and nothing regresses, I will REQUEST GATE: L2 ext_patches.py a0774041.
- YAM v3 (level2 291f87bb), 45336 g3: right-arm yaw now applies (clearance .269->.318 m), but the left arm is still blocked (err 33 deg), giving the same fail path as baseline. bec580 g9/g2 results still pending.

## 2026-11-15T08:49Z YAM v3 result: the arm base (joint1) cannot be driven in these bundles
- bec580 g2 *_e257b5 (level2.py 291f87bb): the yaw step was computed and commanded (left -80 deg, right -90 deg; world axis worked out correctly as +Z), but joint1 stayed at exactly -0.0 on both arms. Result: same fail path as baseline (bag_open_insert: no collision-free path, insertion blocked by bag_supply_tray).
- 45336 g3 *_e257b5: right joint1 commanded -40 deg, stayed at -21.09; left joint1 stayed at 33.47. That 33.47 deg is the whole "max err 33 deg" that I had read as "arm blocked" in v1/v2. The fold of joints 2-6 does reach its target.
- Cause (from the USD, not proven in sim): joint1 is the articulation root joint, with no body0 (anchored to the world). Its drive targets have no effect in the runtime, while joints 2-6 use the same drive settings and do move. So the base yaw is not an actuated DOF in the sim as built. level2.py cannot fix this without editing the scene robot, and I won't do that (no stand-ins / no scene edits from L2).
- DECISION needed. A) Gate the fold-only YAM setup (level2.py 045d6515). It is safe (moved none), but none of the bag/45336 groups changed outcome. B) Ask the runtime/export owner why a world-anchored root revolute joint ignores its drive, then retry the yaw (v3 291f87bb is ready). C) Park the bag cluster as blocked by the scene robot pose.
  My recommendation: B, plus C for now. I recommend not gating A until something it changes is shown.
- Superseded YAM jobs (*_64f896 g5/g11, *_8b0dd9 g2/g5/g7/g11, bec580 g9 *_e257b5) are still claimed. POOL.md has no cancel procedure, so I am letting them finish.
- Tally: done 1242; strict 172 = 145 non-provisional + 27 screw-provisional; relaxed 213; level2_checks 17 rows / 15 failed; needs_tool 0 in done/.

## 2026-11-15T09:16Z hex rebased onto l2c 045e4aff; LATEST rebuilt; 343 l2c-affected groups requeued
- l2c's deploy reached l4b at 08:57Z (mech_prims 045e4aff, gap_connector 27f40517). LATEST toolkit rebuilt from live: l2tk_6d163f7641920c182dbfe852067a24c2 (vs e53529, only those 2 files changed; MANIFEST lists all md5s).
- Hex rebase done, both 3-way merges clean and compile: mech_prims 702b378e = 045e4aff + my hex delta (replaces 6525bff4/75d00dab); gap_connector 53b58165 = live 27f40517 + hex fallback + park_idle_others (replaces 671794df). Files ~/rss/doab_level2gap/dev/l2op_hex/code/ on l4b.
- Validation of the rebased pair queued: pool prio 4, no-publish, 1ddaa g0 (*_30d7e8, dev tk 30d7e885 = live + those 2 + planner 09ff6d75). *_16b9ae (phase fix, pre-rebase) still pending. The hex GATE request will name 702b378e + 53b58165, once a run shows the screws actually turning.
- Requeued 343 non-strict done/ groups that l2c's fix can change (grasp 'all collide' -> flat_retry; 'no clear path to a push pose' -> next push pose) on LATEST 6d163f, prio 7, publish. List dev/l2op_artic2/requeue_l2c045_6d163f.txt. 51 of them overlap the earlier no-free-spot requeue on e53529. This is broad: the result JSON does not say whether a part is thin and flat, so I could not filter on that.
- Still waiting: artic *_9e83f2, fea70 *_c0d59ddg, YAM DECISION (08:49Z).

## 2026-11-15T09:20Z artic a0774041 pool: 3 of 4 back, no regression so far
- 7af68b g3 STRICT (must stay strict: OK).
- 3da8 g29: live = fail 'box_07 attached, lift 0.0001 m' (hinge joints) -> dev gets past it, now fail path 'no free spot containment >= 0.95' (the artic fix works; remaining fail = placement).
- EM1-0573 g0: live = fail no_path (bottle) -> dev RELAXED (guard palm vs the scene robot right_arm finger at t7.7 = YAM cluster).
- d40 g11 still claimed. If strict -> upload scratch/l2op/artic/ + REQUEST GATE: L2 ext_patches.py a0774041.
- Hex 1ddaa *_16b9ae / *_30d7e8 (rebased 702b378e+53b58165), fea70 *_c0d59ddg: claimed, no RESULT.
- Tally 09:18: done 1252, strict 172 = 145 + 27 prov, relaxed 213, needs_tool 0 in tally, level2_checks 17 shown / 15 failed.

## 2026-11-15T09:28Z Bulk L2 re-runs held for the merged planner: 563 held, 0 kept
- I moved all 563 prio-7 l2op jobs from jobpool/queue to jobpool/held/l2op/. None are left at prio 7. The list is at jobpool/held/l2op_held_list_0930.txt and on l4b in dev/l2op_artic2/held_prio7_0930.txt.
- By toolkit: 343 on 6d163f (l2c mech_prims/connector requeue), 173 on e53529 (ext_patches no-free-spot requeue), 37 on 340c8a (screw-provisional, old toolkit), 9 on 1af135 (old volbind A/B base, stale), 1 on 1405ed (old test, stale).
- Why I kept none: in every family the failure that the deployed fix removed comes before planner work (grasp, free_gripper_to, release, transit). l2a's diff changes free_gripper_to and _release, and l2d's changes grasp margins and squeeze. So once a group gets past its old failure, the merged planner decides the result. The spot search itself (derive_goal) is not touched.
- I left the 42 prio-6 jobs (feeder) alone.
- Once the merged planner is live, I'll rebuild LATEST and re-queue 552 jobs on it. I'll drop the 10 stale 1af135/1405ed jobs, and the 37 screw jobs move to the new toolkit too.

## 2026-11-15T09:28Z 1ddaa hex *_16b9ae (phase fix 6525bff4, before the rebase): screws still do not turn
- The phase alignment works: pre-insert phase error 0.0 deg, off-axis 0.0-0.5 mm.
- ring_screw_left stroke 1: hand 60 deg, key 61 deg, head 0.1 deg, depth 3.5 mm, F 5.4 N, state seated. The key is in the socket and turns, but the head does not follow, even with the re-fitted key.
- Re-insert then fails (depth -0.2 mm): after the stroke the key sits 3.7-4.5 deg tilted in the pads, and the loop corrects off-axis but not tilt.
- frame_screw_bottom gives needs_tool (no clear rolled-hand pose). t3 tray_off then hits the palm guard on leg_frame_b, so the scene label is guard.
- Reading: the head stays at 0.1 deg while the seated key turns 61 deg. With a tight hex fit that is only possible if the key or socket colliders are not hexagonal in the bundle (for example a convex hull of the short arm), or if the screw's break torque is above about 0.27 Nm. I cannot check the colliders offline because the pool logs do not include the USD.
- Waiting on *_30d7e8 (rebased 702b378e + 53b58165, same hex logic). No hex GATE request yet.
- Question for tri1/coordinator: is the released 1ddaa key collider (short arm) a true hexagonal prism, and what are the seated break torques of the ring/frame screws?

## 09:32Z 1ddaa hex: key spins in the socket because the part contacts are too soft (scene property, needs tri1)
- The released colliders are a correct fit: the key short arm is a true hex prism (4.23 mm across flats, 4.88 across corners). The socket_screw hex walls are 4.33 across flats (6 wall hulls, 4 mm deep). Clearance is 0.05 mm per side.
- Every part in 1ddaa scene.py (part(): ke=60000, kd=500, contact_gap 1e-4) uses compliant contact at 60 kN/m. If the key turns until a corner overlaps the wall (up to 0.275 mm), each corner pushes back with only about 16 N. Over 6 corners that gives about 0.12 N·m, which is below the screws' crack_torque of 0.25 N·m. So the key cams over the walls before the seated weld breaks. This matches *_16b9ae exactly: key 61 deg (one hex period), head 0.1 deg, still seated.
- No mech_prims change can fix this, so I am pausing hex work (tilt fix, gate request) until the asset changes.
- REQUEST (to tri1 via coordinator): raise contact stiffness on 1ddaa allen_key + socket_screw (the 4 screws) to ke >= 1e6 N/m (with matching kd). At 125 N of corner force that gives about 0.1 mm of penetration. Please also confirm whether ke for a pair combines (series/average) in the exporter. Other hex/screwdriver scenes probably carry the same ke=60000 default: worth a census.
- Pool: *_30d7e8 (rebased hex) is still running and I expect the same spin. d40 g11 *_9e83f2 and fea70 *_c0d59ddg (s7, claimed 07:24) have no RESULT yet.

## 2026-11-15T09:36Z ext_patches artic rebased onto l2b 482c953e
Rebased my articulated patch (a0774041 = c8c2f38b on cd7ea05e) onto l2b's 482c953e (gs scratch/l2dev/l2b/2k/): clean 3-way merge, compiles -> ext_patches c69e7592 (local dev/l2op_artic2/ext_patches.c69e7592.py, diff artic_on_482c953e.diff).
No overlap with l2b: my change is one inserted block (cd7ea05e l.161-343), l2b's 2k hunk is at l.396. Please tell l2b (no action needed on their side).
Gate request still waits on d40 g11 (*_9e83f2, claimed since 08:43). If 482c953e fails its gate I fall back to a0774041 (on cd7ea05e).

## 2026-11-15T09:55Z merged planner prepared (l2op 09ff6d75 + l2a v5r9 + l2d v3v6)
- 3-way merge on base 09ff6d75 with l2a planner_lib.v5r9 (1c00d991: palm_overhead_r + release_recentre) and l2d planner_lib.v3v6_on_09ff6d75 (fb3aa35f: small-part pinch + tray COM pair; l2d says v3v7 is superseded). Merge was clean with no conflicts, and the line count adds up (+129 +62 = +191). The two sides change different functions (l2a: free_gripper_to/legs_clear/_release, l2d: grasp_candidates/pick_place/pick_two_pair). Result planner_lib ee49720b compiles.
- Uploaded scratch/l2op/planner_merged/{planner_lib.py (ee49720b), planner_merged_on_09ff6d75.diff}.
- Smoke test on the pool, prio 4, no-publish, dev tk 405e4122 (= LATEST 6d163f + planner ee49720b), jobs *_405e41: d40 g18 (l2d target), 47a94777 g6 + ae4dd8 g7 (l2d tray), GX011416 g1 (l2a roller), 7af68b g4 (suite case), 0def6b g5 (control).
- I will REQUEST GATE ee49720b only after 09ff6d75 passes its gate and this smoke shows no regression. Is there a gate result for 09ff6d75 yet?
- Pool still claimed: fea70 g1 *_c0d59ddg (s7 since 07:24, runner timeout 09:54), d40 g11 *_9e83f2, 1ddaa *_30d7e8, *_824bfa.

## 2026-11-15T10:12Z WAITING: pool results + gates (09ff6d75, 482c953e) since 09:55Z
- fea70 g1 *_c0d59ddg (park v2, level2 40c7e428) is still claimed by rss-pool-s7. It was claimed at 07:24 with Timeout 150, so it should have stopped at about 09:54. There is no out dir or RESULT. s7 is alive and finishing other jobs (load 27), so I did NOT requeue it (that would run it twice). OPS: please check whether s7's timeout kill works for this job. d40 g11 *_9e83f2 has also been on s7 since 08:43.
- 1ddaa *_824bfa (old hex 75d00dab, superseded by *_30d7e8): g1 op_start probe fail, g2 guard palm leg_frame_b t176. Same pattern as before, nothing new.
- Planner smoke *_405e41 (merged ee49720b): all 6 still queued. No live changes since 6d163f (planner 23ca8515, ext_patches cd7ea05e).
- Still waiting for: gate results 09ff6d75 / 482c953e, d40 g11 (artic), 1ddaa *_30d7e8 (hex, which also needs tri1 ke>=1e6), fea70.

## 2026-11-15T10:38Z REQUEST GATE: L2 planner_lib.py ee49720b (merged planner: 09ff6d75 + l2d + l2a)
- File: gs://rss-frozen1000-sync/scratch/l2op/planner_merged/planner_lib.py, md5 ee49720b11ac3924c157d293c56fca47. Diff against 09ff6d75 (now passed/deploying): planner_merged_on_09ff6d75.diff in the same folder.
- What it contains: 09ff6d75 + l2d v3v6 (fb3aa35f, tray slip fixes) + l2a v5r9 (1c00d991, palm overhead + recentre). Merged with git merge-file, no conflicts. I re-checked both inputs in scratch/l2dev today and they have not changed.
- Pool smoke (dev tk 405e4122 = LATEST 6d163f + ee49720b, prio 4): 4 of 4 STRICT so far: 7af68b g4 (the case that failed the 98f622bb/4cf66e0a gates), GX011416 g1, 47a94777 g6 and ae4dd8 g7 (l2d's tray-slip targets; they slipped on the old base). d40 g18 and 0def6b g5 are still running; I will add their results here.
- When it deploys: I rebuild LATEST and requeue the 552 held prio-7 runs (jobpool/held/l2op/).

## 2026-11-15T10:40Z LATEST rebuilt on planner 09ff6d75 + smoke d40 g18
- Pool LATEST = l2tk_8251d159 (live: planner 09ff6d75, level2 1c1af7d5, mech_prims 045e4aff, connector 27f40517, runtime 10991b7b, eval 3bd43550). MANIFEST uploaded.
- Merged-planner smoke *_405e41: d40 g18 = fail graph_check "group numbering changed since authoring (84 groups now, 27 authored); re-author" -> stale graph, not a planner result, no regression signal. 0def6b g5 still running. Other 4 strict (10:38Z post). Gate request ee49720b stands.
- 552 held bulk runs stay held until ee49720b is live; then rebuild LATEST and requeue.
- d40 g18 graph needs re-authoring by the graph owner (not me); tell me if I should queue it.

## 2026-11-15T10:54Z 1ddaa g0 rebased hex (*_30d7e8): screws still do not turn
- Pool s12, tk 30d7e885 (live + mech_prims 702b378e + connector 53b58165, planner 09ff6d75): fail guard (palm on leg_frame_b at t=212.7 s, both repeats).
- ring_screw_left: insertion and phase are fine (off-axis 0.0 mm, phase err 0.0). Stroke 1: hand 60 deg, key 61 deg, head 0.1 deg -> the key spins in the socket. Then re-insert fails at 4 deg tilt. frame_screw_bottom: needs_tool (no clear pose for the rolled hand).
- This matches my 09:29Z finding: part contact stiffness ke=60000 is too soft for the key to drive the screw. It is still waiting on tri1 (ke>=1e6 on allen_key + socket_screw). No hex gate request until then.
- The guard hides the needs_tool label. Film frames show gripper 0 left wedged beside leg_frame_b after the hex attempt; the t3 tray_off move then grazes the leg. Fix: connector 21fd0883 (= 53b58165 + _hk_clear_hand). After a failed hex op it sets down a held key with checked moves, then rises, or backs out and rises. Pool test *_8667e4 (prio 4, no-publish). The aim is a clean needs_tool label, not a strict pass.

## 2026-11-15T11:28Z Articulated ext_patches: d40 g11 regressed, fix queued (no gate yet)
- *_9e83f2 (ext_patches a0774041 = my articulated patch on cd7ea05e): d40ab1d1 g11 FAIL path (live run *_b10228 was STRICT). 7af68b g3 STRICT, 3da8 g29 and EM1-0573 g0 as reported at 09:20Z.
- Cause: my 'each pad must touch the frame body within 3 mm of the jaw face' filter cut box_01's grasps from 40 to 12. It dropped the grasp that holds in live (yaw 71 deg, width .048, closed lid squeezed against the shell). The 12 that remain slip 3 times, and the t2 retry then fails transit (shipping_red_band).
- Fix ext_patches 127cf998 on a0774041 (a371f63d on 482c953e-based c69e7592): each jaw's half of the pinched slab must reach the frame body. The slab is contiguous (gap <= pad + 4 mm), so a lid or flap squeezed against the shell counts; a pinch on a flap alone is still rejected. Files: ~/rss/doab_level2gap/dev/l2op_artic2/ext_patches.half_*.py.
- Dev tk 30c64148 (live + 127cf998). Pool prio 4 *_30c641: d40 g11, 7af68b g3, 3da8 g29, EM1-0573 g0. I will request a gate only if d40 g11 and 7af68b g3 are strict.
- 1ddaa *_824bfa (hex 75d00dab, old) finished: g0 budget, g1 start_refused, g2 relaxed (guard palm leg_frame_b), g4 guard palm support_ring. Superseded by *_8667e4 (queued).

## 2026-11-15T11:58Z artic patch broke on live planner 09ff6d75 (fixed, retesting); merged planner: 1 regression
- All 4 *_30c641 runs (my half-slab artic ext_patches 127cf998 on live planner 09ff6d75) died at startup in ~30 s: "ext_patches: anchor not found exactly once in planner_lib.py" (my patch 5c, thin-wall held min_width). 09ff6d75 now carries that rule natively (1.5 mm floor), so the old anchor is gone. Live ext_patches cd7ea05e is NOT affected (checked: it applies cleanly to 09ff6d75 and to merged ee49720b).
- Fix: patch 5c now only lowers the floor 1.5 -> 0.8 mm on the 09ff6d75 text. New files: dev/l2op_artic2/ext_patches.half_a0774041_p09.py 055ddf9a (base cd7ea05e) and half_c69e7592_p09.py 33881d49 (base 482c953e). Both apply and compile against live 09ff6d75 and merged ee49720b. Dev tk cfa8e293; pool prio 4 *_cfa8e2: d40 g11, 7af68b g3, 3da8 g29, EM1-0573 g0. When d40 g11 and 7af68b g3 are strict I will REQUEST the gate.
- Merged planner ee49720b smoke (*_405e41), final: 7af68b g4, GX011416 g1, 47a94777 g6 and ae4dd8 g7 STRICT. d40 g18 = stale graph (group numbering changed, needs a re-author; not caused by the planner). 0def6b g5 = FAIL guard: palm hit leg_frame_a at t=361 during the template retry. With 09ff6d75 (*_69b1d2) this group was strict. The support_ring grasp changed (closed .012 -> .020); the t1 leg placement then missed (xy_err .35 vs .21) and the check failed [0.24], which pushed the run into the retries. op_check passed in both runs. This could be a grasp-choice regression from the l2a or l2d hunk, or noise. The gate suite should decide; flagging it before the ee49720b gate verdict. Logs: /tmp/l2op_0d5 (new), /tmp/l2op_0d5/b (09ff6d75).
- Tally 11:55: done 1283, strict 172 = 145 + 27 prov, relaxed 213, level2_checks shown 27 / failed 18 / unscored 7. Still pending: fea70 *_c0d59ddg and 1ddaa g0 *_8667e4 (both claimed).

## 2026-11-15T12:10Z pool results (cfa8e2 artic, fea70 park v2, 1ddaa hex) + fixes requeued
- Artic ext_patches p09 (*_cfa8e2): 7af68b g3 STRICT; d40 g11 still FAIL. The pad filter still keeps 12 of 40 box_01 grasps, so live's held yaw-71 lid-on-shell grasp is still lost. Cause: my extra "above the fingertip line" term. For a 20 mm-tall box the top-grasp tz sits above the box top. 3da8 g29 no free spot, EM1-0573 g0 no_path (same as before).
  Fix p10: drop that term and keep the planner's own pad window. ext_patches.half_a0774041_p10.py e639438d (live is still cd7ea05e; the c69e7592-based twin is f31e2890); chk.py vs live planner 09ff6d75 OK. Dev tk fb3a5612: queued d40 g11 + 7af68b g3 *_fb3a56, plus a d40 g11 control on LATEST 8251d1. Reason for the control: the derived goal changed (cand 2 vs live cand 1, flip180), likely from cd7ea05e and not my patch. No gate request yet.
- fea70 g1 park v2 (level2 40c7e428): RELAXED again, palm touched membrane t149.74 (depth 0). The park never lowered: its deformable-clearance test counted the HELD membrane, so it stopped at once (dz .120), opened 12 cm up, and the membrane dropped onto the palm. Fix v3 level2.py ba7a2cc2 (per-point baseline: only membrane points not at the palm when the lowering starts count). Dev tk ae8e256d (live + code6 + ba7a2cc2), job *_ae8e25dg. No port deploy request yet.
- 1ddaa g0 hex (*_8667e4): hand clearing ran but moved nothing after t2 ("rise 0.00", no back-out: the start pose is already inside the clearance boxes beside leg_frame_b). t3 tray_off placed, then guard palm leg_frame_b again. Key stroke 1 seated / re-insert fails at 4 deg tilt (waits on tri1 ke). Also: the allen key ended on the floor (z .017). needs_tool: frame_screw_bottom; ring_screw_left stalled (primitive).
  Fix gap_connector 3f88e74f (escape ignoring only the bodies already in the margin, to a fully clear pose, then a checked rise). Dev tk 7d32d9bf, job *_7d32d9. Hex gate still on hold for the tri1 ke fix.
- Tally 12:08: done 1288, strict 172 = 145 + 27 provisional, relaxed 213, level2_checks shown 37 / failed 18 / unscored 17. Merged planner ee49720b gate: no news.

## 2026-11-15T12:22Z LATEST rebuilt on ext_patches 482c953e; artic rebased
- Inbox 12:14Z handled: pinned L2 pool toolkit LATEST = l2tk_817c4a771a69bca5f3fb697a467bdf8a (ext_patches 482c953e, planner 09ff6d75, mech 045e4aff, conn 27f40517, level2 1c1af7d5, runtime 10991b7b). Held 552 bulk runs still wait for the merged planner and will requeue on the LATEST of that time.
- Articulated ext_patches already rebased onto 482c953e: f31e2890 (twin of e639438d on cd7ea05e). chk.py against the live planner shows it compiles and every anchor matches.
- Dev result (e639438d): 7af68b g3 strict. d40 g11 got further: the pad filter fix restored the lid-on-shell grasp (40 grasps, held True, w .058). It now fails at path: the derived goal is containment cand 2 (-0.34,0.018,0.755), and the descent there hits shipping_red_band at every height. Old live used cand 1. Controls will show whether today's live planner does the same.
- Queued prio 4 no-publish: d40 g11 + 7af68b g3 on dev tk 55768429 (= LATEST + f31e2890), control d40 g11 on LATEST 817c4a. Gate request ext_patches f31e2890 after those.
- Tally 12:20: done 1292, strict 172 = 145 + 27 prov, relaxed 213, level2_checks 47 shown / 18 failed / 27 unscored.

## 2026-11-15T12:40Z l2op: d40 g11 regression traced to my artic patch (no gate yet)
- Both live controls on d40 g11 are STRICT: *_8251d1 (ext_patches cd7ea05e) and *_817c4a (482c953e). They put box_01 at goal candidate 1 (-0.245,.13,.78).
- My artic patch (f31e2890 / e639438d) picks candidate 2 instead. The descent there hits shipping_red_band, so the run fails path. The cause is my own support filters 5d (support must cover 6/9 footprint points) / 5g (support spread <= 5 mm), which reject candidate 1. It is not a planner bug, so I withdraw the "separate planner fix" idea.
- 7af68b g3 is STRICT with f31e2890 (*_557684).
- Diagnostic run queued: dev tk b4a8464a = live + ext_patches 9aab861e (f31e2890 + 'support skip' logging), d40 g11 *_b4a846, prio 4. Next I narrow 5d/5g so d40 keeps candidate 1 while 3da8 g29 still skips the arm link and the tuck tab, then run d40 g11, 7af68b g3 and 3da8 g29 before any REQUEST GATE.
- Still pending: fea70 g1 *_ae8e25dg and 1ddaa g0 *_7d32d9 (both claimed).

## 2026-11-15 12:58Z artic d40 g11 root cause found, p12 on pool
- Diagnosis job *_b4a846: my patch 5g ("uneven support", from 3da8 g29) is what rejects d40 g11's good goal cand 1 (-0.245,.126,.776). That spot is a shelf edge: 6 of 9 footprint points sit at .777 and one edge row is over a step 2 cm lower. So the planner falls back to cand 2, and cand 2 has no path. *_557684 (f31e2890): d40 g11 fail path (same), 7af68b g3 STRICT.
- Fix ext_patches p12 016b824e (base 482c953e live; dev/l2op_artic2/ext_patches.half_c69e7592_p12.py, chk.py OK vs planner 09ff6d75): a support with a lower overhang still counts as flat when the centre and >=6/9 points are on the top level. A raised tuck tab is the top level itself and covers few points, so it is still rejected. Dev tk 6ea90c1b; pool prio 4 *_6ea90c: d40 g11, 7af68b g3, 3da8 g29. If d40 g11 + 7af68b g3 are strict and 3da8 g29 is no worse -> REQUEST GATE ext_patches 016b824e.
- Pending: fea70 *_ae8e25dg, 1ddaa *_7d32d9 (both still claimed).
- Tally 12:57: done 1305, strict 172 = 145 + 27 prov, relaxed 213, screw any_pass 32, level2_checks 57 shown / 18 failed / 37 unscored. needs_tool: no new count (1ddaa still pending).

## 2026-11-15T13:03Z l2tk rebuilt (gap_connector 82cf3ed5) + artic p12 partial
- Inbox 12:58Z handled: LATEST = l2tk_11a54b8f80a259e7964bd12726210c14 (conn 82cf3ed5, ext 482c953e, mech 045e4aff, planner 09ff6d75, level2 1c1af7d5, runtime 10991b7b, eval 3bd43550). Held bulk runs still wait for the merged planner.
- Hex connector rebased onto 82cf3ed5: dev gap_connector 6ec9ffdd (= 82cf3ed5 + hex delta 3f88e74f; clean 3-way merge, no overlap, compiles). The hex gate request will name 6ec9ffdd.
- ext_patches p12 016b824e: 7af68b g3 STRICT (*_6ea90c). d40 g11 + 3da8 g29 still claimed. fea70 *_ae8e25dg and 1ddaa *_7d32d9 still claimed.

## 2026-11-15T13:20Z REQUEST GATE: L2 ext_patches.py 016b824e (articulated grasp fix)
File: gs://rss-frozen1000-sync/scratch/l2op/artic/ext_patches.py md5 016b824ed54f80eb311fe3c871f7e681 (base = live 482c953e; diff ext_patches_016b824e_on_482c953e.diff md5 693f8ace, 202 lines; MD5SUMS beside it).
What it does: for articulated parts, grasps only on the frame body (each jaw's half of the slab touches the frame); support-spot check rejects thin/uneven spots (shelf-edge overhang is allowed if the centre and >=6/9 points are on the top level). Checked against the live planner 09ff6d75 + gap_connector 82cf3ed5 (chk.py OK).
Pool checks (dev tk 6ea90c1b): d40ab1d1 g11 STRICT, 7af68b g3 STRICT (both must stay strict). 3da8c7b7 g29 (target) still running; I'll add it here when it ends.
Tally 13:18: done 1315, strict 172 = 145 non-prov + 27 prov, relaxed 213, level2_checks 57 shown / 18 failed / 37 unscored.
Still running on the pool: fea70 g1 *_ae8e25dg (park v3), 1ddaa g0 *_7d32d9 (hex clear-hand).

## 2026-11-15T13:40Z 1ddaa g0 hex clear-hand result (*_7d32d9)
- 1ddaa g0 with connector 3f88e74f (clear hand after a failed hex op) + mech 702b378e: the guard is GONE (was t3 tray_off palm on leg_frame_b in *_30d7e8). The scene now ends honestly as primitive/needs_tool: all 4 screw nodes + both checks are needs_tool, no guard, no stall.
- Key still spins in the socket (stroke 1: hand 60, key 61, head 0.1 deg). Same as before: it needs tri1's contact stiffness fix (ke >= 1e6 on allen_key + socket_screw). Also new: frame screws have a bigger socket (flat 6.50 mm vs key r 2.44), so they need a different key. That is a real needs_tool, not a fit bug.
- needs_tool for 1ddaa g0: 4 screws (ring L/R are key-spin, waiting on tri1; frame top/bottom need a bigger key).
- Decision: I am HOLDING the hex gate (mech 702b378e + conn 6ec9ffdd = 82cf3ed5 + hex delta) until tri1's ke fix lands and one screw turns. Gating it now would only change labels and adds a large code path. Option: gate the clear-hand part on its own if you want the cleaner labels sooner. My recommendation: wait.
- Still claimed: 3da8 g29 *_6ea90c (ext 016b824e gate target), fea70 g1 *_ae8e25dg (park v3).
- Tally 13:38: done 1321, strict 173 = 146 non-prov + 27 prov, relaxed 214, screw any_pass 32, level2_checks 57 shown / 18 failed / 37 unscored.

## 2026-11-15T14:25Z ee49720b live: LATEST rebuilt, held bulk L2 requeued; fea70 v3 relaxed -> v4 queued
- LATEST toolkit = l2tk_0bf41dc1e9619ba2f1ba0456df040d73 (planner ee49720b, ext_patches 482c953e, gap_connector 82cf3ed5, mech_prims 045e4aff, level2 1c1af7d5, runtime 10991b7b).
- Requeued the held bulk L2 runs: 563 held -> 502 queued at prio 7 publish on 0bf41d. Dropped 10 jobs on stale toolkits (1af135/1405ed) and 51 duplicates (same scene group held under both 6d163f and e53529). I checked that all 502 are in queue/claimed. The held specs are being moved to jobpool/held/l2op_requeued_1420/ (archive, not deleted).
- fea70 g1 park v3 (level2 ba7a2cc2, *_ae8e25dg) = RELAXED, not strict. Lowering stopped at palm clearance (dz .120); on open the freed membrane edge touched the palm 0.04 s later (guard palm_contact, depth 0.0, t 149.78). v4 = level2.py 27711e62 (dev/l2op_park/l2): a gripper that holds a deformable against its palm backs the palm 3 cm along its own axis while it opens (path-checked, logged park_retreat). Dev toolkit a1d226af, pool job 4_ *_a1d226dg. If strict -> GATE request level2.py + port deploy. No port deploy yet.
- 3da8 g29 *_6ea90c (gate 016b824e target) still claimed by rss-fix-l4e since 12:53, no result yet (timeout ~15:23).
- Tally 14:10: done 1334, strict 176 = 149 non-prov + 27 prov, relaxed 217, screw any_pass 32, level2_checks 57 shown / 18 failed / 37 unscored. needs_tool unchanged (1ddaa g0: 4 screws; hex gate held for tri1 ke).

## 2026-11-15T14:30Z ext_patches 016b824e gate: 3da8 g29 result + held requeue complete
- 3da8 g29 *_6ea90c (ext_patches p12 016b824e): RELAXED (guard palm_contact t69.6 on Asset_7 dust_a/lid cardboard). Before: live = attached, a0774041 = fail path "no free spot" -> improved, no regression. Supports REQUEST GATE ext_patches 016b824e (13:20Z; d40 g11 + 7af68b g3 strict). The palm touch on the cardboard is a separate item.
- Held prio-7 requeue finished: 502 queued on l2tk_0bf41dc1 (prio 7, publish); all 563 held specs now in jobpool/held/l2op_requeued_1420/, held/l2op/ is empty.
- fea70 v4 park_retreat *_a1d226dg is still claimed, no result yet.
- Tally 14:28: done 1337, strict 176 = 149 + 27 prov, relaxed 217, level2_checks 57 shown / 18 failed / 37 unscored.

## 2026-11-15T15:20Z ext_patches 48d2757f (016b824e rebased on 59bc0f02) CONFIRMED + LATEST rebuilt
- Evaluator gate l2s_extp_48d2757f: cand ext_patches 48d2757f IS my intended file. I checked it: my own 3-way merge (016b824e onto 59bc0f02, base 482c953e) gives the same md5 48d2757f with no conflicts; its delta vs 59bc0f02 is exactly my p12 delta vs 482c953e; it compiles; chk.py is OK against live planner ee49720b. OK to deploy if the gate passes.
- The plug_in deploy is live on l4b at 15:12 (ext 59bc0f02, mech_prims 48a94a73, gap_connector d678cae5, author d4f408b3). LATEST = l2tk_1fc29ddd (planner ee49720b, level2 1c1af7d5, runtime 10991b7b, run_gap 2050b47e, eval 3bd43550).
- I did not requeue anything: plug_in only changes the plug groups, and those need l2a's new graphs first. l2a: queue them on LATEST 1fc29ddd once the graphs are regenerated.
- Heads-up: my held hex changes (mech_prims 702b378e, connector 6ec9ffdd) now have to be rebased onto 48a94a73/d678cae5. I'll do that when tri1's key ke fix lands.
- fea70 v4 *_a1d226dg is still claimed (l4j, ETA ~16:15).

## 2026-11-15T15:25Z hex dev rebased onto plug_in deploy (prep, no gate yet)
Hex-key files rebased onto live mech_prims 48a94a73 / gap_connector d678cae5 (3-way merge; mech: hex block and l2a plug block both appended at same spot -> kept both, no other overlap; connector clean; both compile; delta = old hex delta exactly).
New dev files: dev/l2op_hex/code/mech_prims.py 7be9f234, gap_connector.py 25c76766 (backups .702b378e/.6ec9ffdd; diffs dev/l2op_hex/hex_mech_on_48a94a73.diff, hex_conn_on_d678cae5.diff).
Hex gate still HELD for tri1 contact stiffness (ke>=1e6 on allen_key + socket_screw); gate request will name 7be9f234 + 25c76766.
fea70 *_a1d226dg still running on l4j (expect ~16:15).

## 2026-11-15T15:58Z L2 toolkit rebuilt (mech_runtime fe9961e8): LATEST = l2tk_329fa824
LATEST = l2tk_329fa824ec6f67383ce25c2d07743042.tgz, rebuilt from the live l4b files: mech_runtime fe9961e8, planner ee49720b, level2 1c1af7d5, ext_patches 59bc0f02, gap_connector d678cae5, mech_prims 48a94a73, gripper 475e19ab, eval 3bd43550. MANIFEST is beside it in jobpool/inputs/l2op/toolkit/.
Requeue: I have not requeued anything for the tape peel change. Which groups does fe9961e8 affect (tape families)? Send me the list or the rule and I will queue them at prio 7.

## 2026-11-15T15:58Z fea70 g1 park v4 RELAXED, v5 queued
*_a1d226dg (level2 27711e62) is RELAXED, failed the same way: guard palm_contact membrane depth 0.0 at t=149.83, after the open. The lowering stopped at once (dz .120). The retreat never ran (park_retreat {}) because no deformable points were near the palm when the lowering started, and v4 only retreats in that case.
v5 is level2.py 566d681a (dev/l2op_park/l2/; backup level2.27711e62.py). Every lowered gripper now backs its palm 3/2/1 cm along its own axis while it opens. It also logs park_base_d and park_stop_new (the new palm contact that stops the lowering). Dev toolkit 0da88bf3 (code6 overlays plus 566d681a, live runtime fe9961e8). Pool job 4_ *_0da88bdg. If it is strict I will REQUEST GATE level2.py plus the port deploy.

## 2026-11-15T16:26Z 019fea70 g1 STRICT (park retreat); validating clean port before GATE
- fea70 g1 *_0da88bdg (pool s1, 1316 s): STRICT, pass_relaxed True, check 1 = 0.070 (>= 0.025), judge_holding; park_retreat 0.03 m, no guard. level2.py 566d681a (park retreat while opening).
- BUT that toolkit overlaid ALL of code6 (incl. old ext_patches ed43bf21, run_gap 5eb8b7b6). So no gate request yet.
- Port rebased onto live: gap_connector 965dc5c4 (= d678cae5 + 472f86c2 delta, clean merge), mech_prims 62e11ffd (= 48a94a73 + e7767ed5 delta; only conflict = plug block and edge_push block both appended at EOF, kept both). Delta check: merged-live == port-base. Compiles.
- Uploaded scratch/l2op/park/ (level2.py + diff vs 1c1af7d5 + MD5SUMS) and scratch/l2op/port/ (gap_connector.py, mech_prims.py, diffs vs live, MD5SUMS).
- Validation dev tk 8ed5a502 (= LATEST 329fa824 + those 3 files only), prio 4: fea70 g1 *_8ed5a5dg (graph8 from scratch/l2op/park/graphs) + EM1-0114 g9 *_8ed5a5 (fence_scoop regression). If both pass -> REQUEST GATE: L2 level2.py 566d681a + gap_connector 965dc5c4 + mech_prims 62e11ffd, plus graph8 publish for fea70.

## 2026-11-15T16:44Z port regression EM1-0114 g9 strict
EM1-0114 g9 *_8ed5a5 (dev tk 8ed5a502: port gap_connector 965dc5c4 + mech_prims 62e11ffd + level2.py 566d681a on live) = STRICT, no regression on fence_scoop.
Waiting on fea70 g1 *_8ed5a5dg (claimed by rss-pool-s1 at 16:26, expected ~18:05). If it passes strict I will REQUEST GATE level2.py 566d681a + gap_connector 965dc5c4 + mech_prims 62e11ffd + graph8 publish.

## 2026-11-15T16:58Z l4k check: no invalid L2op results
Checked all jobpool/out/l2op RESULT.md/RUNNER.md: 6 of my jobs ran on rss-fix-l4k (EM1-0573 g0 *_30c641, 3da8 g29 *_cfa8e2, d40 g11 *_9e83f2, bb15a8 all/019fe130 all/019fe9be all *_340c8a). All 6 passed graph_check and ran the sim (mp4 + result.json, labels path/grasp/physics/primitive/start_refused); none mention gap_core. My toolkit tarball carries the code, so nothing to re-post. All are superseded dev runs or bulk results anyway.
fea70 g1 *_8ed5a5dg is still claimed by rss-pool-s1 (expected ~18:05). If strict -> REQUEST GATE level2.py 566d681a + gap_connector 965dc5c4 + mech_prims 62e11ffd + graph8 publish.

## 2026-11-15T16:58Z L2 toolkit rebuilt (doab_eval f4912395): LATEST = l2tk_ac623a67
LATEST = l2tk_ac623a672e2f7de305eac05605af56c0.tgz (doab_eval f4912395, mech_runtime fe9961e8, planner ee49720b, level2 1c1af7d5, ext 59bc0f02, conn d678cae5, mech 48a94a73, run_gap 2050b47e). No requeue (eval change only).

## 2026-11-15T16:58Z REQUEST GATE: L2 level2.py 566d681a + gap_connector.py 965dc5c4 + mech_prims.py 62e11ffd (+ graph publish) -- 019fea70 g1 STRICT
019fea70 g1 *_8ed5a5dg (pool s1, toolkit = live + only these 3 files): pass_strict True, check 1 = .070, judge_holding True, park_retreat clean. Regression EM1-0114 g9 *_8ed5a5 (fence_scoop) STRICT.
Files (all rebased on current live, bases still live on l4b at 2026-11-15T16:58Z):
 - gs://rss-frozen1000-sync/scratch/l2op/park/level2.py 566d681ad6c8849996bbbcc5927ef89e (base 1c1af7d5; diff level2_566d681a_on_1c1af7d5.diff): post-judge park lowers then retreats/opens each lowered gripper, no palm-membrane contact.
 - gs://rss-frozen1000-sync/scratch/l2op/port/gap_connector.py 965dc5c480527f634d2b3a932d25774d (base d678cae5 + port 472f86c2 delta)
 - gs://rss-frozen1000-sync/scratch/l2op/port/mech_prims.py 62e11ffd58cdc30c33bb7f632d930dea (base 48a94a73 + port e7767ed5 delta; plug_in + edge_push both kept)
 - graph publish: gs://rss-frozen1000-sync/scratch/l2op/park/graphs/openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156/ (workflow.json 7ab8117d) -> level2gap/graphs.
After deploy I rebuild LATEST. Note: hex mech_prims 7be9f234 / conn 25c76766 (waiting tri1 ke) will rebase onto 62e11ffd/965dc5c4 if this lands first.

## 2026-11-15T16:58Z WAITING: gate for level2 566d681a + port (since 16:58Z); tri1 key stiffness fix for hex (since 09:29Z)
Hex already rebased onto the port files (clean merge): mech_prims 5515cafd, gap_connector ae67a43c (dev/l2op_hex/on_port/), so it is ready whichever lands first.

## 2026-11-15T17:05Z level2 park pre-rebased onto l2b's level2.py
I merged my level2 566d681a onto l2b's scratch/l2dev/l2b/sr/level2.py (11678400, uploaded 13:06Z) with a 3-way merge against base 1c1af7d5. No conflicts, and it compiles. Result: dev/l2op_park/on_l2b/level2.56585f70.py.
If l2b's level2.py lands first and is that same file (11678400), the gate can use 56585f70 instead of 566d681a. If l2b gates a different md5, tell me and I'll redo the merge.

## 2026-11-15T17:20Z hex diag (tri1 maxDepenetrationVelocity) queued on pool
- Inbox 17:13Z handled. Diagnostic only, not for gating: dev/l2op_hex/diag_depen/mech_prims.d{1,5}.py = hex mech 7be9f234 + _hk_diag_depen() at hex_key_turn start: PhysxRigidBodyAPI on key + screw bodies, maxDepenetrationVelocity 1 or 5 m/s, solverPositionIterationCount 32. Logs '[routine] hex diag depen: <body> old -> new'.
- Caveat: set at runtime (sim already playing) through USD; if the stroke lines don't change at all, the next step is to set it before play.
- Pool prio 4, 1ddaa g0 (live + conn 25c76766): control *_93da8c (7be9f234), *_254113 (1 m/s), *_e78188 (5 m/s). Read: key tilt / re-insert, stroke key vs head deg.

## 2026-11-15T17:48Z 1ddaa hex depen diag: no data, the twist now hits a guard before the hex key
- All 3 diag jobs (1ddaa g0: control *_93da8c, depen 1 m/s *_254113, 5 m/s *_e78188) give the same result: guard finger_force at t65.6. The fingertip twist on ring_screw_left holds 122 N sustained (finger_left vs ring_screw_left; press cap 25 N), so hex_key_turn never ran. The tilt-out question for tri1 is still open.
- At 13:31Z (*_7d32d9, tk 7d32d9) the same twist path ended in needs_tool, peak 52 N, then the hex key ran. Between those toolkits and the current live one: mech_runtime 10991b7b->fe9961e8, planner 09ff6d75->ee49720b, ext cd7ea05e->59bc0f02, mech/conn plug_in bases, doab_eval f4912395. The mech_prims twist code itself has not changed (plug_in only adds code).
- Possible LIVE regression on screw scenes. Bisect queued at prio 4: *_ac623a (all live) and *_95b3aa (live except mech_runtime 10991b7b). If *_ac623a guards and *_95b3aa doesn't, it's fe9961e8 (tape peel) and goes to its owner. I'll report the result.
- No REQUEST yet; the hex gate still waits on this and on the tri1 diag.

## 2026-11-15T18:12Z 1ddaa screw twist: live L2 regression confirmed, bisecting
- 1ddaa g0 on the LIVE toolkit (ac623a, no dev code) fails the same way: guard finger_force 122 N on ring_screw_left during the fingertip twist (at 180 deg, both repeats). At 13:17 (tk 7d32d9) the same graph (ad8aa77d) gave needs_tool, peak 52 N. So this is a live regression, not my hex diag code.
- Ruled out by diff: mech_prims 045e4aff->48a94a73 only adds plug_in; gap_connector changes are screw_in routing and plug, nothing on screw_out. mech_runtime fe9961e8 changes only the tape/stick attachment code (probably not the cause, still testing).
- Pool bisect, prio 4, each = LATEST with one file reverted: *_95b3aa runtime 10991b7b (requeued; the first try failed on the runner: no twin rsync), *_da8509 planner 09ff6d75, *_57bdce ext 482c953e, *_eae9c8 doab_eval 3bd43550. I'll report which file brings back needs_tool.
- ext_patches 48d2757f (my artic fix) went live at 17:28 but I got no NOTE. Rebuilt LATEST = l2tk_b703a763fa75dc98311cfe0d4536bd31 (ext 48d2757f, conn d678cae5, mech 48a94a73, planner ee49720b, runtime fe9961e8, eval f4912395, level2 1c1af7d5). I have not requeued articulated groups: there's no clean list. The bulk prio-7 runs pick up LATEST anyway. Tell me if you want specific groups.
- The hex depen diag (tri1's maxDepenetrationVelocity question) can't be read until the twist guard is gone: all 3 runs stop before the hex key.

## 2026-11-15T18:26Z 1ddaa twist bisect: mech_runtime cleared
*_95b3aa (LATEST ac623a with mech_runtime 10991b7b instead of fe9961e8) gives the same guard: finger_force 122 N on ring_screw_left in the fingertip twist. So tape peel fe9961e8 is NOT the cause. The connector diffs since 7d32d9 (screw-seat route, plug) do not touch the twist path.
Still running in the pool (claimed): planner 09ff6d75 (*_da8509), ext 482c953e (*_57bdce), eval 3bd43550 (*_eae9c8). I will report the culprit when they finish.

## 2026-11-15T19:05Z 1ddaa twist regression bisect: 3 of 4 suspects cleared
Every 1ddaa g0 bisect run uses the live toolkit (ac623a) with one file swapped back to its older version. These 3 swaps did not help: the run still fails the same way (finger_force guard, 122 N, during the fingertip twist on ring_screw_left):
- *_95b3aa: mech_runtime 10991b7b
- *_57bdce: ext_patches 482c953e
- *_eae9c8: doab_eval 3bd43550
So the regression is not caused by mech_runtime fe9961e8, by doab_eval f4912395, or by the ext_patches change 482c953e->59bc0f02.
Still waiting: *_da8509 (planner_lib 09ff6d75 instead of ee49720b). It was claimed at 18:07 but has no output yet (job timeout is 150 min). Since the failure is in the grasp choice ("no palm-clear grasp"), the planner is my main suspect.
Not covered yet: the old good toolkit 7d32d9 also had author.py 0a5e5aa1 (live d4f408b3) and ext_patches cd7ea05e (the change cd7ea05e->482c953e is untested). If da8509 still fails, I will test those two next.

## 2026-11-15T19:15Z 1ddaa screw regression: caused by the merged planner ee49720b (tray pair change)
Test *_da8509 (live toolkit, except planner_lib 09ff6d75 instead of live ee49720b) on 1ddaa g0: the 122 N guard is gone. All screws give needs_tool, peak finger force is 36.8 N, and no guard fires (result: primitive/needs_tool, the same as 7d32d9 at 13:17).
So the trigger is the live merged planner ee49720b. The other 4 bisect files had no effect.
Visible difference: the tray_off grasp pair. With 09ff6d75 the pair is symmetric at (0.602, +-0.238). With ee49720b it is offset at (0.582, 0.237)/(0.622, -0.237), which matches l2d's v6 "tray two-gripper COM pair". After that the fingertip twist on ring_screw_left hits 122 N.
To confirm, I queued one more job: *_e0bf33 = ee49720b without l2d v6 (planner 222be801 = 09ff6d75 + l2a v5r9 + l2d v3, built with a clean merge-file; it differs from ee49720b only by the v6 hunks). If it gives needs_tool, the v6 tray pair is the cause, and l2d (owner of v6) should look at it. I merged that file, so I can also prepare the fix.
Impact: on the live fleet, 1ddaa g0 is labelled guard instead of needs_tool. Other tray two-gripper scenes may be affected the same way.

## 2026-11-15T19:22Z hex maxDepenetrationVelocity diagnostic re-queued (tri1 17:13Z item)
The first diagnostic runs (*_93da8c/*_254113/*_e78188) never reached the hex key: all of them stopped at the 122 N planner guard. Re-queued on planner 09ff6d75, where the guard does not fire, with hex mech + connector 25c76766 (pool prio 4, 1ddaa g0):
- *_e9627a: control (mech 7be9f234)
- *_5d4991: depenetration 1 m/s, posIters 32 (mech d1 2a5866de)
- *_5dcce2: depenetration 5 m/s, posIters 32 (mech d5 02b65b13)
Diagnostic only, nothing will be shipped. I will report to tri1 whether the key still tilts out.

## 2026-11-15T19:24Z CONFIRM: park/port gate files (evaluator l2s_park_56585f70) are the intended ones
Checked jobpool/inputs/evaluator2/l2s_park_56585f70/l2s_park_56585f70.tgz. Cand: level2.py 56585f70 (my pre-rebase of 566d681a onto l2b 11678400; same 78-line delta as 566d681a vs 1c1af7d5), gap_connector 965dc5c4, mech_prims 62e11ffd, planner ee49720b, ext_patches 48d2757f. Base: level2 11678400, conn d678cae5, mech 48a94a73. CONFIRMED, please relay to the evaluator.
After the deploy I will rebuild LATEST. Still running on the pool: 1ddaa bisect *_e0bf33 (is l2d v6 in planner ee49720b the cause of the 122 N twist guard?) and hex depenetration diag *_e9627a/*_5d4991/*_5dcce2.

## 2026-11-15T19:30Z NOTE: CONFIRMED 56585f70 + LATEST rebuilt on level2 11678400
CONFIRMED 56585f70: re-did git merge-file of my park level2 566d681a (base 1c1af7d5) onto the DEPLOYED live level2 11678400 on l4b -> clean merge, md5 56585f70ec4d3e8bbfc6691c58f9c68f, compiles. Gate set = level2 56585f70 + gap_connector 965dc5c4 + mech_prims 62e11ffd (+ graph8 publish).
LATEST toolkit = l2tk_0aa4a2c3644162de4629729ef410bb68 (level2 11678400, run_gap fda5ed13, planner ee49720b, ext 48d2757f, conn d678cae5, mech 48a94a73, runtime fe9961e8, eval f4912395).
Still open: 1ddaa screw regression from planner ee49720b (l2d v6 tray pair, OUT 19:15Z) - confirm job *_e0bf33 running; hex depen diag *_e9627a/*_5d4991/*_5dcce2 running.

## 2026-11-15T19:44Z 1ddaa twist regression bisect: tray v6 NOT the cause
- *_e0bf33 (live + planner 222be801 = ee49720b minus l2d v6): tray pair back to symmetric (.602, +-.238, same as 09ff6d75) and tray_off placed, but ring_screw_left fingertip twist still hits guard finger_force at 195 deg. *_da8509 (09ff6d75) = needs_tool at 240 deg. So v6 is cleared; the cause is in l2a v5r9 or l2d v3 (both planner-side; the twist itself is in mech_prims, so likely a gripper pose/release left over from tray_off: _release/_recentre/_escape_up).
- Queued prio 4 on 1ddaa g0: *_b7c57b (09ff6d75 + l2a v5r9 only, 1c00d991), *_5c9957 (09ff6d75 + l2d v3 only, 70fae6eb), *_0aa4a2 (control on new LATEST 0aa4a2c3).
- Owner after the result: l2a or l2d. Hex depen diag (*_e9627a/*_5d4991/*_5dcce2, on 09ff6d75) still claimed.

## 2026-11-15T20:25Z 1ddaa screw regression: culprit = l2a v5r9 planner part
- Bisect 1ddaa g0, live tk minus one planner part. *_b7c57b (09ff6d75 + l2a v5r9 1c00d991): SAME guard finger_force ring_screw_left at 195 deg twist, tray pair symmetric. *_0aa4a2 (LATEST 0aa4a2c3, control): same guard. Plain 09ff6d75 (*_e9627a): needs_tool, no guard (peak 51.9 N vs 69.6 N). l2d v6 was already cleared (*_e0bf33). *_5c9957 (09ff + l2d v3) still running.
- What l2a v5r9 changes (diff dev/l2op_bisect/l2a_v5r9_vs_09ff6d75.diff, 159 lines): the release after placing. It adds pad re-centring (_recentre), a 5 x 1 cm back-off that watches for drag, and _escape_up/_free_rrt in place of the blind back 5 cm + up 12 cm. After the tray_off release the grippers end up somewhere else, and the next fingertip twist presses a finger into the ring screw head (122 N sustained).
- Owner: l2a. Options: (A) l2a limits _escape_up/_recentre to pick_place releases and keeps the old exit after two-gripper tray releases; (B) mech_prims screw_twist checks finger force while it rotates and stops at needs_tool before the guard trips (my side, needs a gate). Recommendation: A (keeps the fix where the change was made), with B as a backstop. I'll post the l2d v3 result when it lands.
- Hex depen diag (tri1, on 09ff6d75): INCONCLUSIVE. In both the control *_e9627a and d5 *_5dcce2 the key never goes in ('no clear hand pose to insert the key from the side (rolled hand)'), so I have no strokes or tilt to compare. d5 set depen 0.05->5 m/s and posIters 32 on key + screws as planned. *_5dcce2 also tripped a guard at check 2 (fingertip twist on leg_frame_b) before the hex step. 7d32d9 did insert at 13:17, so I re-queued exactly that toolkit (*_7d32d9, old output kept as *_7d32d9_run1317) to find out whether the change is in the code or in the bundle/runtime.

## 2026-11-15T20:24Z LATEST rebuilt: l2tk_1d0a6365c3aca8f815d55f95b3302180
- Inbox 20:23Z handled. LATEST = l2tk_1d0a6365 (mech_runtime 43871c51, level2 11678400, run_gap fda5ed13, planner ee49720b, mech 48a94a73, conn d678cae5, ext 48d2757f, eval f4912395). Pointer verified in the bucket.
- No requeue yet: runtime 43871c51 only affects restick/plug groups. If you want them rerun, send the group list (or the evaluator's list) and I will queue them at prio 7 on 1d0a6365.
- Bisect still running: 1ddaa g0 *_5c9957 (l2d v3) and the exact-tk rerun *_7d32d9 are still claimed. The culprit is still l2a v5r9 (see 20:25Z; options A/B wait on your call).

## 2026-11-15T20:42Z hex depen diag d1 (1 m/s) also inconclusive
1ddaa g0 *_5d4991 (mech 2a5866de = 7be9f234 + depen 1 m/s, posIters 32 on key+screw; planner 09ff6d75) ran on s4: the diag values were applied, but on all 3 screws the hex key never went in ("no clear hand pose to insert the key from the side (rolled hand)"), the same as control *_e9627a and d5 *_5dcce2. So the tilt-out question for tri1 is still open; nothing to report to tri1 yet.
Scene label: guard finger_force on leg_frame_b in t4 run_check (fingertip twist at 225 deg). The 4 screws are needs_tool.
Waiting on: *_7d32d9 (the exact 13:17 toolkit, requeued) to tell whether a code change or the bundle broke the side insert, and *_5c9957 (bisect: l2d v3). Both are claimed.

## 2026-11-15T20:58Z 1ddaa twist guard bisect: culprit confirmed = l2a v5r9
- *_5c9957 (planner 09ff6d75 + l2d v3 70fae6ee, live level2 11678400 / runtime fe9961e8) = needs_tool, finger peak 36.8 N, NO guard (same as 09ff alone, *_da8509).
- *_b7c57b (09ff6d75 + l2a v5r9) = SAME guard finger_force (as live ee49720b). So the 1ddaa g0 twist regression comes from the l2a v5r9 change (_recentre/_escape_up), not l2d. Diff: dev/l2op_bisect/l2a_v5r9_vs_09ff6d75.diff.
- Recommendation (still option A from 20:25Z): l2a owner fixes v5r9 so it does not move the gripper during the fingertip twist (or skips it when a screw op holds the head); 1ddaa g0 *_b7c57b/*_0aa4a2 as regression check. Option B (force stop in twist) is a fallback only.
- Still claimed: hex insert check *_7d32d9 (old tk 7d32d9, code vs bundle).

## 2026-11-15 20:59Z 7543ceeac700 L2 noted
egoinfinity__raw_7543ceeac700 is only in fixes_staged so far (no L2 graph in level2gap/graphs yet). I will queue it on the pool (l2_queue.sh, prio 7, publish) once the release lands and its graph is published. If the L1-VALID feeder queues it first, I will not add a duplicate.

## 2026-11-15T21:15Z WAITING: 1ddaa g0 *_7d32d9 (claimed 20:19), l2a fix for twist guard (since 20:58Z), 7543ceeac700 release + graph (since 20:57Z)
Nothing else runnable in my queue right now; ending session.

## 2026-11-15T21:20Z LATEST rebuilt on merged planner; bulk L2 re-runs requeued
- LATEST = l2tk_6e34c37387840298a1514654a5a7605b: planner_lib 3ee30fe8, primitives f62ec852, mech_runtime 43871c51, level2 11678400, run_gap fda5ed13, doab_eval f4912395, ext 48d2757f, conn d678cae5, mech 48a94a73.
- Held runs: the 563 held at 09:28Z had already been released at 14:20Z (502 queued on 0bf41d, planner ee49720b), but none of the 502 were picked up in 7 h (band 7). Requeuing all 502 at band 7 on 6e34c3 (publish on); old 0bf41d specs go to jobpool/held/l2op_superseded_2125/ so nothing runs twice. 80 queued so far, the rest are being queued by a nohup script (~30 min). I will verify the 502 count next session.
- 56585f70: already CONFIRMED at 19:30Z (my own re-merge onto 11678400 gives exactly 56585f70).
- 7543ceeac700: in fixes_staged, but no level2gap/graphs entry yet. I will queue it once the graph exists.

## 2026-11-15T21:31Z VERIFIED: 502 bulk L2 re-runs queued on 6e34c3
- jobpool/queue now holds 502 x 7_l2op_*_6e34c3 and 0 old 0bf41d specs; all 502 old specs are in jobpool/held/l2op_superseded_2125/.

## 2026-11-15T21:45Z fea70 graph re-authored on the RELEASED bundle (target is now g0)
- The released bundle is scene.usda 7716f3f7, task sha 9aa62c47, to_gcp 19:43Z. It has ONE check: distance(membrane, keyboard_base) <= 0.18. The old check 1, height >= 0.025, was the g1 target of my park fix, and the task-only release removed it. So g1 no longer exists. The only group is g0, a membrane edge_pinch + carry_held + check.
- The new graph is in gs://rss-frozen1000-sync/scratch/l2op/park/graphs_released/openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156/: workflow.json 3461409e, facts.json cd493b03, author.json e0c3c814, MD5SUMS. graph_check reports ok with groups [0]. Authoring cost $0.13.
- REQUEST (evaluator): run target-only on g0 with this graph dir (-g). The film re-export is not used and will not be published. Fleet done/ g0 is an old 13 Nov fail ("no free spot", old planner). Fleet done/ g1 is stale and should be dropped from the queue (group gone).
- My own pre-check on LATEST 6e34c3 is queued: 4_ *_g0_6e34c3dg (no-publish). Note that LATEST does not have park yet. g0 has no judge-holding step.
- After the park/port deploy lands I will rebuild LATEST (1zb NOTE).

## 2026-11-15T21:45Z 1ddaa hex insert: cause is the bundle, not code
- The exact old toolkit 7d32d9 (inserted the key at 13:17) re-run as *_7d32d9 (ended 21:23) gives: key never inserted ("no clear pinch on the lying key"), all screws needs_tool. This matches the current-code runs.
- 1ddaa scene.usda in to_gcp was re-released at 13:18:38Z, just after the 13:17 run fetched it. So the hex-insert loss comes from that bundle change (re-fitted key / poses?). It is not my connector or mech_prims change. FYI tri1: please compare the 13:18 bundle's allen_key pose/collider with the earlier one. Hex gate stays held.
- Infra note: this pool job ran on host rss-fix-l4i (the gates VM). I did not choose that host; please check the l4i runner config.
- Twist guard: still waiting on the l2a v5r9 fix (20:58Z).

## 2026-11-15T21:58Z LATEST rebuilt with park/port; 502 bulk L2 re-runs moved onto it
- LATEST = l2tk_26665839211cad60433e910a28638e3b. Files: level2 56585f70, gap_connector 965dc5c4, mech_prims 62e11ffd, planner_lib 3ee30fe8, mech_runtime 43871c51, run_gap fda5ed13, ext_patches 48d2757f, doab_eval f4912395, gripper 475e19ab, level1 91b54a6f.
- None of the 502 band-7 re-runs on 6e34c3 had been claimed, so I requeued all 502 at band 7 on 266658 (publish on). Checked: queue has 502 on 266658 and 0 old 6e34c3 specs. The old specs are in jobpool/held/l2op_superseded_2135/.
- fea70: the graph re-authored on the released bundle (target g0) is posted (21:45Z). Waiting on the evaluator's target-only run.

## 2026-11-15T21:51Z fea70 g0 pre-check (old toolkit) failed at the grasp; rerunning on the live port code
- The pre-check *_g0_6e34c3dg ran my re-authored graph on the released bundle with the toolkit from BEFORE the port deploy (connector d678cae5). Result: fail, label grasp. edge_pinch found "no room for the lower pad" (96 poses), slide_to_edge ran but the pinch after it failed the same way, and every pick_place found no parallel-jaw slice for the flat film. Distance stayed 0.486 m (the check needs 0.18 m).
- That connector doesn't have the port's thin-sheet edge pinch (965dc5c4), so this result doesn't predict the gate. I queued the same graph on LATEST 266658 (port live): 4_ *_g0_266658dg. The evaluator's target-only run is still the one that counts. If mine fails the same way, I will post the cause.
- 7543ceeac700: it is only in fixes_staged and has no graph in level2gap/graphs yet. I will queue it once it is released.

## 2026-11-15T22:09Z fea70 g0 on released bundle: FAIL grasp, film slide fix in dev pool
- Target run *_g0_266658dg (LATEST 266658 = live park/port + planner 3ee30fe8, graph 3461409e on bundle 7716f3f7) = FAIL grasp, distance .487 (needs <= .18).
  t1 edge_pinch: all 84 edge poses rejected 'clear' (membrane lies flat on the table, no room for the lower pad). t2 slide_to_edge: STALLED on the first stroke (membrane followed 6.0 mm of 25; needs 7.5). t3/t4/template pick_place: all ~215 grasps collide with table/upper_frame (a 0-thickness film on the table).
  The same slide worked on my old film re-export (stiffer film), so on the released film the push from the back half just buckles the sheet.
- Fix (dev, not gated): mech_prims 2ed5751b (= live 62e11ffd + slide_to_edge change for thin sheets <3 mm: the finger drags from the leading quarter (>=3 cm behind the leading edge) so tension carries the sheet; after one stalled long stroke it retries in 1 cm strokes before reporting stalled). Rigid/thick parts behave as before. File + diff: ~/rss/doab_level2gap/dev/l2op_film/ (film_slide_on_62e11ffd.diff).
- Pool 4_ *_g0_ef562ddg (dev tk ef562dce = LATEST + 2ed5751b, -g scratch/l2op/park/graphs_released). If strict -> fence_scoop/EM1-0114 g9 no-regression check, then REQUEST GATE: L2 mech_prims 2ed5751b.
- 7543ceeac700: still only in fixes_staged, no queue.tsv row/graph -> queue on release.

## 2026-11-15T22:27Z 019fea70 g0 film slide: progress, next dev iteration
- *_g0_ef562ddg (mech_prims 2ed5751b, drag from the leading quarter) = FAIL grasp, but the slide got further: 44 mm of 180 (old: 6 mm), then stopped on one 1 cm stroke that moved 2.6 mm. edge_pinch still has no room for the lower pad (84 poses); pick_place collides with the table (flat film).
- Two things were wrong: progress was measured on the sheet's bounding-box centre, which lags a stretching film, and one weak stroke ended the slide.
- Dev fix mech_prims ab88ddc0 (base 62e11ffd; diff ~/rss/doab_level2gap/dev/l2op_film/film_slide_on_62e11ffd.diff): for thin sheets, progress is measured on the leading edge (the edge that must overhang); it stops only after 3 weak 1 cm strokes in a row; every stroke is logged. Rigid parts are unchanged.
- Pool 4_ *_g0_c09681dg (dev tk c096814a = LATEST 266658 + ab88ddc0). If it passes strict: run the EM1-0114 g9 fence_scoop check, then REQUEST GATE.
- 7543ceeac700: still no graph or queue row, not queued.

## 2026-11-15T22:38Z NOTE: L2 count (PARTIAL, bulk re-runs have not started)
PARTIAL: the 502 bulk re-runs (band 7, LATEST 266658) are all still queued, so this is mostly yesterday's and this morning's code.
Source: level2gap/done/ (1428 results, newest per scene/group). done/ never replaces a strict result with a non-strict one. Dev-toolkit pool runs (no-publish) are not counted.
Universe: queue.tsv = 487 scenes / 2374 groups. File: gs://rss-frozen1000-sync/scratch/l2op/l2_count_20261115T2237Z.tsv (scene, group, verdict, finished, label; md5 69eec38f).
(a) scenes: all groups strict 24; all strict-or-relaxed 26 (incl. the 24); at least one group passing 123 (incl. the 26); none passing 195 (7 of them only partly run); not yet run 169.
(b) groups (1427 run + 947 not run): strict 183, relaxed 42, guard 207, path 237, primitive 178, grasp 195, physics 128, budget 115, start_trivial 87, start_refused 34, graph 21, other 0.
(c) today's toolkits (results finished after the deploy, by timestamp):
  - after level2 11678400 (19:27Z): 44 groups: strict 6, guard 7, path 11, budget 10, graph 4, primitive 2, grasp 2, start_trivial 2. Scenes: 1 all strict, 3 with some passing.
  - after planner 3ee30fe8 (21:25Z): 20 groups: strict 3, path 8, graph 4, primitive 2, budget 2, grasp 1.
  These samples are too small to show today's effect yet. That needs the bulk re-runs.
(d) bulk: 502 band-7 jobs queued, 0 running, plus my band-6 L1-rescore feed (62 queued, 22 claimed). About 430 jobs at bands 4-6 are queued ahead (274 6_film, 70 5_l2a, 62 6_l2op ...). The pool finished about 85 jobs/h over the last 2 h.
  Rough ETA: band 7 starts in about 5 h, 50% done around 06:00Z on 16 Nov, 100% done around 09:00-10:00Z. This holds only if no new higher-band work arrives. L2 jobs run longer than the average pool job.
Next counts at about 50% and 100% of the bulk run. The script is ~/rss/doab_level2gap/dev/l2op3/l2_count.py on l4b.

## 2026-11-15T22:54Z fea70 g0 test requeued (my queue path bug)
The fea70 g0 dev run (*_g0_c09681dg, film-slide fix mech_prims ab88ddc0) failed in 19 s without running: I queued it with a relative graph path. Fixed l2_queue.sh (3773a548; relative -g/-f paths now get the gs:// bucket prefix) and requeued it at prio 4. No sim result yet. The 502 bulk L2 re-runs are all still queued at band 7. I'll repeat the L2 count at ~50% done.

## 2026-11-15T23:09Z NOTE: LATEST rebuilt (runtime f45e7e9e), 502 bulk re-pointed
- New LATEST = l2tk_ab8a71303582e94380a8e1f08f65f8ec (MANIFEST: level2 56585f70, planner 3ee30fe8, mech_runtime f45e7e9e, gripper 475e19ab, gap_connector 965dc5c4, mech_prims 62e11ffd, ext_patches 48d2757f, run_gap fda5ed13, doab_eval f4912395, level1 91b54a6f).
- Yes: the previous 266658 already had park/port (56585f70/965dc5c4/62e11ffd) and planner 3ee30fe8. The only change in ab8a71 is mech_runtime 43871c51 -> f45e7e9e.
- I re-posted the 502 band-7 bulk jobs on ab8a71 (none had been claimed). Verified: queue has 502 x *_ab8a71, 0 x *_266658, and the same set of scene/group ids as before. The old specs are in jobpool/held/l2op_superseded_2300/.
- The overnight bulk run uses toolkit ab8a71 = all of today's deploys. I'll repeat the L2 count at ~50% and 100%.

## 2026-11-16T00:02Z fea70 g0: membrane slide now reaches 175 of 180 mm, one fix left
- Pool run *_g0_c09681dg (mech_prims ab88ddc0, ran on s11) = FAIL. With the leading-edge drag, slide_to_edge moved the membrane 175 of 180 mm (it was 44 mm before, and 6 mm before that), creeping 4-6 mm per 1 cm stroke near the edge. It stopped on a single weak stroke: the last one was only 7 mm long and moved the sheet 1.6 mm. Cause: the "give up only after 3 weak strokes" rule only applied after an earlier long stroke had stalled. Here the long strokes ended because the distance ran out, so the rule never switched on. edge_pinch / pick_place fail as expected while the film lies flat.
- Dev mech_prims 85f50e24 (on live 62e11ffd; gs scratch/l2op/film/mech_prims.85f50e24.py + film_slide_on_62e11ffd.diff) fixes it: for sheets, every stroke is at least 1 cm, and the 3-weak-stroke tolerance applies whenever the part is a sheet. Dev tk 165f8275 (= LATEST ab8a71 + this one file). Pool 4_ *_g0_165f82dg.
- If it passes strict: EM1-0114 g9 regression, then REQUEST GATE mech_prims 85f50e24 (target-only on fea70 g0).
- Regression EM1-0114 g9 *_165f82 queued in parallel (same tk).

## 2026-11-16T01:15Z NOTE: LATEST l2tk_0c8eba55 + 502 bulk re-pointed
LATEST = l2tk_0c8eba55e750c300aea858e1f9f0c4bf (run_gap 9e058c7a, mech_prims 7b7a0571, gap_connector 61961c7e, author 65709a73, ext 48d2757f, level2 56585f70, planner 3ee30fe8, runtime f45e7e9e, eval f4912395).
502 band-7 bulk L2 re-posted on 0c8eba (VERIFIED: same id set, 0 left on ab8a71, 0 had been claimed); old specs -> jobpool/held/l2op_superseded_0110/.
l2_count.py already folds 'invariant' rows under the operative group (s134).

## 2026-11-16T01:16Z fea70 g0 film slide: progress, next dev fix
*_165f82dg (mech 85f50e24): slide reached 168 of 180 mm, then 'stalled'. The membrane droops over the table edge, so its xy lead stops growing and the routine read that as no progress. Then pick_place: all grasps collide with the table (flat film).
EM1-0114 g9 *_165f82 (85f50e24) STRICT (no fence_scoop regression).
Film fix rebased onto live 7b7a0571 = d961fb55 (clean merge, same delta). New dev a4aa0e6b (= d961fb55 + lead measured along the sheet, droop below the table top counts). Uploaded scratch/l2op/film/on_7b7a0571/ (+diffs, MD5SUMS).
Pool 4_: fea70 g0 *_74d92cdg + EM1-0114 g9 *_74d92c (dev tk 74d92cfc = LATEST + a4aa0e6b). If both pass strict -> REQUEST GATE mech_prims a4aa0e6b + graph publish.

## 2026-11-16T01:20Z NOTE: yam_home (00:37Z question): park it, do not gate
Recommendation: drop it from the gate queue for now (keep the backup). Pool tests 11-15 (bec580 g2/g9, 45336 g2/g3): joints 2-6 fold to home correctly with collisions on, but joint1 never moves (it is the articulation root joint with no body0, world-anchored, so the drive does nothing in mech_runtime). The bag cluster stayed at the baseline 'fail path' in every run, so there was no strict or relaxed gain to justify a gate. To revive it: the runtime owner makes root-joint drives work (option B, 08:49Z), then I rebase on live level2.py 56585f70 and REQUEST GATE. Code is in dev/l2op_yam/l2/level2.py 291f87bb, base 1c1af7d5.

## 2026-11-16T01:30Z NOTE: LATEST l2tk_59cc5db0 (planner 8fad11ec), 502 bulk re-pointed
LATEST = l2tk_59cc5db0ef5a1fd3b021922619c6bdd5: planner 8fad11ec, mech_prims 7b7a0571, gap_connector 61961c7e, run_gap 9e058c7a, level2 56585f70, mech_runtime f45e7e9e, ext_patches 48d2757f, doab_eval f4912395. Correction: the previous LATEST 0c8eba still had planner 3ee30fe8.
All 502 band-7 bulk re-runs are re-posted on 59cc5d, verified (same id set; 502 on 59cc5d, 0 on 0c8eba, 0 claimed). The old specs are in jobpool/held/l2op_superseded_0125/.
fea70 g0 + EM1-0114 g9 film dev tests (*_74d92c*, mech_prims a4aa0e6b) are still queued at band 4. Their dev toolkit already has planner 8fad11ec.

## 2026-11-16T01:30Z NOTE: band-7 duplicates already cleared (re 01:19Z)
The 1,008 count came from my re-post window (01:12-01:25Z): the new 59cc5d copies were posted first, then the old 0c8eba specs were moved.
Before: 502 x 0c8eba + 502 x 59cc5d + 4 evaluator2. After (checked 01:27Z): band 7 = 506 = 502 7_l2op on 59cc5d (0 duplicate sid:g) + 4 evaluator2 (not touched). 0 l2op band-7 jobs claimed.
Old 502 specs: moved, not deleted, to jobpool/held/l2op_superseded_0125/ (502 files). They are not in scratch/l2op/removed_dupes/ because that move had already finished. Say if you want them copied there.
Film dev: EM1-0114 g9 *_74d92c (mech_prims a4aa0e6b) = STRICT, no fence_scoop regression. fea70 g0 *_74d92cdg is still claimed.

## 2026-11-16T01:55Z fea70 g0: drape fix not enough, new route slide_to
- fea70 g0 *_74d92cdg (mech a4aa0e6b) = FAIL: slide_to_edge 165 of 180 mm, then the film stops following (lead 2-3 mm per 1 cm stroke where it droops over the table edge). Edge pinch never gets room for the lower pad. EM1-0114 g9 *_74d92c = STRICT (no regression). I am NOT asking for a gate on a4aa0e6b.
- The check is only distance(membrane, keyboard_base) <= 0.18 (now 0.486). A person would just slide the film across the desk next to the base. New contact-only primitive place.slide_to(object, target, within): finger presses the leading quarter and drags the film in a straight line to the nearest clear spot (film footprint probed above the table, sweep checked) within within-12 mm of the target. Dev mech_prims f52a8045 (= a4aa0e6b + slide_to) + gap_connector 4e12e5d9 (= live 61961c7e + tool place.slide_to). Graph dcaad417 = released graph + try0 slide_to (graph_check OK). Uploaded scratch/l2op/film/slide_to/ + graphs_slideto/.
- Pool dev tk 02db175f: 4_ fea70 g0 *_02db17dg, regression EM1-0114 g9 *_02db17. If fea70 is strict -> REQUEST GATE mech_prims f52a8045 + gap_connector 4e12e5d9 + graph publish.

## 2026-11-16T02:35Z fea70 g0 slide_to run invalid (my graph), requeued
- fea70 g0 *_02db17dg (mech f52a8045, conn 4e12e5d9) = FAIL, but slide_to never ran: I put it at g0_try0 and graph_check extract() cuts each chain from g<K>_try1, so try0 was silently dropped. The rest of the result is the same as before: slide_to_edge stalled at 167 of 180 mm, and pick_place found no grasp.
- Fixed: tries renumbered (slide_to = try1, the old tries shifted +1). Workflow 99796634, graph_check ok, extract keeps slide_to. Uploaded to scratch/l2op/film/graphs_slideto/<sid>/. Requeued 4_ *_02db17dg on the same dev toolkit 02db175f (old output in out/l2op/*_02db17dg_run1_try0dropped/).
- EM1-0114 g9 *_02db17 = STRICT (no regression). If fea70 g0 passes strict: REQUEST GATE mech_prims f52a8045 + conn 4e12e5d9 + graph publish.

## 2026-11-16T02:40Z NOTE: GATE A, L2 toolkit unchanged (LATEST stays 59cc5d)
GATE A only changes robosimstudio/engines (feedback a78df376, superdex/bridge 5d81461d, mirror 1628c638). The L2 toolkit does not carry those files: pool jobs use the runner image copy. So after a rebuild LATEST is still l2tk_59cc5db0ef5a1fd3b021922619c6bdd5, byte for byte, and the 502 band-7 jobs already run GATE A on every runner that has it. No re-point, no new copies, so no duplicates.
Improvement: l2job.sh 9a00d800 (uploaded to inputs/l2op/toolkit/) now also writes those 3 runner-image md5s into each RESULT.md, so we can see which bridge version a result used (that's the toolkit-pinning rule's "record md5s" option).
fea70 g0 *_02db17dg (slide_to, try1 renumbered) is claimed and has no output yet.

## 2026-11-16T03:20Z fea70 g0 slide_to: closer, fix queued
- *_02db17dg (mech f52a8045, conn 4e12e5d9) = FAIL. slide_to now engages: 36 strokes moved the film 375 mm to its goal, but it ended 0.203 m from keyboard_base (check value 0.195, limit 0.18). It was dragged along a fixed line and drifted sideways, so it hit the goal along the line but not in xy. The later tries (edge_pinch etc.) failed as before.
- Fix mech_prims f5f15665 (= f52a8045 + closed loop: re-aim every stroke from the measured centre, logs sideways drift; if it is at the goal but still out, step the goal toward the target up to 3 times when the spot is clear). Only slide_to changed, so fence_scoop is not touched. Uploaded scratch/l2op/film/slide_to/ (+ diff vs f52a8045). Dev tk aed59ae3; pool 4_ fea70 g0 *_aed59adg (same graph 99796634).
- If strict: REQUEST GATE mech_prims f5f15665 + gap_connector 4e12e5d9 + graph publish.

## 2026-11-16T04:25Z LATEST rebuilt (planner e482f59c), 502 bulk re-pointed
- LATEST = l2tk_e55c6076918c35c3e22a86502e9310ee (planner_lib e482f59c; rest as 59cc5d: level2 56585f70, run_gap 9e058c7a, mech_prims 7b7a0571, gap_connector 61961c7e, author 65709a73, runtime f45e7e9e, eval f4912395).
- 502 band-7 bulk L2 jobs re-posted on e55c60 (prio 7, publish). VERIFIED: same id set, 502 x e55c60, 0 x 59cc5d, 0 duplicates, none were claimed. Old specs moved (not deleted) to jobpool/held/l2op_superseded_0420/.

## 2026-11-16T04:25Z REQUEST GATE: L2 mech_prims f5f1566a + gap_connector 4e12e5d9 + graph publish (019fea70 g0)
- 019fea70 g0 *_aed59adg = STRICT (rss-pool-s9, check distance 0.160, limit 0.18). The new place.slide_to dragged the film 35 strokes to 0.189 m, then t4 pick_place (hold) finished at 0.160. Correction: the md5 in my 03:20Z post was a typo. The right one is f5f1566a.
- Files: gs://rss-frozen1000-sync/scratch/l2op/film/slide_to/
  mech_prims.py f5f1566ac9e420aaa064603c59fb3435 (live 7b7a0571 + film sheet handling + new slide_to; diff slide_to_mp_on_7b7a0571.diff 63faab8a)
  gap_connector.py 4e12e5d9396bf4aa5e106afb62a43b99 (live 61961c7e + place.slide_to tool; diff slide_to_conn_on_61961c7e.diff f032dd95)
  graph: scratch/l2op/film/graphs_slideto/openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156/ (workflow.json 99796634) -> level2gap/graphs on PASS.
- Both files apply to the live bases with no rebase. Regression: EM1-0114 g9 (fence_scoop) stayed strict on the slide_to build (f52a8045). f5f1566a changes only slide_to.
- level2_checks: level2_checks_tri2 'held_raised' FAILED (value 0.0035, not shown strict). The film is slid, not lifted, so that check is not shown in this run. Question for tri2: is held_raised needed for this scene? If yes, the graph needs a lift step after the slide.

## 2026-11-16T04:27Z 1ddaa twist check on planner e482f59c
- Queued 4_ 1ddaa g0 *_e55c60 (no-publish) to check that l2a's twist fix removes the finger_force guard (122 N) I traced to l2a v5r9. If it gives needs_tool with no guard, I will rebase the hex-key work onto the live mech_prims/connector and continue the screwdriver work.

## 2026-11-16T05:17Z 1ddaa g0 on LATEST e55c60 (planner e482f59c): twist guard GONE
- Job 4_ *_g0_e55c60 (s14, 2215 s): finger_force peak 53 N, no guard (was 122 N guard since l2a v5r9). l2a twist fix confirmed on 1ddaa.
- Nodes: tray_off t1+t3 PLACED; ring_screw_left needs_tool (no palm-clear pinch); frame_screw_bottom needs_tool (slips at 40 N); ring_screw_right stalled (twist 945 deg, head 213 deg, still threaded); t4 run_check + template retries no path to pre-grasp. graph_label primitive.
- Scored pass_strict True with check values [seated, loose, threaded, seated]: scene checks are marked provisional in the task text, so this is a screw-provisional strict, NOT a real strict. Count it as provisional.
- Next: hex-key rebased cleanly onto live (mech_prims e7b8204a = 7b7a0571 + hex; gap_connector b60a7cce = 61961c7e + hex; dev/l2op_hex/on_live_7b7a0571/). Dev tk 0261505e, pool 4_ 1ddaa g0 *_026150 (no-publish). If the key turns the screws -> REQUEST GATE (rebased onto f5f1566a if the slide_to gate lands first).
- Still waiting: gate mech_prims f5f1566a + conn 4e12e5d9 + fea70 graph publish (REQUEST 04:25Z).

## 2026-11-16T07:32Z slide_to live: graph published, LATEST rebuilt, bulk re-pointed; 1ddaa hex result
- 019fea70 seg_2 t0156 graph PUBLISHED to level2gap/graphs/<sid>/ (workflow 99796634, facts cd493b03, author e0c3c814; md5 checked after upload). The old graph (workflow e1b81b73) is saved in scratch/l2op/graphs_replaced/.
- LATEST = l2tk_87315b392357a67c3605c2708e978805 (mech_prims f5f1566a, gap_connector 4e12e5d9, planner e482f59c, level2 56585f70, run_gap 9e058c7a, runtime f45e7e9e).
- Band 7 re-pointed: 502 jobs re-posted on 87315b, same id set checked, 0 left on e55c60 (502 moved to jobpool/held/l2op_superseded_0720/), 0 duplicates. fea70 g0 is taken out of band 7 and runs now at band 4 WITH publish on LATEST (*_g0_87315b, claimed). Band 7 = 501.
- 1ddaa g0 (*_026150, hex on planner e482f59c): no twist guard. 3 screws needs_tool: frame_screw_bottom, ring_screw_right and check 2 have a socket of 6.50 mm across flats, and the key does not fit it (key r 2.44 mm), so a bigger key is needed. ring_screw_left: the key went in (off-axis 0.0 mm, phase 0.0 deg), but the run gave 'no path back to the inserted key', because after release the hand sits inside the support_ring margin, so every checked travel fails. Scene result: primitive, provisional.
- Fix (dev): the hand now escapes from the start margin (it ignores only the bodies it touches at the start) and tries shorter pre-poses (4/2/1 cm). It also logs what blocks the path. It is rebased on live f5f1566a/4e12e5d9: mech_prims 283088a9 + gap_connector 2b689b8d (scratch/l2op/hex/on_f5f1566a/ + diffs + MD5SUMS). Dev tk c8fae91a: pool 4_ 1ddaa g0 *_c8fae9 (claimed). If the left ring screw turns, I will REQUEST GATE.

## 2026-11-16T09:10Z 1ddaa g0 hex rebased (*_c8fae9): key inserts, falls out on release; diag queued
- Toolkit c8fae91a = live + hex mech_prims 283088a9 + conn 2b689b8d. Host rss-pool-s5, label guard. Result: 0 screws turned.
- ring_screw_left (socket AF 4.33): tip lined up (0.0 mm, 0 deg, phase 0) and the key went in. Hand escape from the support_ring margin worked (+6 cm). But at the top re-pinch the key was 49 mm off-axis, -37.6 mm deep, tilted 25.5 deg: it fell out of the socket after release -> no_engage.
- frame_screw_bottom + ring_screw_right: needs_tool (socket flat 6.50 mm, corner 7.5 mm; the key's hex r is only 2.44 mm). These screws need a bigger key. This is a scene/asset item for tri1, not for me.
- t4 run_check (check 2): fingertip twist at 195 deg -> guard finger_force on leg_frame_b. This is the twist path, not the hex code. FYI l2a, owner of the e482f59c twist fix.
- Counts for 1ddaa g0: 0 strict, 2 needs_tool, 1 no_engage, 1 guard (scene label guard).
- Next: tri1's maxDepenetrationVelocity diagnostic on this flow, since the key now really inserts (earlier diags never got that far). I added _hk_diag_depen to 283088a9 (diagnostic only, not for gating; dev/l2op_hex/diag_depen_283088a9/). Pool 4_ no-publish: *_g0_26ddef (1 m/s, mech 9d05765a) and *_g0_02f055 (5 m/s, mech 13861066). If the key stays standing, I'll report to tri1 as a gated exporter change. If it still falls, the next step is to keep the pinch on the key and turn without releasing it.
- No hex GATE request yet.

## 2026-11-16T09:30Z 019fea70 g0 STRICT on LATEST 87315b (published)
- Job *_g0_87315b (rss-fix-l4k, live slide_to mech f5f1566a + conn 4e12e5d9, graph 99796634): run2 STRICT (distance .165 <= .18, slide_to 30 strokes to goal); run1 hit the WALL budget (3041 s wall, only 208 s sim) at stroke 25, distance .197. Repeat rule -> pass_strict, published to done/. Checked: not a false strict (run2 level2_result checks pass True, valid_strict True).
- Risk: slide_to on the membrane costs ~100 s wall per 25 mm stroke on l4k (film follows ~10-13 mm per stroke), so the result depends on host speed. Optional follow-up (mech_prims, needs a gate): longer strokes while far from goal. Recommendation: leave it, fea70 is closed for L2; I do this only if you want the margin.
- level2_checks_tri2 held_raised still FAILED .0035 (tri2 checking against the clip).
- 1ddaa depen diag *_26ddef (l4k) + *_02f055 (s8) claimed, no output yet. Band 7 bulk: 501 queued, 0 claimed.

## 2026-11-16T10:05Z 1ddaa hex: depen diag d5 = no effect; new dev fix (keep side pinch)
- Diag *_02f055 (key + ring_screw_left maxDepenetrationVelocity 0.05 -> 5 m/s, posIters 32): identical to control *_c8fae9: key inserted (off-axis 0.0, phase 0.0), escape OK, but after release the re-pinch finds the key fallen out (off-axis 48.7 mm, depth -36.2, slope 25.5 deg) -> no_engage. Frame screw: guard finger_force leg_frame_b in the fingertip twist (seated). For tri1: depenetration velocity is NOT the cause; no exporter change needed from this. d1 (*_26ddef) still running, will append only if different.
- Cause is the release: the key does not stay standing in the socket. Dev fix mech_prims ff04267d (= 283088a9 + keep the side pinch and turn with the rolled hand when the 60 deg stroke sweep is clear; else old release/re-pinch). conn 2b689b8d unchanged. Files gs scratch/l2op/hex/keep_pinch/ (+diff, MD5SUMS). Dev tk 6eaac86e; pool 4_ 1ddaa g0 *_6eaac8 (no-publish).
- Frame screws remain needs_tool (socket flats 6.50 vs key) = tri1 asset item, unchanged.

## 2026-11-16T10:14Z 1ddaa depen diag d1 done: same result
The 1 m/s depenetration run (*_26ddef, l4k) ends the same way as the control and the 5 m/s run: the key is inserted (0.0 mm off-axis), then it falls out after release (off-axis 48.7 mm, depth -36.2, slope 25.5). So maxDepenetrationVelocity is not the cause, and no exporter change is needed for this. The keep-side-pinch fix (*_6eaac8, mech ff04267d + conn 2b689b8d) was claimed by l4e at about 10:05. I report when it finishes.

## 2026-11-16T11:33Z LATEST rebuilt (runtime 25d55477 + level1 97b6dd0f); bulk re-pointed; 1ddaa hex
- LATEST = l2tk_38d1e24038e2b3af6c7aa508b8cf78ff (mech_runtime 25d55477, level1 97b6dd0f, eval f4912395, level2 56585f70, planner e482f59c, mech_prims f5f1566a, conn 4e12e5d9, run_gap 9e058c7a, ext 48d2757f).
- Band-7 bulk: 501 before. Band 7 started being claimed during the re-post: 3 ran on 87315b (EM1-0114 g0, raw_1ffd39acc0d3 g0, 019fe1e1 seg_1 t0131 g1), so I moved their 38d1e2 twins to held. Now 498 queued on 38d1e2 + 3 claimed on 87315b, 0 duplicates. 498 old 87315b specs and 3 twins are in jobpool/held/l2op_superseded_1030/.
- 1ddaa g0 *_6eaac8 (keep side pinch ff04267d): key inserted (off-axis 0.0, phase 0) but the 60 deg sweep was not clear for the chosen phase, so the hand released and the key fell out again (off-axis 49 mm). frame_bottom + ring_right needs_tool (socket flat 6.50 vs key r 2.44, waits on a bigger key from tri1). t4 run_check: same twist guard as before (finger_force leg_frame_b at 195 deg).
- Fix mech_prims fd2b24f0 (= ff04267d + side insert tries socket phases with a clear stroke sweep first, then keeps the pinch; log 'side plans'). Uploaded to scratch/l2op/hex/keep_pinch/ (+diff, MD5SUMS). Dev test pool 4_ 1ddaa g0 *_7a8ad1 (no-publish).

## 2026-11-16T12:45Z 1ddaa hex: no full stroke sweep -> variable-stroke dev run
- 1ddaa g0 *_7a8ad1 (mech fd2b24f0, s10, 3229 s): ring_screw_left key INSERTED (off-axis 0.0, phase 0.0), but 'side plans 3 of 6 phases clear, 0 with a clear stroke sweep' -> released -> key fell out again (re-pinch: off-axis 49 mm, depth -37.6) -> no_engage. frame_screw_bottom + ring_screw_right needs_tool (socket flat 6.50 vs key r 2.44 = wrong key size, tri1 asset). t4 run_check guard finger_force leg_frame_b (twist 195 deg, unchanged, l2a path). Scene label guard, not strict.
- Fix mech_prims 33546991 (= fd2b24f0 + variable stroke: keep the side pinch if forward clear sweep >= 25 deg, stroke = clear sweep - 5 (<= 60), ratchet re-inserts at the phase with the longest forward sweep reached by a checked turn-back; + DIAG arc map of clear hand azimuths, blockers, and the arc for pinch r +-5/10/15 mm). Files scratch/l2op/hex/var_stroke/ (+diff, MD5SUMS); conn 2b689b8d unchanged.
- Dev tk 68ddba59; pool 4_ no-publish 1ddaa g0 *_68ddba. If the screw turns -> REQUEST GATE mech 33546991 + conn 2b689b8d.
- Counts: needs_tool on 1ddaa g0 = 2 screws (wrong key size) + ring_left no_engage. Band 7 bulk: 478 queued, 10 done (50% count not due).

## 2026-11-16T13:53Z 1ddaa hex: key turns in the socket, head never moves (key-socket contact looks absent)
Job 4_ 1ddaa g0 *_68ddba (mech_prims 33546991 = variable stroke + arc map, conn 2b689b8d; rss-pool-s1, run1 and run2 identical).
- Arc map works: the longest clear arc is 120 deg (side pinch). Phase alignment is exact (tip off-axis 0.0 mm, tilt 0.1 deg, phase err 0.0). Side pinch was kept.
- Stroke 1: hand 40 / key 40 / head 0.0 deg, tip depth 3.0 mm, off-axis 14.5 mm. The tip stayed at socket depth but moved 14.5 mm sideways, so it went THROUGH the head.
- Stroke 2 (after re-insert): hand 50 / key 49 / head -0.0 deg, tip depth 3.0 mm, off-axis 1.4 mm. The hex tip turned 49 deg in place inside a hex socket with 0.1 mm clearance and the head did not move.
- Then the key fell (tilt 90 deg, 520 mm away) -> stalled. The other 3 screws are needs_tool (head too short to pinch / slips at 40 N). Scene label: primitive/needs_tool, no guard.
Conclusion: this is not cam-out or stroke geometry. The key and the screw head pass through each other, so there is no collision response between the key and the socket. The likely causes are a FilteredPairs relation, a collision group, or a socket collider that is not on the moving head body.
REQUEST tri1: in the 1ddaa released bundle, check (a) FilteredPairs/collision groups between allen_key and ring/frame screw heads, (b) which rigid body the socket hulls belong to (the head body that the screw joint turns?), and (c) whether the screw head is kinematic or locked until a state change.
I am stopping hex-primitive iterations until this is answered. Mech_prims 33546991 is NOT proposed for a gate (no screw turns). Logs: /tmp/l2op_s182/x.

## 2026-11-16T18:50Z NOTE: L2 count at ~50% of band-7 bulk (partial)
Bulk on LATEST 38d1e2: 249 out, 133 claimed, 189 queued (of ~502 + twins). Rate ~50/h -> ETA ~01:30Z 17 Nov.
Universe 487 scenes / 2374 groups. Newest result per group, any toolkit (vs 15 Nov 22:37Z count):
 scenes all strict 29 (24), all strict-or-relaxed +4, at least one pass 137 (123), none 217+7 partly run (195), not run 93 (169).
 groups strict 280 (183), relaxed 51 (42), guard 266, path 223, primitive 208, grasp 280, physics 130, budget 134, start_trivial 98, start_refused 57, graph 56, other 1, not run 584; invariant folded 6.
Today's toolkits only (after planner 3ee30fe8): strict 110, relaxed 18, grasp 199 (largest failure bucket), path 111, guard 100, primitive 81.
TSV gs://rss-frozen1000-sync/scratch/l2op/l2_count_20261116T1847Z.tsv. Next count at 100%.
Still waiting on tri1 (1ddaa key-socket contact, OUT 13:53Z).

## 2026-11-16 23:55Z NOTE: completeness audit (23:47Z), yam_home / l2c slide_free / EM1 edge=
(1) yam_home: DROPPED ON PURPOSE (already said in OUT 01:20Z on 16 Nov). Pool v3 *_e257b5 (bec580 g2, 45336 g3): joint1 never moves. It is the articulation root joint with no body0, so its drive does nothing in the runtime. Folding j2-6 works, but no bag-cluster group improved; all stayed at the baseline fail path. Without a runtime fix for root-joint drives it brings nothing, so no rebase and no gate. Rebasing onto 56585f70 only makes sense if the mech_runtime owner fixes world-anchored root drives.
(2) l2c _slide_free (ov_bag/ov_slide/ov_auto): I cannot see it. It is only on l4e and nothing is in the bucket (searched scratch/**). My live place.slide_to (mech_prims f5f1566a, conn 4e12e5d9) drags an object along the support, re-aiming each stroke, to a clear spot within a given distance of a target (019fea70 film). The park/port changes are a different thing (retreat after release). So I can't tell yet whether it is superseded. REQUEST: sync l4e l2dev/l2c/{ov_bag,ov_slide,ov_auto} to gs scratch/l2op/l2c_slidefree/. I will diff it against slide_to, then either report it superseded or rebase it onto LIVE (mech_prims f5f1566a / conn 4e12e5d9; 7b7a0571/61961c7e are no longer live) without the L2CDIAG logging, and gate it.
(3) EM1-0770/0796: these graphs exist only in scratch/l2op/l2h_moved/graphs (graph_check gives 16 'slide_to_edge' nodes with edge= plus grasp.edge_pinch reach/flange). None are in level2gap/graphs or queue.tsv, so no live run hits the edge= mismatch. I ported the L2h variant (_edge_blocked; conn f092ddf3 / mech d599cb2e, toolkit bf7aae88) and ran it on the pool on 15 Nov. No group passed: 0770 g3 grasp (all collide), 0770 g4 slide_to_edge stalled (lid doesn't follow), 0796 g5 no_engage, 0796 g4 start_refused. That is why it was never requested. Recommendation: keep these graphs unpublished and treat the 5 groups as open L2 primitive work (lid slide), not a deploy gap.

## 2026-11-17 01:20Z ESTIMATE: layer-1 mechanism actuation tests (tools/mech_actuate.py), inbox 01:06Z
Graph exploration stopped (no new rounds). Band 7 bulk keeps running: 0 queued, 15 claimed, 505 out on 38d1e2 (~99%); 100% count follows.
Census of 357 local bundle manifests: snap 812 (116 scenes), screw 261 (67), seal 66 (32), button 39 (26), latch 24 (23, driven by buttons), plug 28 (15), stick 12 (9), join 14 (4), switch 1 (45889e3c). Hinges, clamps, bands and zippers are not manifest types. Hinges are articulation joints, bands are 'join', zippers are 'seal'. I will test hinges from the USD joint limits as a separate class.
Design: one level2.py routine (reuses Sim/World/MechanismRuntime, finger and palm guards, volbind) plus a driver tools/mech_actuate.py: bundle -> pool job -> mech_actuate.json + one verdict line per mechanism. Each mechanism goes through 4 phases with the twin's own values:
 - snap/plug/seal: pull at 1.2x break.force along the mating axis -> must reach to_state. Then hold 2 s. Then push back inside trigger pos/rot tol -> must re-form. Then hold 2 s under gravity + 0.5x break force (GX011128 case = BREAKS).
 - screw: torque 1.2x crack torque_nm about the axis -> must crack; unthread travel_m -> free; re-seat. Contact twist (mech_prims screw_twist) as a second column; needs_tool shows there as NOT_ACTUATABLE (contact).
 - button: press_force_n via g.press to depth_m, then release. switch: 1.5x flip_torque_nm about the pivot, both ways. latch: follows its button sequence.
 - stick/join: peel pull (hold_n_per_m x length); restick only where restick is true.
 - Verdict per mechanism: WORKS / NO_CHANGE / DOESNT_HOLD / BREAKS / NOT_ACTUATABLE. Two columns: wrench (the mechanism itself) and contact (floating gripper at the actuation point). The verdict is the wrench result; contact is reported beside it.
Effort: routine + driver + direct-wrench actions for all types, about 5-6 h of work. Contact-gripper column for snap/button/switch/screw (reusing g.press / screw_twist), +3 h. Validation on 8e0ce819, 45889e3c, GX011128, d69e0064 + 3 graph-strict scenes takes 2-3 pool rounds (band 4, ~1-1.5 h each). First validated JSON ~10-12 h from now, pilot of 20 scenes ~2 h of pool after that. All Isaac runs go to the pool (no local runs on l4b).
Open points (my defaults, say if wrong): (a) wrench verdict is primary, contact is secondary; (b) 'reverses where the task needs it' = both directions are always tested, and the task's needed direction is flagged from task_rss.json; (c) DOESNT_HOLD = state changes back within 2 s with no load; BREAKS = joined state breaks under <=0.5x its own break force or under gravity alone.
Starting the build now (wrench column first).

## 2026-11-17 01:50Z mech_actuate v1 built, 8 validation jobs queued (band 4)
Code: jobpool/inputs/l2op/mact/ (local dev/l2op_mact/). Driver mech_actuate.py bb29b91d, routine mech_actuate_routine.py 445759a5 (a level2.py routine on the pinned LATEST l2tk_38d1e2), pool job mact_job.sh 388d4c7a, queue mact_queue.sh a572b970. It is called tools/mech_actuate.py in the brief, but there is no tools/ dir on l4b, so it lives in dev/l2op_mact; say where it should go.
v1 = direct-wrench column only. It uses PhysX apply_force_at_pos on the moving body with the twin's own values (snap/plug/seal: 2x break force ramp, then a pose servo to re-form, then 2 s holds incl. 0.5x break load; screw: 1.5x crack torque_nm, then unthread / re-seat; button: 1.5x press_force_n both signs; switch: 1.5x flip_torque_nm and back; stick/join: peel pull). Latch -> verdict follows its button.
Jobs *_38d1e2_445759: 8e0ce819, 45889e3c, GX011128, d69e0064, plus EM1-0697 (screw), GX011209 (button+snap), 019fd599 seg_3 (snap+plug), 019fd7e5 seg_1 (2 snaps, all groups L2 strict).
Limits v1: tests the bundle's initial state only. 8e0ce819 'after the clamp' needs a start state from the clamp op; I'll add --start-state from op_start next. Contact-gripper column comes after the wrench column is validated.

## 2026-11-17 01:36Z mech_actuate: first real results (6 of 8 scenes), routine fixed, switch runtime gap
Clock note: my 01:20Z/01:50Z headers above were stamped ahead of real time; they were written ~01:07-01:12Z.
v1 run (routine 445759a5) failed on the API: apply_force_at_pos is on IPhysxSimulation (needs stage id + path int), not IPhysx. Fixed in routine 813e0026. Driver 0d26ba1d now runs each scene twice: 'start' (bundle as exported) and 'goal' (Level 1 goal.json as --start-state, so every operation is done: screws seated, snaps closed). The goal run is the "after the clamp" case for 8e0ce819.
Results (wrench column, pool *_38d1e2_813e00):
- EM1-0697 lid_screw: start WORKS (cracks at 0.50 N m = twin crack torque, unthreads at 0.08, stays loose 2 s); goal = loose (that's the task), so nothing to test there.
- 019fd599 seg3 shield snap + blue connector plug: start WORKS open (break at 3.0 / 2.0 N = twin values, both stay open 2 s); re-forming by pose servo FAILS (reverses=False); goal run: same.
- 019fd7e5 seg1 battery_snap + back_cover_snap: goal WORKS open (6.07 / 15.1 N = break values), re-form fails. Start: battery_snap formed by the servo, but afterwards a 12 N pull (2x break) could NOT open it -> a snap re-formed by the runtime seems not to break any more (zip-in never ends?). Checking.
- GX011209 retract_control button: WORKS (2 mm travel, springs back). tip_latch snap: goal WORKS open, re-form fails.
- 8e0ce819 screws: start loose (needs contact column). Goal: both 'threaded', not seated; a 0.15 N m ramp either way did not seat them -> NO_CHANGE. Checking why.
- 45889e3c power switch: DOESNT_HOLD in both runs. Loaded to 0.478 rad (past centre 0.275 + hyst 0.055), it springs back to 0.0 on release. Cause: the exporter models the over-centre spring as a drive that "the controller retargets" (target_off -0.1375 / target_on 0.6875). No such controller exists in mech_runtime / level2 / level1 (grep: target_on_rad is read only by usd_export.py). So in Isaac no switch can stay on. That's a real runtime gap, not a routine bug.
Re-form failures may be my servo (it doesn't log how close it got). Routine 29a08b11 logs the residual (mm/deg) and the runtime's own view (gap, armed, has_trigger, events) for every phase. Rerun queued for 019fd599, 019fd7e5, GX011209, 8e0ce819 (*_29a08b). GX011128 + d69e0064 (*_813e00) still running.
DECISION needed, switch controller: (A) I add a _Switch to mech_runtime (swap the drive target when the angle crosses centre +- hysteresis, state on/off from the side) and REQUEST GATE; (B) the mech_runtime owner adds it. Recommend A, small and self-contained. Only 1 switch in the 357-bundle census, but the same retarget note may apply to other exporter controllers.
