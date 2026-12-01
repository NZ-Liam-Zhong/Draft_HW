# fixer4g state (2026-11-13 ~23:45Z), machine rss-fix-l4m (asia-southeast1-c)

## Tools
Scratchpad fx4g/:
- claim4g.py FAMILY [--takeover X]
- st4g.py SID CAT STATUS NOTE: status upsert
- resolve4g.py IDSUB VALUE: sets the fix-queue claimed_by (e.g. "resolved:L1 VALID <ts>")

On l4m ~/rss/fixes/fx4f/:
- fin4g.sh SID "note" "changed": twin scenes. Needs VERIFY.json with verdict, FIX.md, DIFF.patch, goal_used.json.
- stage_eval4g.sh LOCAL STAGEDNAME "note": eval packages (doab/task_rss.json). It moves the old top-level files to _superseded_1113/ (GX011212 precedent) first.
- isaac.lock: wrap every Isaac job with flock.
- isaac_pack_new.py: the bag packer.
  - Run: `--bundle staged/isaac --twin staged/twin --goal goal_in.json --cfg pack_cfg.json --out packN --l1-even-if-gate-fails`
  - A goal with deformable_points references packN/<bag>_points.npy. Copy and upload the npy files next to goal_used.json.
- watchJ.sh is still armed. It runs postJ.sh when doab_eval != f2e5e8bc, which now means Release K. It was still f2e5e8bc at 23:40Z.

All of fixer4f's rows are claimed as fixer4g. 898c69ae was claimed as fixer4g on the coordinator's order (it was fixer1q's).

## Done (staged ACCEPTED, status rows written)
- 535f7809: tissue Inside args.a and deformable_subjects changed from softbody_mesh to base_link. L1 9/9, start agrees.
- 9eb78310: the same path fix, plus a minor tweak to the broom OnTop lower bound (0.9245 -> 0.908). L1 7/7, start agrees.
- 063f1648: +14 containment(wallet_NN, mailer_NN) >= 1.0 checks (bag pocket). Goal is an isaac_pack 14-mailer pile, pitch 31 mm, centre (0.34, 0.24). L1 42/42 stable, start agrees. The mailer npys are uploaded.
- Resolved as already VALID: 019fd6be, 019ff66d, wipe_beam_ego, 019ff587 seg_3, 59e0c36b.
- 3d41b9b4: fixer4g's own L1 on l4m with the prior goal: 14/14 stable. Resolved. Evidence is in fixes_staged/_fixer4g_l1_reruns/. L1 STATUS still needs VALID from the rerun owner.

## Open
- **898c69ae** (l4m ~/rss/fixes/egoinfinity__898c69aef4b543dd83b519b8462f6d53). Task: 3 wallets in 3 pouches, stacked on the 20-packet pile, pile_top region.
  - Packer goal: 3-high stack at (-0.12, 0.278), pouch bottoms at 0.960 / 0.996 / 1.032, wallets turned 90 deg, cfg clear_m 0.0035.
  - pack3 result: gate almost passed (wallets 2 and 3 pass; wallet_1 has 1 film point inside it). In L1 the whole stack SLIDES (0.08-0.10 m/s), as in the L1 agent's control run.
  - Next: diagnose why the soft-packet pile won't support a still stack. Check whether the packets tilt or sag, and run L1 with only the packets. A wider, lower layout on the pile is another option.
  - Then tell the release agent a9a5d1626ca41b2b5 when GOAL VALID.
- **fb51a9f7**: the film agent's re-export has ACCEPTED at gs://rss-frozen1000-sync/film_reexport/out/<sid>/ (scene md5 1e9d6d2b; particle_sets bag_1..5 with flap_tip and closed_end, 17 vertices each).
  - The flap checks measure 0.33 m against the 0.30 m limit with the flaps open.
  - Next: a goal with the flaps folded (deformable_points or packer), then L1 on that bundle.
- **Release K**: 20747e74, 019fee26 and 162253 finish staging after postJ, then tell a9a5d1626ca41b2b5.
  - GX011216 becomes ACCEPTED when the K start rerun agrees.
- **Families**: 9e408b4b, GX011063 and 019fe5d1 were already staged ACCEPTED by fixer4e (awaiting release).
  - GX011131, 019fda41 and 019ff662 have a re-score pending.
  - Hands-off rows are unchanged: 84d6a129, 8c34603b, dde3410a, 04e8f42b, 019fe58c, and the rebuild rows.

## Update 23:39Z: Release K landed on l4m
doab_eval 55662132, level1 471fbd16, measure_start 1423756b.
- watchJ fired at 23:36:39Z. After its 5 min settle it runs postJ.sh under isaac.lock (~23:42Z); output in ~/rss/fixes/fx4f/watchJ.out.
- Then finish staging 20747e74, 019fee26 and 162253, and tell the release agent a9a5d1626ca41b2b5.
  - K includes J's joint-scope and joint-name decoration fixes (162253, 019fee26) and support floor_or_contents (20747e74).
- GX011216: re-run measure_start under K. K judges start speed checks after the 0.5 s settle. ACCEPTED if it agrees.
