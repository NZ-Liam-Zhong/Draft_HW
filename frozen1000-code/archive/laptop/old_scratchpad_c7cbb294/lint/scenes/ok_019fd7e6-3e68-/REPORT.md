# openaoe__raw_019fd7e6-3e68-43ec-a5e7-494272a03591_seg_3__t0088__codex

## What still differs from the reference

The twin reconstructs the first-frame arrangement, with a free open phone chassis, detached display, rear cover, precision driver, selected bit, four separate screws and a bit kit. The person is omitted as required. The phone electronics, cover ribs, glass, labels and camera module are simplified authored geometry; fine scratches, torn foil, exact lettering and connector details remain missing. The kit has four rows of six slots, with one selected bit outside it.

The wooden table, turquoise stool, blue perforated shelving, stored boxes, dark divider and tiled floor are built in 3D. Shelf dimensions and contents are approximate; small background tools, cables and upper-frame packaging are omitted. The stool label is a generated English approximation of the printed label. The wood and floor patterns are procedural, without photographic surface textures.

The render uses LAB lighting with key intensity 1.6 and neutral ambient 0.25. It is softer and more uniform than the reference's warm, directional sunlight. The strong human shadows are absent. The fixed camera matches the first frame; the real head-mounted camera moves throughout the clip. No task motion was executed, and no routine, take or strip was made under this batch's scene-only scope.

## Shortcuts and departures from the reference

- Screw threads, thread retention, helical travel and torque-driven loosening are **not modeled**. Each screw is a free rigid body supported on the chassis collision envelope. Heads sit a few millimetres above the visual boss surface. The later evaluator can score removal and placement, but cannot establish that unscrewing caused release.
- The selected bit and screwdriver are separate free bodies without magnetic retention or a socket constraint. They rest beside the kit instead of floating in the omitted hands at the first-frame contact point.
- Moving rigid props use flat bounding-box collision proxies over their detailed visual meshes. The phone's apparent battery cavity is therefore filled for collision. Spare bits are visual parts of the kit body, not individually removable bodies; the selected bit is independent.
- No object poses are scripted, and no latch, spring, attachment, object joint motor or added finger collider is used. No grasp feature was enlarged to make a routine work. The stock `yam_bimanual` is mounted behind the operator edge, with its bases at floor-frame (-0.49, -0.18, 0.762) m and a separate supporting beam. It was not driven.
- Rigid bodies and robot fingers share MuJoCo at 500 Hz. The untouched tissue uses the paper solver on VBD with one-way rigid-to-paper coupling; paper forces do not feed back into the rigid bodies.
- `screws_aside` is an invisible goal region over a free area of the table, not an added tray or fixture visible in the reference. `screw_1` is an assumed identity for one removed screw; the clip cannot settle the count or identity of every tiny fastener.

## Readings judged

The final save built successfully as live generation 7. The page remains paused at the initial state at http://localhost:8105.

Inspected the full clip contact sheet `ref/contact.jpg`, phase stills at 0, 3, 7, 10, 15, 20 and 26.9 seconds, and contact crops `ref/contact_details.jpg`. The samples show screwdriver contact by 3 seconds, removal around 15–17 seconds and continued turning at the end.

Final first-frame pair: `run/cmp_005_beside.png`. Final look sheet: `run/cmp_005_look.png`. Side inspection: `run/snap_002.png`, also posted on the page. Table, mount, stool and shelf frame were checked from the side. The masks in `ref/*_mask.png` are hand-drawn full-extent estimates; the hands obscure much of the chassis and bit case, so their scores are approximate.

| Thing | Render/reference size ratio | Centre offset | IoU |
| --- | --- | --- | --- |
| display | 1.03 | 0 px horizontal, 3 px low | 0.94 |
| back_cover | 1.06 | 6 px left, 5 px low | 0.80 |
| phone | 1.03 | 3 px right, 6 px low | 0.85 |
| bit_case | 0.99 | 2 px left, 7 px low | 0.90 |

Final gate, recorded in `run/check.json` and `run/log.jsonl`:

```text
PASS builds        final rebuild landed
PASS finite        every state value finite
PASS camera        reference 1920x1080, vertical FOV 74.94 degrees; clip 1920x1080
PASS objects       all 14 named scene items present
PASS penetration   worst overlap 0.06 mm, phone / screw_2; bar 1 mm
PASS rest          largest drift 1.47 mm over 60 steps; bar 2 mm
PASS finite_after  state remains finite
```

The largest drift is the paper tissue, 1.47 mm. Screws drifted 0.27–0.28 mm; the phone drifted 0.02 mm. No gate FAIL is accepted. The 14 named items include the tissue.

