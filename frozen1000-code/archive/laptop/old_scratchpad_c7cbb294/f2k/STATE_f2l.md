# fixer2l state (2026-11-13 ~22:30Z). Claims: e77b8baf + 112768bd claimed_by fixer2l; c5a56d60 resolved.
Tools are in l4h:~/rss/fixes2/f2k (copies in scratchpad f2k/): waabb.py (world AABB + kinematic flag), wallslice.py (unreliable clipping,
superseded by tridbg.py, which dumps triangle planes), tridbg.py SCENE ASSET x0 x1 AXIS, discprof.py, compco2.py (points in exact
compartment coordinates), e77b_goal2.py, e77b_rd.py TAG.. (s,t,lean,in per part from level1 results), c5a5_floor.py, e77b_ybounds.py,
tset.py (triage upsert).

## c5a5: DONE. Re-staged ACCEPTED 21:4xZ. 73 checks: +14 floor_fixer2l (extra_box_spool not_on floor band, bin not_on, box not_knocked_over upright>=cos45). L1 73/73 x4; probes OK. VERIFY sha256 patched + uploaded. Status, triage and queue rows updated. Release agent a9a5d16 told.

## e77b (package l4h ~/rss/fixes2/E/eval_1__e77b8baf86e146188f6bf05daa75271f, NOT staged)
Applied: staged/doab/task_rss.json y-bounds tweak (ruling 2a) on all 5 compartments of the 7 containment checks: y -0.0420/+0.0427 (backup .pre_f2l).
EXACT bin geometry (collision = one triangle box tilted 8 deg about x, world-aligned body, origin world (0.0119,-0.175,0.517)):
  inner -y wall n.p=-0.0502, n=(0.0086,0.9902,0.1392); inner +y wall n.p=+0.0538 (same n); floor top m.p=-0.0333, m=(0.001,-0.1392,0.9902).
  Compartment length along the row is 104 mm. Dividers sit at x~0.115-0.119 (C4|C5).
Part hulls (colfix, 16 each): overlap-free coaxial pitch from hull points is 15.8-18.2 mm (C5 pairs) and 17.7 (C4). Pitches of 13-14.6 mm overlap and make the settle chaotic (part_6 flew 29 m in run e).
L1 runs f2l_a..e (e77b_rd.py): C5 is NOT repeatable. Identical C5 goals give different leans (max 0.56-0.94). The uphill parts domino-lean into the ~19-25 mm slack (5 parts in a 7-part compartment). Best so far: run a (pitch 14.6): parts 3/4 at 0.119, 5: 0.56, 6: 0.26, 7: 0.47.
C4 BLOCKER: part_1 always ends in the wedge between the -y wall and the FALLEN pile disc (asset_0009, kinematic). It sits at s=6.5 mm from the wall plane, which is ~2 mm penetration, and its origin is at body y -0.0441, so containment fails even at -0.0420. Twin defect: asset_0009's standing pile discs float 7-13 mm above the floor and one pile disc lies fallen in C4's downhill 46 mm gap. part_2 stands on the fallen disc fine (lean 0.15-0.45).
Source lean (frame t=118 s, full_118.jpg; zoom_118.png): rough estimate only. Camera tilt to the bin normal in the row plane is ~6.5 deg (inner face of the far end wall visible ~25-30 px of ~70 mm depth). The rim-ellipse aspect is ~0.25-0.39 including thickness. That gives a lean of ~10-21 deg with large uncertainty. The +5 deg margin gives ~26 deg, below the sim's uphill leans (28-42 deg).
Row check: evaluator option upright "horizontal_project": true is in Release K (doab_eval ced9ece5), NOT deployed yet. a61367a will message the deployed md5.
NEXT: (1) decide C4 (scene fix of the pile asset? that's a new decision, so ask). (2) C5 settle repeatability: try settle-and-reuse (diag 9 upright checks -> full R, settled state as the goal) or larger clearance. (3) source lean measurement with proper camera geometry. (4) row checks after K deploys. (5) L1 x3, probes, start, rest, overlap, stage.
## 112768bd: untouched (plan per ruling 3; fixer5 mass patch rss-fix-l4g:~/rss/fixes/f5/f5_mass.py LAST).
UPDATE: upright horizontal_project is LIVE (Release K, doab_eval 55662132, all VMs incl. l4h) per a61367a. The e77b row checks can be added now (args: local_axis = thin axis, world_axis = row axis, unsigned, horizontal_project: true, >= 0.9659).
