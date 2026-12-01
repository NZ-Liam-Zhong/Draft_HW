# Fixer 1z state (2026-11-14 ~04:00 UTC). Owner id aa8a0168c24cefe1f (OWNERS.md names 1z). Successor: update OWNERS.md.
Background: fx1r/STATE_1r.md. Helper: scratchpad/vm.sh <vm> '<cmd>'. Kill by PID only, filtered to your own lane paths.
DEPLOY: python3 scratchpad/deploy/shared_deploy.py deploy --file <rel ~/rss> --src <file> --base <md5-8> --owner <id> --vms all
  RUN IT FROM THE LAPTOP (plain-ssh version; bucket ops go via ssh to l4d). On a VM it fails as "LOCKED {'raw': ''}".
  mech_runtime.py is GATED: needs gs://rss-frozen1000-sync/deploy/tests/<md5>.json (pass, md5, n_cases>=20) first.
Machines: l4g (shared, GPU busy), l4h (coordinator allowed for the clamp cmp, <=2 jobs; 7b holds slots 6-7), l4e (L2 cmp), l4i if idle.
Contacts: coordinator = SendMessage "main". L2g aaf61680a6cfa8aa1. Fixer 7b a1f0170406004f9d7 (features). Fixer 6b a7e34e100003c6a3b
  (finished; parked on clamp + crease for GX011116). Re-score service a0224b132542d5117. Fixer 3d a649562ab8ab8016a. z095 owner: unknown
  (1ai said not theirs; coordinator routing).

## DONE
- Screw exporter DEPLOYED 03:45/03:47Z all 11 VMs: roundtrip.py 3abd92d4->3f7e7c80, usd_export.py 61ec8ea4->01271686.
  cmp2 (l4g ~/rss/fixes/f1j/cmp2, cmp2_sum.py): 37/38 none worse; BETTER EM1-0746, 51e5b951, 74b66, 8e0ce819, ba0295, 019fe5ee,
  reka 1b4829; 2e7a69 isaac_check ok. z140/019ff39f "worse" = goal defects (fix-queue rows appended; with intended mech states both
  exporters full marks). 019fe71c = settle flakiness (fix-queue row). 187 IDs appended to fx1r/reexported_scenes.txt; re-score svc,
  6b, 1ai, 3d told; user summary sent to coordinator. Fixer 2n (id unknown) not told about 74b66 -> coordinator asked.
  OPEN: 019ff620 (l4g cmp2, z_lane) still running as extra evidence; if WORSE, roll back from .bak_61ec8ea4 / .bak_3abd92d4.

## NEXT 1: joint-limit clamp (6b) -> deploy, message 6b the md5
- Candidate scratchpad/fx1z/clamp/usd_export.py bc00902d = 01271686 + fx6b/usd_export_clamp.diff. Base for deploy: 01271686.
- Test (l4h ~/rss/fixes/f1z/clamp_test.out): GX011116 --settle 0 roundtrip: before ok False rest drift 24.8 mm; after ok True 4e-7. PASS.
- cmp4 (l4h ~/rss/fixes/f1z/z4_lane.sh x2 over clamp_list2.txt, 37 scenes) -> f1z/cmp4/<sid>/new4.out; 15/37 done at 04:00.
  Base = l4g ~/rss/fixes/f1j/cmp2/<sid>/new2.out (screw candidate == deployed now). Compare with cmp2_sum.py's score() logic.
  Clamp touches ~all gripper scenes (fingers ~6e-8 m past limit) and 019fe9bc Keyboard (3.3 deg outside [-75,0]).
- After deploy: reexported rows (gripper scenes = all compared + GX011116 + 019fe9bc), message 6b md5, user summary paragraph.

## NEXT 2: button return springs (coordinator task) -> deploy after clamp
- Bug: twin-local joints' mujoco:dof_passive_stiffness/dof_springref not exported (GX011187 buttons sag to "pressed" by 0.08 s).
- Candidate scratchpad/fx1z/spring/usd_export.py 267f7fe5 (on 01271686): folds passive k/ref into the PD drive exactly
  (ke+k, target (ke t + k r)/(ke+k)); counts["joint_passive_stiffness"]. REBASE onto the clamp md5 before deploy (separate hunks).
- Scan (l4g ~/rss/fixes/f1z/twinpy = all bucket twins' .py): only GX011187 writes passive stiffness; 80 library rss.button/switch
  scenes already exported via _device; 3 Robotiq scenes compared but their manifests show no joint_passive_stiffness -> unchanged.
- Test fx1z/spring_button_test.py (joints minute_button_2,start_button_2): before sag 2.25 mm pressed FAIL; after 0.036 mm PASS.
- cmp3 (l4g ~/rss/fixes/f1z/cmp3, new2 vs new3, 7 scenes): all identical; GX011187 L1 2/2 both (L2 timer checks are what change).
- After deploy: reexported row GX011187, tell L2g (its timer_set/timer_started were start_trivial), user summary paragraph.

## NEXT 3: mech_runtime v2 (scratchpad/fx1r/mech_runtime_v2.py c8f0aad7; base b6e9b150) -- ON HOLD
- Tests (l4g ~/rss/fixes/f1z/tf_diag.py; 1r's test + fixed rethread placement + TF_NOCOLLIDE + TF_UNSCREW): rethread v2 PASS / b6 FAIL;
  ba0295 seat_thread_1 stall = head/clamp contact (colliders off -> turns 78 deg); 019fd5fb screw_01 under v2 winds out (4794 deg at 2x).
  Minor: v2 creeps 18.9 deg at 0.5x on the 0.005 Nm screw (holds_below_friction false there).
- L2 thr (l4e ~/rss/fixes/f1r/thr_v2.sh, 19/36 THR lines at 04:00): v2 op False on 019fd5fb g2 and 1ddaa g0 (b6 True): the L2
  fingertip twist doesn't drive the screw (b6 passes only via the free-spin wind-out bug). L2g is measuring per-stroke slip under h2
  (~/rss/fixes/f1r/h2, synced to fleet; only mech_runtime differs; re-sync when L2g says). L2g marked 25 b6 unscrew passes provisional
  (gs://rss-frozen1000-sync/level2gap/audit/screw_provisional_20261114.tsv).
- Deploy only when L2 ops are clean under v2 + the gated regression report exists. Then: L1 consistency diff to the evaluator (STATE_1r B).

## NEXT 4: snap/seal total-load (STATE_1r C.2) -- not started. Then fixer 7b packages: crease (priority; ~2-3 h, 29/29 same so far),
  band pre-strain, tape->stick (its diff touches mech_runtime._Stick peel_law "opening" -> gated file).
- Re-score svc: for clamp/spring batches append full scene IDs to prioritise to scratchpad/l1rs/prio_release.txt (one per line); rows re-score when RELEASE_LOG rows land.
- 04:30 fixer 6b: z095 ACCEPTED (22/22 x2) via deployed screw exporter 01271686; z095 owner question resolved (6b staged it). 6b still waits on clamp for GX011116.
- 04:50 h2 re-synced after L2g moved-groups deploy (run_gap 2050b47e, gap_connector, scene_facts, author, plan_moved, moved_groups, batch_gap) + evaluator doab_eval/level1/measure_start; only mech_runtime differs.
- 019ff620 done: same (4/4). cmp2 FINAL 38/38, 0 worse -> no rollback needed. z_lanes on l4g finished.
- 05:10 STOPPED (coordinator: 1zb owns everything). Local waiter killed. l4h clamp lanes z4_lane.sh PIDs 3643453, 3644134 left running for 1zb (25/37 done; results f1z/cmp4).
