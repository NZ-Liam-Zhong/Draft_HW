# holoassist__z140-aug-16-22-gladom_disassemble__codex

## What still differs from the reference

The main functional limitation is the fasteners: their bodies and clearance holes are present, but thread locking is absent. This is an initial-state scene reconstruction, not a demonstrated physical unscrewing task.

The tray silhouette, rim, pressed inner seam, small rivets and exposed leg caps match the first-frame arrangement closely. The paint remains flatter and greyer than the reference, particularly on the front wall; the reference's bright central specular patch is not reproduced. The LAB panel and neutral dome approximate the brightness, but their direction, warmth and shadow distribution differ.

The curtain folds are regular rather than the irregular real folds. The cart, ladder, equipment rack, case and partly visible tan bag are simplified three-dimensional approximations. Small equipment, cable clutter, labels and surface wear remain incomplete. The room has a floor and rear wall, but no complete ceiling or side-wall enclosure, visible as an open horizon from the side camera. No person's body or hands are built, as instructed; the retained YAM is behind the first-frame camera.

No task motion, routine, take or strip was made, per the batch instruction. The final arrangement is specified in task.json from the reference, rather than reached in simulation.

## Shortcuts and departures from the reference

- **Fasteners:** screw_top and screw_bottom are free rigid screws resting through the two central connection holes. They do not constrain the frames or require rotation before removal. Separate mating barrel nuts/caps visible among the small hardware are omitted. The precise connection layout is partly occluded and is approximated by upper and lower crossed-frame tabs.
- **Manipulated geometry:** each welded leg rectangle is one rigid compound of solid tube proxies. support_ring uses 64 round capsule segments, with its cross-section assumed. The tray uses a smooth lathed visual and a disk plus 96 rim colliders. The L-shaped key has square-section bar proxies, and screw sockets are circular recess proxies rather than exact hexagonal sockets. These are geometric approximations, not hidden supports.
- **Background fixture constraints:** the curtain is the shipped cloth membrane with every vertex fixed in a pleated rest shape. tan_bag is the shipped SuperDex bag shell with a custom inflated sewn shape and handles, held by permanent compliant node constraints around an assumed rigid load. monitor_cable and rack_cable are the shipped SuperDex Cosserat cable kind, with all nodes and twists anchored along their installed routes. These fixture constraints preserve the room arrangement. All six table pieces and the key remain free rigid bodies.
- **Robot:** the starter yam_bimanual model is retained with its base at world (0, -0.62, 0.80), facing +y. Its separate stand has 170 mm horizontal clearance from the round worktable. Its location substitutes for the camera wearer's stance; no robot joints were commanded for the task.
- **Textures:** no photograph or still crop is used as a scene texture. assets/carpet.png is a seeded synthetic fibre texture. The equipment-case label and barcode are procedural geometry. ref/tray_mask.png is a manually traced analysis mask, not a texture. There are no camera-projected images or background photo slabs.

Rigid was chosen for the tray, painted metal ring, welded leg frames, screws and steel key because they retain their shapes throughout the clip. The fixed worktable, floor and room equipment use rigid fixtures. The background curtain uses cloth, the tan carrying bag uses bag, and the installed leads use cable/rod, matching their material kinds. The floor's carpet fibres are represented by appearance on a fixed support, not individual simulated fibres.

## Readings judged

Reference: ref/contact.jpg for the whole clip; ref/t000.00.jpg for the initial view; the selected contact/phase stills in ref/timeline.json; run/phases_5s.jpg for the full action sequence; and ref/t168.00.jpg for the last clear separated-parts arrangement. The 5-second sheet is a coarse phase guide, not exact event timing.

Final visual judgment: **run/cmp_008_beside.png** and **run/cmp_008_look.png**, against ref/t000.00.jpg. The tray mask gives size ratio 1.018, width ratio 1.016, height ratio 0.990, centre offset (+2.9, -0.5) pixels, and IoU **0.9417**. The traced mask excludes hand occlusion, while the render contains no hands, so this is an approximate silhouette measure. **run/snap_003.png** checks the side geometry, robot placement and separate stands.

run/cmp_007_beside.png unexpectedly drew the table black. The live model still read RGB (0.84, 0.825, 0.79); repeating the render without any scene edit produced the correct white table in cmp_008. The dark render was rejected as a transient renderer material result. The final comparison and gate share scene hash **205d7d5a3a**.

Final gate, run/check.json, log entry 17:

