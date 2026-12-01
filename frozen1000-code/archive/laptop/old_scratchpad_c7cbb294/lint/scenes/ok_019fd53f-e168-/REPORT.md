# Circular-device disassembly twin

## Shortcuts and departures from the reference

- The four screws use **passive revolute joints**, limited to six loosening turns. Their cross recesses and the driver's cross tip are collision geometry, but there are no helical threads, axial screw extraction, or cover release. The back panel stays part of the free device body. Tool engagement has not been exercised by a robot.
- The compressed wipes have a hidden rigid support (`wipes_stack`); the snap lid is fixed. The untouched packed cotton swabs form one fixed bundle; two loose swabs are separate fixed accessories. The bowl and unused tools are fixed because they do not move in this clip. Both packet wrappers remain deformable `rss.bag` shells. Their contact radii, 12 mm for the mint packet and 3 mm for the swab packet, exceed film thickness and help support their filled shapes.
- The curtain is a real cloth mesh with its perimeter secured kinematically to a modeled frame. That mounting is an assumption: the clip does not show the attachment. The tablecloth sits fully inside the tabletop edge so its boundary does not fall off during settling.
- The retained, unmodified `yam_bimanual` stands on a separate front support. Its base is at world `(-0.530, 0.160, 0.750)` m; the support and table have a 50 mm gap. The arm home posture and fingers are unchanged. The device and main screwdriver are free bodies; their poses are not scripted, and the screws have no motors.
- This batch requests an initial scene only. There is no routine, robot execution, or take. Cloth pinch performance is untested; cloth uses vertex contact rather than full-surface SDF contact.

## What still differs from the reference

The first-frame layout is close for the device and bowl. The device's shallow dish, rim wear, fastener details, and bridge profile remain approximations. The open stand-off gap beneath the real bridge is simplified into the rigid shell/bridge connection. The wipe's folds and the mint packet's print and crinkles differ; the swabs are a simplified bundle.

The room has a table, support legs, window frames, beige walls, a cloth curtain, and a small windowsill plant. The distant street is represented by two ordinary rectangular photographs beyond the window. It has no street depth or moving traffic. Curtain brocade, wall wear, and small background details are simplified.

A broad area light is placed above the window side. Exterior-wall brightness and the bowl's dark interior patches/highlights still differ. Human hands and their shadows are absent, as required. The calibrated camera stays at the estimated first-frame pose; the real head-mounted phone moves during the clip.

## Readings judged

- Reference: `ref/contact.jpg` covers the full 30 seconds. Anchors are in `ref/timeline.json`, including flip at 2.4 s, wiping at 4.8 s, screwdriver contact at 13.2 s, and the last frame at 29.96 s. Contact crops: `run/wipe_contact.png`, `run/driver_contact.png`, and `run/last_contact.png`.
- Final comparison: **`run/cmp_007_beside.png`**, **`run/cmp_007_look.png`**. Device: **size ratio 0.984, offset (-6.6, 0.5) px, IoU 0.9094**. Bowl: **size ratio 1.022, offset (-0.9, 0.5) px, IoU 0.9516**. The device mask is an approximate amodal outline across the human hand occlusion; the bowl mask follows its visible boundary. These are silhouette checks, not exact ground-truth segmentations.
- Final side inspection: **`run/snap_003.png`**. It shows object depth, the robot bases on their support, and clearance from the table.
- Final gate (`run/check.json`):

```text
PASS  builds       the last rebuild landed
PASS  finite       every number in the state is finite
PASS  camera       phone 1920x1080, fov 75 deg; clip 1920x1080
PASS  objects      all of circular_device, yellow_screwdriver, wipe_cloth, green_bowl, mint_wipes_packet, swab_packet, grid_tablecloth, left_curtain, yam_bimanual are in the scene
PASS  penetration  worst overlap 0.01 mm between work_table and yellow_screwdriver (bar 1 mm)
PASS  rest         nothing moved more than 1.66 mm in 60 steps (bar 2 mm); not measured (no position to read): green_bowl
PASS  finite_after still finite after 60 steps
```

**All gate lines pass. The world-fixed bowl has no body-pose row, so the rest line correctly lists it as unmeasured.**

- Starting-state measurements from `./ctl eval` are in `run/start_measurements.json`: **rear-normal z component -1.000000; screw angle 0.000000 rad; wipe–bowl distance 0.3401 m; driver–bowl distance 0.1875 m**. All four task checks are false at the start. The task checks are final-state proxies; wiping cleanliness and the action sequence require trajectory/visual evaluation.

