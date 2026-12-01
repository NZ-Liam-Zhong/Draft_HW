# Fan disassembly twin

## What still differs from the reference

Dynamics remain limited: the unsupported housing can roll, the boards and tool fall, and the unthreaded screw can bounce. The clip's person is omitted, as requested. A YAM bimanual robot stands on separate pedestals on the operator side. This delivery reconstructs the first frame; it has no routine, animation, take or strip.

The fan has an open pedestal, internal motor and screw bosses, a tilted circular rear grille with 24 radial ribs, a central cover, a molded seam and a small charging-port opening. These are measured approximations, not a recovered product CAD model. The internal gears, solder connections, fastener threads and fine molding are incomplete. The detached cover, battery sleeve, PCB components, connector and loose screws are present. Some surfaces hidden by hands in the first frame were inferred from the later inspection views.

The turquoise cloth is a folded deformable membrane. Its particular folds and fine weave differ. Background stock is simplified bread in rigid clear trays; retail labels and the lower stock's flexible wrapping are omitted. The wall, laminate shelf, red front rail, perforated backboard, channel uprights, right shelf cheek, tiled floor and two bins are geometry. Bin rims are brighter and larger than in the photo. Background proportions remain approximate. Light is a neutral dome and overhead panel; its direction, warmth and human-cast shadows differ from the phone capture.

## Shortcuts and departures from the reference

- The board, tool, wire and housing are free at their first-frame positions. The human support forces are absent. They can fall or shift when stepped; no invisible support, latch, weld to a hand, pose animation, object motor or added finger collider substitutes for those forces. The final page is left paused at reset.
- The fan head and pedestal are one rigid body. The clip does not resolve any motion of a fan tilt joint, so no unobserved hinge is introduced. Internal motor parts and screw bosses are geometry belonging to that body.
- Screw thread engagement is not modeled. `internal_screw` is a separate free rigid body; a later evaluator must review loosening visually or add a thread model. The clip does not clearly establish complete removal of that screw.
- `wire_assembly` uses `robosimstudio_materials.rod` on the SuperDex Cosserat backend. It is not soldered or joined to the two rigid boards. Its lightweight reaction on rigid bodies is omitted by the backend's `feedback='off'` setting. No grasp latch is used.
- `towel` uses `robosimstudio_materials.cloth.ClothSpec`, a mesh membrane with nonzero rest curvature and 90 settling frames. The fold memory and material coefficients are assumed. No pins or kinematic holder are used. SuperDex reaches its 69-iteration linear-solver limit during some cable settling steps; finite-state checks pass, but cable dynamics are not calibrated.
- Fan and screwdriver collision meshes are authored convex pieces that preserve the open shell and thin tool shaft. The cover, battery, boards and pry tool use box collision approximations. The clear trays have thin separate wall proxies. Backboard perforations are dark shallow circular mouths on a solid collision panel, rather than through-holes.
- Robot mount position and independent pedestals are additions required by this batch. No robot motion is demonstrated or claimed.
- No photograph is used as a texture, backdrop projection or surface image. All visible assets are local procedural meshes and flat materials.

## Readings judged

Reference: `ref/contact.jpg` covers the whole 27-second clip; `ref/contact_details.jpg` crops the contact phases. The timeline includes 0, 1, 3, 6, 8, 20, 23 and 26.96 seconds. The comparison reference is `ref/t000.00.jpg`.

The delivered appearance was judged on **`run/cmp_006_beside.png` and `run/cmp_006_look.png`** after the last rebuild. Earlier comparisons 1–5 record the camera, lighting, cloth and shelf refinements. The manually drawn `ref/*_mask.png` masks estimate full silhouettes, including hand-hidden fan portions; these are silhouette measurements, not appearance scores.

| Thing | Size ratio | Center offset (x, y) | IoU |
| --- | ---: | ---: | ---: |
| `fan_housing` | 1.028 | (0.3, 4.1) px | 0.8247 |
| `base_cover` | 0.961 | (1.2, 0.8) px | 0.8998 |
| `battery_pack` | 1.022 | (1.6, 0.6) px | 0.8778 |

