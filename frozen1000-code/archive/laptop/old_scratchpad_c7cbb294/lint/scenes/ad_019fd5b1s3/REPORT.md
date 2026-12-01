# Tag and cord packing bench

## What still differs from the reference

The human is omitted, as requested. The unsupported working tag and lock are lowered onto the table; the required YAM bimanual robot stands behind the work area. The scene represents the first frame rather than the moving head-camera views later in the clip. The dense real pile is reduced to 22 tags, 24 open cords, 12 backing strips, seven fasteners, a clear pouch, and a small elastic ring. The printed label, regular tread pattern, blue channel, and room geometry are approximations. The strings remain more orderly and less dense, and no cords are draped across the completed tag pile. The pouch and pile are flatter than in the clip. The YAM grippers enter the image at the sides. The steel has a regular raised pattern and more uniform, matte lighting; the curved backsplash and long bright reflections of the real bench are not reproduced. The silver return and printed text remain simplified.

## Shortcuts and departures from the reference

The working tag, cord, and fastener start as separate free components; the reference already has a tag supported in the left hand. Existing completed tag assemblies also have no simulated ties between their components. The working tag has a physical 4.4 mm hole and the working fastener has a hollow sleeve, but its microscopic one-way locking teeth are omitted. Six spare fasteners use simple box shapes. The raised steel tread is visual geometry over a continuous flat collision surface. The blue channel is treated as a fixed fixture because it never moves in the clip.

All 67 loose objects remain dynamic. No manipulated object has a pin, weld, latch, attachment, motor, or scripted pose. The material constructors perform their standard physical settling. Paper now uses a 0.5 mm contact radius, matched to the pile spacing; this is thicker than the nominal 0.5 mm stock in contact. Spare fasteners are spaced in a clear patch beside the backing strips after one was pushed by a strip in the first gate. No robot routine, recording, or take was made for this batch. All textures are procedural label graphics; no photo pixels, frame projections, or room photographs are used.

## Readings judged

Reference: `ref/contact.jpg`, `ref/t000.00.jpg`, phase stills at 1, 5, 8, 11, 14, 17, and 21.96 seconds, and `run/contact_detail.jpg`. The contact sheet shows placement around 10–12 seconds and gathering immediately afterward; the supplied 14/17 second annotations are approximate. The last part begins another assembly.

The original delivered save built successfully (live generation 6, 380.9 seconds). The initial 100-step gate passed builds, finite state, camera, object presence, penetration (0.00 mm), and finite_after; it failed rest because fastener_00 moved 14.23 mm. That fastener was touching a backing strip. The final revision separates all six spare fasteners and corrects the paper contact clearance. Final visual judgment used `run/cmp_003_beside.png`, `run/cmp_003_look.png`, and the side view `run/snap_001.png`. The paper silhouettes are now solid and the worktop covers the view. The rear-tag width/height ratios are 1.09/0.94, center 6 px left and 10 px low; IoU is 0.50. Its segmentation is fragmented where tags overlap, so area/IoU is not a reliable full-tag measurement. The blue base ratios are 0.93/0.73, center 1 px right, IoU 0.61; its key includes the curved real channel while the model segmentation names the flat base. The side view shows the separate robot pedestal and table with clearance. The final gate in `run/gate_final.json` passes every line: builds PASS; finite PASS; camera PASS (1920×1080, 73.6803°); objects PASS (all 67 free things named); penetration PASS (0.00 mm, bar 1 mm); rest PASS (worst 1.33 mm in 100 steps, bar 2 mm, paper_strip_00); finite_after PASS. No gate failure is accepted. The spare-fastener spacing fixed the earlier failure. The page is paused and reset to the built initial state; `run/final_status.json` records generation 6 with no pending save or build error. No strip was produced because this batch explicitly excludes takes.

## Assumptions

The camera file supplies intrinsics only, despite the batch template mentioning poses: 1920×1080, fx=719.2884, fy=720.7792, principal point (960,540), vertical field of view 73.6803°. Estimated eye is (-0.34,0,1.31) m, target (0.22,0,0.75) m, up=(0,-0.075,1), giving about 6° of roll. The table is 0.75 m high, with an assumed 1.13×3.20 m worktop and a 230 mm backsplash. Its hidden span was extended beyond the camera frame. The blue channel is about 156×56 mm; the robot base is at (-0.53,0,0.75) m on its own pedestal. The elastic ring is about 20×14 mm. Absolute scale, hidden depth, underside supports, mass, friction, and stiffness are not settled by the reference. Neutral lighting uses key intensity 1.6 and ambient 1.45; these are renderer settings fitted by eye, not measured illumination.

