# Keyboard disassembly twin

## Shortcuts and departures from the reference

- **Fasteners have no threads or retention.** Five free screw heads can be lifted straight out; their shanks and the cover's screw wells are visual details. The rear cover has no snap fit. The task therefore evaluates separation and setdown, rather than thread disengagement.
- **The bag is an approximation.** It uses the shipped `robosimstudio_materials.bag` SuperDex shell with a custom pocket and handle openings. Its unseen central bottom beneath the cup is omitted, leaving an annular base clear of the rigid cup floor. Film is thickened to 1.5 mm, with 20 MPa stiffness and strong damping so it stands without pins. Its creases and optical appearance differ from the thin reference film.
- **Tea volume is not faithful.** `rss.liquid` uses the viscous honey preset, coloured amber, on implicit MPM. A 3 mm grid, 1.5 mm particle spacing, 100 Hz stepping and collision projection keep it contained, but settling compresses it into a very thin layer. This twin cannot evaluate liquid level or pouring. The lemon wedges are rigid visual parts of the cup; the sealed takeaway cup and its unseen contents are one rigid body.
- The screwdriver rests on the cover instead of already being held, because the person is excluded. No routine, take, hand attachment, pose-driven motion or prop motor is supplied. The starter `yam_bimanual` remains at the operator's edge on two separate pedestals.
- Key faces are parts of the rigid key bed, and the 24 spare bits are parts of their rigid tray. The cover's two folding feet have real, passive revolute joints with limits [-1.2, 0] rad and no drive. The internal silver plate is a separate free rigid body.
- The round tabletop has a round visual mesh and 19 supporting box bands. The clear cup has an open round visual shell and hidden 8 mm box walls/floor for liquid contact. These are collision approximations, not thin moulded shells.

## What still differs from the reference

The first-frame keyboard and tray footprints agree closely, but the casing has simplified moulding, wells, wear and printing. The tray bits are simpler and darker; the final render also gives the metal screwdriver overly dark highlights. The screw cluster, phone screens, pink packet, red pocket item, drink graphics, lemon pieces and plant are approximate. The hallway, doorway and floor extend in 3D, but their dimensions and dressing are not a surveyed room reconstruction. The floor pattern is more regular than the reference.

The light is a neutral overhead panel and dome (`key_intensity=1.6`, ambient 1.0). The reference's cooler light from the left, warmer local cast, reflections and shadow directions are not reproduced exactly. The blue glazing is geometry, not a photographic light source. The camera is fixed to the first view; the clip's head motion and lens distortion are absent.

The visible action lifts the **black rear cover** and exposes the silver internal plate, which remains seated at the end. This differs from the dataset note's claim of metal-plate extraction. `task.json` follows the visible action. No motion reproduction or strip is claimed, as instructed for this batch.

## Readings judged

- Viewed the whole clip through `ref/contact.jpg` (25 frames, every 2.5 s), plus anchors at 0, 9.5, 12, 26.5, 31, 47.5, 52, 54.5, 57 and 60.76 s. `ref/timeline.json` records them. Contact details were inspected in `run/cover_reference.png` and `run/drinks_reference.png`.
- Final pair and look sheet: **`run/cmp_005_beside.png`**, **`run/cmp_005_look.png`**. The cover footprint is about 1.00x the reference, IoU 0.88; the tray is about 0.94x, IoU 0.81. The cover mask infers its complete outline under the hands; these metrics measure footprint agreement, not human occlusion or surface realism.
- Depth and robot clearance were inspected in **`run/snap_002.png`** (overview) and **`run/snap_003.png`** (side). Robot supports stand clear of the round table. No object was made static to pass the rest test.
- **`run/final_gate.json`** names all 30 free objects and materials. It runs 100 control steps at 50 Hz, i.e. 2 s, with the standard 1 mm penetration and 2 mm rest bars. Every gate line passes:

