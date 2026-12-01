# openaoe__raw_019ff614-6208-4d98-a3a9-e067718fd1a3_seg_7

## What still differs from the reference

The person and hands are omitted as required. The two initially held parts are laid loose on the cloth. The stock YAM stands at the near side of the bench; no fastening motion has been run.

The yellow mouldings approximate the reference's stepped barrels, bores, collars and ribs. Fine chamfers and mould details differ. The phone has a rectangular case, and the translucent tub's outline and hardware packing are approximate. The 77 spare mouldings do not reproduce an identifiable part-by-part inventory.

The floral print and red plywood are procedural approximations. The cloth is flatter and its pattern differs substantially from the reference. The workshop has a second supported bench, red stools, a blue box, pale floor and a shutter, but omits the people, bags and much of the adjacent workstations' clutter. Neutral panel/dome lighting differs from the source's warmer reflections, especially on the phone, metal fittings and flask-like cylinder.

## Shortcuts and departures from the reference

- The main fastening pair is **two free rigid bodies** with open bores and segmented male/female helical contact surfaces. Its fastening motion, seating torque and grasp feasibility are untested. There is no routine, take or strip in this scene-only batch.
- The two elbow assemblies and `completed_union` each remain one preassembled rigid body; their secondary caps cannot be removed independently. The retained black seal is part of the main body's rigid visual geometry, and `loose_seal` is a rigid torus rather than compliant rubber.
- The 77 free spare parts use convex collision hulls, which close their visible bores. The primary threaded pair retains its open, detailed collision geometry. The free tray has 2 mm visible walls backed by 6 mm collision walls. Inventory rolling resistance is assumed at 0.001 with six-dimensional friction contacts; the built model was read back to verify that setting.
- The metal fittings are stationary, non-colliding dressing inside a fixed tub. The flask-like cylinder is fixed. The white tray is treated as a rigid shell because no deformation is observable; plastic versus cardboard cannot be established from the clip.
- `floral_tablecloth`, `black_strap` and `strap_tail` use the shipped `robosimstudio_materials.cloth` membrane kind. Cloth coupling is one-way. No other deformable material is inferred for the handled rigid connectors.
- The robot is mounted at work-frame `(0, -0.65, 0.0006)`, rotated 90 degrees about z, on two added pedestals. Its stock fingers and colliders are unchanged. These mounts replace the person's working position. The side view was inspected for support and clearance.
- `assets/settled_parts.json` records initial poses measured after passive settling. All 85 free rigid bodies remain dynamic after construction; the file is not a motion script.
- The exact final location is occluded during the camera turn. `finished_area` is an assumed return region beside the existing coupling. Task checks cover one representative fastening pair and geometric placement; they do not establish thread torque, alignment, hand clearance or release.

## Readings judged

Reference: `ref/contact.jpg` covers the whole 68.47 s clip; `ref/hand_phases.jpg` shows the contact sequence. Anchors and phase labels are in `ref/timeline.json`. The first-frame comparison uses `ref/t000.00.jpg`.

Final pair and look sheet: **`run/cmp_005_beside.png`**, **`run/cmp_005_look.png`**. The clean yellow key is the unoccluded `completed_union`: size 1.00 times the reference (width 0.99, height 1.15), centre 3 px right and 3 px high, IoU **0.73**. The held target is partly hidden by the reference hands, so it is not used as a complete silhouette measurement. The look sheet shows the remaining differences in the print, tub, phone, hardware, room and lighting listed above.

Final side inspection: **`run/snap_003.png`**. The scene rebuilt successfully after the last scene edit (generation 13). `run/check_scene.py` invokes `./ctl check --camera reference` with all 85 free rigid bodies and the three cloth pieces named. Final readings are in `run/check.json`:

- PASS builds: latest rebuild landed.
- PASS finite: all state values finite.
- PASS camera: `reference`, 1920 by 1080, about 69 degrees vertical FOV; clip 1920 by 1080.
- PASS objects: all 88 requested names present.
- PASS penetration: **0.12 mm**, between `spare_top_24` and `spare_collar_30`; bar 1 mm.
- **FAIL rest: `spare_sleeve_1` drifts 3.90 mm in 60 steps; bar 2 mm.** The cloth's worst particle drifts 2.54 mm. The loose inventory continues to settle slightly; this is retained as an advisory limitation of its estimated packing and contact properties. The main body, collar, preassembled connectors, loose seal, tray and phone move at most **0.01 mm** in that same reading.
- PASS finite_after: still finite after 60 steps.

`run/start_measurements.json` records the built starting state: collar/body distance **35.287 mm** (goal <=28 mm); body/finished coupling distance **116.531 mm** (goal <=90 mm); `finished_area` containment **0.0** (goal >=1.0). All three task conditions were measured false. No end-state success is claimed.

## Assumptions

No metric dimensions were supplied. A **75 by 160 mm phone case** is the scale anchor. Its corners and the rear partition's straight edges give a perspective estimate: eye `(-0.05643, -0.21732, 1.20305)` m in world coordinates, vertical FOV **68.8713 degrees**. Lens distortion is omitted. The camera fit and all inferred depths remain estimates.

Major dimensions: worktop **1.06 by 0.60 m**, height **0.75 m**, top thickness **30 mm**; partitions about **290 mm** high and **10 mm** thick; tray **220 by 240 by 46 mm**; flask-like object about **50 mm** diameter and **184 mm** tall. The main body is about **49 mm** long; the collar is about **28.4 mm** across and **13.2 mm** long. Its assumed thread pitch is **2.4 mm**, represented by 24 straight segments per turn, with deliberately coarse clearances. The clip cannot settle those thread dimensions.

Assumed masses: body and completed union 18 g each, collar 6 g, elbows 25 g each, loose seal 0.3 g, tray 75 g, phone 180 g; spare collars 6 g, long sleeves 15 g and short barrels 10 g. Sliding friction is 0.6 on the declared parts. Their contact stiffness/damping are 100000/100 with a 0.15 mm activation gap. Inventory rolling friction is 0.001. These are staging assumptions, not measured properties.

Cloth uses 0.22 kg/m² areal density, 0.7 mm particle radius, 10000 N/m stretch/area stiffness, 0.025 bending stiffness and friction 0.45; the main strap uses 0.45 kg/m² and 0.07 bending stiffness. The rigid arrangement uses CPU MuJoCo at 50 Hz control, ten global substeps and two rigid backend substeps; cloth uses VBD, one-way coupling and no CUDA graph capture.

Render assumptions: LAB panel intensity 1.9, neutral ambient 1.2, plastic roughness 0.29 and tub opacity 0.32. Textures **`assets/floral_print_v3.png`** and **`assets/red_plywood_v2.png`** are procedural drawings. **No textures were cropped from the stills.** All other colours and detailing are geometry/materials on the objects themselves.

All packing coordinates in `assets/settled_parts.json`, remaining background dimensions and material values in `scene.py` are estimates. The supplied assets folder is required. The scene is left paused at its documented starting state.
