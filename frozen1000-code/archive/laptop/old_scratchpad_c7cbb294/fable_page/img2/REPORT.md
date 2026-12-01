# egoinfinity__535f7809e01f43448f6ff90ecf687f8a — sweep four crumpled tissues into a dustpan

Clip `ref/clip.mp4` (15 s, phone held above a marble coffee table, true camera in `ref/camera.json`): a hand broom,
four crumpled tissues and a dustpan lie on the table; the left hand sweeps the tissues into the pan with the broom
and lays the broom back down. This folder holds the scene of the clip's first frame, standing still, with the robot
beside it. There is no routine and no take (batch rule: the whole time goes into the scene).

**Where it started.** `scene.py`, `layout.py`, `make_assets.py`, `assets/` and three scratch scripts in `run/` were
copied at the start from the earlier session's folder for this same clip
(`../egoinfinity__535f7809e01f43448f6ff90ecf687f8a__claude.fable1`, read only, not edited). That build passed the
gate, the linter and the Isaac check as copied. Changed here: the four tissues (new meshes, traced from the frame),
the marble (now procedural, no photo pixels), the broom's handle, the dustpan's round back, its colliders and its place (12 mm back),
`task.json`, `FIDELITY.md` and this report.

**State delivered.** The scene builds (last physics change built 07:46; last rebuild 07:48 after a comment in `layout.py`; no error). Gate, every thing named
(`run/check_final.txt`): penetration 0.00 mm, rest 0.64 mm in 100 steps (0.39 mm on the run before), finite — all PASS. Linter: no findings.
Isaac check: PASS (last run started 07:47, after the last physics change). Ten compare rounds (`cmp_002` … `cmp_011`). The success checks in `task.json` are
false as built (no tissue is in the pan).

## What still differs from the reference

- **Marble.** Black with cream branching veins of about the clip's width and spacing, but generated: no vein is where
  the clip has it. The clip's top is polished (a window's blue-grey sheen over the right half, a lamp glint at lower
  left); the scene's is matt.
- **Light.** Even studio light and the tiled renderer's flat shading; the clip has warm daylight from the upper
  right and soft shadows under the tissues and the pan.
- **Tissues.** Soft tetrahedral wads with each tissue's own footprint and a creased top; the paper's fine sharp folds
  are 6 mm facets. They squeeze and spring back rather than keeping a crease as paper does. `tissue_1` starts
  4.5 mm clear of the bristle tips it touches in the clip.
- **Broom.** Bristles are one rigid fan with 20 drawn strips; they do not bend. The grip inlay is a flat grey oval.
- **Dustpan 12 mm from its place**, back along its handle (17 px in the frame), so that its lip is 20 mm clear of
  `tissue_1` and `tissue_4`; in the clip both touch the lip. See the next section.
