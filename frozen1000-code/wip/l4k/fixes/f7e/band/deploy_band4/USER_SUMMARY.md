Rubber bands and closed loops
Closed elastic loops (rubber bands, hair ties, tag cords) were exported slack. Where a band wrapped around an object, the
exporter also switched off contact between the band and that object, because it mistook "wraps around" for "threaded
through". Now:
- a band that was stretched in the real scene is exported with that stretch,
- a band keeps touching the objects it wraps (only cords that really pass through a hole are still exempt),
- every closed loop is tagged as a measurable "band" mechanism, so the evaluator can check it once tri1 adds the band measure.
Test: in a 16-card bundle held by a band, the band now holds the end card against a pull of 0.07-0.08 N. Before it held
0.03 N, which is about the card's own weight, so the card came loose.
Scenes: of the 28 scenes with rods, 5 have different physics, 16 only gain the band tag, and 7 export byte-identically.
On the 5 with different physics, Level 1 is unchanged: 347354e9 21/21, 8752272d 289/289, d0f27295 30/30, 019fea1c 37/37,
8b05e381 2/8 (same failures as before). No scene newly passes or fails.
8b05e381 is not fixed by this. Its card fans still collapse, and its elastic_band check can only be measured once tri1 adds
the band measure (format: gs://rss-frozen1000-sync/scratch/f7e/band_descriptor.md).