## Assumptions

**Scale and camera.** No absolute dimension or camera pose is supplied. `ref/camera.json` explicitly contains intrinsics only, despite the batch's generic description mentioning poses. The supplied `K_rgb` is used directly: `fx=737.463745`, `fy=700.000044`, principal point `(960,540)`, resolution `1920×1080`, vertical FOV `75.295238°`. The first pose was fitted to 15 approximate grid intersections, with maximum reprojection residual about 9.9 px. A **50 mm grid pitch** sets the entire metric scale; all sizes scale with that assumption. Camera eye is world `(-0.249214, 0.194792, 1.243236)` m. The work-surface origin is world `(-0.015, 0, 0.750)` m.

| Thing | Assumed geometry or material |
| --- | --- |
| Worktable | 0.73 × 1.50 m, 44 mm top, 0.75 m high; dimensions and edge inferred from the grid. |
| Circular device | Rigid white plastic assembly: large disk Ø142 × 14 mm, small disk Ø116 × 12 mm, centers 116 mm apart; bridge 37 × 224 × 14 mm. Body mass 0.36 kg. Rear panel Ø139 × 1.5 mm remains fitted. |
| Screws and driver | Screw heads Ø7 mm, approximately 1.25 mm thick, 1.1 mm cross-slot width, 0.65 mm recess depth; 2 g each. Driver about 126 mm long, 21 mm maximum handle diameter, 3.8 mm shaft diameter, 2.8 mm cross tip, mass 52 g. Slot dimensions and weak joint damping/friction are modeling choices. |
| Bowl and unused tools | Rigid glazed bowl: approximately Ø155 × 62 mm, tilted 8° toward the operator to match the opening. Utility knife about 140 mm, spare driver about 117 mm, tweezers about 104 mm long. Their unseen depth is estimated. The initial device and driver body-origin heights, 9.3 and 9.21 mm over the work-surface frame, were set from simulated resting positions; the driver also uses its passively settled handle-roll orientation. |
| Wipe and tablecloth | `robosimstudio_materials.cloth` through `rss.sheet`: a wrinkled 100 × 67 mm wipe, 85 g/m² and 0.6 mm nominal thickness; tablecloth 0.72 × 1.49 m, 220 g/m² and 1 mm. Fabric stiffness, friction and damping are unmeasured. |
| Packets | `robosimstudio_materials.bag` through `rss.bag`, simulated by SuperDex. Mint pouch 103 × 195 mm, 0.25 mm film; transparent swab pouch 88 × 96 mm plus a 6 mm lip, 0.2 mm film, display opacity 0.24. Hidden contents proxy 78 × 160 × 20 mm; lid 54 × 36 × 4 mm. The bundle contains 27 approximate 86 mm swabs. |
| Curtain and room | Curtain is a 0.54 × 1.65 m cloth panel, 300 g/m², 1 mm thick, with roughly 35 mm pleats and an assumed perimeter mounting. Unseen room/decor dimensions are estimates; geometry and coordinates are in `scene.py`. |
| Lighting and contact | Window-side renderer area light: 0.8 × 0.8 m at world `(0.46,0.18,1.40)` m, tilted 35°, intensity 5000 in renderer units, ambient 0.8. These are image-fit settings, not measured lux. Rigid bodies share MuJoCo at 500 Hz; cloth uses VBD and bags use SuperDex. Table/driver friction is assumed near 0.6. |
| Evaluation | Rear-face normal cosine ≥0.9, upper-left screw rotation ≤−2π, wipe–bowl distance ≤0.17 m, and driver–bowl distance ≤0.12 m are assumed thresholds. The exact screw turn count and a deposit into the bowl are occluded. Later cover removal from the full recording is outside this segment. |

**Textures from the stills.** `assets/device_label.png` is only the device's own red-bordered label, rectified from `ref/t002.40.jpg` using corners approximately `(815,789), (850,783), (866,886), (829,894)`; it is on the rear panel. The allowed far-field window photographs are `assets/street_left.jpg`, cropped from `ref/t000.00.jpg` at `(245,0)–(795,335)`, and `assets/street_right.jpg` at `(875,0)–(1190,335)`. Neither contains the workbench or hands. They are ordinary UV-mapped vertical window vistas, not camera projections. The grid and mint print are procedural; other surfaces use geometry and colors. No reference frame is projected onto the table or handled objects.
