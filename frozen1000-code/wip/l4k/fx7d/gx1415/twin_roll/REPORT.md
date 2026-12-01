# egoinfinity__GX011415_6e6b451c4f07__codex

## What still differs from the reference

This is a static initial scene and task specification for fastening and placing the **second** caster assembly, approximately 5.75–14.46 s. No robot routine, take, or end-to-end task success is supplied, as required by the batch instructions.

The fastening mechanism is represented by mating helical collision geometry, but **complete fastening failed validation and remains unresolved**. The retained version supports an engaged nut and short clockwise/downward and counterclockwise/upward motion. It did not demonstrate complete seating; stronger torque made the nut climb and tilt. A lower-friction, lower-damping clearance revision ejected engaged nuts and was rejected. The delivered scene restores the earlier stable version. This is not a validated complete fastening twin, and a distance-to-seat check must not be accepted as proof of fastening or preload.

The first assembly and driver rest on the bench rather than occupying the person's held poses. The person is omitted. The casters have simplified compound housings, mounting bosses, hubs and rigid tires; small molded recesses, fastener details and the exact casing contours differ. There are 247 separate supply nuts, substantially fewer and more regularly spaced than in the photograph. Four designated task nuts have internal threads; the supply nuts have simplified open hexagonal bores.

The green scratched bench, conveyor, other assemblies, aerosol can, orange utility knife, floor and hanging air hose are present. Under-bench bags/towels, the steel spring balancer and some peripheral clutter are omitted. Conveyor supporting machinery is abbreviated. The can label is generic. The factory wall and ceiling are assumed surfaces used for light bounce, not measured room geometry. The render remains flatter and less reflective than the clip; the source direction, warmth, shadows and shiny steel highlights do not match exactly.

## Shortcuts and departures from the reference

- **No powered pneumatic motor is modeled.** The driver has a rigid, open six-sided socket. A later policy would have to rotate it physically with the wrist. Motor operation, socket pickup reliability and tightening preload have not been demonstrated.
- The first caster is supported on an added 18 mm bench rest so it can stand without a human hand. The driver is laid flat. The second caster is staged toward the reachable part of the bench; these initial placements are assumptions rather than calibrated measurements.
- Thread geometry is deliberately coarse and enlarged: 3 mm pitch, 9 mm bolt crest diameter, approximately 14 mm nut across flats, 9 mm nut thickness. The retained thread roots have half-width 0.38 pitch, with nut friction 0.50, bolt/frame friction 0.65, and contact damping 1000. The rejected 0.18-friction / 60-damping narrower-root variant is not delivered; these coefficients and the coarse fit are simulation assumptions. This is not a recovered metric thread standard.
- Wheel revolute joints retain the wheels axially even before nut installation. Installing a nut therefore does not change wheel retention. The caster frames and axle shafts form single free rigid bodies, with four passive wheel joints each.
- The conveyor belt is a fixed support, without belt transport. Background assemblies are free articulated props. No free item was made static to pass the rest gate.
- The air hose uses the shipped `rss.rod` / SuperDex Cosserat cable kind, with a genuine overhead end clamp. Its lower end is near, but not attached to, the free driver; there is no pressure or balancer force. No robot latch or grasp pin is active.
- Mechanism diagnostics temporarily initialize one nut in an engaged pose and apply an external test wrench. These are contact-model tests, not robot task executions. Every diagnostic removes its force stage and resets the scene afterward. The delivered scene has no task motion hook, object pose script, attachment, spring, or driven object joint.
- All texture images are procedural: `assets/worn_green.png`, `assets/tire_tread.png`, and `assets/lubricant_label.png`. No photograph crop, camera projection, hand, shadow or reference-frame texture is used.

## Readings judged

Reference: `ref/contact.jpg` and the twelve phase stills in `ref/timeline.json`, including first contact, flipping, the two assemblies' fastening phases, and placement. The file ends at about 14.46 s; the dataset's 14.25 s endpoint is approximate.

