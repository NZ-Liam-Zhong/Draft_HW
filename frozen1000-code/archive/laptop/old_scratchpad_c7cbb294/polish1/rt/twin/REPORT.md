# egoinfinity__a49865cb4f894fdca772d8a26ce6c9ba -- sweep a crumpled tissue into a dustpan

Built fresh (cross-machine rebuild). Scene: `scene.py`; meshes from `make_assets.py` into `assets/`.
Objects: `tissue_1` (crumpled tissue, **soft body**), `dustpan_1` (rigid, free), `broom_1` (rigid, free),
`table_1` (black marble top, static), `chair_seat` (orange chair beside the table, static background),
`yam_bimanual` (starter robot at its default mount on the bench's -x edge, facing the table).

Materials and why:
- `tissue_1`: crumpled paper tissue -> SuperDex soft tetrahedral body (`rss.SoftSpec` with a generated tet mesh,
  `assets/tissue.npz`, 480 nodes, edges 3.7-13 mm, Kuhn-split hex lattice with a lumpy implicit surface and
  ~1 mm jitter). Shape is the clip's twisted wad: a wide flattish lump (~6.4 x 5.4 x 2 cm) joined by a twisted neck
  to a smaller lump (~4.4 x 3 cm), ~12.7 x 8.7 x 2.1 cm overall as built (read off its nodes after the settle). Material young 1.5e4 Pa, density 25 kg/m3 (~1.5 g
  in the wad's ~60 cm3), friction 0.5: a light, very soft lump that keeps its crumpled shape and slides when pushed.
  A wad rather than a flat `rss.paper`/`rss.sheet`: the brief requires the crumpled lump, and a cloth sheet
  pre-crumpled into a self-touching wad would start in self-contact (the Isaac 1 mm soft spacing lesson).
- `dustpan_1`: rigid hard plastic, free body, 85 g, compound collider (a 4-corner floor, nine wall segments
  around the rounded back rising from 8 mm at the front to 36 mm at the back, the handle and the grey front lip,
  each its own convex hull) so the pan is an open receptacle the tissue can go into. Pan 13.8 x 14.4 cm (front)
  / 11.6 cm (back), handle 8.5 cm.
- `broom_1`: rigid, free, 65 g, compound collider (bristle fan, half-elliptic head, handle). The bristles are
  rigid per the brief's list (b) (`broom_1_bristles` is "rigid in reality" for this batch); colour light grey.
- `table_1`: static textured top, 20 mm thick, rounded-corner outline (the real top is an oval).

## What still differs from the reference
- Table outline: rounded rectangle, not the true oval; the bench (grey) shows past its edge where the clip shows
  the wooden floor; no glossy reflections or ceiling-light highlights (renderer).
- Dustpan: flat-faced wall segments (rounded back built as 9 facets); the real one has smoothly curved walls and
  a moulded step across the floor; it keys at 1.10x the photo's size (IoU 0.71) because its rim stands nearer the
  camera than the 15 cm scale reference. Broom: no hanging hole through the handle (a dark patch stands for it); bristles a solid
  fan, rigid (do not bend).
- Tissue: on the tiled renderer every soft body is drawn plain white (its colour is set white in scene.py anyway).
- Light: house room light, not the clip's warm overhead spots.

## Shortcuts and departures from the reference
- None of the contact-rule kind: no routine is built (batch rule), nothing is scripted, welded or kinematic.
- Scale is assumed: the clip has no depth files here; the phone's K (f = 1369.3 px at 1440x1920) plus an assumed
  15 cm wide mini-dustpan pan give 0.357 mm/px and a camera 0.49 m above the table, looking straight down.
- The scene is shifted +8 cm in x relative to the bench centre so the table reaches the robot's edge.

## Readings judged
- `./ctl check --camera clip --steps 100 --object dustpan_1 --object broom_1 --object tissue_1 --object yam_bimanual
  --object table_1`: all PASS (penetration 0.00 mm, rest 0.14 mm). At 200 steps rest 0.62 mm and at 400 steps
  0.22 mm (the dustpan's contact jitter, not a creep). The tissue's nodes move 4e-9 m over 1 s at rest; its lowest
  node sits 0.9 mm above the table (SuperDex contact padding). The camera line prints "fov 45 deg" although the camera is given the
  clip's fx = fy = 684.65 px at 720x960 (70 deg vertical); the pair confirms the field of view matches.
- Lint (`~/rss/runner/lint_scene.sh`): 0 errors, 0 warnings.
- Isaac check: NOT RUN -- `~/rss/runner/isaac_try_c.sh` does not exist on this machine (service unavailable).
- Compare rounds: run/cmp_001 ... cmp_008_beside.png / _look.png (8 rounds; the last, cmp_008, is the one judged).
  Side view: run/snap_001.png (everything rests on the table top; the robot stands clear at the near edge).
- Textures from the stills: `assets/marble.png` = bare marble crop of ref/t000.00.jpg, pixels (150,420)-(470,740)
  (left of the dustpan, no object, shadow or highlight), mirrored 2x2 for seamless tiling on the table top only.

## Lint
`~/rss/runner/lint_scene.sh` after the last physics change: 0 errors, 0 warnings, 0 notes.

## Assumptions
- broom_1's bristles are rigid because the brief's list (b) says so; the dataset note calls them flexible.
- The tissue is a soft volumetric wad, not a cloth sheet: it has to start crumpled, and a self-touching cloth
  wad would start inside itself.
- No objects were left out or removed. The beige fabric in the top-left corner (the wearer's clothes) is not built.