```
PASS  builds       the last rebuild landed
PASS  finite       every number in the state is finite
PASS  camera       clip 1920x1080, fov 60 deg; clip 1920x1080
PASS  objects      all of keyboard, metal_plate, back_cover, screwdriver, bit_tray, cover_screw_1, cover_screw_2, cover_screw_3, cover_screw_4, cover_screw_5, removed_screw_01, removed_screw_02, removed_screw_03, removed_screw_04, removed_screw_05, removed_screw_06, removed_screw_07, removed_screw_08, removed_screw_09, removed_screw_10, removed_screw_11, removed_screw_12, phone_lower, phone_upper, pink_packet, red_lighter, takeaway_cup, carry_bag, tea_cup, tea are in the scene
PASS  penetration  worst overlap 0.36 mm between cover_screw_5 and back_cover (bar 1 mm)
PASS  rest         nothing moved more than 0.94 mm in 100 steps (bar 2 mm)
PASS  finite_after still finite after 100 steps
```

- `run/task_initial_checks.json` measures all seven success conditions false at the built start. Settled cover/base separation was 18.706 mm, below the 160 mm success threshold. Object names and the exact task JSON field sets were validated. This is the live Newton gate; no Isaac Sim run was performed here.

## Assumptions

No absolute measurement was supplied. A standard full-size keyboard width was chosen and the camera/other sizes fitted around it; depth and room scale remain assumptions.

| Item | Assumed size / interpretation |
| --- | --- |
| Keyboard cover | 448 x 150 mm; nominal 3 mm skin with raised rim; 220 g |
| Key bed / silver plate | About 445 x 146 mm / 430 x 134 x 2.4 mm; 660 g / 180 g |
| Fasteners | Five remaining and twelve already removed; 4.5 mm heads, 1 g each; counts obscured by hands |
| Table | 900 mm diameter, 750 mm high; origin at world (0, 0, 0.75) |
| Bit tray / screwdriver | About 57 x 154 mm / 134 mm long, 9 mm handle diameter |
| Drinks | Takeaway cup about 86 mm across its lid and 112 mm high; clear cup about 74 mm across its rim and 82 mm high; nominal tea seed cylinder 36 mm diameter x 18 mm high |
| Room props | Red pocket item treated as a lighter; pink packet as a rigid closed box; plant treated as one unhandled rigid fixture |

Camera `clip` is 1920 x 1080, vertical FOV 60 degrees, eye (0.035, -0.340, 1.080), look-at (0.025, 0.025, 0.750), up (0.08, 0, 1), in world metres. The robot base is at work-surface (0, -0.46, 0), yaw +90 degrees. Masses, friction 0.8 and unobserved internal construction are estimates. Phase times and screw count are approximate.

Only **`assets/poster_blue.png`** and **`assets/poster_white.png`** come from the reference: rectified crops of each poster's own printed surface in `ref/t060.76.jpg`, trimmed to exclude the table and phone. Blue source corners were (869,27), (1298,30), (1214,286), (866,318), then a print-only trim; white corners were (1325,1), (1535,0), (1394,277), (1240,274), likewise trimmed. The final crops were viewed. `assets/oak_planks.png` is procedural, and the keyboard/drink labels are authored graphics. No whole-frame projection, hand image, cast-shadow crop or reflection crop is used.

## Gate result (runner)

Attempts: build, repair, fresh; kept attempt 2 (fresh).

- 0 build: local -- 6 of 46 bodies and 0 of 1 deformables failed
- 1 repair: local -- 4 of 46 bodies and 0 of 1 deformables failed
- 2 fresh: local -- the grain heap failed its check

## Hand fix

**What failed.** The Isaac grain check: all of the tea heap fell through (`fraction_fell_through` 1.0, 3.8 % of grains thrown). I reproduced this locally (`run/gc.sh`: the same `rss_isaac_export --settle 100` and `grain_check.py`). The grain check moves only the grains. Every rigid body is a collider at its exported pose, and the 120 g tea cup is a *dynamic* collider. The tea weighs 25 g. With the cup unsupported, Newton's implicit MPM treats it as a light, compliant collider, so the tea sinks steadily through the cup's 8 mm floor box. It ends on the static tabletop about 1 cm below where it started, which counts as "fell through". Diagnostics run in Isaac's Newton on the exported stage:

