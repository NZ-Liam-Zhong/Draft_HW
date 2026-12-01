# GX011440 bracket transfer

## What still differs from the reference

All major observed object groups are present: 60 source brackets, 12 brackets initially in the receiving bag, the pink perforated basket, a genuinely deformable open bag, 24 clear sleeves, eight flattened cardboard sheets, three blue pouches, two white packing sheets, scissors, two tape rolls, the narrow and large cartons with their contents, the workbench, stool, wire cart, floor cartons, 28 flexible floor strips and two yellow cords. Counts hidden by the pile are estimates.

The scene is not yet a complete visual match. The metal pile is more regularly arranged, the clear films look too opaque, the receiving bag's lip is flatter, and the worktop is lighter than the video. The tiny printing, creases, wire-cart detail and floor cracks are approximations. FIDELITY.md records unmatched rows rather than claiming full fidelity. The YAM robot replaces the person, so the foreground and occlusion differ. No task motion was requested or tested.

## Shortcuts and departures from the reference

No object pose is driven during simulation. No target is fixed, kinematic, deleted, attached to a hand, or made soft. All metal_bracket_001 through metal_bracket_060 and bag_bracket_001 through bag_bracket_012 are independent dynamic rigid bodies. The 15 corrected old-list targets remain metal. No joints, seals or adhesive bonds are used: the clip operates no such mechanism.

The metal visual mesh has rounded ends, two holes, and a folded raised strap. Twelve box contact pieces approximate the stamping, including open mounting holes; the collision holes are rectangular approximations of round holes. The basket's visual lattice and rounded rim use a five-piece rectangular shell collision proxy. These affect small-feature contacts.

The destination and sleeves are rss.bag BagSpecs with twin-local cloth implementations in geometry.py. They are sewn triangle shells with active, unpinned nodes and self contact on VBD, sharing the solver with the contents. The initially attempted SuperDex bag was displaced during construction and failed Isaac; it was replaced by the same material and deformable shell on VBD, never by a rigid substitute. Material stiffness was not reduced to pass a check. The final numerical settings provide 1.1 mm self-contact radius, 1.65 mm margin, 1024 rigid contacts and 2048 particle contacts per body. The latter fixes observed dropped contacts at the previous 256 limit. White packing-sheet damping is assumed (tri_kd .03, edge_kd .005); its stiffness is unchanged.

The robot is mounted on an added shelf and two pedestals at the viewer side, 120 mm farther back than the first robot placement to clear the packing supplies. Floor strips and cords were moved clear of these pedestals. Untouched cartons, scissors, rolls, stool, cart and furniture are static fixtures. The card sheets, pouches, films, floor strips and cords are free deformables.

## Readings judged

Reference contact.jpg and all selected stills were inspected, including close crops of the bracket in the hand and the bag lip. Phases are recorded in ref/timeline.json.

Four comparisons completed and visually inspected: cmp_001_beside.png / cmp_001_look.png through cmp_004_beside.png / cmp_004_look.png. Round 4 basket silhouette dimensions were 0.94x reference width and 1.02x height, offset 7 px right and 13 px high (1.1% of frame); IoU 0.40 includes holes and occlusion and is not a complete appearance score. Round 4 shows the remaining appearance differences explicitly. No take or strip was made, as instructed.

An early main-object check passed with no measured penetration, finite state and maximum 1.84 mm drift over 100 steps, but the subsequent comparison caught the bag misplaced during construction; that pass was not accepted as fidelity. With the bag on VBD its observed bounds were x [-0.2955, -0.1003], y [-0.1324, 0.0972], z [0.7509, 0.7797] metres, correctly around the contents, and it drifted 0.92 mm in a partial check. The expanded scene then failed finite_after because newly added floor strips and a cord intersected robot pedestals; these placements were corrected. A further build exposed particle-contact buffer overflow and the final capacity was increased. Final full check and final images are pending and will be recorded below.

First independent Isaac test: USD validation PASS, rigid bodies PASS (maximum drift 14.56 mm), finite PASS; deformable bag FAIL, maximum point motion 209.86 mm. That result was for the superseded SuperDex bag. A second export/check was requested after changing to VBD and correcting floor placements; result pending. A result from an earlier revision is not a final pass.

The fifteen target containment checks were measured as 0.0 in the initial scene. They must become >=0.9 for one second; merely having the twelve pre-existing bag brackets inside does not satisfy the task.

## Assumptions

Metres, kilograms and seconds. Cell is void, so the table top is world z=0.750 m and task positions use that cell frame. Basket approximately 240 x 340 x 80 mm; each bracket approximately 45 x 17 x 13 mm and 9 g. No physical dimensions were supplied; scale is inferred from hand and bracket proportions. The 60 source / 12 destination count, 24 sleeves, three blue pouches, eight card sheets and 28 floor strips are visual estimates, not exact observations.

Receiving bag: 65 micrometre polyethylene, 60 g/m², nominal Young modulus 200 MPa, Poisson ratio .42; VBD membrane and bending coefficients are stated in scene.py. Clear sleeves use 40 micrometre film, blue pouches 120 micrometre film. Cardboard uses a 3 mm thin-sheet model with corresponding bending stiffness; small instruction slips are 0.2 mm paper. White packing sheets are thin compliant packing foam represented as cloth sheets, not solid pads. Yellow strapping is represented by two free rods.

The worktop DURAPLEX print, cardboard creases, product-box symbols, carton labels, concrete and stool grain are generated own-surface textures. The only reference-derived texture is dark ink extracted from the blue pouch's own printed panel in t000.00.jpg, crop pixels (186, 290)–(268, 383); background shading was discarded and the ink was placed on a uniform blue texture. No reference frame is projected onto geometry, and no image carrying hands or other objects is used as a scene surface.

## Lint

The last completed lint before final fixes reported 0 ERROR and 0 WARN, with an INFO soft_contact_large note for blue_pouch_00–02 at 1.1 mm. The scene already uses the recommended 1.1 mm radius and explicitly separated initial layers; this INFO is retained rather than changing the material. Earlier floating INFO for the destination brackets prompted re-seating. Final lint will be added with the final check.
