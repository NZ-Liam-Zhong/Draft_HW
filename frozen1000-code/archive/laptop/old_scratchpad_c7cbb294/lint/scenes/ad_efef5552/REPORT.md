# egoinfinity__efef5552c04d461996e75e052ca6f6c0

## What still differs from the reference

The strings are separate from the paper: their knot fastening is omitted, and all sixteen loops are loosened and parked along the far tabletop edge behind the cards and bound inventory. The source string-untangling interaction is not reproduced. Punched holes and the secondary narrow tag are printed details, not separate geometry. The receiving stack rests on the tabletop instead of in a person's left hand, as the benchmark adaptation requests. The person is omitted; the starter yam_bimanual remains in its original mount and home configuration.

The loose pile contains the sixteen task cards rather than all surplus cards visible in the source. The twelve bound inventory bundles are simpler, regular stacks. The red food-carton graphics are authored approximations rather than the source's photographs and exact typography. White packing sheets are supported flat on carton tops; their creases, sag and the source's blue packaging print are missing. The neutral overhead panel and dome differ from the source's warmth, directional reflections and exposure. The camera is a fixed estimate of the initial ego viewpoint, whereas the source camera moves.

## Shortcuts and departures from the reference

All sixteen task tags, including tag_11 and tag_12, are free, unpinned deformable paper with positive particle mass. No object is fixed to a hand, no grasp latch or world anchor is enabled, and no object motion is scripted. No robot routine or take was created, as required by this batch; successful robot execution is not claimed.

Materials: rss.paper with robosimstudio_materials.paper.CARDBOARD represents stiff card stock that can bend and crease. The slight paper-surface warpage was sampled after five seconds of physical settling and saved as initial geometry in assets/tag_*_rest.obj; every vertex remains dynamic. The final cord curves in assets/string_rest.json are separated analytic U-shaped loops. The card's initial warpage is retained as its rest shape. All sixteen loops were then placed on clear tabletop to eliminate continuing contact-driven drift. The source tangle and its removal are not physically reproduced. rss.rod supplies flexible capsule chains, with no additional finger colliders, fingertip/scenery exclusions, anchors or latches.

The bound bundles and receiving starter stack are free rigid aggregates of compressed paper. Their initial placements in assets/bundle_rest.json were relaxed in physics; they are not kinematic. Side cartons are static supports; their near ends stop at bench x=-0.26 m to clear the YAM shoulders. Their white covers are dynamic rss.sheet cloth membranes, interpreted as open packing film rather than closed bags. The rendered surfaces use assets/tag_face.png, assets/bundle_face.png, assets/carton_surface.png and assets/carton_print.png. These are newly authored graphics; no pixels from a still, hand crop, reflected highlight or projected video frame are used as a texture.

## Readings judged

Reference: ref/contact.jpg covers the full clip in 24 tiles. Phase anchors are in ref/timeline.json; contact crops are ref/contact_tag_detail.jpg, ref/held_tag_detail.jpg, ref/bundle_detail.jpg and ref/top_bundle_detail.jpg. The initial broad view is cmp_001_beside.png and cmp_001_look.png. The final comparison has been requested and is still rendering; final visual matching has not been reviewed. The side view is pending; when pending, final depth review is incomplete. No strip exists because the batch prohibits routines and takes.

The final gate names all 47 free things: 16 tags, 16 strings, 12 bundles, the receiver and both packing sheets. It uses 100 steps (1.67 s) and the default strict 1 mm penetration / 2 mm rest bars:

```
PASS  builds       the last rebuild landed
PASS  finite       every number in the state is finite
PASS  camera       ego 1920x1080, fov 48 deg; clip 1920x1080
PASS  objects      all of tag_01, tag_02, tag_03, tag_04, tag_05, tag_06, tag_07, tag_08, tag_09, tag_10, tag_11, tag_12, tag_13, tag_14, tag_15, tag_16, string_01, string_02, string_03, string_04, string_05, string_06, string_07, string_08, string_09, string_10, string_11, string_12, string_13, string_14, string_15, string_16, bound_bundle_01, bound_bundle_02, bound_bundle_03, bound_bundle_04, bound_bundle_05, bound_bundle_06, bound_bundle_07, bound_bundle_08, bound_bundle_09, bound_bundle_10, bound_bundle_11, bound_bundle_12, receiving_stack, left_packing_sheet, right_packing_sheet are in the scene
PASS  penetration  worst overlap 0.00 mm (bar 1 mm)
PASS  rest         nothing moved more than 0.71 mm in 100 steps (bar 2 mm)
PASS  finite_after still finite after 100 steps
```

Mobility evidence is in run/dynamic_audit.json and run/free_objects_audit.json. All paper particles have positive inverse mass and active flags; no tag has a pinned set. The minimum tag-particle mass is 7.2498551e-06 kg. In particular tag_11 and tag_12 are dynamic. All task object names exist. All 32 task checks are false in the initial state: the centroid distances are 128.7–306.0 mm against an 18 mm target, and every card's fraction in the receiving region is zero. The final gate is RoboSimStudio's check; the later Isaac Sim export itself was not run here.

## Assumptions

No ruler or camera calibration appears in the clip. Tags are estimated from fingers and proportions as 95 x 55 mm, 0.6 mm thick and 500 g/m². Their stiffness and friction are approximations, not material measurements. String collision radius is 0.4 mm, enlarged relative to the apparent thread. Bundle thickness is 14 mm and mass 80 g; the starter receiver is 6 mm thick and 25 g. Carton cover dimensions are 584 x 770 mm. Side packing heights are assumed as 240 mm left and 180 mm right. The ego camera has a 48 degree vertical field of view, at world (0.32,0.02,1.18) m, looking at (0.65,0.02,0.755) m.

The dataset notes supply the count of sixteen. Phase boundaries are approximate anchors rather than exact per-tag annotations. Success distances use paper-particle centroids and the receiver's center. Containment uses the fraction of each card's particles in a 100 x 61 mm work-frame footprint above the original receiver position. These checks constrain gathering and edge alignment; common punched-end orientation and topological string untangling still require visual evaluation, and fastening is not modeled.
