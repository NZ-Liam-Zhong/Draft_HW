# egoinfinity__2243fac5e9504ab19699adf036ee6e56 — clip bagging twin (benchmark eval_4, rebuilt)

Built fresh as an RSS twin (benchmark rebuild, user-approved 2026-11-13). No robot routine (batch rule): scene + task only.
Work-surface frame of `bench_075`: origin at the bench-top centre (world 0.6, 0, 0.75), robot `yam_bimanual` (starter
placement) at -x facing +x, +y = the clip's left. Camera `ego` is in world coordinates.

## What still differs from the reference

- **Clips**: the clip's "clips" are tiny elastic loops/clips; each is a free rigid flat box 12 x 4.4 x 2 mm, 0.15 g, six
  colours. The pile is ONE layer of 207 free clips (pitch 14.5 mm, no two touching) in an ellipse 0.25 x 0.22 m; the clip
  shows a denser, heaped pile of hundreds. A heap of touching light bodies is what the Isaac export caps and what
  drifts, so it is a single non-touching layer. Batches: `clip_batch_k_0..7` (8 clips each), scattered among
  `clip_pile_00..`.
- **Bags**: 3 task bags + 2 more loose empty bags (empty_bag_4, empty_bag_5). The clip's empty_bag_pile is a STACK; here
  its lower bags are 6 static clear film sheets 1.5 mm thick, stacked flat and slightly fanned (`empty_bag_pile`,
  `empty_bag_pile_1..5`; never touched in the clip), bag_2 and bag_3 lie on top of it side by side, and empty_bag_4/5
  lie on the mat beside it, all mouths toward the pile.
  Reason: SuperDex does not collide one bag shell with another in this build: a bag authored 8 mm above another (with
  and without its own settle) ended at the same height as the one below, interleaved with it (each bag's settle steps
  the whole pipeline). Side by side, nothing interpenetrates. Bag size 0.10 x 0.07 m (estimated from the hands). Render: soft
  bodies render grey/white in the path tracer; the film's material is clear (opacity 0.2).
- **white_bin**: static open box 0.26 x 0.36 x 0.10 m interior (white). `packed_bags_in_bin_*`: 8 static translucent pink
  slabs (filled bags seen as a mass), the front-left slot left open; the clip shows them heaped above the rim.
- **Background**: back wall a plain light-blue slab; foam walls plain grey slabs (no diamond tread); cable a chain of
  static thin slabs; cardboard sheet a flat slab without print.
- **Light**: LAB panel + dome; the clip is soft daylight, slightly warmer.

## Shortcuts and departures from the reference

- bag_1 is held open above the pile by the hands at t=0; the person's body is not built, so bag_1 lies on the mat in
  front of the pile, its mouth (+x) facing the pile.
- Static scenery (never touched in the clip): white_bin, packed_bags_in_bin_*, table_mat, cardboard_box_sheet,
  white_cable_*, foam walls, back wall, floor, empty_bag_pile + empty_bag_pile_1..5 (the stack's lower bags as film sheets).
- No seal (open pouches, none in the task). No joins / snaps / screws.
- Goal demo (run/goal_demo.py, result run/goal_demo.json, picture run/snap_002.png): each bag carried into white_bin by
  pinning its nodes (a scripted carry standing in for the hands), its top wall lifted 14 mm, its 8 batch clips put on
  its bottom wall, the wall lowered, pins released, 1.5 s settle + 0.5 s hold: **24/24 clips in their pockets, all 3
  bags 1.0 inside the bin region, clip drift 0.0 mm over the last 0.5 s**. Then `./ctl reset`. In the narrow front-left
  slot a filled bag lost 1-2 clips (squeezed out at the seam), so the demo lays all three on top of the packed bags.

## Assumptions

- Mat 0.48 x 0.80 m, bin 0.26 x 0.36 x 0.10, bag 0.10 x 0.07: estimated from the first frame against the hands.
- Clip mass 0.15 g (small PE/TPU loop).

### Materials

- Bags: `rss.bag` (robosimstudio_materials.bag, SuperDex, substeps 2): CANVAS base replaced by a PE film: thickness
  0.05 mm, areal_density 0.05 kg/m^2, shell_young 2e8 Pa, poisson 0.4, particle_radius 2 mm (the pocket's layer gap and
  the soft contact distance, > 1 mm), friction 0.35; cells (10, 7) on 0.10 x 0.07 m (10 mm, evenly shaped quads), lip
  10 mm at 0.35 rad (mouth open), mass_damping 5, settle_frames 100.
- Clips: rigid, 0.15 g, friction 0.5 (MuJoCo CPU, multiccd).
- Physics: `rss.SEAL_500HZ` with rigid on MuJoCo CPU and `bag` on SuperDex (the setup that passed Isaac on the
  c1bce19b bag twin).
- Textures: `assets/mat_floral.jpg` cropped from ref/t000.00.jpg (pixels x 540-800, y 750-940: the mat's own floral
  print, no hand, no clip, no shadow), tiled on `table_mat` (uv_scale 4 x 5 per metre). Everything else plain colours.

## Readings judged

- `./ctl check --camera ego --steps 100` with every free thing on the final build (5 bags, 207 clips, robot): all PASS (worst overlap
  0.00 mm, rest 0.00 mm).
- Isaac check (`isaac_try_c.sh`): first build PASS; build with the side-by-side bag pile PASS (strict, USD valid; worst
  soft object empty_bag_5 lowest point dropped 3 mm, max motion 62 mm). Final run on generation 12 (the bag stack, the last edit): PASS (strict, USD valid; worst soft object empty_bag_5 lowest point dropped 3 mm, max motion 63 mm).
- Compares: run/cmp_001 (camera wrongly in work frame), cmp_002 (camera in world frame), cmp_003 (dense pile, floral
  mat, bag pile side by side), cmp_004 (cardboard over the mat's right edge), cmp_005 (bag stack; latest). Goal demo re-run on the final build: 24/24, bags 1.0, drift 0.08 mm. Goal picture: run/snap_002.png.
- task.json: 51 checks (24 clip-in-pocket containments in the bag's own frame, 3 bag-in-bin containments, 24 clip
  heights); measured at start: all containments false (run/goal_demo.json "start"), true in the goal demo.

## Lint

`~/rss/runner/lint_scene.sh` does not exist on this machine (only `isaac_try_c.sh` is in ~/rss/runner): not run.

## Page restarts

None.
