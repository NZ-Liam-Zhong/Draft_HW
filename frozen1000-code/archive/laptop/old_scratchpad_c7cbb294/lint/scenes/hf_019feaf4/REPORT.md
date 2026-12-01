# Phone-case assembly twin

## Shortcuts and departures from the reference

- The snap fit is represented by separate **free rigid** shells and back plates with an open cavity and insertion clearance. Elastic detents and retention are not modeled. There is no attachment, weld, latch, object-joint motor, extra finger collider, scripted object motion, or robot routine.
- Passive packing films and electrical leads deform against the rigid scene with force feedback disabled. The 0.3 mm woven mat contacts the table but ignores phone cases; this prevents an unresolved thin-film contact from driving the rigid pile. Phone cases remain fully dynamic in MuJoCo. Background cable contact is limited to fixtures, and bag contact to fixtures and nearby clear/pink stock, excluding distant task stock from their passive mirrors.
- Stock is arranged in supported, fanned piles and an upright receiving row. These placements regularize the reference's much more irregular pile. The first frame's hand-held deposit is represented already resting; the next set starts separately on the work surface.
- The person is omitted and the required YAM pair stands on a separate pedestal at the near edge. The fan is a stationary fixture; its blades do not spin. Its wire cage remains in the visual mesh, with coarse cylindrical collision envelopes for the cage and bezel. The black desk folio is treated as a closed rigid pad.
- The three packing bags are coarse self-colliding pouches rather than exact crumpled shopping-bag meshes. Nine additional free case blanks are assumed inside the two pale packing pouches to give them physical volume.

## What still differs from the reference

The pile order, occluded stock count, local tilt, individual phone model details, film crumpling and cable routing are approximate. Clear plastic is more uniform than the scratched, frosted reference. The room is simplified to a tabletop, legs, two walls and the visible wood-colored window edge. The soft overhead/dome illumination does not reproduce the capture's exact directional light, exposure, wall marks or shadows. The scene reconstructs the initial assembly setup; no motion reproduction or take is requested in this batch.

No reference photograph is projected into the scene. The orange weave and green packaging marks are procedural (`assets/golden_weave_fine.png`); plaster and wood use the toolkit's procedural finishes. Reference crops are used only for inspection and segmentation.

## Readings judged

- The final source build landed at **02:07:03 UTC**, generation 11, after 511 seconds; the page reported **finite=True** and no routines. This validates construction, not idle stability.
- Inspected the whole-clip `ref/contact.jpg`, eight timed stills and the contact crops in `ref/contact_phases.jpg`.
- `run/cmp_006_beside.png` and `run/cmp_006_look.png`: the clean black liner measured a 0.96x linear size ratio, 0.97x width, 0.98x height, 2 px right and 3 px low, IoU 0.86. The manually drawn `ref/target_liner_mask.png` keys that single plate and excludes its camera opening.
- **Final validation pending:** the final 300-step gate must explicitly name all 116 free entities. No final stability pass is claimed in this interim report.
- `cmp_006` predates the final fanned stock, smaller fan and window placement. A final comparison and side view are queued behind the full idle gate and have not yet been visually judged.
- Earlier readings record failed contact arrangements and are superseded; they are retained in `run/log.jsonl`. No take or motion strip exists, as required for this batch.

## Assumptions

- `ref/camera.json` supplies intrinsics only, explicitly no per-frame poses. The first-frame camera uses fx=724.9035 px, fy=713.6363 px, principal point (960,540), 1920x1080, vertical FOV 74.2287 degrees. Pose was fitted to the clean liner outline and the back edge of the bench, assuming a flat plate; eye=(0.19623,-0.16548,1.34569) m. The camera remains fixed despite head motion in the clip.
- Shell outside dimensions: 84x167x10 mm; back thickness 1.5 mm. Liner: 76x159x2 mm. Cavity: 79x162 mm, giving 1.5 mm side clearance. These are inferred phone-size assumptions, not metric ground truth from the video. Shell mass 32 g, liner mass 25 g, rigid sliding friction 0.8.
- The worktable is 1.85x0.78 m with its top at 0.75 m. `cell='void'` means all coordinates are floor/world coordinates. The work mat is a 1.40x0.69 m cloth membrane. Bench height, hidden structure and room depth cannot be settled by this clip.
- Grey stock uses actual independent liners inside the shells; all 110 rigid pieces are free. The remaining six free entities are one cloth mat, three bags and two cable rods. The bags use 0.25 mm film, approximately 10 mm cells and 4 mm self-contact radii; these radii are a coarse contact proxy. Cables have radii 2.5 mm and 2.0 mm and use the shipped rod kind on SuperDex.
- Rim ports and mold seams are visual mesh details; conservative convex rim contact pieces retain a continuous supporting edge. Rounded camera openings use rectangular convex contact partitions. Exact detent force and polymer flexure cannot be identified from the recording.
- Task checks test part-origin proximity and proximity to the receiving case. They intentionally do not claim to measure the click or full perimeter engagement.

