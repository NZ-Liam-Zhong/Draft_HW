# Hangtag packing-table twin

## What still differs from the reference

The table, five sorted bundles, loose tag field, white side surface, purple fan, carton, wall corner and cabinet are reconstructed in 3D. The human is omitted as requested. The native `yam_bimanual` is parked at the operator's edge; no task routine, take or robot task motion is provided.

The loose tags follow the reference's distribution rather than individual identities. The sorted bundles are thinner and tidier, most white tie strings and the yellow rubber bands are absent, and the active bundle rests in the work area instead of being held in a human hand. Printed labels are redrawn approximations; black/grey cards do not reproduce the exact Chinese branding or differing front/back print. Coarse card meshes, cord curves and the opaque grey care-label stock simplify the real thin material.

The blue board has a procedural roughness map instead of geometric plastic wrinkles. The fan is static with no airflow. The room, closed carton and cabinet lack small seams, labels and wear; unseen side-table supports are omitted. Illumination is a neutral dome and soft overhead panel: the reference's directional warmth, human shadows and sharp plastic highlights are not reproduced exactly. A pinhole camera approximates the clip's wide-angle lens.

## Shortcuts and departures from the reference

- **Contact rule:** every tag is free, unpinned `rss.paper`. There are no tag pose writes, attachments, welds, grasp latches, springs, task-joint motors or added finger colliders. All settling is ordinary physics. The six cord loops and power lead are free `rss.rod` objects; nothing invokes a rope hold or pin.
- **Robot placement:** the original YAM model and parked posture are retained on a new mount at `(0, -0.47, 0.775)` m, rotated to face the work. Its mounting bar and legs replace the operator's support arrangement. Read-only IK in `run/robot_home_fit.json` reached both work-area targets `(+/-0.12, -0.12, 0.93)` m within 0.003 mm; those motions were not executed. The parked posture leaves the reference objects visible.
- **Counts and shape:** 236 physical paper objects comprise 148 loose cards, 82 cards in five existing bundles (14 in each white bundle and 18 in each dark bundle), and six staggered active cards. These are assumed representative counts. The six active cards and five bundle tops have actual punched slots and 2.2 mm corner radii; remaining leaves use rectangular 3 by 7 grids.
- **Ties and bands:** only six representative white loops are built, lying beside the bundles. They are unthreaded and do not tie or constrain cards. The power lead is not attached to the fan. Rubber bands are omitted, so upper bundle leaves can relax freely. The fan's guard, hub, blades and housing are fixed geometry; the carton is a closed rigid block.
- **Materials:** tags use `robosimstudio_materials.paper.CARDBOARD` with 450 g/m² areal density, 0.4 mm recorded thickness, 0.35 mm particle radius, bending stiffness 500 and friction 0.6. This represents semi-rigid coated tag stock, without measured material calibration. Paper uses VBD and one-way coupling with finger contact feedback. The white side cover is `rss.sheet` cloth (220 g/m², 0.6 mm particle radius). Cords use the shipped SuperDex rod kind (0.65 mm radius; power lead 1.3 mm radius), effective Young's modulus 5 MPa and friction parameter 0.49. All furniture and untouched fixtures are rigid/static. There are no manipulated jointed objects.
- **Contact approximation:** rigid/paper contact is particle-based; full-surface rigid contact is disabled because the decorative fan meshes have no SDF. Paper self-contact spacing is 0.75 mm, with a 1 mm margin and 12 VBD iterations. Initial particle settling is 180 frames at 16 substeps. Thin-sheet contact and bending remain approximate; no grasping or pressing performance is claimed.
- **Textures:** no image crops, camera projections or photographic backdrops are used. Active maps are `assets/tag_*_v3.png`, `table_print_v3.png` and `blue_roughness.png`, drawn procedurally from the observed label/board appearance and applied in each object's own coordinates. Both sides of a given paper card share its print map.
- **Evaluation:** `task.json` describes the completed gather-align-press-place cycle near 50.4 s. The final seconds begin another bundle. Its ten 5 mm centroid-distance checks are compactness proxies, permit any layer order, and cannot certify edge parallelism, pressing force, table support or hand release. Those conditions need inspection by the later evaluator.

## Readings judged

Reference: `ref/contact.jpg`, `ref/contact_details.jpg` and the full stills at 0, 4.8, 12, 21.6, 33.6, 43.2, 50.4 and 57.33 s. Bundle masks were traced on the first frame (`ref/bundle_masks.jpg`).

