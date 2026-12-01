# Electronics enclosure: rear fastener removal

## What still differs from the reference

The twin reconstructs the settled starting arrangement. The clip's human is omitted as requested, so surfaces hidden by the hands and arms are visible. The drill begins supported on the table rather than in the right hand during its placement. There is no routine, motion playback, or take.

The enclosure has the rack ears, separate cover, vent detailing, rear connectors and warning label, but lacks its exact printed legends, fingerprints, internal electronics and fine stamped features. The drill housing, grip, chuck, torque ticks, trigger and labels are modeled, with simplified molded detail. The phone's case pattern and glass reflections are approximate. The carpet, blind and green backdrop are reconstructed rather than photographed. Lighting is a neutral soft overhead panel and dome; the clip's directional light, green reflections, hand shadows and phone exposure are not reproduced exactly.

## Shortcuts and departures from the reference

- **Fastening mechanics:** six representative free rigid screws sit in clearance bores. There are no helical threads, screw torque thresholds or rotational release constraints. A screw can be pulled out without unscrewing. The exact fastener count and whether each visible operation concerns a panel screw or a connector fastener could not be resolved. This limits the task's mechanical fidelity.
- **Drill:** the tool has a free housing, a continuous passive bit revolute joint, and a passive trigger slide limited to 0–3.2 mm. Neither joint is powered. Its visible rounded housing uses simpler box contacts. Powered drilling and bit engagement are not validated.
- **Cover:** this is a separate free sheet-metal cover, not a hinged lid; no hinge is visible in the clip. Its side flanges stop about 3 mm before the front face so they clear the rack ears. The six screw bores are rectangular clearance openings rather than machined circular threaded holes. Vent slots are visual surface details.
- The small loose screws have flat hexagonal head facets so they rest stably. Their exact head profiles are not resolved in the reference. The 24 bits are visual parts of one free bit-tray body rather than separately removable bodies. The washer's collision hull fills its small central hole, while the visual mesh retains the hole.
- The green backdrop uses the shipped cloth membrane implementation. All its vertices are clamped to an assumed background frame; it does not billow. Carpet and blinds are fixed scenery. This clamp applies only to the room backdrop.
- The starter `yam_bimanual` is retained on an added pedestal at the near edge, with its mount turned 90° to face the work. It substitutes for the person and has no manipulation routine. No handled object is attached to a hand, scripted, fixed, or kinematic. No extra finger colliders are added.
- All textures are authored synthetic assets: `drill_label.png`, `warning_label.png`, `laminate.png` and `carpet.png`. No reference pixels, projected frames, baked hands, shadows, highlights or reflections are used as scene textures.

## Readings judged

Reference: `ref/contact.jpg` covers the whole 78 s clip. Phase stills are `t000.00.jpg`, `t002.00.jpg`, `t005.00.jpg`, `t010.00.jpg`, `t012.00.jpg`, `t022.00.jpg`, `t040.00.jpg`, `t062.00.jpg`, and `t077.90.jpg`.

The phone mask in `ref/phone_mask.png` traces its case. The first colour key found no phone region and was replaced with that mask. On `cmp_003_look.png` / `cmp_003_beside.png`, the phone measured 1.09× silhouette area, 1.04× width, 1.02× height, 9 px left and 5 px low, IoU 0.80. The earlier look sheet identified the oversized blocky drill, clean table, missing floor and incorrect table-edge angle; these were subsequently edited. `cmp_003_look.png` also showed the extension's angle mismatch and the blind intruding into the foreground; both prompted the final edit. The side inspections `snap_002.png` and final `snap_003.png` showed the chassis and tools supported on the table and both robot bases supported by the separate pedestal, with clearance from the table.

Final visual judgment: `cmp_004_beside.png` and `cmp_004_look.png`. The phone retains IoU 0.80; the corrected extension reaches IoU 0.79, area ratio 0.98×, width 0.86×, height 0.88×, 1 px left and 4 px low.

On that look sheet, the phone still lacks the exact rounded case corners and diagonal glass reflection; it sits against the white tabletop and the distant grey blind. The extension lacks the reference's stepped head, small grooves and surface wear; the background is the same white table with loose hardware. Their reference shadows are broad and soft; the rendered panel/dome illumination is more uniform. The enclosure lacks the fingerprint reflections and fine vent depth. The floor remains darker than the clip, and the added robot pedestal replaces the area occupied by the person/chair in the reference. These differences remain in the delivered scene.

The final no-touch gate, including every free object and the mounted cloth, is saved in `run/check_final.json`. It ran 100 control steps (2 s at 50 Hz), then reset the scene. No FAIL is accepted. The final build is loaded and the page is left paused at the initial state.

