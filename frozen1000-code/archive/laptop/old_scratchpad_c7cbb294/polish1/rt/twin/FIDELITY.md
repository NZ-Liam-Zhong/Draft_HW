# Fidelity -- egoinfinity__a49865cb4f894fdca772d8a26ce6c9ba

Judged on run/cmp_001 ... cmp_008_beside.png (last: cmp_008) (clip camera vs ref/t000.00.jpg).

| object | scene.py names | present | count (video / scene) | shape matched | colour matched | notes |
|---|---|---|---|---|---|---|
| tissue_1 (crumpled white tissue) | tissue_1 | Y | 1 / 1 | Y | Y | soft tet wad with a lumpy crumpled surface, twisted two-lump shape ~12.7 x 8.7 x 2.1 cm (wide crumpled lump + twisted neck + small lump) as in the clip; colour set white in scene.py (tiled renderer draws soft bodies white anyway) |
| dustpan_1 (white mini dustpan, grey lip) | dustpan_1 | Y | 1 / 1 | Y | Y | open pan tapering toward a rounded back, side walls sloping up to the back, handle, grey rubber front lip; keyed IoU 0.71, 1.10x photo size (its 36 mm rim is nearer the camera) |
| broom_1 (white hand broom, grey bristles) | broom_1 | Y | 1 / 1 | Y | Y | flat-lying handle with grey grip insert and hanging-hole mark, half-elliptic head, fanned light-grey bristles (rigid per brief) |
| table_1 (black marble with white veining) | table_1 | Y | 1 / 1 | Y | Y | 20 mm top with rounded corners, marble texture cropped from the first frame (bare patch), tiled mirrored |
| orange chair beside the table | chair_seat | Y | 1 / 1 | Y | Y | orange slab along the table's left rim |

## Known differences
- Table outline is a rounded rectangle, not the true oval; mirrored tiling makes the veining repeat; no gloss,
  reflections or ceiling-light highlights; the bench shows past the table edge where the clip shows a wooden floor.
- Dustpan walls are flat facets (the real walls curve smoothly and the floor has a moulded step).
- Broom bristles are one rigid fan (no bending); the handle hole is a dark patch, not a through-hole.
- Beige fabric in the clip's top-left corner (the wearer's clothing / a cushion edge) is not built.
- Light is the renderer's house room, not the clip's warm spotlights.
