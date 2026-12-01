# MPM (Newton grain) scenes in the frozen 1000 -- inventory (read-only, nothing simulated)

Count: **7** scenes (5 released rice twins + 2 eval packages). Listed in mpm_sids.txt.
Method: v3 task.json (`material: granular`, "MPM"/"grains" text, fill_fraction checks), twin scene.py (`rss.heap`, `GRANULAR_60HZ`),
isaac/grain_check.json, STATUS_v3.tsv, ~/Desktop/frozen1000_L1_STATUS.csv, HANDOVER.md. Scan was limited to v3 task.json for all 1000
plus twin scene.py of the candidates; a NAS-wide scene.py grep timed out (slow NAS), so a scene with grains described nowhere in
task.json would be missed -- low risk, since all rice scenes carry "MPM grains" in initial_state.

## Not counted (mention Newton/grains for other reasons)
Newton rest-gate / SuperDex rod / FEM / cloth / bag notes: 1b940a0f, 4149c70a, 8da2e382, GX011134, GX011421, GX011507, Video_803b6d61,
Video_a43307171, raw_4036c380, raw_48e72efe, b5a3875a (rigid chips, explicitly "not an MPM heap"). "Not grains" notes: 2e8e853, 39fc7ea2,
77a9ce61, b9f27076 (rods/bands), caryx EM1-1451, openaoe raw_019feff3 etc. (rigid specks, wood grain).

## The 7 scenes
| sid | material | particles | grain-dependent checks | Isaac L1 (STATUS_v3 / L1_STATUS.csv) |
|---|---|---|---|---|
| egoinfinity__01a8c42d | brown rice, rss.heap, GRANULAR_60HZ | 34,668 | fill_fraction(brown_rice_1 in saucepan) >= 0.97; L2 NEEDS_MEASURE scooped_with_mug | unmeasurable/error (fill=0.0, "grain_points copied unchanged"); old CSV: VALID 11-14 |
| egoinfinity__08dbb2f2 | brown rice, rss.heap | 30,924 | fill_fraction(rice outside floor) <= 0.03; L2 "8% in frying pan" | unmeasurable/error (same); old CSV VALID |
| egoinfinity__11ce18cd | rice, rss.heap | 33,705 | 2x fill_fraction(rice spill) <= 0.02/0.01; L2 scoop_pour_count>=2 | unmeasurable/error; old CSV VALID |
| egoinfinity__14be2858 | rice_grains, rss.heap | 28,125 | 2x fill_fraction spill <= 0.02/0.01 (no positive pour check) | unmeasurable/error; old CSV VALID |
| egoinfinity__6e9caff2 | rice, rss.heap | 28,125 | 3x fill_fraction (mug-cavity <= 0.005, spill <= 0.02/0.01) | unmeasurable/error; old CSV VALID |
| eval_4__07fba252 | brown_rice (MPM) | not recorded in task.json; ~45 mm bed | 2x fill_fraction (mug cavity empty, spill <= 0.02) | unmeasurable/error (no twin md5/files); old CSV VALID, next_action "rebuild with MPM grains" |
| eval_3__GX011574 | metal pins as MPM grains (vibratory-feeder task) | not recorded | pins-into-bowl fill_fraction (pins unmeasurable in L1) | NOT_VALID / blocked (eval package, no twin on NAS, MPM crashes/OOM in settle; HANDOVER options a/b/c) |

Notes: the five twins' goal fill_fraction checks are "spill <= x" style (mostly rest-state), so PhysX L1 measured 0.0 because Isaac cannot
move Newton grains. All five were released 2026-11-14 as VALID on Isaac L1 earlier; STATUS_v3 reclassifies them unmeasurable. Per user
23:58Z these are set aside from Isaac results. The v3 NEEDS_MEASURE scoop checks (scooped_with_mug, scoop_pour_count) also need grain
positions. 07fba252 and GX011574 have NAS paths in frozen1000_paths.csv that no longer exist under Usable_Scenes_1278 (twin dir missing).

## How RoboSimStudio runs MPM natively
- Library: ~/robosimstudio/robosimstudio_materials/mpm/ (spec, presets RICE/SAND/BEANS/FLOUR, entity EntityParticleBody, physics GRANULAR_60HZ,
  measures fill_fraction/mass_in_region/spill_fraction/heap_height/spread). Entity settles the heap at build, particles exposed as a point handle.
- Runner: scripts/bench_run.py (policy/graph over task episodes via robosimstudio_bench.run.rollout) and `rss.view(env)`; testrun.py tiers
  (medium/slow need a GPU). A twin's scene.py builds the scene directly on Newton (rigid bodies as colliders, vessels with 8 mm walls).
- Isaac-side Newton path: rss_isaac_export/grain_check.py (isaac's bundled Newton 1.6.1, SolverImplicitMPM; settles the grains in the exported
  stage, pass = finite, <1% fell, centroid < 2 cm). Level-1 hook: doab level1.py with DOAB_NEWTON_GRAIN=1 and goal.json `grain_points` poses the
  goal grains in Newton at the PhysX final poses (archive/.../grainl1/, f7c2 notes). Not deployed fleet-wide; per-scene.
- No floating-gripper / doability rollout script for Newton exists in the repos I searched (only grep-level; not exhaustively verified).

## Plan: Newton-native validation (per scene)
Native Level 1 = (1) build twin scene.py in Newton (heap settles), (2) step to rest ~2 s, assert heap finite, centroid drift < 2 cm, <1% fell,
(3) measure fill_fraction/spill with robosimstudio_materials.mpm.measures, check source container still holds >= X%, (4) goal check: place the
goal state by reusing grain_check.py's load/settle path with bodies at goal poses, settle the grains, measure fill_fraction (>= 0.9 / task
threshold). Goal poses come from the existing goal.json / PhysX final poses (rigid parts do not need Isaac if poses are authored).
Floating-gripper doability in Newton: feasible as a kinematic mocap gripper (mug as a rigid body driven by a pose trajectory -- a mug-carry,
not a physical grasp -- through the scoop/pour path), with grains as MPM colliders; ~30 k grains at 60 Hz needs a GPU (likely OOM/slow on
shared L4; the laptop must not run it). Gripper grasp fidelity (finger-mug friction) is the only part needing new code.
Effort: 5 twins share one pattern -- build the one Newton L1 runner (~1.5-2 d), then ~0.25 d per twin for tuning thresholds and confirming
checks. Scoop-trajectory doability test: +1-2 d. 07fba252: rebuild needed first (~0.5 d); GX011574: depends on MPM settle crash/OOM fix
(1-2 d per HANDOVER) -- recommend exclude unless the user wants it. Total ~4-6 d for the 5 twins; all runs on GCP GPU (user approval required).