```text
PASS  builds       the last rebuild landed
PASS  finite       every number in the state is finite
PASS  camera       phone_camera 1920x1080, fov 74 deg; clip 1920x1080
PASS  objects      all of chassis, cover, power_drill, smartphone, driver_extension, bit_tray, panel_screw_1, panel_screw_2, panel_screw_3, panel_screw_4, panel_screw_5, panel_screw_6, loose_screw_1, loose_screw_2, loose_screw_3, loose_screw_4, loose_screw_5, loose_screw_6, loose_screw_7, loose_screw_8, red_washer, green_backdrop are in the scene
PASS  penetration  worst overlap 0.03 mm between worktable and power_drill (bar 1 mm)
PASS  rest         nothing moved more than 0.41 mm in 100 steps (bar 2 mm)
PASS  finite_after still finite after 100 steps
```

`run/task_start_measurements.json` records the initial screw-to-chassis distances: 0.211139, 0.151324, 0.108622 and 0.108622 m. The four thresholds are 0.216139, 0.156324, 0.113622 and 0.113622 m; all predicates are false at time zero. All object/check names exist, and the drill joints are `bit_spin` and `trigger_slide`. No take or strip is produced, per the batch instruction.

## Assumptions

- `ref/camera.json` contains **intrinsics only**, despite the batch prompt mentioning poses. It explicitly says that the head-mounted phone moves and no per-frame poses are available. The camera uses its supplied 1920×1080 calibration: fx 747.5808105, fy 710.7693437, principal point (960, 540), horizontal FOV 106.969°, vertical FOV 74.451°.
- Metric scale assumes a 73×152 mm phone case. A planar fit to its four first-frame corners estimates the camera eye at (0, −0.390, 1.013728) m in the room frame, about 264 mm above the 750 mm table. These are inferred extrinsics, not supplied measurements. Only the initial camera pose is reproduced; head motion is not.
- The white worktop is 1.20×0.75 m, 25 mm thick, at 0.75 m height, yaw 11.522°. Its visible near-edge line was fitted by intersecting image rays with the table plane. Legs, pedestal and backdrop frame dimensions are estimates.
- The enclosure body is assumed 430 mm wide and approximately 193 mm deep, with a 45 mm chassis wall, 2 mm cover and 4 mm feet. The rack-ear span is about 486 mm. Width uses the common rack-enclosure scale; the shorter depth follows the projected first-frame short side. No physical size was provided by the dataset.
- The drill is about 177 mm from motor rear to bit tip, with a roughly 120 mm grip span, scaled to the reference. Its label is generic rather than a brand claim. The driver extension is about 90 mm long. The phone, extension, bit tray, loose screws and washer remain free portable bodies even when the clip leaves them untouched.
- Assumed masses: chassis 2.1 kg, cover 0.42 kg, drill 0.95 kg, phone 0.19 kg, bit tray 0.16 kg, extension 0.04 kg, panel screws 3 g each, loose screws 2 g each, washer 1 g. Friction is estimated, not measured.
- Materials: steel enclosure, cover, screws, washer and extension are **rigid**; phone and bit tray are **rigid**; the drill is **jointed** rigid plastic/rubber/metal; the mounted green backdrop is **cloth** (`robosimstudio_materials.cloth`). The carpet is represented by a fixed textured floor rather than deformable pile. No handled cable, liquid, granular material or other deformable appears.
- The local annotations and observed progression are interpreted as **removing** rear fasteners. The whole-recording note describes fastening more generally. The cut occurs during the right-hand operation, so `task.json` checks extraction of four representative left-to-middle fasteners, not complete cover removal or completion of the last right-side screw. These checks use screw-to-chassis body-origin distances, with thresholds 5 mm beyond each screw's initial radius. Region centers in this library do not rotate with a body, so attached regions are not used for these checks. Rigidly rotating the enclosure with its seated screws preserves the scored distances. The checks can also pass for sufficiently large relative displacements other than extraction; they do not prove screw rotation, thread release or powered operation.

## Retrofit

- **Added mechanisms (`rss.screw`):**
  - `panel_screw_1_screw` (`part="panel_screw_1"`, `into="chassis"`)
  - `panel_screw_2_screw` (`part="panel_screw_2"`, `into="chassis"`)
  - `panel_screw_3_screw` (`part="panel_screw_3"`, `into="chassis"`)
  - `panel_screw_4_screw` (`part="panel_screw_4"`, `into="chassis"`)
  - `panel_screw_5_screw` (`part="panel_screw_5"`, `into="chassis"`)
  - `panel_screw_6_screw` (`part="panel_screw_6"`, `into="chassis"`)