The judged pair and look sheet for the delivered source hash `d349b3d0bc` are `run/cmp_004_beside.png` and `run/cmp_004_look.png`. The visible-wheel reference mask is `ref/first_caster_mask.png`. Its first-caster reading is width ratio **0.879**, height ratio **0.990**, center **19.2 px right / 64.9 px low**, IoU **0.3643**. The mask contains the exposed wheel fragments while the simulation exposes the whole caster, so area ratio 1.229 is not a clean full-object size measurement. The look sheet still shows missing density, casing detail, the held-tool pose, and steel highlights. `run/snap_001.png` was opened to inspect the scene from the side, including supports and depth. There is no strip because no take was requested.

The full 100-step gate on this exact delivered source hash (`run/log.jsonl`, entry 8) passed every line: builds, finite, camera, objects, penetration **0.11 mm** (1 mm bar), rest **0.81 mm** (2 mm bar), and finite_after. All 15 free entities were named, including `supply_nuts`; that collection's handle includes every independent nut body, so its drift reading covers the entire supply. At 50 Hz, 100 steps is 2 seconds. These results are preserved in `run/final_check.json` and `run/check_before_final_contact_revision.json`. The rollback restores the exact checked source bytes; hash `d349b3d0bc` was independently recomputed. A later `run/check.json` can refer to the rejected experiment and is not the delivered model's provenance.

Mechanism evidence: `run/force_instrument.json` confirms that the external wrench actually acts: an isolated 8 g nut under +0.20 N rose 77.47 mm in 0.1 s, ending at 1.519 m/s upward. Thus lack of rotation is not a dead force instrument. `run/thread_probe.json` retained an engaged nut under +0.20 N for 1.2 s, with about 0.319 mm change in its caster-local axial coordinate. `run/thread_high_torque_probe.json` produced approximately -1.013 rad / downward motion and +0.839 rad / upward motion at ±0.03 Nm, consistent in direction with the 3 mm helix. `run/thread_seating_probe.json` failed the full-seating test at -0.18 Nm: the nut ended approximately 6.5 mm outward and 7.7 mm sideways from its intended axis. These are explicitly not successful complete-fastening demonstrations.

Initial goal measurements are in `run/initial_measures.json`: the four nut-to-seat distances are **174.2, 287.5, 233.0, 308.0 mm**, and relative axis angles are approximately **1.55–1.57 rad**. The second caster is outside the conveyor destination. All nine task checks are false initially. Task object/check names were validated against the loaded scene. Seat offsets and relative-axis conventions are documented in `task.json`; a later evaluator must also release the hands and test axial retention, since the allowed geometric measures do not establish preload.

Final mechanism verdict: **FAIL for reliable complete fastening**. `run/thread_final_contact_probe.json` tested the rejected low-friction/damping revision: its nut escaped by metres under the diagnostic loads. That revision was rolled back. `run/cmp_005_beside.png` and `run/cmp_005_look.png` were opened, but describe that rejected revision. The delivered source is the earlier exact hash with the passing static gate and the limited retained-thread evidence above. The failure requested by the batch prompt was explicitly tested; it was not hidden behind a `fastened_to` label. The requested task remains specified in full rather than weakened to a proximity or partial-threading task.

## Assumptions

All dimensions, masses, friction values and camera extrinsics are monocular estimates; no metric calibration was provided. The work frame is the `void` cell/world frame, with the bench top at z = 0.75 m. The bench is 0.86 × 0.94 m. Tires are 104 mm diameter and 47 mm wide; axle centers are 146 mm apart. Each caster has a declared 0.65 kg frame and four 0.18 kg wheels. Driver mass is 0.65 kg and each task/supply nut is 8 g.

The task nuts are rigid metal bodies. Caster frames and tires are rigid because the clip shows no tire deformation; wheel joints are passive continuous revolutes. The driver, can and knife are rigid. The flexible hose is a 0.63 m long, 9 mm diameter Cosserat cable; it is not approximated as rigid scenery. No grains, liquid, cloth or bags are simulated in this twin.

