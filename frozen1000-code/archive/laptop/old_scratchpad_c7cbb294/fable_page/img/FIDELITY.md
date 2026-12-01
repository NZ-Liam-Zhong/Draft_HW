# Fidelity -- egoinfinity__535f7809e01f43448f6ff90ecf687f8a

Judged on `ref/t000.00.jpg` against the `clip` camera, ten compare rounds (`run/cmp_002` ... `run/cmp_013`,
last: `run/cmp_013_beside.png`, `run/cmp_013_look.png`), and on the side view `run/snap_001.png`.

| object | scene.py names | present | count (video / scene) | shape matched | colour matched | notes |
|---|---|---|---|---|---|---|
| crumpled tissues | tissue_1, tissue_2, tissue_3, tissue_4 | Y | 4 / 4 | Y | Y | Each wad has its own footprint, lobes and height read off the first frame (about 10x9x4, 9x14x3, 6x5x4 and 10x5x4 cm) and lies where the clip's lies, to about 1 cm. Soft tetrahedral wads; the tiled renderer draws soft bodies plain white, which is the tissues' colour. Their surface is lumpy (7 mm lattice) where the real ones show sharp paper creases: see Known differences. |
| hand broom | broom | Y | 1 / 1 | Y | Y | White half-oval head, white handle with grey grip inlay and hanging hole, grey-blue bristle fan 105 mm long widening 62 -> 88 mm, drawn as 20 strips in two greys. Outline lies on the photo's on `cmp_003_look.png` and after. Bristles are one rigid fan. |
| dustpan | dustpan | Y | 1 / 1 | Y | Y | White pan 124 mm deep, 168 mm wide at the mouth, 140 mm at the rounded back, walls 10 mm at the mouth rising to 38 mm, grey rubber lip, flat handle 94 mm. Keyed against the photo: width 1.04x, height 1.04x, centre 2 px off (`cmp_005`). Back corners are 3-segment arcs, walls are vertical: the moulded flare and step are not there. |
| marble coffee table top | table | Y | 1 / 1 | Y | Y | Stadium outline 1.33 x 0.73 m, turned 3.5 deg to the camera as in the clip; black marble with cream veins, texture quilted from a bare patch of the clip's own first frame. Vein pattern is smaller in scale and repeats: see Known differences. |
| table base (ribbed, beige) | table_apron | Y | 1 / 1 | Y | Y | Ribbed since round 9: a darker beige core with a lighter rib every 10 mm round the whole stadium, directly under the top's edge, as the band of flutes the clip shows there (`cmp_013`). Only that band is in the clip's frame. It is 40 mm high and stands on the robot's bench; the real base runs on down to the floor (Known differences). |
| orange leather seat | sofa_seat, sofa_seat_left, sofa_seat_right | Y | 1 / 1 (in three sections, split at the two arm mounts) | Y | Y | Since round 9 each section is a mesh with the rounded leather edge (35 mm radius) toward the table, its top 15 mm under the table top and its edge 5 mm from the table's, so it lies under the table edge as in the clip (`cmp_013`). The part in frame is the middle section between the two arms. Split at the arm mounts of `yam_bimanual` so nothing interpenetrates (Known differences). |
| wooden floor | floor | Y | 1 / 1 | Y | Y | Flat slab in the floor's light wood colour, no plank lines. |
| dark brown box on the floor beyond the table (top edge of frame) | dark_box | Y | 1 / 1 | Y | Y | Only its lower edge is in frame; a plain dark brown box at the same place in the image (`cmp_011`). The white cable lying on it is not built. |
| wooden cabinet corner (top right corner of frame) | wood_cabinet | Y | 1 / 1 | Y | Y | Only a corner is in frame; a plain wood-coloured block at the same place in the image. The white surface above it is not built. |

## Known differences

- **Tissues**: lumpy "cauliflower" wads, not thin crumpled sheets with creases; they are volumes that squash and
  spring back, they do not unfold. tissue_2 (the long near one) still lies about 5 mm left of the clip's: nearer, it would
  start touching tissue_3.
- **Marble**: veins come from one bare 11 x 24 cm patch of the first frame, quilted; the real slab has large
  veins that never repeat. No gloss: the real top mirrors the window and a lamp, the render's is matt.
- **Dustpan**: vertical faceted walls (a rounder 12-segment back was tried in round 5 and dropped: it crept
  1.14 mm in 300 steps where this one moves 0.36 mm), no moulded step or flare, handle a flat bar without the hanging hole's rim.
- **Broom**: bristles are a rigid fan of flat strips; no individual fibres, no bending.
- **Table**: a 20 mm top on a 40 mm ribbed base standing on the bench (top 0.81 m above the floor), not a coffee table
  about 0.45 m high with a ribbed base. The base is flush with the top's edge (the real one is set in a little). A narrow dark strip of the bench
  still shows between the base and the sofa.
- **Sofa**: three sections with gaps where the robot's arm mounts stand (the real seat is one piece); rounded
  edge but flat-shaded, no leather sheen or highlights.
- **Robot**: `yam_bimanual`'s two arms stand at the near table edge (the clip has a person's hands; the body
  is not built by rule) and show in the bottom corners of the render.
- **Room**: beyond the table only the floor, a dark box and a cabinet corner are built, as plain blocks; this
  scene's floor lies about 0.36 m lower under the camera than the real one (taking the real table as 0.45 m high), so they stand farther off and larger to
  fall on the clip's pixels. The white cable on the box and the white surface above the cabinet are missing.
- **Light**: the clip is lit by a window to the upper right with warm lamp reflections; the render is evenly
  lit, with no reflections and softer shadows.
