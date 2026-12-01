# Packaging, labeling and bag sealing twin

## Shortcuts and departures from the reference

- No task motion, robot routine, attachment to a hand, or take is supplied, as requested for this batch. The person’s body and hands are omitted. All 50 devices and the pink counter are free rigid bodies; all 50 bags are unpinned deformable bag shells. There are no added finger colliders or object joint motors.
- The person-held starting package is placed at rest among the stock. A separate unlabelled `device`, loose `label`, and empty `pe_bag` are supplied for evaluating the next packaging cycle; the empty bag is moved into clear space at the front right. The reference begins midway through another unit and repeats several cycles.
- Stock device collision uses bounding boxes. The task device has one box collider and rounded visual details on that same body, all box shapes, so the real contact-adhesive tape can bind to it. Key rings, screws and the black ribbed side are fixed details; whether the black side is a compliant cord cannot be resolved and is assumed rigid. Stock labels are printed visual details; only the task `label` has adhesive physics. The paper label roll is a loose spiral without a core, winding tension or interlayer adhesion; it can unwind under gravity. That label is pre-separated from the paper liner: peeling from the roll is not simulated, and the task instruction begins with label application.
- PE is an effective 0.15 mm, 2 MPa shell, with 2.5 mm particle contact radius, coarse stock grids and added damping. The material is softer and collision-thicker than thin real film. Two-way bag reaction is filtered and capped at 0.18 m/s per control step for the task bag and 0.05 m/s for stock film on a separate host island. The two film islands do not collide directly with one another, but both collide with rigid devices and fixtures; stock contact penalty is reduced to 1e6 for the light packaging. The bag can fold and self-contact but has no self-adhesive flap or permanent heat-seal law.
- The initial rigid poses and stock film/paper shapes come from 1.35 s of gravity-only preparation (`assets/settled_initial.json`, `settled_bags.npz`, paper meshes), with zero construction velocities; the final build also performs 12 control steps of automatic material settling. This is construction-time initial geometry; no poses or particles are corrected during operation. Residual relaxation is disclosed below.
- The tray's hollow rounded visual mesh has five slab colliders; its tapered rounded corners are approximated for contact. The robot stands on a separate support, 100 mm below the bench surface, rotated to approach from the operator side. Its fingers reach the work area geometrically; no manipulation or IK trajectory has been verified.

## What still differs from the reference

The red/black stock, white tray, paper label strip/roll, clear bags, gray worktop, blue quilted wall pad, white wall seams, right cardboard carton, tissue and pink counter are represented. Counts and individual stock poses are approximate. The devices' enclosure details and inspection print are simplified. The large orange/white supply sack revealed by later head movements is omitted. The cardboard print, wrinkles in the tissue, and the pad's irregular creases are not reproduced.

On the judged look sheet:

- Devices and bags: the photo has finer mould seams, natural label print and sharp, irregular PE crinkles. The render has simplified enclosures and darker, broader film shading. Behind them are the gray worktop, white tray and blue pad. The reference highlights suggest a broad source above/left; the renderer supplies a neutral dome and overhead panel.
- Tray: the photo has a broad glossy rim, small moulded notches and scuffs. The render has a smooth rounded rim and simplified collision walls. Gray counter and pale wall stand behind it. Warm white highlights and edge shadows are approximate.
- Blue pad: the photo has embossed diamonds, uneven wrinkles, binding and joins. The render has procedural diamonds, plain binding and one join, with no true padding deformation; pale wall seams stand behind it. Its color and brightness are closer than its surface relief.
- Label stock: the photo shows Chinese print, a curled white reverse and a loose roll. The render uses illustrative English print on both faces and a simpler curved paper strip/roll over the gray counter and device pile. The unsupported strip can relax under gravity.

The camera matches the first-frame aspect and approximate head-camera pose, but remains fixed while the real camera moves. The blue pad has synthetic fine quilting and binding. Film remains darker, less glossy and less finely crinkled than the real PE; display IOR 1.0 and opacity 0.018 approximate transparency. Lighting uses `replace(LAB, key_intensity=1.8, ambient=(1.35,1.35,1.35), scenery="")`. It is an overhead soft source and neutral dome; the reference's direction, warmth and sharp film highlights are only approximated. No lamp is visible in the reference crop.