- treating the cup as kinematic, or 100x heavier, holds the tea;
- 2.5x and 5x heavier still sink 100 %;
- 10x heavier sinks 7 mm;
- a thicker floor does not help.

A mass change was therefore no fix: no plausible cup mass passes, and the cup must stay a free body.

**What I changed (dressing.py, `tea_cup` and `tea` only).**
- The cup's floor box is now visual only (`collision=False`). The four hidden wall boxes reach down to the cup's foot (half-height 35 → 39 mm, centre 39 → 35 mm). Four hidden 45° corner walls were added, so the hidden inside is an octagon (apothem 23.5 mm) that stays inside the round glass. The tea now rests on the static tabletop, enclosed by the cup's walls. In Isaac and RSS the cup stands on its wall boxes, at the same pose, footprint and look as before. The glass bottom disc is thinner (2 → 1 mm, centre −3 → −3.5 mm) so it does not cover the tea.
- Tea: built as a cylinder 46 mm across and 4.5 mm high, on the tabletop (`at` z −0.7 mm, so the bottom particles sit on the table). Before, it was 36 mm x 18 mm, 2.6 mm above the floor box. `settle_frames` 0 → 60, which changed nothing measurable.
  - The 18 mm column compresses by about 30 % under gravity in the implicit-MPM honey material (the delivered report already notes it compressed to a thin layer). On the tabletop it drifted 3.2–4.2 mm in 200 steps; this flatter layer drifts 1.5 mm.
  - The tea's volume is smaller (about 7 ml as built). Liquid level was already declared not faithful and is not evaluated.
- Nothing removed, nothing softened, no joins or mechanisms added (as the hand-fix brief requires), and no change to task.json.

**What I checked.**
- `./ctl check --steps 200` after a fresh reload: builds, finite, penetration (worst 0.36 mm, cover_screw_5/back_cover, unchanged), rest (max 1.50 mm: cover_screw_2; tea 1.48 mm) and finite_after all PASS.
- Local Isaac grain check of the same scene with a square 4.5 mm tea layer (before the octagon and cylinder edit), 2700 grains: 0 % fell through, 0 % thrown, centroid drift 0.1 mm, max grain motion 3 mm, ok.
- Local `isaac_check.py` on that export: ok, rigid_ok, deformables_ok. The worst drift is cover_screw_2 at 5.6 mm, the same as delivered.
- The final cylinder/octagon export result is under **Final local Isaac run** below.
- The linter (see ## Lint) and compares `run/cmp_001`–`cmp_004` (4 rounds). In the close-ups `run/snap_001.png` and `run/snap_002.png`, the square layer's corners showed outside the glass in the first, so the inside was made an octagon; in the second nothing shows.

## Lint

- `liquid` (WARN): kept. The tea is visible in the clip, and the hand fix keeps it. The cause of the warning, a cupped liquid sinking in the grain check, is fixed by resting the tea on the static tabletop inside the cup's walls; the grain check passes.
- `mech_missing` (WARN): not changed. This hand-fix session's brief says to add no join or mechanism unless the failing issue is about one, and the issue is the grain check. The snap and screw retrofit is reported correct separately.
- `floating` (INFO, back_cover 3.2 mm above metal_plate): as delivered. The cover's own plate is 0.2 mm above the metal plate, and rest passes (the cover moves under 1 mm). Not touched.

**Final local Isaac run** (cylinder tea in the octagonal cup, `run/isaac_out`): grain check ok (2247 grains, 0 % fell through, 0 % thrown, centroid drift 0.1 mm). isaac_check ok, rigid_ok and deformables_ok, with 0 bodies over the rest or pose tolerance and the worst drift 6.0 mm (screws, as delivered). The runner's own export and check run after this session and decide.
