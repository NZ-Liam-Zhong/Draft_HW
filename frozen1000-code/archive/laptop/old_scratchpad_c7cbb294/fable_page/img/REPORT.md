# egoinfinity__535f7809e01f43448f6ff90ecf687f8a -- sweep four crumpled tissues into a dustpan

Scene only (batch rule: no routine, no take). `scene.py` builds; the gate passes with every free thing named;
lint is clean. Per-object fidelity is in `FIDELITY.md`.

## What still differs from the reference

- **Things.** Tissues are lumpy soft wads, not creased paper sheets. The dustpan has vertical faceted walls
  (no moulded flare or step). The broom's bristles are a rigid fan of strips. The marble's veins are a quilt
  of one small bare patch of the first frame, so they are smaller and repeat; the top is matt, not glossy.
- **Background.** The table is a 20 mm top on a 40 mm ribbed beige base standing on the robot's bench (top 0.81 m
  above the floor), not a floor-standing coffee table with a ribbed base; the bench's dark edge shows between
  the table and the sofa. The sofa is three orange cushions with a rounded edge, split at the arm mounts. The floor is a plain wood-coloured slab; beyond
  the table only a dark box and a cabinet corner stand, as plain blocks. `yam_bimanual`'s arms show in the bottom corners where the clip has a person.
- **Light.** Even light; no window reflection, no lamp highlight, softer shadows than the clip.
- **Motion.** None was attempted (no routine by rule). The clip's sweep (left hand sweeps, right hand
  steadies the pan) is written down in `task.json` only.

## Shortcuts and departures from the reference

- No routine, nothing scripted, welded, kinematic or attached. Every handled thing is a free body: `dustpan`,
  `broom` (rigid), `tissue_1..4` (soft). Nothing was removed or made static to pass a check.
- The broom's bristles are rigid (one convex fan collider 12 mm thick): they push like a blade and do not bend.
- The dustpan's wall colliders stand on the table and its floor is 4 mm thick with a 5 mm lip wedge (real: about
  2 mm plastic): a 3 mm plate lying on the table crept 3.7 mm in 300 steps; as built it moves 0.36 mm.
- The table stands on the bench instead of the floor so the robot at its default mount can reach the work
  area; the sofa is split into three cushions so the arm mounts stand between them (no interpenetration).

## Materials chosen and why

- `tissue_1..4`: SuperDex soft bodies (`rss.SoftSpec`, `SoftMaterialSpec(young=1.5e4, poisson=0.25,
  density=20, friction=0.5, stiffness_damping=8e-3)`), 263-771 nodes each. A crumpled tissue is a light springy
  wad that a broom pushes and that squashes against the pan wall: soft volume fits that better than a rigid
  lump, and a cloth sheet would not hold a crumpled shape. Density 20 kg/m3 gives 1-3 g per wad.
- `dustpan` (0.090 kg), `broom` (0.070 kg): rigid free bodies, friction 0.6 (hard plastic on stone), each with
  convex collider parts (pan: floor, 9 wall segments, handle, lip; broom: bristles, head, handle).
- `table`, `table_apron` (ribbed visual, plain prism collider), `sofa_seat*`: static meshes. `floor`,
  `dark_box`, `wood_cabinet`: static slabs.

## Textures from stills

- `assets/marble.png` only: a bare patch of the table top from `ref/t000.00.jpg` (the marble beyond the
  broom, pixels u 765-1208, v 147-307), rectified to the table plane with the clip's camera and quilted
  into a 0.96 m tile. It is the table's own surface: no object, hand or shadow is in it, and the rows carrying
  a lamp's reflection were cut out (round 5). Nothing else is textured; all other colours are flat materials.

## Readings judged

- Gate, after the last edit: `./ctl check --camera clip --steps 100` naming dustpan, broom, tissue_1 ...
  tissue_4, table, table_apron, yam_bimanual, sofa_seat, sofa_seat_left, sofa_seat_right, floor, dark_box,
  wood_cabinet: builds PASS, finite PASS, camera PASS, objects PASS, penetration PASS (0.00 mm),
  rest PASS (0.54 mm in 100 steps, all of it the dustpan; the same pan read 0.24 mm in 100 and 0.36 mm in
  300 steps two builds earlier, so the reading varies run to run and stays under the 2 mm bar), finite_after PASS. (`run/check.json`)
- Compare rounds against `ref/t000.00.jpg`: `cmp_002` (first build), `cmp_003` (table and pan yaw, sofa,
  bristle strips), `cmp_004` (pan size, lip, tissues moved), `cmp_005` (pan stands still, bigger tissue_1;
  dustpan keyed: w 1.04x, h 1.04x, centre 2 px, IoU 0.60), `cmp_006`/`cmp_007` (marble tile, rounder pan
  back), `cmp_008` (tissue_2 moved 10 mm toward the pan), `cmp_009`/`cmp_010` (dark box, cabinet corner, longer
  floor), `cmp_011` (stiller pan back), `cmp_012` (ribbed table base, sofa cushions with a rounded edge), `cmp_013`
  (final: sofa edge higher and up to the table). Judged last on `run/cmp_013_beside.png` and
  `run/cmp_013_look.png`; side view `run/snap_001.png`. Ten rounds in all.
- Round 5's rounder pan back (12 wall segments, 34 mm high) crept 1.14 mm in 300 steps (still a PASS at
  0.42-0.71 mm per 100), so the 9-segment pan of round 4 was put back: 0.36 mm in 300 steps.
- Start clearances (`run/clear.py`): nearest tissue to the bristles 3.8 mm, to the pan 5.3 mm, tissue to
  tissue 5.1 mm: nothing starts in contact with anything but the table.
- Isaac check: **not run**. `~/rss/runner/isaac_try_c.sh` does not exist on this machine (looked again at
  06:47 after the last change), so there is no result either way.

## Assumptions

- Scale: the camera is 0.44 m above the table top, from the clip's ARKit poses (`run/scale.py`; a plane
  search gave 0.42-0.46 m). Every size and place was read off the first frame through that camera; a 5 %
  error in the height is a 5 % error in every size.
- Table 1.33 x 0.73 m: only the near half is in frame; the far end is extrapolated as a symmetric stadium.
- Table height and base: not measurable from this view; the top is put 60 mm above the bench.
- Masses (pan 90 g, broom 70 g, tissues 1-3 g) and frictions are typical values, not measured.
- Tissue heights (3-4.5 cm) are judged from shading and overlap, not measured.
- The robot stays at the starter's default mount (arms at the near table edge, y = +-0.31 m); the tissues,
  the pan and the broom lie 0.1-0.3 m in front of the arm bases, between them.
- `dark_box`, `wood_cabinet`: what they are is a guess from a sliver at the frame's edge; their size and
  distance follow from this scene's lower floor, not from the room.
- `task.json`: the four containment checks are false as built; the broom/dustpan resting checks state the
  end condition and hold at the start (marked `holds_at_start: true`).

## Lint

`~/rss/runner/lint_scene.sh`, run after each group and once more after the last edit: 0 errors, 0 warnings,
0 notes ("no findings").

## Page restarts

None.
