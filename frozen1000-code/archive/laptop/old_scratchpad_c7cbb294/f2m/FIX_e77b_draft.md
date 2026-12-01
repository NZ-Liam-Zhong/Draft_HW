# e77b8baf86e146188f6bf05daa75271f: fixer2m draft (2026-11-13), continues fixer2k/2l. NOT STAGED: row checks wait for Release K.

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
- PENDING: row checks with upright horizontal_project: true once doab_eval ced9ece5 (Release K) is deployed (status 22:1xZ: f2e5e8bc everywhere).

## Goal (settle-and-reuse, relax.py precedent fx4c)
- f2m/goal_g3_15.json (e77b_goal3.py): C5 = the source arrangement, a nested row leaning downhill 15 deg in the bin frame
  (23 deg world), part_3 flush on the -y wall, overlap-free pitch + 0.5 mm; C4 from the s0 settle.
- Settled once (settle_goal.py = level1_diag 6 s, official level1 ab0530a5 + pose dump) -> f2m/goal_g3_15_settled.json.
- L1 (official, doab_eval f2e5e8bc, level1 ab0530a5) x4 (f2m_r1..r4): pass, stable, identical values each run; worst motion
  after settle <= 0.02 mm. Leans |thin.z|: p1 0.171, p2 0.449, p3 0.450, p4 0.560, p5 0.248, p6 0.255, p7 0.174 (max 34.1 deg).
- Probes: part_2 moved to C3 -> inside_fourth fails; part_7 flat on the row -> upright 0.947 fails. Start (measure_start
  842f1873): stable, 0 mm, no task check met at start.
