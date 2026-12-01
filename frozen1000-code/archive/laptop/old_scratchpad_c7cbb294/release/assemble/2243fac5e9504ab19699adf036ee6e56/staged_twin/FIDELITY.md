# Fidelity — egoinfinity 2243fac5 clip bagging

Compare rounds: run/cmp_001 ... cmp_005 (latest cmp_005_beside.png).

| object | scene.py names | present | count (video / scene) | shape matched | colour matched | notes |
|---|---|---|---|---|---|---|
| bag_1 | bag_1 | Y | 1 / 1 | Y | Y | rss.bag open pouch 0.10 x 0.07, clear film (renders grey); on the mat instead of in the hands |
| bag_2 | bag_2 | Y | 1 / 1 | Y | Y | on top of empty_bag_pile |
| bag_3 | bag_3 | Y | 1 / 1 | Y | Y | on top of empty_bag_pile beside bag_2 (not on bag_2: see Known differences) |
| clip_batch_1 | clip_batch_1_0 ... clip_batch_1_7 | Y | ~handfuls / 8 | Y | Y | flat 12 x 4.4 x 2 mm rigid clips, pink/purple/blue/orange/yellow |
| clip_batch_2 | clip_batch_2_0 ... clip_batch_2_7 | Y | ~handfuls / 8 | Y | Y | as above |
| clip_batch_3 | clip_batch_3_0 ... clip_batch_3_7 | Y | ~handfuls / 8 | Y | Y | as above |
| clip_pile | clip_pile_00 ... clip_pile_182 (+ the batches) | Y | hundreds / 207 | Y | Y | one non-touching layer; the clip's pile is heaped and denser (see below) |
| empty_bag_pile | empty_bag_pile, empty_bag_pile_1 ... _5, bag_2, bag_3, empty_bag_4, empty_bag_5 | Y | ~8-10 bags / 10 | Y | Y | stack: 6 static clear film sheets (1.5 mm each, fanned) with bag_2 and bag_3 on top, 2 loose bags beside |
| white_bin | white_bin, white_bin_* | Y | 1 / 1 | Y | Y | static open white box 0.26 x 0.36 x 0.10 |
| packed_bags_in_bin | packed_bags_in_bin_0 ... _7 | Y | many / 8 | Y | Y | translucent pink slabs in rows, front-left slot open |
| table_mat | table_mat | Y | 1 / 1 | Y | Y | floral texture cropped from the mat itself |
| work_table | work_table (+ bench_075 top) | Y | 1 / 1 | Y | Y | red trim on the near edge |
| cardboard_box_sheet | cardboard_box_sheet | Y | 1 / 1 | Y | Y | flat brown slab, no print |
| white_cable | white_cable_0 ... _11 | Y | 1 / 1 | Y | Y | static chain of thin slabs along the left |
| left_foam_wall | left_foam_wall | Y | 1 / 1 | Y | Y | grey slab, no diamond tread |
| right_foam_wall | right_foam_wall | Y | 1 / 1 | Y | Y | grey slab |
| back_wall | back_wall | Y | 1 / 1 | Y | Y | light blue |
| floor | floor | Y | 1 / 1 | Y | Y | grey |

## Known differences

- The clip pile is a single layer of 207 clips; the video shows a heaped pile of hundreds (touching light bodies in a heap
  are what the Isaac export caps and drifts).
- Bags render grey/white (soft bodies in the renderer); their material is clear film.
- Foam walls have no diamond tread; cardboard has no print; packed bags are slabs, not bags.
- empty_bag_pile: the lower bags of the stack are static clear film sheets (never touched in the clip), because SuperDex
  bag shells do not collide with each other (a bag built above another fell into it); bag_2 and bag_3 lie on the stack
  side by side, not one on the other.
- bag_1 is on the mat (the hands holding it are not built).
