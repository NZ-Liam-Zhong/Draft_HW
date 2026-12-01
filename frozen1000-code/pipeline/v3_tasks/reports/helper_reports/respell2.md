Pass 2 is done, but 17 CORE checks still have `NEEDS_*`. They name an outcome the instruction asks for and no existing v3 measure can express them, so I left them and listed them. The upload is done: 244 changed files went to `gs://rss-frozen1000-sync/scratch/rewrite_v3/v3/<sid>/`, 3 in parallel with process_count 1. I md5-checked 5 of them (4 random scenes plus GX011574) and they match.

**Numbers**
- CORE `NEEDS_*` checks went from 294 to 17, in 15 scenes.
- Of the 215 `count` checks, 205 are respelled (`count` or `fraction`, `items`, `prefix` or `match`, one `check`) and 10 remain.
- mated_pose went from 58 to 3, and `closed`, `outside`, `apart`, `beside`, `side_of`, `stacked`, `on_support` and `near` are all done. `threaded` (2), `unmoved` (1), `flipped` (1) and 10 `count` checks remain.
- CORE checks went from 3023 to 3308 and DETAIL from 4286 to 4346. 244 scenes changed.

**What changed**
- **mated_pose:** I used the mechanism `rel_pose` from `isaac/manifest.json`. Each mate becomes a CORE `distance(part, mate, b_offset=rel_pose) <= 3–5 mm`, 194 checks in all. Groups of fewer than 4 mechanisms also get a CORE orientation check, `upright(a, b, deg) <= 10` (66 checks). For groups of 4 or more, the orientation checks go to DETAIL (59).
- **closed:** the three `closed` checks became the same mated-pose geometry of the case latches.
- **Target lists:** "one per container / any assignment" is dropped. The container list is given as `b: [..]` instead, and `respell2_notes` records this in each scene.
- **Fixed assignment:** 44 per-pair checks replace counts whose target differs per item. They are stricter than the instruction, since only the batch's assignment passes.
- **GX011574:** `on(wooden_box = asset_0079, b = asset_0044)` >= 0.5. The release left `box_stack` unbound. The box is the missing top crate slot c0_r0_l3, so it returns onto `stack_crate_c0_r0_l2`. It already holds at the start.
- **Other fixes:** 11 count sub-checks carried a `">"` arg the grader refuses, now value 0.8. A `rubber_band` prefix and a `tag_stack` prefix were wrong. An `encircles` count used a sub-measure the grader doesn't accept.
- **Backups:** `v3_pre_respell2/` and `v3_index_pre_respell2.tsv`.

**Lint**
- unknown_name is 4. Two are the EM1-0334 keyword false positives. The other two are the GX011574 paths, which do exist in that scene's `doab/doab_info.json`; the old lint doesn't read that file.
- I also checked the new checks against the grader's arg guards and group sizes. There were no errors apart from the `NEEDS_*` ones.

**Assumptions to review** (also in `RESPELL2.md`)
- The top printer drawer is `paper_tray_slide`, by elimination of the other three slides.
- "Beside" means centre distance <= 0.20 m, an estimate.
- Six inline regions without a z range got item start heights ±0.15 m.
- The clips-on-card tolerance (0.05 m for `raw_df2bca5499d8`, 0.045 m for sibling scenes) is a guess.
- The mate body names are manifest prim paths such as `/root/Robots/base_2/lid`.

**Remaining lists**
- **17 CORE `NEEDS_*` checks:** 10 `count` (tumblers near nozzles, oil pans on blocks, bracket bundle with band, hang-slot orientation, `plastic_part` / impeller compartments with no region, tags inside sleeves, carton flap joints), 3 mated_pose, 2 threaded, 1 unmoved, 1 flipped.
- **NO_CORE:** 90 went to 27 still without a measurable CORE. 23 have zero CORE (6 caryx lid/jar scenes, and wipe/power/flap-only scenes), and 4 have only unresolved `NEEDS_*`. The 6 caryx scenes may be measurable and are worth a recheck. The instructions are listed in `rewrite/RESPELL2.md`.