```text
PASS builds        last rebuild landed
PASS finite        all state numbers finite
PASS camera        ego 896x504, fov 40 deg; clip 896x504
PASS objects       seven task bodies, bag, two cables and curtain present
PASS penetration   worst overlap 0.15 mm, support_ring / leg_frame_b; bar 1 mm
PASS rest          maximum drift 1.83 mm in 60 steps; bar 2 mm
PASS finite_after  still finite after 60 steps
```

No final gate FAIL is accepted. The largest drift is the small key; tray drift is 0.40 mm and ring drift 0.33 mm. Background cloth, bag and cable drift is 0.00 mm under the stated fixture constraints.

Read-only static IK, without moving either arm, reaches the two near-rim targets (-0.19, -0.12, 1.26) and (0.19, -0.12, 1.26) m with downward approach. Position residuals are 0.00186 and 0.00205 mm. This establishes kinematic reach, not a collision-free task path.

run/initial_measurements.json records all 11 success checks as **false at the start**, measured with ./ctl eval after the gate reset. Heights above the worktable body's origin are: tray 0.499 m, ring 0.494 m, each frame 0.272 m, upper screw 0.488 m and lower screw 0.051 m. Distances from tray, ring, upper screw and lower screw to leg_frame_a are 0.227, 0.222, 0.216 and 0.221 m respectively. Key-to-tray distance is 0.571498 m. No end-state rollout or strip was produced.

## Assumptions

The actual supplied clip is **175.6 s**, approximately **29.93 fps**, **896x504**; the prompt's 41 s was not used. Phase boundaries in task.json are approximate, generally within a few seconds. The view after roughly 171 s turns away, so the final parts layout is inferred from the preceding clear frames.

There is no metric calibration in the clip. All physical dimensions, masses, friction, hidden structure, room depths and camera extrinsics are estimates; scene.py and components.py contain their exact declarations. Principal values are:

| Item | Assumed dimensions / behavior |
| --- | --- |
| Tray | 450 mm outer diameter, 27 mm rim, 2 mm base collider; 0.80 kg |
| Support ring | 422 mm centreline diameter, 8 mm round-section proxy; 0.24 kg |
| Each leg frame | 470 mm between leg axes, 520 mm height, 14 mm leg tubes, 11.4 mm rail tubes; 0.65 kg |
| Frame layout | Yaws 35 and 122.5 degrees; upper rail centre 472 mm and lower rail centre 35 mm over the worktable |
| Screws | 5 mm shank diameter, 9 mm shank length, 9 mm head diameter; 0.005 kg each; 6.4 mm clearance holes |
| Hex key | 55 mm long leg, 17 mm short leg, approximately 2.6 mm square section; 0.012 kg |
| Main contacts | Friction 0.65; stiffness 60000 N/m, damping 100, contact gap 0.1 mm |
| Worktable | 980 mm diameter, top at world z=0.750 m, 24 mm thick; hidden pedestal/base assumed |
| Curtain | 3.8 m wide, 2.7 m tall, 130 mm pleat period, about 52 mm maximum depth; placed 3.3 m behind the work area |
| Bag | Canvas pouch about 800 x 340 mm, inflated to about 150 mm depth with carrying handles; rigid packed contents and fixed shape assumed |
| Room | Cart about 2.73 m back, rack/case about 2.9 m back, ladder about 3.52 m back, rear wall at 4.2 m; widths and equipment heights estimated |

The key's initial position on the right side of the worktable is assumed because the first frame hides it. Two fastener sets follow the dataset notes; the extra small mating pieces are not separately modeled. The ring's section, tube wall thicknesses, underside construction, screw engagement and packed bag contents cannot be settled from the reference.

The fixed ego camera is 896x504 with 40-degree vertical FOV, eye (0.003, -0.520731, 1.500122) m and look-at (0.003, -0.020731, 1.294353) m. It is fitted to the first-frame tray, with no lens-distortion calibration; the later moving camera is not reproduced. LAB lighting uses key intensity 0.45, neutral ambient 1.7 and preview quality, with no stock scenery. Its panel is 2.45 m above the ground through the 0.75 m work-surface frame.

Task distances use named body origins. Task height(a,b) means position(a).z - position(b).z; the worktable origin is 12 mm below its top. End thresholds assume the tray/ring/hardware lie to the right of the flat frames as shown. They test the separated layout and tool placement; they cannot certify genuine unscrewing, thread disengagement or hand contact.

The page is left paused at the initial scene, available at http://localhost:8107. All deliverables and supporting assets remain in this twin folder.
