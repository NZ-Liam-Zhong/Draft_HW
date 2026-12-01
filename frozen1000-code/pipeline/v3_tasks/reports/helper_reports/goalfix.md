I repaired 27 of the 62 repairable scenes. Each one now passes every CORE check on the settled state and passes Level 1 x1 in Isaac. 35 are GOAL_UNFIXED, and the 12 TASK scenes are listed but not repaired.

| class | fixed | unfixed | report only |
|---|---|---|---|
| GOAL_WRONG_FOR_CORE (49) | 22 | 27 | – |
| PHYSICS (13) | 5 | 8 | – |
| TASK (12) | – | – | 12 |

Two of the 8 eval-package scenes are fixed: eval_1__9e7e and eval_1__GX011449.

**How it ran:** live toolkit (level1 41aaeebb, doab_eval 679a827c, goal_settle eb25b6e1), owner tag v3g, prefix 4_. That was 8 jobs plus a smoke job, with at most 2 attempts per scene. A scene was accepted only if every CORE check held on the settled state and the L1 pass flag was true. No checks were loosened.

**Why 35 are unfixed:**
- **26 skipped before Isaac.** The CORE check itself is wrong for the task or its geometry, so no plausible goal can pass it. These need task fixes:
  - containment checks on the toner or relay socket box, which the task's own mated pose places outside (6 scenes);
  - distance thresholds smaller than the manifest mate offset (GX011319 ×2, ff50b);
  - counts that require more items than the check lists (3);
  - wrong region frames or containers, and eval "upright" checks that actually mean lying flat.
- **4 failed attempt 1 and were then skipped.**
  - GX011136: the bag-seal strips can't fit inside the carton.
  - GX011112: the region floor is 1.4 mm below the carton floor, so the check needs calibration.
  - b9f27: the bin is too shallow for an upright bag.
  - ff5d7: a packed bag would have to be packed in the simulator.
- **4 failed CORE after 2 attempts:** b0d62, f36866, GX011091 and fe473.
- **raw_81aa:** goal_settle timed out at 900 s in all 3 runs, all on host rss-pool-s8. The released goal settled in 104 s in round 1, so I can't tell whether the host or my goal is at fault. One rerun on a different host would settle it.

**Two accepted scenes to look at:**
- **reka t0370:** the label slid 25 mm down the speaker's side during settle but stayed flat against it.
- **fdc42:** the earrings slid 2–3 cm and two flipped during settle.

Both are delivered as the state they came to rest in.

The first eval job missed eval_1__9e7e because I hadn't copied over the restage step (the release scene file kept in scratch/v3e_restage). I added it and reran with the same goal, so that rerun doesn't count as an attempt.

**Files** (in `rewrite/`):
- `goals_v3/<sid>/` for each of the 27 fixed scenes: `goal.json` (the settled state) and its npy files, `goal_presettle.json`, and `SETTLE_REPORT.json`. Uploaded through the relay to `gs://rss-frozen1000-sync/scratch/rewrite_v3/goals/<sid>/` (208 files).
- `GOALFIX.tsv` and `GOALFIX.md`: sid, class, status, change or reason, settled core x/y, L1 pass, attempts, for all 74 scenes.

No robot contact, VM changes, NAS writes, releases, live-code edits or git.
