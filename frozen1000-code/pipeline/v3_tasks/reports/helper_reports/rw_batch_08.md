Batch_08 is done: all 71 scenes have a v3 `task.json`, and the lint and name check came out clean. I read the NAS twins read-only and ran nothing on the robot or the sim. The sid list in your message has 71 entries, not 76.

**Counts.** The totals are 230 CORE, 124 DETAIL and 38 PROCESS checks. Three scenes are NO_CORE (`ff185…seg_1__t0000`, `ff3d6…seg_4__t0125`, and `feeb8-5ac4…seg_4`). The last has the same state at start and end, so only history shows it. I wrote its press-then-pull-off as a PROCESS sequence check.

**Lint and name check.** Every check has a measure, and no CORE check is pure history. The name check found no missing names, and I confirmed it flags a made-up name. It couldn't fully clear these:
- **Names I left as `NEEDS_NAME`:** the ribbon-connector mechanism in `ff06f…seg_2__t0160`, the "ninth hairpin" in `feb95…t0000`, and the cloth contact for wiping in `fee4a` and `fefaf`.
- **`encircles` args:** I couldn't find an `encircles` schema, so the `{a, b}` args in `fec67` and `ff123` are an assumption.
- **Where to look:** these four scenes are flagged `NEEDS_NAME` in the TSV (`batch_08_changes.tsv`).

**Top NEEDS_MEASURE uses** (only four were needed):
1. `count`: 23. Each carries the old per-item checks as `interim_checks`. Those interim checks don't tolerate permutations.
2. `apart`: 3
3. `flipped`: 2 (hard drive, keyboard)
4. `side_of`: 1 (`ff073`, "place the display to the right")

**Choices to check.**
- **Thresholds kept:** I left existing containment thresholds as they were, including the bag at 0.35 and the pencils at 0.75. The soft-body and whole-object rules would tighten them.
- **Upright:** I only loosened these, to 0.9 (about 25°).
- **Closure state plus geometry:** I kept the closure state together with geometry as CORE, per correction (e).
- **Not-modelled labels:** `wipe`, `seal`, `flap_fold`, `film_peel`, `peel_liner`, `brush_clean`, `fold_end` and `secure_pins` are written into each scene's `not_modelled`.

**Needs a human look (ambiguous instruction or no check possible):**
- `feeb8-5ac4…seg_4`: press then pull off, so the end state equals the start.
- `ff39f`: "refasten the selected screws" doesn't say which ones.
- `feff3…t0027`: the check names (`right_lower_case` vs `left_mat`) don't match "stack the mats on the left".
- `feff3…t0000`: "adjust the stack" is unspecified.
- `fefc8`: "adjust the switch" is unspecified.
- `fefd2`: "adjust the key assembly" is unspecified.
- `feb95…t0000`: only 1 of 15 unused cards had a check.
- `febea…seg_4__t0257`: "replace the parts tray" has no check.
- `ff3d6…seg_3__t0256`: "set the cover down" has no check.
- `ff0a1-0191`: "secure the ghost's pins" has no defined outcome.
- `ff426`: the bit install and remove ends at the start state.
- `ff073`: which side counts as "right" is unclear.
- `ff07c`: "return the tool to the table" is only checked as distance to `green_box`.
- `fef0d` and `fef5a`: "turn over" needs `NEEDS_MEASURE:flipped`.

**Output paths.** `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/out/<sid>/task.json` for each scene, plus `out/batch_08_changes.tsv`. The generator and spec are at `/tmp/w8/gen.py`. `/tmp/w` is shared with another worker who overwrote my `sids.txt`, so I moved my work to `/tmp/w8`.