`./ctl eval` measured both task checks false at the initial state: screw_1-to-phone distance 0.0561796 m (goal >0.08 m), and containment in `screws_aside` 0.0 (goal >=1.0). Exact positions, region bounds and names are retained in `run/task_start_measurements.json`. End-state task success has not been demonstrated.

## Assumptions

- **Camera:** `ref/camera.json` explicitly contains intrinsics only and says no per-frame poses are available. Used its K directly: fx=746.172424, fy=704.545448, principal point=(960,540), resolution 1920x1080. K implies horizontal FOV 104.2868 degrees, whereas the separate metadata says 107.45 degrees; K takes precedence. Vertical FOV is 74.9368 degrees. The first-frame pose was fitted from the display rectangle and table edges, with the camera about 418 mm above the tabletop. Fit data are in `assets/calibration.json`.
- **Scale:** no metric dimension was supplied. The detached front/display is assumed 60 x 116 x 8 mm. This anchors a 61 x 119 x 7 mm chassis, 60 x 116 x 4 mm cover, 65 x 171 mm bit kit, and a 488 x 760 x 26 mm tabletop. Table height is assumed 740 mm; the void cell's work frame is the floor, and the scene adds this height explicitly. The stool seat is 230 x 210 mm at 640 mm height. Depth, hidden geometry and shelf dimensions are estimates, not recovered measurements.
- **Identity and fasteners:** the left black front assembly is treated as the detached display of this phone rather than a second intact phone. The small red tabletop device is approximated as a compact camera. Four edge screw sites are inferred behind the hands; modeled screw heads are 2.6 mm across, with 1.3 mm shafts. The visible chassis is treated as having an empty battery well. There are no hinged phone parts in this already-open state.
- **Materials:** phone, display, cover, kit, screws, bit, driver, red camera and loose component are rigid bodies because their shapes remain rigid in the clip. The table, steel shelving, stool, divider, boxes and floor are static rigid fixtures. The white crumpled tissue is `rss.paper`, using a creasing shell with 28 g/m² areal density, 0.30 rad yield angle and authored corrugations as its rest shape; it is not a rigid visual stand-in. No cloth, rope, cable, bag, tape, soft body, grains or liquid is instantiated.
- **Dynamics:** assumed masses are chassis 95 g, display 65 g, cover 14 g, kit 140 g, driver 25 g, selected bit 1 g, each screw 0.06 g, red camera 100 g, loose component 3 g and metal rod 3 g. Sliding friction is approximately 0.6–0.65. These parameters have not been identified from motion data.
- **Textures:** `assets/oak.png`, `assets/stone.png` and `assets/stool_label.png` are generated locally. No texture was cropped from a still; no frame, shadow, hand, reflection or highlight is projected onto geometry.
- **Evaluation:** the segment shows a screw removal followed by more unscrewing, not completed disassembly. The English task therefore asks for one removal. The goal region's world bounds are x=[0.015,0.160], y=[-0.120,0.050], z=[0.740,0.751] m, an assumed clear placement area. The containment and distance checks reject the start and do not reward dropping the screw on the floor.

## Retrofit

Added two mechanisms operated by the task (`physics=rss.MUJOCO_500HZ` was already present on the scene):

- `bit_snap`: `rss.snap('bit_snap', 'screwdriver', 'selected_bit', break_force=5.0, state='separate', mated=(0., -.051, 0., 0., 0., 0., 1.))`.
  - **Why:** Phase 1 of the task fits `selected_bit` (`0.001` kg) into `screwdriver` (`0.025` kg). The two parts begin apart on the tabletop (`state='separate'`) and end fitted together (`state='snapped'`). In `screwdriver`'s body frame, the front chuck face is at `y = -0.042` m and `selected_bit`'s hex shank rear face is at `y = +0.009` m, so `mated` places `selected_bit` at `(0, -0.051, 0)` m with identity relative rotation `(0, 0, 0, 1)`.
  - **Force:** `break_force=5.0` N (exceeding `max(5 * 0.001 * 9.81, 2.0) = 2.0` N for the 1 g bit).
- `screw_1_thread`: `rss.screw('screw_1_thread', 'screw_1', 'phone', pitch=.0005, thread_len=.002, crack_torque=.2)`.
  - **Why:** The task unscrews fastener `screw_1` (`0.00006` kg) from the open `phone` (`0.095` kg) and sets it aside on the table. `screw_1` starts `"seated"` at its threaded site on `phone` with its shaft along `+z` (`0.5` mm pitch over the `2.0` mm shaft length, 4 turns) and ends `"loose"`. Other parts that are not removed by the task (`screw_2`, `screw_3`, `screw_4`, `display`, `back_cover`) are left unchanged.
  - **Torque:** `crack_torque=0.2` N m, `pitch=0.0005` m/turn, `thread_len=0.002` m.

