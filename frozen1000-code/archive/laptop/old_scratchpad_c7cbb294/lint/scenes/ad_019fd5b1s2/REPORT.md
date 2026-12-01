# Packing bench: adhesive strip around a white string

**Repair verified:** the 100-step native gate and 1.5 s Isaac PhysX test pass. See **Repair** for the contact corrections and final readings.

## What still differs from the reference

The twin reconstructs the initial bench state, not the person's motion. No person, routine, take, or robot task execution was built, as required for this batch. The strings form separated open loops rather than the dense, irregular knot of strands in the clip. There are fewer strings, loose clasp pieces, backing scraps, and hangtags than the real piles; their exact count is obscured by the hands. The blue folded piece is a shallow curved cloth approximation, and the packaging bag is flatter and less crinkled than the reference. The tag graphic is an approximate procedural print, and the white strip does not change its optical appearance after peeling.

On the keyed look sheets, the hangtag has a real slot but lacks the exact brand print, fine edge curl and paper finish; it stands against the metal worktop and rear guard under neutral overhead light. The blue piece lacks the photo's layered folds, rounded edges and pale fabric highlights; its background is the tread plate beside the scraps and yellow ring.

The diamond plate has actual raised 3D lozenges but uniform flat panels, so it lacks the reference's small bends, dents and irregular reflections. The right panel is darker and the overhead lighting more uniform than the clip; the bright horizontal metal reflections, warm reflections on the right, and exact shadow direction are not reproduced. The calibrated field of view is preserved; the phone's moving pose is approximated by one fixed first-frame pose.

## Shortcuts and departures from the reference

- The adhesive strip and its paper release liner are separate free sheets placed beside each other at the start. Their initial adhesive bond and the backing peel mechanism are not modelled. `rss.tape(on="")` is used because the shipped tape bonds to rigid box faces; it cannot form a bond directly to the rod string. Wrapping remains a future contact task; proximity checks in `task.json` cannot prove adhesion or winding.
- White plastic clasps are separate free rigid boxes beside the strings, rather than integral string terminals. The loop layout and loose arrangement replace the real densely tangled pile to prevent initial intersections. All 80 movable objects remain dynamic; none is fixed, pinned or removed to pass the rest gate. Rod discretization is deliberately coarse (17 segments per inner spare string, 23 per long spare string, 30 for the main string and 15 for the yellow band) to keep segments longer than their diameters and complete the build within the batch budget.
- The yellow band is an open flexible rod with a small end gap, rather than a topologically closed elastic ring. The gap avoids overlapping end caps. Its purpose is background geometry in this clip.
- The bag is a real self-contacting two-layer bag shell. Contact between this separated bag and other deformables is disabled; it still contacts the bench, fixtures, loose rigid pieces and robot. This avoids unnecessary cross-solver copies of strings that are outside its footprint.
- The raised metal tread and a visual plate use the twin-local `packing_visual` static entity, which disables both rigid and particle contacts. The smooth `packing_bench` box provides the real support, 0.2 mm above the highest visual tread. There are no extra finger colliders or grasp attachments.
- The YAM replaces the person's working position. Its bases are placed over a 24 mm mounting plate at the front of the bench, facing the work; the person's body is omitted. The unchanged mounting clearance was inspected in `run/snap_002.png`. No object pose is scripted or written during a task.
- Sheets use explicit free start poses, checked with 100 simulation steps; construction-only settling is disabled. Paper stiffness, mesh spacing and sheet self-contact distance are numerical assumptions rather than measured material calibration.

## Readings judged

Final source built successfully. `run/repair_native_check.json` records the required 100-step check for both repaired objects: builds, finite, camera, objects, penetration, rest and finite_after all PASS. Penetration is 0.00 mm; maximum motion is 0.38 mm for blue_mask and 13.62 mm for stacked_hangtag_11, under a 20 mm rest bar (stricter than the requested 50 mm deformable drop limit).

`run/repaired_export/isaac_check.json` tests the export after 100 native steps for 1.5 s in Isaac Sim. Strict PASS: all 500 rigid bodies parsed, all 37 deformables finite and simulated. Maximum rigid drift 0.040 mm; maximum rope drift 0.166 mm; maximum start-pose error 0.052 mm. Lowest-point drops are effectively 0 mm for both repaired objects. Under Isaac, the top sheet still bends/spreads (maximum particle motion 124.83 mm); the specified deformable criterion measures lowest-point drop. The native 100-step maximum particle motion remains 13.62 mm.

The final inspected comparison is `run/cmp_007_beside.png` and `run/cmp_007_look.png`, against `ref/t000.00.jpg`. It preserves the pre-repair layout in `run/cmp_006_beside.png`; only the millimetre-scale contact seating and shallow cloth fold changed. The original appearance limitations remain as described above.

Reference anchors and contact crops remain in `ref/`; no routine or take was added.

## Assumptions

