# Hangtag sorting and elastic binding

## What still differs from the reference

This is an approximation with an explicit elastic-binding model, not a demonstrated robot solution. The four white-stringed groups and one black-stringed group represent the crowded reference bundles with fewer leaves and cords. Small plastic string locks, fine paper-edge printing, and the exact tag counts are omitted. The loose foreground cards are laid flat as two adjacent halves: the real first-frame stack is supported upright by the person's hands. The loose rubber band is on the table instead of a wrist.

The side sacks are real sewn deformable bags, represented folded and empty on inclined storage supports; their unseen contents and bulky wrinkles are unknown. The red laminated covering and rear panel are rigid supports with re-authored graphics. `assets/red_packaging_print.png`, `sack_print.png`, and `tag_print*.png` are generated surface artwork, not camera projections or crops of the scene. No texture came from a still. The food illustrations, typography, sack logo, and tag labels are simplified. Lighting is the neutral overhead panel and dome; the reference's warmer directional highlights and foil wrinkles are not reproduced.

The YAM pair replaces the person and stands on a separate mount clear of the worktop. No person, robot routine, take, or scripted task motion was built, as requested for this batch.

## Shortcuts and departures from the reference

**Binding is not represented by a latch or a band-to-tag weld.** `elastic.py` extends the shipped SuperDex closed Cosserat rod with an explicit smaller natural circumference for the five already-banded stacks. The actor builder initializes strain with temporary construction-time node constraints and releases them before simulation. There are no operational pins, band attachments, object pose writes, finger modifications, or motors on the tags. The loose `elastic_band` is the stock closed rubber-band material and can stretch through contact.

`measurements.band_state(sim,a,b)` is the required read-only adapter for the `mechanism_state` check in `task.json`. It checks finite-length winding around every disconnected leaf and tensile strain of at least 0.3%. This is **not a native snap/joint mechanism state**. An evaluation/export platform must preserve closed topology, natural length, rod-to-sheet contact and self-contact, and dispatch that check to this adapter. A proximity-only substitute would repeat the earlier failure. Isaac export and the adapter's integration into that later platform have not been tested here.

Tags use the shipped CARDBOARD material on `rss.sheet` / SuperDex. The shipped plastic-paper kind cannot run on that solver; attempting `paper` on SuperDex was rejected by the compiler. Consequently the tags retain elastic bending but do not form permanent creases. There is no rigid block hidden inside a tag stack. Each pre-banded group has 16 independent leaves; each foreground half has 12. Physics settles them for 100 control frames during construction, then they remain free.

Four manufactured cords per group stand for the dense tassels. Each is a genuine flexible rod with one endpoint joined to a leaf corner. These 28 permanent manufacturing connections are not task-operated glue/snap joints and do not join any band to a tag or any object to the world. They are SuperDex endpoint welds, not 28 stiff MuJoCo joints. Their names are:

- white_bundle_1_cord_0:start -> white_bundle_1, white_bundle_1_cord_1:start -> white_bundle_1, white_bundle_1_cord_2:start -> white_bundle_1, white_bundle_1_cord_3:start -> white_bundle_1
- white_bundle_2_cord_0:start -> white_bundle_2, white_bundle_2_cord_1:start -> white_bundle_2, white_bundle_2_cord_2:start -> white_bundle_2, white_bundle_2_cord_3:start -> white_bundle_2
- white_bundle_3_cord_0:start -> white_bundle_3, white_bundle_3_cord_1:start -> white_bundle_3, white_bundle_3_cord_2:start -> white_bundle_3, white_bundle_3_cord_3:start -> white_bundle_3
- white_bundle_4_cord_0:start -> white_bundle_4, white_bundle_4_cord_1:start -> white_bundle_4, white_bundle_4_cord_2:start -> white_bundle_4, white_bundle_4_cord_3:start -> white_bundle_4
- black_bundle_cord_0:start -> black_bundle, black_bundle_cord_1:start -> black_bundle, black_bundle_cord_2:start -> black_bundle, black_bundle_cord_3:start -> black_bundle
- loose_half_a_cord_0:start -> loose_half_a, loose_half_a_cord_1:start -> loose_half_a, loose_half_a_cord_2:start -> loose_half_a, loose_half_a_cord_3:start -> loose_half_a
- loose_half_b_cord_0:start -> loose_half_b, loose_half_b_cord_1:start -> loose_half_b, loose_half_b_cord_2:start -> loose_half_b, loose_half_b_cord_3:start -> loose_half_b