`run/snap_002.png` inspected the delivered geometry from the side and above, including the free fan shell, worktop, shelf cheek and independent robot pedestals. `run/snap_001.png` is an earlier lower side view. No geometry was changed after the final side picture.

Final gate: `run/final_gate.json` (also `run/check.json`), logged after the final rebuild:

```text
PASS  builds       the last rebuild landed
PASS  finite       every number in the state is finite
PASS  camera       phone 1920x1080, fov 75 deg; clip 1920x1080
PASS  objects      all of fan_housing, circuit_board, switch_board, base_cover, battery_pack, towel, wire_assembly, screwdriver, internal_screw, yam_bimanual are in the scene
PASS  penetration  worst overlap 0.00 mm (bar 1 mm)
FAIL  rest         internal_screw drifted 331.43 mm in 60 steps left alone (bar 2 mm)
PASS  finite_after still finite after 60 steps
```

The rest FAIL is accepted as a documented dynamics limitation. The screw has no thread constraint and can fall or bounce; the PCB and tool lose the support supplied by the omitted hands. The housing also shifts and the deformables continue settling. This does **not** establish agreement with the clip's motion or a stable unattended resting state. Measured 60-step drift:

| Thing | Drift (mm) |
| --- | ---: |
| `fan_housing` | 90.76 |
| `circuit_board` | 72.28 |
| `switch_board` | 65.30 |
| `base_cover` | 0.00 |
| `battery_pack` | 0.00 |
| `screwdriver` | 113.68 |
| `internal_screw` | 331.43 |
| `yam_bimanual` | 0.00 |
| `towel` | 14.75 |
| `wire_assembly` | 15.26 |

The final page is paused and reset to the reviewed initial state. No routine, take or strip was made, per the batch instructions. No library test tier was run for this live twin.

`run/task_initial_measurements.json` records the task checks at reset: board-to-housing distance **0.076302 m** (<0.17 m) and housing reference-point height **0.052000 m** above the tabletop (<0.10 m). Both checks have `holds_at_start: false`; all task object names exist in the scene. `task.json` leaves screw loosening, wire placement and inspection to trajectory/visual review because the two rigid-body checks cover extraction and lifting only.

## Assumptions

- `ref/camera.json` explicitly says **intrinsics only; no per-frame poses**. The supplied calibration is retained exactly: 1920×1080, fx 737.300354, fy 704.545448, principal point (960,540), vertical FOV 74.9368°. Camera pose was fitted to four visible shelf-bay corners. An assumed 1.10 m bay width gives approximately 0.32 m shelf depth and a camera tilt of 61.6° downward. `run/camera_fit.json` records the intermediate fit at a 1.28 m trial scale; the final scene uses the scaled 1.10 m assumption. Absolute metric scale is underdetermined and every metric size inherits this bay-width assumption.
- The tabletop is 0.75 m above the floor, 1.50 m wide overall and 0.32 m deep. The custom cell's origin is the center of this top. Camera coordinates remain world coordinates; scene placement helpers convert surveyed x/y values to that centered frame.
- Fan head diameter is about 0.13 m, pedestal about 0.10 m, detached cover about 0.103 m, battery about 0.076×0.024×0.018 m and board about 0.030×0.018 m. These sizes follow the inferred camera scale; the reference provides no ruler or product dimensions.
- Masses are assumed: housing 0.22 kg, cover 0.024 kg, battery 0.038 kg, main board 0.007 kg, screwdriver 0.020 kg. Sliding friction is generally 0.6–0.65. Contact parameters are engineering defaults, not identified from this clip.
- Wire radius is 1.3 mm with 16 centerline segments, effective modulus 2 MPa and axial stiffness 200 N. The cloth uses 0.12 kg/m² areal density, 1.5 mm contact radius, bending stiffness 0.08 N·m/rad and friction 0.7. No reference force or fabric measurements constrain them.
- Phase times follow the inspected clip: extraction 0–1.5 s, placement 1.5–3 s, grasp/lift 3–6 s, screwdriver work 6–21.5 s, inspection 21.5–24.5 s, then more screwdriver work through 27 s. These are approximate transitions, not claimed millisecond annotations.