- **Dustpan.** Plain white inside (the clip's has a faint warm stain); drawn back corner (9 segments) and its
  collider (3 segments) differ by up to about 1.5 mm.
- **Background.** Sofa seat is three flat-topped blocks with two gaps (the robot's arm mounts), not one bulging
  leather cushion; floor without planks; the dark box and the cabinet corner are plain blocks of guessed size.
- **Robot.** `yam_bimanual` at the cell's default mount; its dark arms show in the bottom corners of the render and
  are not in the clip. The person is not built (brief).
- **Motion.** None: no routine was written, so nothing of the clip's 1.8–15 s is reproduced.

## Shortcuts and departures from the reference

- No routine, no take, no robot motion (batch rule). No pose is written onto anything, no weld, latch or spring; the
  scene has no mechanisms (no joints, snaps or screws).
- The table stands on the cell's bench: its top is 60 mm above the work surface (world z 0.81 m), not at a coffee
  table's height above the floor. The floor slab, the sofa and the far furniture are placed relative to that top so
  the camera sees them as the clip does.
- The sofa seat is split in three so the two arm mounts overlap nothing.
- `tissue_1` moved 4.5 mm (3.5 mm in x, −2.8 mm in y) away from the bristles so nothing touches at the start.
- **The dustpan was moved 12 mm away from the tissues** (back along its handle; `layout.py`). Found at 07:39, late:
  with the lip 8 mm from `tissue_1` and `tissue_4`, as traced, the soft bodies pressed on the lip although the
  gate read 0.00 mm overlap; the pan rocked in pitch (up to 1.6°) and walked 3.3 mm in 250 steps, and the gate's
  rest line read anything from 0.46 to 1.52 mm in 100 steps. Lifting the lip's collider off the table did not
  help (tried, undone). At 20 mm the pan creeps 0.9 mm in 250 steps and the gate reads 0.39 mm. Its mass,
  friction and colliders are unchanged; nothing was softened or fixed.
- Nothing was removed, nothing free was made static, fixed or kinematic, and no material was softened to pass a
  check. Free: `dustpan`, `broom`, `tissue_1..4`. Static: `table`, `table_apron`, the three `sofa_seat*`, `floor`,
  `dark_box`, `wood_cabinet` (furniture and room).

## Readings judged

- **Pictures** (all opened): `run/cmp_002_beside.png` (starting point), `cmp_003` (creased lump wads — broke into
  separate-looking balls, dropped), `cmp_004` (procedural marble), `cmp_005` (tissues traced from the frame),
  `cmp_006` (tissue_1 moved off the bristles; marble too dense), `cmp_007` (marble too sparse; new broom handle),
  `cmp_008_look.png` (marble accepted; broom and pan outlines on the photo's), `cmp_009_beside.png` (round pan
  back), `cmp_010_beside.png` / `cmp_010_look.png` (pan at the clip's place), `cmp_011_beside.png` (final state: pan 12 mm
  back; its look sheet was not opened, the only change being the pan's place). Also `run/tissue_zoom.png`, `run/trace_grid.png`
  (the traced outlines), `run/pan_zoom.png` (the pan's grey lip in the clip).
- **Key**: dustpan on `cmp_011` (final): width 1.04x, height 1.01x, centre 17 px right and 3 px low (the 12 mm move),
  IoU 0.59; on `cmp_010`, at the clip's place: centre 2 px right and 1 px high, IoU 0.61. The photo's
  key splits the pan at the shadow inside it, which costs overlap; the outer outlines agree. The broom's colour key
  finds only a fragment (IoU 0.17 on `cmp_008`) and measures nothing; the broom was judged by eye on the look sheet.
- **Gate** (`./ctl check --camera clip --steps 100`, all 15 things named, 07:50, `run/check_final.txt`):
  builds PASS; finite PASS; camera PASS (960x720, the clip 1920x1440, same aspect); objects PASS;
  penetration PASS, worst overlap 0.00 mm (bar 1 mm); rest PASS, 0.64 mm in 100 steps (0.39 mm at 07:47 on the same physics: the reading varies from run to run) (bar 2 mm; `floor`,
  `dark_box`, `wood_cabinet` are slabs with no position to read); finite_after PASS.
- **Rest, per thing** (07:47 run): dustpan 0.39 mm, `tissue_2` 0.07 mm, broom 0.02 mm, everything else
  0.0 mm in 100 steps. Traced over 250 steps with `./ctl eval`, the dustpan creeps 0.9 mm (about 0.36 mm per 100
  steps, steadily, mostly toward its handle) with a pitch wobble of about 0.2°: it is under the bar but not
  perfectly still, and the cause of the remaining creep was not found in the time.
- **Start clearances** (`run/clear.py`): `tissue_1` 4.5 mm from the bristle fan and 20.4 mm from the pan's lip;
  `tissue_2` 9.6 mm from the broom head; `tissue_4` 20.8 mm from the pan's lip; tissue to tissue at least 8.0 mm
  (`tissue_3`–`tissue_4`).
- **Task checks at the start** (measured with `./ctl eval` on the delivered scene, 07:50): share of each tissue's nodes
  inside the pan 0.0 for all four, so the four containment checks are false as built (`holds_at_start: false`);
  broom 0.000 m above the table top, at rest, 0.31 m from the pan; pan tilt 0.001 rad — those four checks hold at
  the start by design and say so (`holds_at_start: true`).

## Assumptions

- **Camera** 0.44 m above the table top; pose and lens from `ref/camera.json` (ARKit), looking 52° below level.
  The clip gives no absolute scale check other than ARKit's; sizes below rest on it.
- **Table** 1.33 x 0.73 m stadium, turned 3.5°: the near edge and both ends are in frame, the far edge is
  extrapolated. Its height above the floor is not used (it stands on the bench).
- **Dustpan** pan 124 mm long, 168 mm wide at the open front and 140 mm at the back, walls 10→38 mm, 4 mm thick, 45 mm back corners,
  handle and a 16 mm grey lip; **broom** 0.30 m long overall. Read off the first frame on the table plane; heights
  judged from the oblique view.
- **Masses** (not in the clip): dustpan 0.090 kg, broom 0.070 kg, typical for small polypropylene ones.
- **Tissue heights** 2.6–4.0 cm (peak of each wad), judged from the oblique view; footprints are measured.
- **Robot** at the cell's default mount, table's near edge about 0.2 m in front of it, so the work area (0.27–0.42 m
  out, ±0.17 m across) is inside both arms' reach. Reach was not tested with a motion.
- **`dark_box`, `wood_cabinet`, floor extent**: only slivers are in frame; sizes and depths guessed.
- **Task**: "into the dustpan" is taken as at least 70 % of a tissue's nodes inside the pan's walls for 1 s; "back on
  the table" as the broom within 3 cm of the top, still and released. Where the broom is laid is not checked.

## Materials chosen and why

- **Tissues**: soft tetrahedral bodies, `SoftMaterialSpec(young=1.5e4, poisson=0.25, density=20.0, friction=0.5,
  stiffness_damping=8.0e-3)`. A crumpled tissue is a light, springy, mostly-air wad that a broom pushes as one piece
  and that deforms against the pan's lip: a soft body does that; a sheet of paper crumpled into this shape could not
  be built and settled in the time. 15 kPa is very soft foam (a wad gives under a finger), density 20 kg/m³ gives
  0.6–3 g per wad (a real tissue is about 1–2 g), friction 0.5 for paper on stone/plastic. Values unchanged from the
  starting point; not tuned to pass a check.
- **Dustpan, broom**: rigid free bodies with compound convex colliders (pan: floor, wall segments, handle, lip; broom:
  bristle fan, head, handle), friction 0.6 (plastic on polished stone, rubber lip). Bristles rigid: bending bristles
  would need a bundle of rods and was out of reach in the time.
- **Table, apron, sofa, room**: static rigid (furniture), friction 0.5–0.6.

## Textures from stills

None. `assets/marble.png` is generated by `make_assets.py` (random-walk veins on black); no pixel of the clip is in
it. (The starting point's quilted patch cut from the frame is kept only as `run/marble_quilt.png` and is not used.)
All colours were picked by eye from `ref/t000.00.jpg`. The tissues' outlines traced on the first frame are geometry
(mesh footprints), not texture.

## Isaac check

`~/rss/runner/isaac_try_c.sh`: **PASS** — `ISAAC CHECK: PASS | tolerance: strict | finite: True | USD validation:
True`. Run six times, PASS each time: on the starting point; after the tissues/marble/broom changes; after the
dustpan's collider change (started 07:29); twice on that state with the pan at the clip's place (07:33, 07:37);
and last on the delivered physics, after the pan's 12 mm move (started 07:47:28, read 07:48:53). The only edit
after that start is a comment in `layout.py` (the scene rebuilt and the gate was run again; no physics change).

## Lint

`~/rss/runner/lint_scene.sh`, last run 07:47 after the last physics change (the pan's move): `0 error(s), 0 warning(s), 0 note(s)` —
no findings. Nothing to explain.

## Page restarts

None.
