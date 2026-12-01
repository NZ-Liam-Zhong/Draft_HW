# caryx__EM1-0956

## Shortcuts and departures from the reference

- No task routine, scripted object motion, robot attachment, latch, weld to a tool, or added finger collider is supplied. This batch requests the initial scene only. The person is omitted. The original `yam_bimanual` geometry is retained on a separate stand in front of the table, with its arms parked away from the work.
- The mug is a **free rigid body**. Its collision shell is approximately **8 mm thick**, with a **10 mm bottom**, to meet the granular solver's tool-thickness requirement. A hidden inscribed box supports its circular visual foot. Mass **0.30 kg** and friction **0.7** are assumed. The mug is included in the heap's `containers`.
- The pan and source container are **static rigid fixtures**, because neither moves in the clip. Smooth visual shells surround **10 mm slab collision walls** and support floors. The pan's handle and metal neck are stationary visual parts. These contact proxies approximate the reference's thinner metal walls.
- Rice is a genuine **`rss.heap`**, using the shipped rice material and **GRANULAR_60HZ** rigid/MPM settings. A scene-local display skin places elongated kernels at the live MPM particle centres. Their seeded orientations are visual approximations; individual grain rotation is not simulated. No particle positions are scripted.
- The rug is **`rss.sheet` cloth**, on the SuperDex backend with feedback disabled. It rests against fixed furniture and the floor; it does not push back on those fixtures. Only the cloth backend extends GRANULAR_60HZ. Each material receives 180 settling frames before the initial state is recorded.
- Chairs use fixed rigid frame/upholstery shapes. All wood and rug textures are **procedural**. No texture comes from a reference still, and no photograph, hand, reflection, highlight, shadow or whole frame is projected onto geometry. Unique JPEG assets and `render_isolation.py` give this twin its own renderer material namespace after an observed texture-cache alias. No library source files were edited.

## What still differs from the reference

The first-frame arrangement, pan silhouette, mug, handle and source container agree closely in position and size. The rounded pale table, wood strip, pale wall, orange chairs, wood floor and striped cloth rug are modeled in 3D. The final side view shows the robot on its own support, separated from the table; feet over the rug allow its 4 mm thickness.

Remaining differences visible on `cmp_005_look.png`:

- **Rice/container:** the settled rice is 15 px left and 7 px low at 720×960. It has more uniform colour and a flatter surface. The reference's dark depression/operator shadow and varied grain colours are absent. The bowl's fine rolled-rim grooves and reflections are simplified.
- **Mug/pan:** the mug rim is thicker and brighter; handle curvature and seams are approximate. The pan lacks the broad, structured window reflection. Its wood-look handle uses approximate grain and a simplified neck joint.
- **Background/light:** the table's near corner and edge translucence, chair upholstery rounding, rug pattern and wood grain remain approximate. Lighting uses a neutral dome and overhead panel (`key_intensity=0.9`, ambient 1.65), rather than the reference's directional daylight and window-shaped highlight. The omitted person casts no shadow.
- **Motion:** no robot execution or final poured-state take was requested or generated. `task.json` describes the two scoops, pours and mug return for later evaluation; contact-driven task success has not been demonstrated.

## Readings judged

The final save **built successfully**, generation 6, in **163.27 s**. The page is left paused at its reset initial state, with no routines.

Final gate (`run/check.json`, `run/final_check_reply.json`, log entry 9):

```text
PASS builds       the last rebuild landed
PASS finite       every number in the state is finite
PASS camera       phone 720x960, fov 70 deg; clip 1440x1920
PASS objects      mug, pan, rice_container, rice, rug present
PASS penetration  worst overlap 0.85 mm between table and mug (bar 1 mm)
PASS rest         maximum drift 1.85 mm in 60 steps (bar 2 mm)
PASS finite_after still finite after 60 steps
```

Individual drift: mug **1.50 mm**, rice **1.85 mm**, rug **0.00 mm**, pan/source container **0.00 mm**. No gate failure is accepted. The earlier 7.10 mm rug drift was resolved by support clearance and longer physical settling.