The `ego` camera is 1280 × 720, vertical FOV 50°, eye (0.04, -0.61, 1.32), looking at (0.04, -0.14, 0.78). Its 16:9 aspect matches the 1920 × 1080 clip. The YAM pair stands at (0, -0.48, 0.75), facing the work area, on its own pedestal. The part arrangement leaves the robot mounts clear of the bench and conveyor.

Rigid contact runs through MuJoCo's C solver while the scene remains on CUDA for rendering; CUDA graph capture is disabled explicitly. The hose runs through SuperDex. This twin was checked on the live page, not in Isaac Sim; transfer behavior and a full four-nut robot execution remain untested.

The rollback rebuild completed successfully in 79.6 s on the live page after the last source edit. The delivered source remains `d349b3d0bc`, matching the passing 100-step gate and comparison 4. No further scene edits followed.

## Retrofit

Four `rss.screw` mechanisms were added in `scene.py` to model fastening the four loose hex nuts (`nut_1` through `nut_4`, mass 0.008 kg each, weight 0.0785 N) onto the four threaded axle ends of `second_caster` (frame mass 0.65 kg, total assembly mass 1.37 kg with four 0.18 kg wheels):

- `nut_1_screw`: `rss.screw("nut_1_screw", "nut_1", "second_caster", pitch=0.003, thread_len=0.009, crack_torque=0.5, axis=(0, 0, 1), state="loose", mated=(-0.073, 0.0, 0.0715, 0, 0, 0, 1))`
- `nut_2_screw`: `rss.screw("nut_2_screw", "nut_2", "second_caster", pitch=0.003, thread_len=0.009, crack_torque=0.5, axis=(0, 0, 1), state="loose", mated=(0.073, 0.0, 0.0715, 0, 0, 0, 1))`
- `nut_3_screw`: `rss.screw("nut_3_screw", "nut_3", "second_caster", pitch=0.003, thread_len=0.009, crack_torque=0.5, axis=(0, 0, -1), state="loose", mated=(-0.073, 0.0, -0.0715, 1, 0, 0, 0))`
- `nut_4_screw`: `rss.screw("nut_4_screw", "nut_4", "second_caster", pitch=0.003, thread_len=0.009, crack_torque=0.5, axis=(0, 0, -1), state="loose", mated=(0.073, 0.0, -0.0715, 1, 0, 0, 0))`

Why these mechanisms and parameters were chosen:
- The task requires fastening the four loose hex nuts onto the four axle ends on both sides of `second_caster` using the nut driver. All four nuts start away from `second_caster` on `parts_bench` (`state="loose"`), so each mechanism specifies its `mated` seat pose in `second_caster`'s body frame matching the housing outer faces (`z = ±0.0670` m plus nut half-height `0.0045` m -> `z = ±0.0715` m at `x = ±0.073` m) and the outward bolt axis (`(0, 0, 1)` on the `+z` face and `(0, 0, -1)` with `quat=(1, 0, 0, 0)` on the `-z` face).
- `pitch=0.003` m (3 mm per turn) and `thread_len=0.009` m (9 mm engaged travel, 3 turns) match the bolt and nut thread geometry in `geometry.py`.
- `crack_torque=0.5` N m reflects a seated hex nut fastened with a nut driver (within the 0.2–3.0 N m range for machine screws/nuts) and axial retention has `break_force=None` (non-pull-off thread).
- Four corresponding `mechanism_state` checks (`nut_1_screw` through `nut_4_screw` `== "seated"`) were added to `task.json`.
- No mechanisms were added to `first_caster` or background casters (`rear_caster`, `staged_caster`, `conveyor_caster_1`, `conveyor_caster_2`) because the evaluated task only operates on `second_caster`.



## Isaac result: relaxed pass (added 2026-11-06)

This scene passes the Isaac rest check only at the relaxed tolerance, not strict: the largest rest drift in 1.5 s is 28.3 mm (strict allows 20 mm for a rigid body; relaxed allows up to 30 mm). See isaac/isaac_check.json (tolerance: relaxed).
