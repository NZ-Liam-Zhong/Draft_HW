# fixer4f state (2026-11-13 ~22:45Z), machine rss-fix-l4m (asia-southeast1-c)

Tools (scratchpad fx4f/): claim4f.py FAMILY [--takeover X], st4f.py SID CAT STATUS NOTE (status csv upsert, flock), *_FIX.md drafts.
On l4m ~/rss/fixes/fx4f/:
- fin4f.sh SID "note" "changed files": fin4e plus goal_used.json upload, agent fixer4f.
- isaac.lock: wrap every Isaac job with `flock ~/rss/fixes/fx4f/isaac.lock`.
- watchJ.sh, watchJ.out: Release J watcher. It runs postJ.sh automatically when doab_eval != f2e5e8bc.
- isaac_pack_new.py (f9a1025f, from l4h ~/rss/fixes1g), bbox.py, geo84*.py, kabsch84.py.
- Per scene: run4f.sh writes to after/ and run4f.out.
VERIFY: `python3 ../r3_verify.py SID VERIFY.json L1_after=after/l1 start_after=after/start`, add verdict PASS/..., then fin4f.sh.
Staged twin dirs lack ref/. If scene.py reads ref/camera.json, copy it from gs://rss-frozen1000-sync/to_gcp/doability/<sid>/twin/ref/ and exclude it with `diff -ru -x ref`.

## Done
- 019ff07c: ACCEPTED (user option 1; cap beside keyboard, N_well rails removed). L1 8/8, start agrees.
- 019fe58c: staged DEFERRED. Trigger return spring 1000 N/m kd 1. reverse_slide check deferred (detent = new mechanism). L1 5/6, start agrees.
- dde3410a: blocked on exporter cloth self-collision (fixer 1j confirmed, no ETA). Status row exporter_gap.

## Waiting
- Release J: still f2e5e8bc at 22:45Z. watchJ runs postJ.sh (20747e74, 019fee26, 162253) and writes fx4b scene dirs fx4c/.
  - Then finish staging and tell the release agent a9a5d1626ca41b2b5. Not done yet.
- GX011216: write ACCEPTED when the evaluator's Release K start rerun agrees. Not checked yet.
- fb51a9f7: film agent ae01b5308bd9551b6 says the re-export (fr_bagsets hook; flap_tip/closed_end sets) is moving to l4d. It will message on landing.
  - Before L1, check that manifest particle_sets has bag_1..bag_5 with both sets.

## In progress
- 84d6a129 (l4m ~/rss/fixes/egoinfinity__84d6a129f48e4aea8a256564a738e8db). Root causes found:
  (1) The outer_case_1 start vertices are already at yaw 0. The old goals rotated the case -0.22 rad, 12.6 deg off the shell.
      The goal is now the Kabsch fit of the start vertices onto the case_snap anchors (resid 0.43 mm mean): kabsch84.py, gap 3 mm, shell (.4802, .165, .78756) on stack A.
  (2) The export has no collision filter between attached outer_case_1 and inner_shell_1. The L1 run still threw finished_case_06 0.77 m and the shell 0.13 m with the correct goal.
      Tested: staged/isaac adds PhysicsFilteredPairsAPI on /root/Objects/inner_shell_1 -> outer_case_1 (staged dir is a test only, NOT uploaded).
      Official L1 (after/) read stable true with no body > 20 mm, but both containments were 0.
      The level1_diag dump (diag1/) shows shell+case thrown together to (7.1, 4.4, 32.2) m and the foam on the floor at x 1.66.
      So the attached pair still blows up: either the filter isn't honoured for deformables, or the attachment/collision setup is unstable.
      Next: check whether any other soft-snap scene passes L1 snapped (precedent), and ask the exporter owner how soft attachments are filtered.
      Possibly try an OmniPhysics element collision filter. Treat this as an exporter gap, not a goal problem.
- 8c34603b: isaac_pack pack1 (no cfg) gate FAIL.
  - bag2 passes. bag1 has 27 film points in plastic_box_1, bag3 has 6. ring_1 and bag4 rings fail. Stable.
  - Next: cfg clear_m / poses; precedents 2dc16d71, 449cf569 (l4g ~/rss/fixes1c).
  - Bag rows belong to fixer1l. Tell them if you change the packer.

## Not started (claimed rows)
- 535f7809 (eval_1): rerun CHECK DEFECT. The Inside(tissue_N, dustpan_1) args.a points at the render mesh .../softbody_mesh. Fix: point it at .../base_link (deformable body), also in doab_info deformable_subjects.
- 9eb78310 (eval_1): rerun CHECK DEFECT.
  - OnTop(hand_broom, countertop) lower bound 0.9245 came from a pose with the broom on the dustpan; a free rest gives origin 0.910-0.912. Fix: lower bound about 0.908 (minor tweak).
  - Also the same tissue render-mesh path defect.
- simreal__wipe_beam_ego: L1 didn't finish in 30 min.
- 063f1648: settled state is not "each wallet inside its own mailer".
- 019fd6be: goal not shown settled in 4 runs.
- 019ff66d: toolkit_lid_latch snap breaks.
- 3d41b9b4: L1 never ran (slot wait). Rerun.
- Skip: GX011131, 019fda41, 019ff662 (re-score pending); 019ff587 (re-run); 59e0c36b (evaluator re-run only).
- Hands off: 04e8f42b, ca777549, GX011417, 9c52c673, 82bc3212.
