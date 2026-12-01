# caryx__EM1-1379

## What still differs from the reference

The initial kitchen layout, spoon, sponge, towel, detergent, hand soap, faucet, drain, counter and nearby background are reconstructed. The render remains cleaner and more uniform than the footage: wet steel droplets, wear, soap lather, running water and dirt removal are absent. The spoon reflects a simple overhead panel; the photograph has warmer, asymmetric reflections. Light direction, warmth and shadow softness are approximate.

The sponge lacks its separate green abrasive backing. The towel has a woven pattern and small geometric waves, but not the photographed terry loops, exact folds or care-label print. Bottle plastic is opaque and its shoulder shape is approximate. Far cabinetry, the dark appliance and storage tub are simplified geometry. No task motion is supplied, as requested for this batch.

## Shortcuts and departures from the reference

- **Contact geometry:** the spoon is a free rigid body with a concave visual bowl, but two box colliders approximate the handle and bowl. Contact therefore does not reproduce the bowl's full curvature. The open sink uses a floor and 32 wall boxes; the counter uses four slabs. Bottle and faucet contact geometry is simplified. The tub has five collision walls. Drain and overflow details do not implement plumbing.
- **Untouched pump:** the hand-soap pump starts at its lower stop, about 7.56 mm depressed, rather than released as in the photograph. It has a passive prismatic joint; no return spring or powered drive is used. The detergent has a passive flip-cap joint and the faucet a passive lever joint.
- **Robot placement:** the catalog-sized `yam_bimanual` stands on a new cantilever support with two foot pads and a rear rail, 23.5 mm above the counter. Its arms are parked backward to clear the phone view. The person is omitted. Original fingers and colliders are retained.
- There are no object pose writes during action, grasp attachments, added finger colliders or nonzero object-joint drives. No routine, take or strip is provided. The scene remains at the initial state; the task file describes the later action rather than claiming it was executed.

## Readings judged

Reference inspection: `ref/contact.jpg`, the phase stills in `ref/timeline.json`, and `ref/contact_details.jpg`. `run/release_late.jpg` at 18.13 s shows the released spoon on the towel. This contradicts the dataset note about returning it to the sink; `task.json` follows the footage.

Final visual judgment: **`run/cmp_006_beside.png` and `run/cmp_006_look.png`**. The outlines are collider-based and the spoon mask was drawn manually.

| Thing | Size ratio | Center offset | Overlap IoU |
| --- | ---: | --- | ---: |
| spoon | 0.96 | level, 4 px low | 0.68 |
| sink | 1.02 | 10 px left, 2 px high | 0.88 |
| sponge | 0.98 | 1 px right, level | 0.83 |
| dish_soap | 0.89 | 8 px right, 2 px low | 0.79 |

`run/snap_004.png` was inspected from the side: the basin is open, the mount clears the counter, and the background objects have three-dimensional geometry. Final build generation: 11. The page is paused at the reset initial state.

Final gate, recorded in `run/check.json`:

```text
PASS  builds       the last rebuild landed
PASS  finite       every number in the state is finite
PASS  camera       phone 1440x1920, fov 66 deg; clip 1440x1920
PASS  objects      all of spoon, sponge, towel, sink, faucet, dish_soap, hand_soap, storage_tub, spare_spoon are in the scene
PASS  penetration  worst overlap 0.00 mm (bar 1 mm)
PASS  rest         nothing moved more than 1.40 mm in 60 steps (bar 2 mm)
PASS  finite_after still finite after 60 steps
```

No gate FAIL is accepted. Individual drift: spoon 1.40 mm, faucet 0.91 mm, detergent 0.41 mm, hand soap 0.50 mm, sponge 0.00 mm and towel 0.12 mm. Cloth settling uses the same 16 substeps as runtime.

`run/task_start_reading.json` records spoon origin height 0.728632 m and both task checks false at the start. Named-object references were verified. Read-only IK reached the spoon approach vertically and the sponge approach tilted 30 degrees forward, with numerical position residuals below 0.01 mm; this is not a collision-aware trajectory or grasp test.

## Assumptions

**Camera and scale.** `ref/camera.json` supplies the 1440×1920 intrinsics: fx=fy=1467.2312 px, principal point (699.4500, 967.0687), vertical field of view 66.3929 degrees. Its first ARKit pose supplies gravity, pitch and roll; horizontal heading is aligned to the counter. A second camera, `drying_view`, uses pose 264 and its metric translation.

The MP4 is **18.47 s at 15 fps**, despite the supplied 36.87 s source duration. All 277 poses correspond by frame index; metadata timestamps are approximately twice MP4 seconds. Task phases use MP4 seconds.

Six views of the stationary drain give camera height about 0.528 m above it, with 3–11 mm ray residuals and a leave-one-out range of 0.503–0.555 m. The chosen model height is 0.541 m. This replaces the initial assumed 20 cm spoon scale with a factor of 0.84; allow roughly 10% absolute size uncertainty. Details and observations are in `assets/calibration.json`. Counter height, not established by the clip, is assumed to be 0.880 m.

Approximate final dimensions: spoon 171×41 mm; basin opening 376×416 mm and depth 150 mm; sponge 111×74×23 mm; towel 454×202 mm and thickness 4.2 mm. Camera eye is (-0.27132, 0.00420, 1.27480) m in the floor frame.

**Materials.** The spoon is rigid steel, mass 20.7 g. The sponge uses `robosimstudio_materials.soft` through `rss.sponge`: a free FEM foam with 432 vertices and 1584 tetrahedra, Young's modulus 30 kPa, Poisson ratio 0.25 and density 65 kg/m³. The towel uses `robosimstudio_materials.cloth.TERRY_TOWELLING` as a free thick cloth slab. Fixtures and unhandled background props are static rigid bodies; the faucet and bottles use real limited joints. Masses, friction and elasticity are assumptions, not measurements: metal friction 0.55, foam and cloth 0.8, counter 0.7. Faucet travel is 0–32 degrees; flip-cap travel is 0–120 degrees.

**Textures.** Only the bottles' own labels come from footage, both from `ref/t002.40.jpg`: green label crop x=998–1150, y=695–814; pink printed-label quadrilateral approximately x=967–1203, y=1464–1647. These are rectified and mapped onto their own label surfaces in `assets/dish_label_photo.png` and `assets/hand_label_photo.png`. Stone, towel weave and foam textures are procedural. No frame is projected onto scene geometry, and no photographic room backdrop is used. USD texture paths are relative and portable.

The success checks certify placement on the named `drying_area` and elevation out of the basin. Cleaning, rinsing, faucet operation and hand withdrawal require action-history or visual evaluation; no cleanliness state is simulated.