The foreground split is pre-labelled as two halves, although the leaves within each half are disconnected and dynamic. Task row slots are invisible evaluation regions, not physical guides. The exact new-bundle slot is based on the annotation's left-end instruction; the clip partly obscures placement and subsequently handles the remaining foreground half.

## Readings judged

The clip was inspected through `ref/contact.jpg`, the twelve anchors in `ref/timeline.json`, and `run/reference_phases.jpg`; contact details at 50, 62 and 69 s were inspected at full size. `run/projection_overlay.jpg` is explicitly an authored-bound projection diagnostic, not a simulation render.

The rejected first material gate passed builds, finite, camera, objects, penetration (0.00 mm) and finite_after, but failed rest: **49.62 mm** drift of `white_bundle_1` in 100 steps. This failure was not accepted as a finished twin. The subsequent source adds real initial band tension, a direct solver, and a construction settle. Generation 5 loaded successfully at 09:05:43 CST and was finite. The final save reduces the sacks' friction regularization speed to avoid creeping down their inclined supports; it must also finish rebuilding before final validation.

The first image took about sixteen minutes; the second comparison also spent several minutes rendering. The page was never restarted. No test tiers were run and no tests were added to the repository.

Final all-object gate has not returned yet. A successful build is NOT a passed stability test.

Binding measurements (`run/initial_measurements.json`):

- white_bundle_1: loose; 16 leaves; enclosed fraction 1.0000; strain -0.00037.
- white_bundle_2: loose; 16 leaves; enclosed fraction 1.0000; strain -0.00035.
- white_bundle_3: loose; 16 leaves; enclosed fraction 1.0000; strain -0.00035.
- white_bundle_4: loose; 16 leaves; enclosed fraction 1.0000; strain -0.00038.
- black_bundle: loose; 16 leaves; enclosed fraction 1.0000; strain 0.00133.
- new_bundle: loose; 12 leaves; enclosed fraction 0.0000; strain 0.00000.

Measured row checks at the start: black_bundle=False, loose_half_a=False, white_bundle_1=False, white_bundle_2=False, white_bundle_3=False, white_bundle_4=False.
The two foreground halves start 0.05700 m apart; the task requires at least 0.20 m.

Comparison files: cmp_001_look.png; their matching `_beside.png` files.

No take or strip exists: task execution was excluded by the batch instructions. A binding-positive result on existing bands is a mechanism/rest check, not evidence of a robot completing the task.

## Assumptions

- All metric dimensions are inferred from the hand/tag proportions; the clip contains no ruler. Tags are 50 x 100 mm; representative leaves are 1.0 mm thick with a 0.6 mm contact radius and 0.65 kg/m² areal density. Elastic shell modulus is 100 MPa, friction 0.45. The coarse 3 x 6 grid per leaf is an approximation.
- Initial upright leaves lean 68 degrees from the table (35 degrees for the black group). Unbound halves are laid flat. Inter-leaf pitch is 1.7 mm before settling. Actual tag counts, paper gauge, and compressed stack thickness are not settled by the reference.
- Existing bands have a 1.0 mm circular cord radius, 3 MPa modulus, density 1100 kg/m³, friction 0.9 and natural circumference 0.82 times the initial authored loop. The loose band has a 45 mm natural centreline diameter, 1.0 mm radius and 1.5 MPa modulus. Real flat rubber-band cross-sections are replaced by equal-order round cords. These are assumed parameters, not measured material calibration.
- Cords have 0.65 mm radius, 10 MPa modulus and 900 kg/m³ density. Their knots/locks are permanent endpoint connections; tying and opening those knots is outside this task.
- The rigid worktop is 860 x 480 mm at z=0.75 m, centred at y=-0.025 m. Because the cell is `void`, these z values are also in the cell's work-surface frame, whose origin is the floor. The goal regions use the same frame.
- The fixed ego camera is at (0,-0.38,1.32), looking at (0,0.035,0.76), 55-degree vertical field of view, 1280 x 720. Head motion and lens distortion are omitted. The side camera inspects clearance rather than matching another reference camera.
- Sacks are folded on 20-degree supports with dry friction 0.65; final friction falloff is 0.1 mm/s to approximate static friction without raising friction or mass. Their stuffing and support arrangement are assumptions, since the clip does not show beneath them.
