# Phone-case foam liner removal twin

**Delivery status:** scene builds and final images were inspected. The mandatory final 71-object rest/finite-after gate had not returned by 04:52:09 UTC; stability is unverified, not a PASS.

## What still differs from the reference

The first assembly rests flat on the mat instead of being held by a person. The stock is arranged into stable separate columns; the reference has taller, irregular, leaning piles. Clear stock cases and their foam liners are combined into white soft bodies, while the three named task assemblies have separate translucent cases and white foam liners. The stock therefore lacks much of the reference's transparent rim detail.

The orange and black printing is approximate, the metal strip has no markings, and the distant packing bag is a folded flat bag rather than the bulky crumpled bag in the clip. The fixed camera approximates the first head-mounted view; camera motion, the person, film peeling, and manipulation motion are not supplied, as requested for this batch. The renderer uses a neutral overhead panel and dome; the reference's white balance, directional shadows and bright reflection on the brown tabletop are not reproduced exactly.

## Shortcuts and departures from the reference

- The human-held first assembly is supported on the mat for an unattended stable initial state. The next two assemblies are exposed on top of right-hand stock columns. The spare phone is slightly more central than in the first reconstruction so that it remains visible and sits securely on the mat.
- Fifty-seven background case/liner pairs are each one free elastic FEM body. Their clear shell and foam are not separately removable. Only `case_1`–`case_3` and `liner_1`–`liner_3` are separate task parts.
- The woven orange sack is an unsewn cloth sheet over an assumed 1 mm protective backing. The black printed packaging is a cloth sheet. The bag on the stool uses the shipped bag kind. Three small foam offcuts represent existing scraps whose individual positions are obscured in the clip.
- The case wall is 3 mm thick, with a 1.2 mm back, to provide a resolved flexible contact surface. These thicknesses are assumptions. Foam and cases are elastic; crushing, fracture, adhesion and a separate protective film are not modeled.
- No loose part uses an attachment, weld, latch, object-joint motor, scripted motion or pin; no finger collider was added. Every loose part remains free. The original `yam_bimanual` geometry is retained, idle on a separate support beam on the operator's side. There is no routine or take.
- Contact crops at 0, 11, 43 and 60 s show phone-shaped white parts separating from clear outer cases. `task.json` uses full foam-liner extraction, although the supplied action notes call the removed part a small rectangular center piece. The camera aperture already appears open at t=0. This interpretation remains an annotation ambiguity.

## Readings judged

- Reference: `ref/contact.jpg` covers the whole 73.108 s clip; `ref/contact_details.jpg` enlarges contact. `ref/timeline.json` anchors 0, 6, 11, 16, 23, 30, 43, 52, 60, 69 and 73.07 s. All extracted stills were inspected.
- `run/cmp_001_beside.png` and `cmp_001_look.png`: initial bench and first foam body. Its white color key incorrectly included neighboring reference parts; it was replaced with an explicit mask.
- `run/cmp_002_beside.png` and `cmp_002_look.png`: camera alignment and initial stock columns. The inferred first-assembly mask measured 0.962 area ratio, width 1.224, height 0.933, offset 25 px left / 17 px low, IoU 0.579. This was an earlier combined assembly, not the final separate case/liner.
- `run/cmp_003_beside.png` and `cmp_003_look.png`: full bench with separate cases and liners. The liner key measured width 1.16, height 0.89, 26 px left / 22 px low, IoU 0.35. Its segmentation is fragmented where the thin foam and clear case surfaces meet; the pair is more useful than its area score. The reference mask includes inferred hand-occluded boundaries, not an exact visible-surface segmentation.
- `run/snap_001.png` and `snap_002.png`: side inspection of the bench, robot, stock and stool. Subsequent edits corrected the pedestal lengths and extended the background wall to the floor.
- Earlier stock gate: `run/check_left_columns.json`, all seven lines PASS, worst penetration 0.00 mm and maximum point drift 0.11 mm over 100 steps. This covered the original 37 free parts.
- Final visuals: `run/cmp_004_beside.png`, `cmp_004_look.png` and `snap_003.png`, all inspected after the last successful rebuild. Main liner bounds measure width 1.18×, height 0.87×, center 2 px left / 5 px low, IoU 0.37; the thin-surface segmentation remains fragmented. The side view confirms the corrected stand and floor-height wall.
- Final preflight: `run/preflight.json`, finite, all 71 free objects present, no penetration rows. The final 71-object 100-step gate started at 04:33:23 UTC and had not returned by 04:52:09 UTC. Its rest and finite_after lines are UNVERIFIED. The earlier 37-object PASS is not a substitute for this final gate; no final stability PASS is claimed.
- No take or strip was made, per the batch instruction. Isaac Sim itself was not run here; the rest check is in the live toolkit.

## Assumptions

- `ref/camera.json` has intrinsics only and explicitly says there are no camera poses. Its exact 1920×1080 K is retained: fx 764.1955, fy 721.87495, cx 960, cy 540; vertical FOV 73.5968°. Estimated world camera eye is (0.01, -0.25, 1.06), looking at (0, -0.015, 0.73), with a small roll. Absolute scale is inferred from a phone-sized part, not independently calibrated.
- Work-surface origin is world (0, 0, 0.73) m. Table: 1.20×0.68 m, 0.73 m high; mat: 0.69×0.56×0.003 m. Case: 78×162×8 mm; foam liner: 71×155×3 mm; camera opening: about 30×32 mm. Rounded outer corners have a 6 mm radius. Stock bodies are 78×162×8 mm and start with 0.3 mm vertical spacing.
- Stock count is estimated because the piles occlude one another: 31 left, 10 center and 16 right. The three task assemblies and three 27×29×4 mm scraps are additional. Spare phone: 76×156×8 mm; steel strip: 18×110×1.2 mm. The inferred folded bag footprint is 200×160 mm; stool seat radius is 150 mm.
- White parts use the shipped soft/FEM kind (`SoftSpec` and `rss.sponge`): E=0.20 MPa, Poisson ratio 0.22, density 100 kg/m³, friction 0.8. Translucent cases use the same soft kind with E=0.30 MPa and density 1050 kg/m³. These are effective, unmeasured parameters, not a calibrated EPS or TPU constitutive model. Covers use cloth membranes with a 5 MPa effective modulus; the bag uses a 1 MPa membrane and increased damping. Table, wall, mat, stand and stool are rigid fixtures; spare phone and strip are free rigid bodies. No jointed object is visible.
- Physics: 60 Hz control, four host substeps, two SuperDex steps per control step, an 80-iteration CG cap and 30 initial settling frames. The final rest gate advances 100 control steps (1.667 s) without manipulation.
- The robot base is at work-frame (0, -0.47, 0.022), yawed 90°, facing the work area. Its support is separate from the table. The supplied home posture is retained.
- All displayed textures are generated locally: `wood_v2.png`, `mat_v2.png`, `orange_weave_v2.png`, `black_packaging.png` and `phone_surface.png`. **No texture or background uses pixels cropped from the clip**, and no camera projection is applied to scene surfaces.
- Task success uses a 100 mm separation between each named foam liner and its corresponding case, held for 1 s. Final particle-centroid distances were measured as 4.70, 5.74 and 5.73 mm (`run/initial_task_metrics.json`), so all three checks are false initially. Separation alone does not prove lack of damage or an exact set-down orientation; these limits are stated in `task.json`.
