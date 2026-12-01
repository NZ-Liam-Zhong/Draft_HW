# caryx__EM1-1338__codex

## What still differs from the reference

**Runtime verification is incomplete.** The live page logged the last successful scene rebuild in 9.6 s, then aborted at **17:44:54 UTC** with `malloc_consolidate(): unaligned fastbin chunk detected`. The final check request could not connect. The page was not restarted, as required. The earlier rest gate failed; final stability is unresolved.

The scene reconstructs the initial frame with four paper scraps, an open dustpan, a small brush, striped towel, marble top, wooden cabinet with a passive hinged door and brass pull, wood flooring, and the required YAM on a separate pedestal. The person is omitted. No routine, take, or scripted object movement is supplied, as requested.

The towel's edge, stripe phase and woven relief remain approximate. The pan is somewhat too large in the last live comparison; its bowl curvature, handle and grey lip are simplified. The last live look sheet also showed paper displacement and towel showing through part of the pan after settling. Final edits lowered the cloth rest surface, increased paper bending resistance, removed that unstable settling initialization, and corrected tool heights; these changes loaded but could not be rendered or checked again before the native crash. They must not be treated as verified fixes.

Marble veins and wood grain are procedural approximations. Lighting is neutral soft overhead light; the reference is warmer, with stronger directional highlights and a large reflection on the marble. The exact light direction, warmth and reflections are unmatched. The cabinet's hidden dimensions, door mechanism and offscreen brush placement are inferred. Robot reach is plausible from the operator side but was not demonstrated with IK or motion.

## Shortcuts and departures from the reference

- Paper rest shapes were reconstructed from manually outlined silhouettes plus invented 3D corrugation. They are separate **`rss.paper`** meshes with plastic hinges, rather than rigid stand-ins. The final 60 gsm, 0.12 mm paper proxy and bending stiffness are assumptions; actual tissue composition and strength were not measured.
- The towel uses **`rss.sheet`**, with the shipped terry membrane material adapted to 3 mm thickness and an authored rolled edge. It does not resolve individual terry loops or volumetric compression.
- The pan is one free rigid body. Separate convex floor, wall and handle proxies preserve its open cavity. The collision floor is flatter than the visible bowl. The grey leading strip is part of the same body.
- The brush uses **`rss.brush`**: 128 bristles, each represented by three flexible capsule segments, rooted in the tool's rigid handle. This is a coarse substitute for the dense real filament field. The initially offscreen brush is placed on the far tabletop.
- The cabinet door has a real passive vertical revolute joint, limits −100° to 0°, closed at 0°, with zero motor stiffness. Its hinge location and opening direction are assumed because the clip never opens it.
- No robot-to-object attachment, extra finger collider, object-joint motor, or runtime object-pose script is used. Connections within the brush and cabinet are ordinary tool/furniture assembly joints. The YAM and its pedestal replace the operator's working position.

**Textures:** `assets/towel_weave.png`, `assets/oak_grain.jpg`, and `assets/marble_procedural.jpg` are generated surface patterns. No photographic texture, camera projection, foreground cutout, or room photograph is bound to the scene. Reference crops and the overlay are inspection evidence only.

## Readings judged

Read the full 23-tile `ref/contact.jpg`, all extracted anchors in `ref/timeline.json`, and contact close-ups in `ref/contact_details.jpg`. The MP4 itself is **11.53 s**, 173 frames at 15 fps, despite the source-camera metadata's **23.0025 s** duration.