- **Why:** The task turns the enclosure (`chassis`, `2.1 kg`) to expose its rear connector panel and unscrews the rear-panel fasteners (`panel_screw_1` through `panel_screw_6`, `0.003 kg` / `0.0294 N` each) using the cordless drill. Previously, these six fasteners sat as unjoined free bodies in clearance bores and could slide out without rotation. Joining each fastener to `chassis` with `rss.screw` keeps all six seated while the enclosure is rotated and requires unscrewing about the hole axis to transition from `"seated"` through `"threaded"` to `"loose"`. Each mechanism has a corresponding `mechanism_state == "loose"` check in `task.json`.
- **Parameters, forces, and torques:**
  - Initial `state="seated"`; target state in `task.json`: `"loose"`.
  - `axis=(0.0, 1.0, 0.0)` in `chassis`'s local frame (pointing outward from the `+y` rear panel).
  - `pitch=0.0007` m (`0.7 mm` travel per revolution, typical M3/M4 panel screw).
  - `thread_len=0.008` m (`8 mm` engaged thread travel for the `11 mm` shaft).
  - `crack_torque=0.4` N m (loosening torque required to crack each seated fastener into `"threaded"`, with default `thread_friction=0.04` N m).
  - `break_force=None` (cannot be pulled out axially without unscrewing).
- **Other candidate parts and known limits:**
  - `cover` (`0.42 kg`) on `chassis` (`2.1 kg`): already unfastened/loose at `t=0` (the hands lift the loose cover slightly at `t=2.0–5.0 s` before any rear screws are unscrewed, and it remains resting on the chassis), so it is not joined.
  - `loose_screw_1` through `loose_screw_8` (`0.002 kg` each) and `red_washer` (`0.001 kg`): already removed and resting loose on the worktable for the entire clip (and per known library limit, `rss.screw` has no `mated=` pose for fasteners starting away from a threaded hole).
  - `power_drill` (`housing` `0.93 kg`, `bit` `0.012 kg`, `trigger` `0.008 kg`): already modeled as a free articulated body (`bit_spin`, `trigger_slide`). The earlier moving-device control limitation is superseded; this asset already has its own trigger joint, so the targeted pass below checks that joint directly. Tool motor logic remains unmodeled.


### Targeted control pass — 2026-11-06

The initial-delivery passages above describe the historical reconstruction. The existing screw retrofit supersedes their claims of unthreaded loose panel fasteners. This targeted pass changes only the control check and this report. The inherited task text says four extracted fasteners while its prior retrofit checks all six; that pre-existing discrepancy is preserved under the instruction to change nothing else.

- Followed case 1: the control is already articulated. `assets/drill_jointed.usda` defines `PhysicsPrismaticJoint /Object/trigger_slide`, connecting `/Object/housing` to `/Object/trigger`, along local +Y with limits 0–0.0032 m. `scene.py`, all assets, object poses, geometry, materials, camera, and physics are unchanged. The existing MuJoCo 500 Hz rigid backend and VBD backdrop routing remain. No duplicate button/switch mechanism was added.
- Added one `joint_position` check in `task.json`: `a="power_drill"`, `joint="trigger_slide"`, position >= 0.002 m. This measures the existing trigger slide; it is not a `mechanism_state` check because this is an asset joint. The six existing screw mechanisms and their checks are preserved.
- Reference judged: `ref/contact.jpg` and `ref/t077.90.jpg`. The right hand holds the drill at the final rear fastening point while the left steadies the enclosure. Trigger displacement is occluded; 2.0 mm (62.5% of the modeled 3.2 mm travel) is an assumed pressed threshold, with no added hold duration. It checks the interpreted operating state at the cut, not whether the drill was powered earlier.
- No forces or torques were changed. Existing trigger damping is 0.2 and friction 0.02; no return spring or motor was added. The passive bit and trigger remain a limitation: this predicate does not validate powered drilling, bit engagement, or contact-only task completion. No routine/take was added.
- Rechecked the drill, chassis, cover, all six joined screws, and mounted backdrop for 100 steps: `run/retrofit_control_check.json` reports PASS for builds, finite, camera, objects, penetration (0.01 mm, 1 mm bar), rest (0.00 mm, 2 mm bar), and finite_after.
- Direct joint readback is saved in `run/retrofit_control_joint.json`; the pressed predicate is false at rest. `run/retrofit_control_unchanged.sha256` verifies that scene.py and the jointed drill asset are byte-for-byte unchanged.
- Current visual pair: `run/snap_001_vs_ref.png` (render `run/snap_001.png`). The same authored arrangement and existing visual departures remain; no geometry, light, or camera edits were made. The prior report’s look sheets are not present in this copy of the twin, and `ctl log` initially contained no readings.

- Isaac re-check: **PASS**, strict tolerance, finite state, USD validation **PASS**. Saved delivery-gate results are `run/retrofit_control_isaac/isaac_check.json`, `validation.json`, `roundtrip.json`, and `done.json`. This verifies exported rest stability; it does not demonstrate the manipulation task.
- Delivery state: page paused at its initial state; no scene or asset edits.

## Lint

The final live linter (`run/retrofit_control_lint.txt`, `lint.json`) reports **0 errors, 0 warnings, 1 informational note**. `floating` reports the cover 43.2 mm above the worktable. The cover rests on the chassis, not directly on the table; the 100-step rest check measures 0.00 mm cover drift. Its authored placement is preserved under the targeted-pass restriction.
