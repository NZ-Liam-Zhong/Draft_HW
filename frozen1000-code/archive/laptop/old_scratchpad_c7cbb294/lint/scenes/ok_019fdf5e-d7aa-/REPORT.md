# Optical-drive mounting-bracket twin

## What still differs from the reference

The main task geometry matches the first-frame drive silhouette closely, but this is a simplified reconstruction. The white tissue is a **flat free paper sheet**, rather than the crumpled wad in the clip. The optical drive's stamped shell, exposed front mechanism, bezel tabs, loose panel and bit kit have simplified detail. The bit kit's fitted bits and case are one rigid assembly. Wall controls and the printed wall chart are background fixtures; their typography and detail are approximate.

The wood grain and stone veining are procedural and less varied than the reference. The tiled renderer produces harder shadows, simpler metal reflections and a brighter, more uniform surface than the phone capture. Robot shadows remain visible. The person is omitted, and YAM stands at the near edge of the workbench. Only the first camera pose is reconstructed; the head camera moves during the clip. No routine, take or motion reproduction was requested for this batch.

## Shortcuts and departures from the reference

- The tissue was flattened after wrinkled paper drifted about 20 mm during the live rest check. It remains simulated `rss.paper`, with no pins or rigid proxy.
- Unchanged drive internals, screws and the printed label belong to the single free `optical_drive` body. The untouched bit kit is one free rigid assembly. Its individual bits and lid are not independently articulated.
- **`bracket_snap` is the only task mechanism.** It connects the free `optical_drive` and free `mounting_bracket`, starts `separate`, and re-forms at the explicit mated pose `(0, -0.087, 0, 0, 0, 0, 1)` in the drive frame. Release force is 12 N. The bracket has an open compound collider; the long opening is not filled by a hull.
- The central retaining tab is simplified to 4 mm high, and the drive front bar's upper edge was lowered 1 mm to leave a clear insertion path. This represents tab retention with a snap, without modelling plastic tab flexure. The installed collider boxes have no overlapping pairs (`run/mated_clearance.json`). Actual robotic insertion was not tested.
- The black strip was shifted 9 mm left and 16 mm rearward to clear the kit. The loose screw near the panel was shifted 12 mm right to clear the panel. Their exact poses are partly obscured in the clip.
- The starter `yam_bimanual` is retained, rotated to face the work from the person's side, with two support mounts. A custom cell replaces the starter's coincident table surface, retaining the 750 mm work height and world work-surface origin `(0.6, 0, 0.75)`.

No scripted object motion, kinematic manipulated object, world attachment of a task part, extra finger collider or task routine is used. The snap is the physical assembly mechanism expressly required for this batch.

## Readings judged

Reference: `ref/contact.jpg` and anchors at 0, 0.9, 1.8, 2.7, 6, 10, 17 and 20.96 s. The excerpt shows bracket assembly, despite its broader dataset family being “disassembly.”

Final appearance: **`run/cmp_004_beside.png`** and **`run/cmp_004_look.png`**. With the hand-drawn drive silhouette mask, size ratio is **0.99**, offset **3 px left / 2 px high**, and IoU **0.96**. The initial grey colour key was rejected because it also selected the tabletop. The mostly hand-occluded bracket is judged visually against the lift and alignment anchors, without a misleading fragment-based score. Side view: `run/snap_002.png`.

Final live gate (`run/check.json`, log entry 10), 100 steps, all ten free objects plus the robot and mounts:

- PASS builds, finite, camera (1920 × 1080, supplied 75.295° vertical FOV), objects.
- PASS penetration: **0.22 mm**, worktop/black strip; bar 1 mm.
- PASS rest: **0.00 mm at reported precision**; bar 2 mm. Static mounts have no position reading.
- PASS finite_after.

Final independent Isaac check: **strict PASS**, `run/isaac_final/isaac_check.json`. Over 1.5 s, maximum rigid drift is **1.492 mm**; tissue maximum point motion and lowest-point drop are each **0.500 mm**, finite and explicitly not pinned. `bracket_snap` passes the mechanism checks, begins separate, and has a force/weight ratio of 34.95. USD structural validation also passes (`run/isaac_final/validation.json`).

The requested `~/rss/runner/isaac_try_c.sh` wrapper was absent. The installed `rss_isaac_export` module and Isaac `isaac_check.py` were run directly on GPU 2, with outputs inside this twin. The final export used `--settle 0` after the scene's declared paper settling. An earlier rigid-only Isaac check also passed.

`run/task_validation.json` records the measured initial `bracket_snap` state as `separate`, making the task's `snapped` success check false at the start. All task object and check names exist. No take or strip exists because this batch explicitly excludes routines.

## Assumptions

The reference supplies no measured object dimensions. A standard desktop drive size of **146 × 170 × 41 mm**, mass **0.72 kg**, sets the scale. Bracket: **149 × 41 mm**, nominal face thickness **3 mm**, mass **35 g**. Snap force **12 N**, position tolerance **2 mm**, rotation tolerance **0.05 rad**. These are estimates, not force measurements from the video.

Other assumed sizes/masses: phone 75 × 151 × 10 mm / 190 g; kit about 149 × 150 mm / 280 g; panel 135 × 170 × 4 mm / 90 g; metal spudger 85 × 10 × 3 mm / 28 g; black strip 105 × 18 × 3 mm / 12 g; two loose screws 0.8 g each. All are rigid bodies. The tissue is paper, 91 × 40 mm, 60 g/m² with 1 mm particle contact radius, on VBD; the robot and rigid bodies use MuJoCo at 500 Hz. Walls, worktop, supports and organizer are static rigid fixtures. No cable, rope, liquid or granular material is visible.

`ref/camera.json` explicitly says **intrinsics only; no per-frame poses**, contrary to the generic batch description. The camera preserves fx=718.716553, fy=700.000044, cx=960, cy=540 at 1920 × 1080. Its pose is fitted to four drive-top corners under the assumed drive dimensions; eye relative to the work surface is approximately `(-0.0653, -0.2561, 0.2343)` m. The fit and source coordinates are retained in `assets/camera_fit.json` and `run/calibrate.py`.

Only **`assets/drive_label.png`** comes from the reference: the drive's own printed label in `ref/t000.00.jpg`, rectified from corners `(944,479), (1133,444), (1150,490), (955,526)` and incorporated into `assets/palette.png`. It includes no hand, other object or surrounding scene. The barcode is generated geometry. Wood, stone and wall-chart textures are generated, not frame projections. No photograph is used as a scene background.
