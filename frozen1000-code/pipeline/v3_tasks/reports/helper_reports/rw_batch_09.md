All 82 scenes in batch_09 are rewritten to rubric v3 and written under `out/`. Lint is clean: every file is valid JSON, every check has a measure, no named outcome is missing without a label, and no CORE check is history-only. I ran no simulations and made no NAS writes, robot contact or git operations.

**Counts**
- **CORE:** 268 checks.
- **DETAIL:** 109 checks.
- **PROCESS:** 37 checks.
- **NO_CORE:** 3 scenes (`019ff587…seg_2__t0175`, `019ff587…seg_3__t0000`, `reka__629b69c2…`). Each names only wipe, fold, scrape or hold actions.

**Name check (rule c):** every a/b/ref/items name appears in that scene's `task.json`, `scene.py` or `isaac/manifest.json`. The check only confirms the name appears as text, not that it is a real object. Four scenes carry `NEEDS_NAME` placeholders:
- `…ff440…seg_4`: the corner screws have no names.
- `…ff92a…t0133`: the carton flap joints.
- `reka__3e9e20dd…`: the tray region.
- `reka__71471c9a…`: the stamped parts.

**Top NEEDS_MEASURE uses**

| Measure | Uses |
|---|---|
| `count` (interchangeable groups; originals kept as interim) | 52 |
| `mated_pose` (rule e: closure state paired with geometry) | 12 |
| `apart` | 4 |
| `side_of` | 3 |
| `beside` | 2 |
| `supported_on` | 1 |

**Labels used (`not_modelled`)**
- Wipe, scrape and file effects.
- Bag seal, zipper and open.
- Label, film and adhesion.
- Cloth fold and box flap fold.
- Carton flap tuck.
- Press stamping, grinding, cutting and marking.
- Wire untwist.
- Power and start.

**Needs human attention**
- **Case closed** (`4f3`, `656`, `66d`): I wrote "closed" as `lid_hinge ≥ -0.17` (about 10°), assuming opening is negative. Please confirm the sign.
- **Carried-over nut** (`…ff620`): "carry the nut over the tray" is kept as nut-in-tray, though carrying would otherwise be PROCESS.
- **Handset beside phone** (`…ff64a`): the `beside` check has no interim, because the original measures separation.
- **Count from the video** (`reka__efa05883…`): the 7 inserted contacts come from the video; the instruction gives no count.
- **Unmeasured named outcomes** (listed in the TSV): turn-over and orientation clauses, gather-into-central-pile, spread rings, and unplaced items. Examples are `…ff4ae`, `…ff613_t0116`, `…ffb05` and `reka__10fd8fae`.
- **Start-true reinstall/tighten clauses** (`…ff59c`, `…ff59e`, `…ff52d`): demoted to DETAIL under rule f.
- **Per-cavity interim only** (`reka__0b49f28c` carrier cavities): not permutation-tolerant.
- **Left/right placement** (`…ff440` tissue, `…ff582`, `…ff50b_t0196`): the region is assumed to be on the correct side, or the `side_of` check is NEEDS_MEASURE.

**Output paths**
- Scene files: `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/out/<sid>/task.json`
- Change log (one line per scene): `…/rewrite/out/batch_09_changes.tsv`
- Generator scripts: `…/rewrite/tools9/` (`part1.py`, `part2.py`, `part3.py`, `lint9.py`, `lint_x.py`)