Final pictures opened and judged: **`cmp_005_beside.png`**, **`cmp_005_look.png`**, and **`snap_004.png`** (side/support inspection).

| Object | Sim/photo size ratio | Centre offset | IoU |
| --- | ---: | --- | ---: |
| Pan | 1.01 | level | 0.976 |
| Mug | 0.96 | 2 px right, 6 px high | 0.878 |
| Pan handle | 1.00 | 2 px right, 7 px high | 0.868 |
| Rice | 0.98 | 15 px left, 7 px low | 0.781 |

The full clip was inspected through `ref/contact.jpg`; phase anchors are in `ref/timeline.json` and `ref/anchors.jpg`. Contact close-ups include `t008.80.jpg` (body grasp/scoop), `t014.70.jpg` (first pour) and `t024.00.jpg` (second pour). Release occurs by about 31.8 s. No take or strip exists, per the batch instruction. Earlier `cmp_003_*` readings are stale and are not used for final validation.

`run/initial_goals.json` measures **116,647 particles**, pan fill fraction **0.0**, source fill fraction **1.0**: both task checks are **false initially**. World rice bounds are approximately (0.0834, -0.1479, 0.7630) to (0.2984, 0.0678, 0.8110) m.

## Assumptions

- **Camera/scale:** supplied `K_rgb` has fx=fy=1372.8383 px, principal point (727.7850, 959.2198), at 1440×1920. `phone` uses half-resolution intrinsics, the same aspect, and about **69.9° vertical FOV**. ARKit's camera basis is converted to the toolkit's vision basis and gravity to +z. `phone_end` preserves the final supplied pose.
- A joint fit of the stationary pan rim in the first/last frames uses the supplied metric camera displacement **(43.93, 2.96, -13.85) mm** after alignment. It gives **291.75 mm pan diameter**, **463.11 mm camera height above the table**, with **1.85 mm radial residual**. This supersedes the initial single-view **280 mm** diameter assumption. The short camera baseline and hand-traced contours leave roughly **5–10% scale uncertainty**.
- **Dimensions:** table height **750 mm**; tabletop about **1.307×0.943 m**, **25 mm** thick; pan depth **45 mm**; source bowl height **77 mm**; mug height **93 mm**; wood strip thickness **36 mm**. Fitted opening diameters are approximately **266 mm** for the bowl and **93 mm** for the mug. The bowl mesh is **260 mm** across; that small difference remains. Chair seats are approximately **0.46×0.48 m**, at **0.47 m** above the floor. Hidden furniture/room depths are inferred.
- **Frame/robot:** work-frame origin is world **(0,0,0.75 m)**. Pan centre is (-0.0990, 0.0793), bowl (0.1909, -0.0401), mug (-0.0183, -0.1196) m in that frame. The YAM base placement is **(-0.45,-0.55,0)** with **+90° yaw**; its separate stand is **0.88×0.23 m**. The stand/table gap is about **170 mm**. This placement and parked posture are departures required to retain the robot while omitting the person.
- **Materials:** rice uses the shipped preset (density **1500 kg/m³**, internal friction **0.68**), **2.5 mm particle spacing**, **4 mm MPM voxels**, and **3 mm container margin**. Its tapered seed volume is approximately **1.83 L**; the clip supplies no mass. The rug is **1.70×1.30 m**, **4 mm** nominal thickness, **1.1 kg/m²** areal density, **0.3 MPa** shell modulus and friction **0.8**.
- **Task threshold:** at least **20%** of the heap's particles must occupy the central pan region, while at most **90%** remain in the source region, held for **1 s**. This tolerance is an assumption from two partly filled mugs. Regions are work-frame boxes and count particles, not rendered kernels. Both `holds_at_start` flags are measured false.
- Two separate scoops, body grasp, empty-mug return and hand clearance require trajectory-level assessment. Upright/return checks are omitted from the numeric goal because those conditions also hold initially. The later evaluator must assess them from the trajectory.