- Tags and backing strips use `rss.paper`, with the stiff CARDBOARD material (500 g/m², 0.5 mm nominal thickness). Tags are estimated at 185×82 mm from their image outline and assumed camera height. The working tag uses a perforated mesh; the other tags are free deformable grids. Paper/table friction is assumed 0.5; paper contact stiffness is 100 kN/m, damping 0.1, and the numerical contact radius is 0.5 mm after the repair below.
- Cords use `rss.rod` on SuperDex, with free ends: 1.3–1.5 mm diameter, density 650 kg/m³, Young's modulus 2 MPa and axial stiffness 15 N. Their polylines approximate the visible loose bundle; skin friction is assumed 0.6, with 0.05 mm contact padding and 0.15 mm threshold. The elastic ring uses the same rope kind with rubber-like elasticity.
- The clear pouch uses `rss.bag`, adapted to a 230×180 mm polyethylene pouch: 0.12 mm nominal film, 110 g/m², modulus 20 MPa, 0.5 mm contact radius and 0.24 opacity. Its effective collision thickness is greater than real film thickness.
- Plastic fasteners are free rigid bodies, about 8×3.6×2.4 mm and 0.12 g each. The steel table, backsplash, silver return, blue channel, wall, floor, and robot pedestal are rigid static supports or fixtures.
- The label is clean procedural print approximating the reference. Its wording and the fastener's internal mechanism are not recoverable precisely from the images.
- Task success distances are placement proxies. They cannot establish threading topology, one-way locking, or how neatly the cords have been gathered; these need additional visual or topological evaluation.

Initial task readings in `run/initial_measurements.json`: tag-to-right-pile centroid distance 0.4721 m (success threshold 0.22 m), fastener-to-tag distance 0.1626 m (threshold 0.105 m); both checks are false at the start. These thresholds and the selected pile landmark are evaluation assumptions.

## Repair

The exported start failed at finished tags 00–10 and 12, blank tag 00, backing strips 05/06/10, and the clear pouch, with lowest-point drops up to 750.36 mm. The thin stack exported oversized contact layers (paper radius 2 mm, pouch 1.5 mm) despite sub-millimetre layer separation. Two rear cards crossed, and the bottom completed tag intersected the pouch.

Reduced the numerical contact skins to 0.5 mm, adjusted VBD self-contact radius/search margin to 0.5/1 mm, separated paper start levels by 1.1 mm before physical settling, and re-seated the pouch bottom. All names, dimensions, material kinds, mass, stiffness, damping, friction, free motion, camera, robot, lighting and fixtures are retained. No pins, attachments or additional supports were introduced. The largest settled centroid change is 10.51 mm (`paper_strip_09`); the repaired surface analysis finds no crossing sheets (`run/repair_layers.json`).

Generation 3 built successfully. `run/repair_gate.json` passes every line for all 67 free objects at 100 steps: penetration 0.00 mm; maximum motion 1.05 mm; finite and finite_after PASS. The unmodified export of this repaired start passes the strict 1.5 s PhysX gate (`run/repair_export/isaac_check.json`): all 23 rigid bodies parsed, start-pose error 0.027 mm, rigid drift 0.40 mm, worst deformable lowest-point drop 0.49 mm, all 35 deformables finite and simulated. No required gate failure remains. The raw PhysX maximum per-point-motion field still reaches 259.64 mm on `finished_tag_17`; the prescribed lowest-point test does not establish zero lateral paper deformation.

Judged both `run/cmp_004_beside.png` and `run/cmp_004_look.png`: the delivered layout and appearance remain, including the previously reported background and lighting approximations. Rear-tag IoU is 0.498 and blue-base IoU 0.607, essentially unchanged. Both task checks remain false at the repaired start (0.47349 m tag-to-pile and 0.16027 m fastener-to-tag; `run/repair_task_measurements.json`). The page is paused at the built initial state.

## Gate result (runner)

Attempts: build, repair; kept attempt 1 (repair).

- 0 build: local -- 0 of 23 bodies and 11 of 35 deformables failed
- 1 repair: pass -- passed (strict)
