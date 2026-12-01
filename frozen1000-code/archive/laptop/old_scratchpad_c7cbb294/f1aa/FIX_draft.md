# GX011136 open-seal L1 goal (fixer1aa-w, 2026-11-14): DRAFT, NOT FITTED, nothing staged

## Result

STOP: the open seal does not fit. I made no packer copy and ran nothing in Isaac, because the geometry fails before integration.

- The bundle was re-synced from gs://rss-frozen1000-sync/film_reexport/out/egoinfinity__GX011136_48ba5de1c9ed/isaac. Nothing changed (scene.usda e67bff1d).
- A fresh probe matches w1u/probe.* exactly.

## Builder (~/rss/fixes1g/w1aa/)

- `wrap1aa.py` is `wrap1uw.py` with the seal section replaced by an OPEN seal:
  - each layer (A = the top strips and the A film they hold; B = the bottom strips and the B film they hold) has its own placement: dx/dy/dz and a roll about the roller axis;
  - groups 0 and 2 fold about that layer's own hinge on its own film line.
- New checks:
  - strip-vs-strip separation for every pair (SAT test);
  - other-layer film vs each strip;
  - an emulation of how the level1 writer places the strips (8 nearest START points, then Kabsch);
  - a lower bound on stretch at the side seams next to the strip ends.
- Files:
  - `proto1aa.py`: the runner;
  - `search1aa.py`: random + local search (8 processes, 500 samples, 6 rounds);
  - results in `s*.jsonl` and `q_*.json`.
- Sanity check: with the A and B hinges set the same, the builder reproduces fixer1u's closed collar exactly (LP margin -0.71 mm, max edge ratio 1.445).
- Carton +x limit is the flap-tip inner face, 0.1239 (carton frame), instead of 0.1252.
- Roller layout is the same as w1u (X_r 0.106, zc -0.005). Film clearance stays at 3 mm.

## Why it binds

1. **The level1 writer moves the strips from mixed point sets.** `level1.apply_deformable_points` places each strip by fitting (Kabsch) the 8 START film points nearest to it.
   - Those 8 points mix both layers: top_0 and bottom_0 each get 4 A + 4 B; the other strips get 6 of their own layer + 2 of the other.
   - So if the two layers separate by a distance delta, the writer misplaces the strips by about delta/2 (pair 0) or delta/4 (pairs 1 and 2).
2. **The side seams stretch.** A and B are joined at the side seams right next to the strip ends (vertices 556-557-1091 and 574-575-1107).
   - Pulling the strip ends of a pair apart stretches those short bridges.
   - In the best open design with no limit on writer error (LP margin +1.19 mm), the bridge must stretch to 1.78x, and the relaxed film reaches 1.82x.
3. **The B film near the mouth still stretches.** Even with the bridges held to 1.001x or less, the relaxed film stretches to about 1.24x in the B layer near the mouth (edges 1016-1062). The closed collar's worst stretch, 1.44x, is in the same zone.
4. **Keeping the writer error small brings back the closed result.** When the writer's placement error is held to 2-5 mm, the best LP margin is -0.88 / -0.59 mm. That is no better than the closed collar.

## Margins (open designs, relaxed 8000 iterations)

All lengths in mm; edge ratios and the bridge bound are dimensionless. "Writer error" = level1 writer strip placement error.

| design | LP margin | max / p95 edge ratio | min film clearance (points / edge midpoints) | min strip-strip separation | other-layer film vs strip | writer error | bridge bound |
|---|---|---|---|---|---|---|---|
| closed repro | -0.71 | 1.445 / 1.040 | 2.99 / 1.58 | 1.08 | -0.73 | 0.02 | 1.0011 |
| s3_0 (no writer-error limit) | +1.19 | 1.819 / 1.000 | 2.99 / 2.97 | 3.96 | -0.25 | 28.9 | 1.78 |
| s1 | +0.86 | 1.234 / 1.002 | 2.99 / 1.75 | 2.33 | -0.28 | 17.9 | n/a |
| s4_8 (bridge-limited) | +0.27 | 1.235 / 1.009 | 2.99 / 2.87 | 1.18 | -0.21 | 11.0 | 1.0011 |
| s4_0 (bridge-limited) | -0.15 | 1.242 / 1.008 | 2.99 / 2.39 | 1.43 | -0.50 | 14.4 | 1.0043 |

In every design: strip vs roller 1.96-1.97 mm, strip vs carton (flap-aware) 1.4-2.1 mm, carton gap 1.0 mm.

## Packer

- The deployed packer is now cd9a565b (b9116092 + fixer1w release_settle + fixer1x).
- No `isaac_pack_1aa.py` was written. `cfg1aa/` is empty.
