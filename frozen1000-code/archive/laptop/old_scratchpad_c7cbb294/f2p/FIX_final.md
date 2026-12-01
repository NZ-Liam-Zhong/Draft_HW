# e77b8baf86e146188f6bf05daa75271f: fixer2k/2l/2m/2o/2p (2026-11-13/14). Staged ACCEPTED by fixer2p 2026-11-14T00:08Z (Release K: doab_eval 55662132).

## Scene (geometry fix, ruling 2; NOT a task change)
- asset_0009 (kinematic pile of pre-placed discs, triangle-mesh collider): its 21 standing discs floated 5.8-6.5 mm above the bin
  floor. Each one was translated along -floor normal to 0.3 mm clearance (visual + collision, same shift). Tool f2k/settle_pile.py;
  report staged/scene.usda.pile_settle_f2m.json; backup staged/scene.usda.pre_f2m; customData fixer2m_pile_settle on base_link.
- The tilted flat disc in C4's downhill gap is KEPT: the source raw_video.mp4 t~2 s (the twin's initial frame: C1-C3 full, C4 3
  standing + 1 lying, C5 empty) shows a disc lying tilted at the near (-y) end of compartment 4. It already touches the floor.
- Earlier (fixer2k): thin_scale part_1..7 to 17.3 mm; colfix part_1..7 to 16 hulls.

## Checks (minor tweaks, recorded in task_rss.json)
- Row bounds (ybounds_fixer2m): -0.0452/+0.0459 (was -0.0420/+0.0427). Same rule as ruling 2(a) (wall minus origin-to-face) with
  the measured least origin->hull support distance 5.5 mm (hull 14.6-15.1 mm across at its thinnest, off-centre origin), not 8.65.
  Evidence: settled part_1 flush on the -y wall (hull s_min 0.0 mm) had origin y -0.0442 and failed the old bound.
- Upright bar (lean_fixer2m): |thin.z| <= 0.6756 = sin 42.5 deg = measured source max 37.5 deg + 5 deg (ruling 2). Measurement:
  zoom_118.png nearest C1 disc, lower-arc aspect 0.35 matched to the pile-disc mesh silhouette (disc_view.py) -> 20-23 deg view
  angle; camera 6.5 deg off the bin normal toward +y; far faces visible -> discs lean toward -y 26.5-29.5 deg from the walls;
  +8 deg twin bin tilt -> 34.5-37.5 deg world.
- Row checks (fixer2o, l4h f2o/row_add_hp.py; backup doab/task_rss.json.pre_f2o): 7 checks aligned_row(part_i): upright on the part's
  local thin axis vs world_axis [0,1,0], unsigned, horizontal_project true, >= 0.9659 (cos 15 deg). They need Release K (doab_eval 55662132).
  The disc's horizontal normal must point along the bin row (y) within 15 deg, so a disc twisted in yaw fails. Total checks: 21.

## Goal (fixer2p; goal-only change; settle-and-reuse, relax.py precedent fx4c)
- The f2m goal (C5 row on the -y wall, leaning downhill 15 deg) FAILED the row checks. The 5 C5 parts fill 92-97 mm of the 104 mm
  compartment (the source compartments hold 7 discs; C5 gets 5). In the settle, parts 5-7 twisted in yaw into the open +y end
  (row 0.894/0.682/0.935). fixer2o lean scans (-y wall, uniform bin lean 0-25 deg) all failed one bar or toppled.
- fixer2p sweep (f2p/e77b_goal4.py: start wall, per-part bin-frame leans, overlap-free nested pitch + 0.5 mm, zero yaw, centred;
  settle once 6 s, then official L1). Readback (f2p/e77b_pa.py):
  vA -y wall, 21 deg uniform (row reaches the +y wall): rows OK, the row compresses on nesting, leans 0.79/0.74/0.82 > 0.6756. FAIL.
  vB -y wall, lean 15->29.8 deg increasing to the open end: lean p5 0.675 (at the bar), p6 0.750, p7 0.826. FAIL.
  vC +y wall, 23.5 deg uniform, top toward the +y wall (uphill; bin tilt 8 deg makes this 15.5 deg world): PASS, max lean 0.590 (p7),
     C5 rows >= 0.995. The row spans the full compartment, so no slack is left.
  vD +y wall, 18->29.2 deg increasing to the open end: PASS, max lean 0.621, C5 rows >= 0.989.
  Matching the source pitch exactly is not possible: 104 mm / 7 = 14.9 mm, but the overlap-free nested hull pitch is 15.8-18.2 mm,
  and earlier pitches of 13-14.6 mm overlapped and made the settle chaotic (fixer2l). Both vC and vD use the least overlap-free pitch.
- Chosen: vC (more margin) = f2p/goal_vC_settled.json (sha256 87947ace..., = goal_used.json). C4 (part_1, part_2) is unchanged from
  the f2m goal. The task names no direction for the row, and it still holds 5 upright discs in C5 that touch the wall and each other.
- L1 (official, doab_eval 55662132) x4 on l4h (f2p/l1_vC_r1..r4): pass, stable, identical values each run. Leans |thin.z|: p1 0.171,
  p2 0.449, p3 0.273, p4 0.392, p5 0.423, p6 0.477, p7 0.590 (bar 0.6756). Rows: p1 0.999, p2 0.985, p3 1.000, p4 0.996,
  p5 1.000, p6 1.000, p7 0.995 (bar 0.9659). vD x3 also passed with identical values (backup).
- Probes (each fails the intended check; all stable):
  yaw: part_7 yawed +25 deg about world z through its hull centroid, AWAY from the row axis (goal row 0.858) -> aligned_row part_7 0.909 FAIL
       (part_2 +25 deg away -> 0.965, just under the bar, also FAIL). Earlier -25 deg versions rotated toward the row and were discarded.
  compartment: part_2 pose from f2m/goal_neg_comp (in C3) -> inside_fourth containment 0.0 FAIL.
  flat: part_7 flat (thin axis vertical) on top of the row (lifted 45 mm, +35 mm along y) -> upright 0.934 FAIL. (A flat probe left
       above its own empty slot fell back upright and passed; it was discarded as a probe because the slot was empty.)
- Start (measure_start): stable, no task check met at start. fx.sh: start agree, L1 21/21 pass/stable, rest 5 s finite/stable, no breaks.
  Overlap query (ovq.sh, t=0): passed, 0 dynamic penetrating pairs (shipped overlap_audit.json stale after the pile fix -> requal_native --scene-changed).
- VERIFY.json: base_twin_scene_sha256 added by hand (= sha256 shipped/scene.usda 9a166ede...; estage omits it).


Verdict (fixer2, 2026-11-14T00:08Z): PASS {"start_agreement": true, "start_stable": true, "level1_pass": true, "level1_stable": true, "no_joint_breaks": true, "shipped_equals_nas": true, "scene_fix_requalified": true, "checks_cover_all_native_predicates": true}