No photo-derived texture is used. `device_colors_v3.png` and `label.png` are authored swatches and illustrative English inspection print, not a transcription of the Chinese label. `padded_wall_v3.png` is procedural diamond quilting. No frame, hand, shadow, reflection or highlight has been projected onto geometry. `assets/README.md` records the assets.

## Readings judged

- Whole-clip review: `ref/contact.jpg`; phase/contact crops: `ref/phase_crops.jpg` and `ref/phase_review.jpg`; seconds: `ref/timeline.json`.
- Final first-frame pair: `cmp_006_beside.png`; look sheet: `cmp_006_look.png`. Keys are the blue pad and the hand-drawn full tray silhouette (`ref/tray_mask.png`). The held, partly occluded package is not assigned a misleading color-fragment metric.
- Final comparison: blue_pad: sim is 1.01x the photo's size (w 0.97x, h 0.97x), centre 64 px right, 8 px low (3.4% of the frame), IoU 0.84
finished_tray: sim is 0.85x the photo's size (w 1.04x, h 1.02x), centre 24 px right, 34 px high (2.2% of the frame), IoU 0.69
- Side/depth/robot-support view: `snap_006.png`. The legs meet the floor, and the robot support is separated from the worktop. No take or strip was made under the batch instruction.
- Latest live build succeeded after the final scene edit. `run/final_check.json` and `run/final_gate_output.txt` contain the default 60-step gate over every moving object, plus the tray and robot:

```text
PASS  builds       the last rebuild landed
PASS  finite       every number in the state is finite
PASS  camera       reference 1920x1080, fov 60 deg; clip 1920x1080
PASS  objects      all 107 checked names are present (full list: final_gate_output.txt)
PASS  penetration  worst overlap 0.00 mm (bar 1 mm)
FAIL  rest         label_roll drifted 16.26 mm in 60 steps left alone (bar 2 mm); not measured (no position to read): finished_tray
PASS  finite_after still finite after 60 steps
```

Accepted advisory failures: rest: label_roll drifted 16.26 mm in 60 steps left alone (bar 2 mm); not measured (no position to read): finished_tray. The unpinned film and paper can relax when human support is absent, and the dense free stock remains an approximate coupled contact system; this is not a validated stationary or manipulation-ready pile. Task-object drifts were device 0.00 mm, pe_bag 0.00 mm and label 0.00 mm. The largest stock-film drift was 6.77 mm.

Initial evaluation measurements (`run/initial_measures.json`, through `ctl eval`): label/device centroid distance 0.202189 m; device inside bag bounding box 0.0; device inside tray 0.0; bag particles inside tray 0.0; adhesive bonds initially 0. All four task checks start false. Final geometric checks are intended for a future policy; neither a completed seal nor task success has been demonstrated.

## Assumptions

Materials follow the observed behavior: the device is rigid per the dataset notes; the PE pocket uses the shipped bag shell for its sewn edges, open mouth and self-contact; paper is used for the creasable liner, label roll and tissue; the task label uses contact-adhesive tape so pressure can make real bonds to the device. No dimensions, masses, camera calibration, friction or stiffness were provided. Scale is estimated from the hands and device/tray ratios: device red body 94 x 42 x 18 mm, black side making about 53 mm total width; 65 g each. Stock bag 142 x 85 mm plus a 14 mm lip; task bag 145 x 85 mm plus an 18 mm lip. Label 57 x 27 mm. Tray about 482 x 682 x 86 mm, on a 1.52 x 0.92 m worktop 0.75 m high. Pink counter 85 x 55 x 14 mm, 50 g. Rigid friction is about 0.55, film 0.28. These values are assumptions, not measurements with known scale.

`reference`: 1920 x 1080, 60 degree vertical FOV, eye (0.01,-0.52,1.45), look-at (0.025,0.10,0.88), up (-0.06,0,1), world metres. A small roll matches the sloping wall/table line. `tray_interior` is x [-0.705,-0.315], y [-0.260,0.325], z [0.014,0.100] in the work-surface frame. Success uses the newly supplied task device, bag and label, not the six pre-existing packages. Fold closure and adhesive quality require visual/bond-state review beyond the allowed distance/containment measures.
