# Rubber-band packaging twin

## What still differs from the reference

The scene models the initial bag and the two complete packing cycles requested in the dataset notes. The video continues packing after about 53 s; those later repetitions are not additional scored bags. There are 112 source bands and six existing sample packs, fewer than the dense reference pile. The source bands form supported stacks rather than a tangled heap; the existing packs lie flat rather than standing against other packs. Clear film looks darker and smoother than the wrinkled reference film. Bins have square slab walls rather than rounded molded corners. The blue panel wall, cartons and timer are geometric approximations; cardboard printing and loose paperwork are omitted. Lighting is brighter neutral overhead illumination, without the reference's exact directional reflections. No photographic textures are used.

## Shortcuts and departures from the reference

The initially hand-held bag rests on the middle bin floor so it remains supported without a person. The empty bags lie separately in the right tray. The original `yam_bimanual` and its mount are retained; narrow pedestals support its bases and clear the bench. There is no robot routine or take, as requested, and no task object is fixed, kinematic, attached to a hand, or moved by a scripted pose.

All bags use `rss.bag` on SuperDex. `packing_bags.py` authors the pocket's resting upper/lower surfaces while preserving the shipped bag topology and seal rows. All bands are real closed elastic rods, with self-contact; source loops have 12 segments and contained loops 20. They export as articulated capsule chains. Existing sample packs' closures are not operated or scored and are not separately modeled.

The three task mechanisms are `seal_initial`, `seal_1`, and `seal_2`: `rss.seal`, initially **open**, three points each, 1.5 N per point. The seal test used temporary compliant grips on lip nodes to separate and press the lips; it did not assign object poses or mechanism states. Those test grips were removed and the scene reset. This verifies a material mechanism, not a robot policy. The task assigns source bands 00–02 and 03–05 to the two new bags as a measurable substitute for arbitrary handfuls. Timer controls are visual parts of one free rigid body, outside the task.

## Readings judged

- Reference: `ref/contact.jpg`, `ref/contacts_detail.jpg`, and phase frames across 0–74.03 s. Both initial comparison pairs and look sheets were opened: `run/cmp_001_look.png`, `run/cmp_002_look.png`. The first color key selected only a fragment; the later bin footprint mask is an approximate alignment aid, including occluded area, not a precise visible-pixel score. `run/cmp_003_beside.png` and `run/cmp_003_look.png` were also opened, along with the side view `run/snap_001.png`. The final pair and look sheet `run/cmp_004_beside.png` / `run/cmp_004_look.png` were opened: approximate bin-footprint width ratio 0.91, height ratio 0.95, centre 4 px right / 32 px high, IoU 0.64. Film remains visibly too dark despite its transparency setting.
- `run/seal_probe.json`: all three mechanisms changed **open → closed** at simulated 1.96 s, all nine points joined, and all three stayed closed for 1 s after releasing the grips. `run/sealed_contents.json`: every centreline node of each of the four initial bands remained between the actual closed bag surfaces (fraction 1.0 each).
- `run/initial_measurements.json`: all 12 success checks were false after reset: seals open and placement/content fractions 0.0.
- Smaller checkpoint live gate: every line PASS, penetration 0.00 mm, worst drift 1.09 mm over 100 steps, including all free things and the robot (`run/check_padding_fixed.json`). Its independent Isaac/PhysX check **PASS**, strict tolerance, finite state, valid USD (`run/isaac_first/`). Isaac validates the initial rest state; seal manipulation was tested in RoboSimStudio.
- Final physics revision: **all live gate lines PASS**, penetration 0.00 mm, maximum drift **1.11 mm / 100 steps**, finite before and after; every free object and the robot was named (`run/check_final.json`). Linter: **0 errors, 0 warnings, 0 notes** (`run/lint_final.json`). The final independent Isaac check started at about 04:28 CST and is pending. The final appearance revision rebuilt successfully (generation 8); its changes affect only camera and film appearance. All task object/check names resolve; seals are open, state is finite, and there are zero temporary probe pins. The latest reset measurements again show all 12 success checks false.

## Assumptions

No metric dimensions or camera calibration were supplied. Worktop: 595 × 1300 mm, height 750 mm. Main bins: 450 × 370 mm, floor top 18 mm above the worktop frame and 75 mm walls. Right tray: 440 × 300 mm. Bags: 120 × 100 mm plus a 7.5 mm lip. Camera: 1280 × 720, 55° vertical field of view, world eye `(0.22, -0.05, 1.30)`, looking at `(0.65, -0.01, 0.86)`.

Bag film is a polyethylene surrogate: 0.25 mm thickness, 0.23 kg/m², 20 MPa modulus, friction 0.55, and 1.5 mm contact radius. Rubber: 1.5 MPa modulus, density 1100 kg/m³, friction 0.9, 1.2 mm cord radius; source diameter 37 mm and packed-band diameter 26 mm. Rod contact padding is explicitly 0.5 mm: the default 10 mm wrongly inflated these small contents. Source layer pitch is 4.4 mm, leaving 2 mm between authored tube surfaces. Film rendering uses opacity 0.035 and IOR 1.08 (deliberately below physical polyethylene to reduce the renderer’s dark glass appearance). Seal force is assumed, not measured from the clip. Bag containment must use its deforming cavity, not merely an AABB; the AABB was sufficient only to establish the initial negative checks.

## Lint

The final physics revision has zero errors, warnings or notes (`run/lint_final.json`). The host warns that the rod's legacy latch/filter fields are not solver material parameters; both are disabled, and no latch is created or used.

Final reporting status (2026-11-07 04:45:14 CST): the final export has valid USD and no unsupported entities (`run/isaac_final/validation.json`, `manifest.json`), but its independent round-trip/rest job has not completed. **A final Isaac PASS is not claimed.** The earlier smaller checkpoint passed Isaac; the full delivered scene passed the live gate and lint. The page is paused at reset with open seals. No scene edits remain pending.
