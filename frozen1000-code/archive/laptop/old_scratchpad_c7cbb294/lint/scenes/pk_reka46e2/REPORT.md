# reka__46e2faf5-c805-41a2-8c62-e6e5fb993684__t0009

## What still differs from the reference

This is the initial assembly station, with the requested YAM bimanual robot replacing the operator. The reference changes from a wide camera at 0 s to a moving head camera by about 0.8 s. `reference` matches the wide first frame; it does not reproduce that later camera motion.

The black motor/pump units retain their mounting feet, aluminium cooling fins, circular inlet, open terminal trough, carrying handle and gridded fan shroud. Their casting contours, inlet depth, fastener seats and labels remain approximations. The four black shrouds in the blue tote are shorter and simpler than the reference parts. The green bin contains 35 separate screws, but they are much sparser and more occluded than the bright bulk fasteners in the reference. The clear liner/bag around that stock is omitted.

The orange board, framed notices, rails, yellow markers, foil-covered upright, power strip, red packaging, foreground bin, tray stack, storage shelves and floor are geometric approximations. Printed notices and motor ratings are synthetic. Wear, scratches, moulded tote handles, exact packaging, distant clutter and people are not reproduced. The steel surface is cleaner and the far room darker. The overhead light housing is built; illumination uses the renderer's neutral soft panel and dome. It lacks the reference's fluorescent directionality, uneven reflections, warm cast and clipped highlights.

There is no demonstrated task motion, as requested for this batch. The final reference frame still shows rear screw driving; the annotated leftward slide at 20 s is beyond what can be reliably observed.

## Shortcuts and departures from the reference

- The screwdriver rests on the bench instead of being held. The flexible pneumatic hose is lowered onto the clear bench perimeter instead of hanging in the air. Its end is near the driver, without a simulated pneumatic connection. These changes permit a stable scene with the human omitted.
- Each motor is one free rigid assembly with 14 compound collision pieces. The terminal trough and handle gaps stay open. Fine screw threads, rotor motion, driver-bit rotation, thread engagement and tightening torque are not simulated. Small inlet and fastener details are visual geometry.
- Screws, shrouds and the driver use flat box collision approximations under their detailed meshes. The screws were separated into a single layer and designated `screw_01` through `screw_05` for task evaluation. Those identities and their exact count cannot be recovered from the clip.
- Bins, racks, power strip, signs, background storage and transit trays are fixed fixtures. All eight motor units, the driver, all 35 screws, all seven loose shrouds and the hose remain dynamic. No free item was fixed or removed to pass stability. The stock robot and its fingers are unchanged; there are no object attachments, pose-writing routines or grasp latches.
- The hose uses the cable/rod material on SuperDex with one-way coupling: rigid bodies can contact it, but its forces do not push the rigid bodies back.
- The five task checks are geometric assembly proxies: each designated screw must be within 0.205 m of the motor's body origin. They do not establish actual screw engagement or torque. An evaluator needing true fastening must add those observations. No left-slide check is asserted for an unobserved final displacement.

## Readings judged

The full clip was inspected in `ref/contact.jpg` (25 views, 0.8 s apart). Phase anchors are in `ref/timeline.json`: 0, 2, 4, 7, 10, 14, 18 and 19.96 s. Contact crops are `ref/contact_top.jpg`, `ref/contact_side.jpg` and `ref/contact_rear.jpg`.

Final first-frame comparison: **`run/cmp_007_beside.png` and `run/cmp_007_look.png`**. The blue tote is 1.05x the reference width and 1.04x its height; visible segmented area is 0.91x, centre 13 px left and 9 px high, IoU **0.75**. The hand-drawn `ref/blue_bin_mask.png` keys its silhouette. The earlier blue colour key also selected clothing and was rejected. The tote's slope corrected the earlier 112 px vertical error. The final look sheet still shows simplified shrouds, sparse screw stock, clean surfaces and generic background fixtures. `run/snap_003.png` was inspected from the side for depth, bin seats and robot-stand clearance.

`cmp_005_look.png` and `snap_002.png` exhibited stale texture/material colours and were not used to accept appearance. The fresh `station_atlas_v2.png` restored the colours and printed surfaces, confirmed in comparisons 006 and 007. No page restart was used.

Final gate: `run/final_check.txt`, `run/check.json`, and entry 18 in `run/log.jsonl`; **all 52 dynamic things were explicitly named**, for 100 control steps (2 s):

```text
PASS  builds       the last rebuild landed
PASS  finite       every number in the state is finite
PASS  camera       reference 1920x1080, fov 34 deg; clip 1920x1080
PASS  objects      all 52 named dynamic things are present
PASS  penetration  worst overlap 0.97 mm between rack_lower_shelf and screw_bin (bar 1 mm)
PASS  rest         nothing moved more than 0.67 mm in 100 steps (bar 2 mm)
PASS  finite_after still finite after 100 steps
```

Worst drift was `screw_11`; the motor and driver each moved 0.30 mm, `fan_cover_1` 0.41 mm, and the hose 0.14 mm. No final gate failure is accepted. This is the live simulator check, not an Isaac Sim execution. No take or strip was made under the batch's scene-only instructions.

After reset, `run/initial_measurements.json` measured designated screw-to-motor distances of **1.016, 1.067, 1.120, 1.175 and 1.230 m**. All five task predicates are therefore false initially. Task object names were checked against the live scene names. `run/delivery_status.json` records generation 15, a successful final build, finite state, no error, and a paused scene.

## Assumptions

No dimensions, mass measurements or camera calibration were supplied. Absolute scale was estimated from the worker's hand and tool; it is not a metric measurement from the video.

- Floor-frame cell `void`; bench top at z=0.780 m, size 0.86 x 3.80 m. The robot stands on its own pedestal, with 0.17 m between the mounting platform and bench edge.
- Motor visual bounds about 0.316 x 0.152 x 0.196 m; mass 3.4 kg. Eight assemblies represent visible production stock, with `motor_unit` the designated workpiece.
- Driver 0.272 m long, 44 mm diameter, mass 0.55 kg. Screws about 18.5 mm long and 8.1 mm across the head after a 1.1 scale adjustment, mass 3 g each. Shrouds weigh 0.16 kg each; the four main-tote shrouds use 0.8 visual scale.
- Tote slopes are about 30.9 degrees for the blue tote and 40.2 degrees for the green tote. Their supports and positions were fitted to the visible rim geometry. Imported free rigid bodies use friction 0.9; exact contact materials are unknown.
- The fixed first-frame camera is 1920x1080, vertical FOV 33.76 degrees, eye approximately (0.584, -2.244, 2.167) m, with a fitted viewing direction and roll.
- **Materials:** motors, screws, shrouds, screwdriver, plastic bins, bench and fixtures are rigid. The pneumatic hose is a real deformable `robosimstudio_materials.rod.rod`, radius 6 mm, with a stress-free polyline resting on the bench. No cloth, paper, bag, grains or liquid is simulated. The fixed notices are treated as rigid laminated signs; the small red packaging's substrate is unresolved and represented as rigid boxes. Short internal wire-end markings are visual parts of the motor assembly.
- **Textures:** no pixels from the clip were used as scene textures. `assets/station_atlas_v2.png` is an authored colour palette and synthetic printed motor plate; geometry and UVs were generated by `run/build_assets.py`. The photo masks and crops are for comparison only. No frame projection or photographed foreground/background surface is used.