The final task checks are false for the declared initial poses (approximately 0.315 m liner-to-frame and 0.191 m frame-to-receiving-case). Live measurements are queued in `run/start_checks.json`; they are not yet available while the gate is running.

## Retrofit

The reference stills (`ref/contact_phases.jpg`, 3.0–19.8 s) show assembly: a black liner is inserted into a clear shell, then its rim and corners are pressed home. Retention is a reusable snap fit, not glue.

- `target_liner_snap`: `target_frame` → `target_liner`, initially `separate`. Its explicit mated pose is `(0, 0, 0.0017, 0, 0, 0, 1)` in the frame body coordinates: matching camera openings and orientation, with the liner above the 1.5 mm shell back and 0.2 mm clearance. The original separate starting poses are preserved.
- `assembled_liner_snap_0`, `assembled_liner_snap_1`, `assembled_liner_snap_2`, `assembled_liner_snap_3`, `assembled_liner_snap_4`, `assembled_liner_snap_5`, `assembled_liner_snap_6`, `assembled_liner_snap_7`, `assembled_liner_snap_8`, `assembled_liner_snap_9`, `assembled_liner_snap_10`: each `grey_i` → `assembled_liner_i` starts snapped at its original assembled pose.
- `finished_stack_liner_snap`: `finished_stack` → `finished_stack_liner`, initially snapped at its original pose. The completed row represents independent assembled cases; adjacent cases simply rest against one another.

All 13 snaps use **15 N** break force, an assumed hand-removable phone-cover fit. The clip does not identify a measured force. This exceeds three times either individual part's weight (0.94 N for the 32 g shell, 0.74 N for the 25 g liner), and even three times the complete assembly weight (1.68 N). Default re-engagement tolerances are 2 mm and 0.05 rad. All joined parts were already free dynamic bodies; no fixed-body conversion was needed. The existing physics configuration is based on `rss.MUJOCO_500HZ` and is preserved, including its passive deformable backends.

The original scene positions, geometry, masses, friction, materials, camera, instruction and phases are preserved. `task.json` now additionally requires `target_liner_snap` to be `snapped` for one second, and names all 12 completed-case snaps in checks requiring them to remain `snapped`. The historical statements above about absent retention and proximity-only checks are superseded by this retrofit. Elastic detent deformation, individual corner engagement and tactile clicks remain unmodeled.

Validation completed on the rebuilt scene (generation 3):

- `./ctl check --camera phone --steps 100` with `--object` for all 26 parts of the 13 snaps: **PASS** for builds, finite, camera, objects, penetration, rest and finite_after. See `run/check.json` and `run/log.jsonl`.
- Penetration: maximum overlap **0.04 mm** (worktable / purple_0_0), below the default 1 mm limit. Rest: maximum drift **0.14 mm** over 100 steps, below the default 2 mm limit. All state values remained finite.
- Live `./ctl eval` reads of `sim.mechanisms[name].state` after the gate reset confirmed `target_liner_snap == "separate"`, `finished_stack_liner_snap == "snapped"`, and every `assembled_liner_snap_0` through `assembled_liner_snap_10 == "snapped"`. The corresponding `holds_at_start` values in `task.json` are false for the target check and true for the completed-case checks.
- Python syntax and JSON parsing passed. The idle gate verifies stability at the preserved initial setup; it does not execute the task or prove full physical insertion under robot control.