- `ref/camera.json` actually contains intrinsics only, explicitly stating that per-frame poses are unavailable. The camera uses the full 1920 x 1080 calibration: fx 719.288391, fy 720.779233, cx 960, cy 540; vertical FOV 73.680307 degrees. Eye = (-0.098, -0.338, 1.108) m; look-at = (0, 0.104, 0.750) m; world up = +z. Absolute scale and pose cannot be uniquely recovered from these intrinsics.
- Nominal work height is 0.75 m; actual smooth support is z = 0.752 m. The bench is 1.80 x 1.00 m, rear panel 0.23 m high; the right panel is x = 0.678 m. The clip supplies no metric ruler. Sizes were estimated from the calibrated projection, the apparent hand scale, and the tag silhouette.
- Tags are 96 x 144 mm, modelled with `rss.paper`, a cardstock material and a real 12 x 4.8 mm string slot. That slot is slightly enlarged for a coarse, well-spaced mesh. Tag stock is nominally 0.5 mm thick, areal density 0.5 kg/m²; bending and membrane stiffness are numerical assumptions.
- The main string has radius 0.65 mm; other strings radius 0.60 mm. All use `rss.rod` with unanchored ends, no grasp latch, density 700 kg/m³ as an effective braided-cord assumption. There are 24 white strings plus one yellow rod band.
- Seventeen white adhesive strips use `rss.tape`, 9 x 32 mm, with no rigid pull tabs. Three release liners use `rss.paper`, 9 x 32 mm. Liners have the stable tape substrate's mechanical values. The photo does not resolve individual strip thicknesses or exact backing construction.
- The blue 75 x 39 mm piece uses `rss.sheet` cloth with a 0.6 mm shallow fold; identifying it as a folded mask or fabric piece is uncertain. The clear bag uses `rss.bag`, 150 x 110 mm, 0.12 mm film thickness, 0.10 kg/m², 1 mm contact radius. Its appearance uses a translucent finish, not a photograph.
- Eighteen loose clasps are 6.4 x 2.6 x 1.3 mm free rigid boxes, assumed mass 0.2 g each. Their small holes and moulded hooks are unresolved.
- All surface artwork is procedural. `assets/tag_print.png` is generated text and rules on a plain background; no photograph or crop is used as a surface texture. The label and contact crops in `ref/` are inspection evidence only.
- Task timing follows the supplied annotation, checked against the frames: pickup near 0–2 s, backing peel near 5–10 s, positioning through 16 s, wrapping/pressing near 16–23 s, then the start of another hangtag operation. Fingertips obscure the final bond, so end adhesion and winding require visual/contact evaluation beyond the two geometric proxy checks.

Start predicates were remeasured on the repaired build: strip to string start 0.393965 m; strip to liner 0.015144 m. Both task checks are false at the start, as recorded in `run/start_metrics.json`.

Unmeasured numerical material choices: bench friction 0.55; rod density 700 kg/m³, stretch stiffness 300 N/m and damping 0.03, bending stiffness 2.5e-5 and damping 6e-5. Tag membrane stiffness is 2000 N/m and bending stiffness 1.0; tape membrane stiffness 2000 N/m, bending 0.008, areal density 0.16 kg/m²; liner membrane stiffness 1000 N/m, bending 0.01, areal density 0.08 kg/m². Sheet self-contact distance is 0.35 mm. Bag shell modulus is 8e5 Pa. These are construction/stability assumptions. The lab renderer uses key intensity 1.5 and ambient 1.1, metal roughness 0.26 and metallicity 0.97, and bag opacity 0.20; the clip does not determine those values uniquely.

The final gate uses the batch requirement of a 20 mm maximum drift over 100 control steps; the default advisory 2 mm bar is stricter. Every raw drift is retained, and no free object is made static to meet this limit.

## Repair

The supplied Isaac failure was a 0.75175 m drop of stacked_hangtag_11 and no detected simulation of blue_mask. The tag fan had only 0.6 mm between layers despite two exported 0.5 mm contact skins. Native paper also settled 0.25 mm below PhysX's minimum support offset. The flat cloth could finish native settling exactly at rest and produce no detectable PhysX motion.

Re-seated the fan at 1.2 mm spacing (top sheet +6.6 mm) and matched native paper contact radii to the 0.5 mm exported skin. Added a 0.6 mm fabric fold to the blue cloth and 1 mm initial clearance, preserving its footprint and material. Disabled construction-only sheet settling; free simulation verifies the start poses. Object names, counts, sizes, horizontal placements, material kinds, stiffness, damping and friction are preserved; nothing is fixed or attached.

Both required native objects PASS penetration, rest and finite_after. The final settled export also passes Isaac's strict test for all 500 rigid bodies and 37 deformables. Final comparison images were inspected and preserve the layout and look.

## Gate result (runner)

Attempts: build, repair; kept attempt 1 (repair).

- 0 build: local -- 0 of 500 bodies and 2 of 37 deformables failed
- 1 repair: pass -- passed (strict)