- `run/cmp_001_beside.png` and `run/cmp_001_look.png`: first live render; showed excessive towel width and overly regular scraps.
- `run/check.json`, historical initial-scene gate: **PASS builds; PASS finite; PASS camera** (720×960, 66° vertical FOV, matching 1440×1920 aspect); **PASS objects; PASS penetration** (0.00 mm, 1 mm bar); **FAIL rest** (`paper_2`, **420.26 mm** in 60 steps, 2 mm bar); **PASS finite_after**. This failure is not accepted as correct behavior. Contact buffers were overflowing and were increased afterward.
- `run/cmp_002_beside.png` and `run/cmp_002_look.png`: improved near edge and surface materials, but unstable settling displaced the paper. Pan size ratio **1.06**, width **1.11**, height **1.07**, center **8 px right**, IoU **0.62**; paper silhouettes were substantially misplaced, up to **179 px** horizontally. This is an intermediate state, not proof of the final scene's appearance.
- `run/serve.log`: subsequent builds with the cabinet hinge and final material/initialization changes loaded, including the last **9.6 s** rebuild. The native allocator crash follows that load. `run/final_check_attempt.txt` records the failed final gate request: server not accepting connections.
- `run/authored_geometry_overlay.png`, `run/authored_geometry_side.png`, and `run/authored_geometry.json`: **offline asset inspection, without importing or running the scene**. The oblique view checks physical relief and the separate support. Initial mesh silhouette IoUs are pan **0.7528** and papers **0.9733 / 0.9837 / 0.9747 / 0.9749**. Paper geometry was derived from those outlines, so these numbers only check authored placement; they do not validate rendering, dynamics or contact. Initial vertex containment in the pan region is **0.0** for all four papers.

There is no strip because the batch explicitly excludes routines and takes. No final live side snapshot or successful final rest gate was obtained after the crash.

## Assumptions

**Task endpoint:** the first collection is complete around MP4 **5.4 s**. Around 5.5–6.6 s the operator appears to put the scraps back onto the towel and starts another pass. At literal file end, **11.46 s**, paper remains on the towel and the pan looks empty. `task.json` therefore evaluates the completed **0–5.4 s cleaning cycle**, and explicitly documents the later reset/incomplete repetition. It does not falsely label the final file frame as full containment.

**Camera and scale:** the supplied first ARKit pose fixes gravity-relative pitch and roll; yaw is aligned to the towel edge. Original `K_rgb` has fx=fy=1469.5928 px, cx=698.7504, cy=970.1745 at 1440×1920. `phone` carries exactly half these intrinsics at 720×960, vertical FOV **66.3085°**. The unknown table-plane offset assumes the camera is **0.50 m above the tabletop**. `assets/calibration.json` stores the transformation. Later camera motion is not animated.

Dimensions inferred under that scale: pan basin **220×200 mm**, about **320 mm** including handle; top **920×1240 mm**, **750 mm** above the floor; towel about **455×910 mm** in unrolled coordinates, with roughly **60 mm** of near-edge drape. Paper footprints are approximately **72×34, 56×69, 51×48, and 68×84 mm**, with invented relief around **15–17 mm**. No supplied metric object dimension independently fixes these values.

Pan mass **110 g**; brush handle **65 g**; brush sole **160×32×6 mm**, bristles **45 mm** long, radius **0.65 mm**. Paper friction **0.6**, pan **0.65**, towel **0.7**, tabletop **0.55**, handle **0.8**; paper bending coefficient **2.0**, yield angle **0.20 rad** and in-plane coefficients **10000** are uncalibrated numerical choices. Final paper/towel settling frames are **0**, leaving validation of rest behavior outstanding. Physics uses GENERIC with VBD **12 iterations**, rigid contact capacity **1024**, body-particle capacity **4096**, and self-contact radius/margin **1/2 mm**.

The robot mount is at work-frame **(−0.57, 0.03, −0.05) m**, world height **0.70 m**, exactly the pedestal's top. Pedestal front x=−0.465 m and table near edge x=−0.210 m leave **255 mm** separation. The model is retained with its normal fingers. Final robot/furniture collision validation remains unavailable.

The success region is attached to the moving pan: local xy **[−0.093, −0.077, 0.093, 0.090] m**, z **[0.002, 0.065] m**. The **95%** material-point containment threshold and **0.3 s** hold are evaluator assumptions. Initial false flags were verified from authored mesh coordinates because final `ctl eval` was unavailable. End containment is visually supported by the selected reference endpoint, not by a simulation rollout.