Final comparison: **`run/cmp_004_beside.png` and `run/cmp_004_look.png`**, against `ref/t000.00.jpg`, camera `reference`. The five bundle bounding boxes agree closely; collider-derived masks sample only fragments of these thin sheets, so area/IoU is not a full rendered-silhouette score.

| Bundle | Width ratio | Height ratio | Centre offset x, y (px) | IoU |
| --- | ---: | ---: | ---: | ---: |
| `white_stack_back` | 1.01 | 0.96 | +5.5, -1.3 | 0.37 |
| `white_stack_left` | 1.04 | 0.95 | +12.7, -2.7 | 0.38 |
| `black_stack_front` | 1.00 | 1.04 | +0.7, -12.2 | 0.26 |
| `gray_stack_middle` | 0.96 | 0.93 | -2.4, -14.6 | 0.29 |
| `black_stack_back` | 0.97 | 0.95 | -1.9, -5.6 | 0.32 |

Side inspection: **`run/snap_004.png`**, with table legs, robot mount, paper layers and the full 3D fan visible. `run/snap_003.png` also records the earlier side inspection. No take or strip was made, per the batch instruction.

Final gate: `./ctl check --camera reference` with every scene name supplied through `--object`; full output is `run/final_check.txt`, details and per-object drift are `run/check.json`.

```text
PASS  builds        the last rebuild landed
PASS  finite        every number in the state is finite
PASS  camera        reference 1920x1080, fov 64 deg; clip 1920x1080
PASS  objects       all 269 scene names present
PASS  penetration   worst overlap 0.00 mm (bar 1 mm)
FAIL  rest          gray_stack_middle_16 drifted 2.69 mm in 60 steps left alone (bar 2 mm)
PASS  finite_after  still finite after 60 steps
```

**Accepted rest failure:** an upper grey-bundle leaf (`gray_stack_middle_16`) and the grey top move 2.69 mm; the white back-bundle top moves 2.21 mm, against a 2 mm limit. These are unrestrained paper leaves; the reference's retaining rubber bands are not modeled. This residual relaxation remains a limitation. The six scored active tags move at most **0.47 mm** in the same 60 steps. The gate resets to the initial settled state afterward.

`run/initial_measurements.json` records the final reset state read through `./ctl eval`. All ten task checks are false at start; their measured distances range from 6.96 to 17.72 mm, above the 5 mm threshold. All 254 task object names and every check endpoint exist in the scene. No library test tiers were run for this live twin.

## Assumptions

No metric scale, paper count, thickness, mass, friction or camera calibration was supplied. All metric geometry and mechanics are assumptions inferred from the image proportions; per-card positions and rotations are seeded approximations (`310` in `scene.py`). In the `void` cell, coordinates are world/floor coordinates: the blue work surface is at z = 0.748 m.

- Table: 1.00 by 0.74 m, 32 mm thick, surface height 748 mm. White extension: 0.40 by 0.74 m, about 2 mm lower. The mounting supports and unseen furniture depths are inferred.
- Care/active tags: 45 by 100 mm. Loose dark tags: 65 by 145 mm. Fitted white bundle tops: approximately 93/99 by 145 mm; dark bundle tops: approximately 54–63 by 139–148 mm. Slot width is 7.2–9 mm and height 1.6 mm, 6 mm from the long end. Bundle thickness follows the assumed leaf counts and contact spacing.
- Fan: approximately 200 mm guard diameter; hub centre about `(0.59, -0.085, 0.87)` m. The carton is approximately 0.34 by 0.24 by 0.44 m. Unseen depths and the far cabinet dimensions are estimates.
- Camera: 1920 by 1080, vertical FOV 64.39 degrees, eye `(-0.0873, -0.3495, 1.3558)` m, aimed at `(-0.00386, 0.00636, 0.748)` m with a fitted roll. Lens distortion and camera movement over the clip are not modeled.
- Lighting: `LAB` panel intensity 1.35, neutral ambient 1.2, final quality, with house scenery disabled and explicit room geometry. These are appearance settings, not measured photometry.
- Material constants, six-tag task selection, 5 mm success tolerance, 1 s hold and phase boundaries are evaluation assumptions. The clip supports the action sequence and a placement near 50 s, but does not establish those numerical choices.
