I've written the label draft for all 1000 scenes to `rewrite/LABELS_v3.tsv`, with the summary in `rewrite/SUMMARY_v3.md`. I ran no sims and did not touch the robot or any VM. The only external call was reading job outputs over ssh.

I applied the whole-task start-must-fail rule to the 84 neg-control hits. Only 14 are real hits, meaning every core check passes at the start. Of the other 70, 52 are now READY-candidates and 18 are "core not reached" because Level 1 failed. I used each run's own per-run negative-control flag to decide.

The files are in `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/`. Every row has `level2_status = PENDING`.

| label | n |
|---|---|
| READY | 602 |
| READY_WITH_LIMITATIONS | 210 |
| NOT_READY_YET | 164 |
| NO_CORE | 24 |
| total | 1000 |

**Limitation kinds** (a scene can have several): power/sound/LED 53, other 44, seal 43, wipe/clean 41, fold/crease 38, adhesion/label 9, wrap 6, tension 5, marking 2, connector reseat 1, machining 1.

**Top NOT_READY causes** (owner):
- Goal doesn't meet the core: 67 (goal repair)
- No bundle or md5 staging problem: 17
- GPU/Kit crash again on re-run: 15
- Start state already passes all core: 14 (task fix)
- Core not reached because of physics: 13 (goal repair)
- Core not reached because of task threshold or definition: 12 (task fix)
- Goal unstable after settle: 11 (goal repair)
- Tool or asset limits: 11 (tool bug)
- Unmeasurable names or measures: 4 (task fix)

**Summary:** Of the 1000 scenes, 812 pass Level 1 on the new grader. 602 are clean READY. 210 are READY with limitations, where something the instruction asks for can't be simulated: seals, power or LEDs, wiping, folds, adhesion and similar. For those we grade the contents or end position only.

164 are not ready yet. About 90 need a better goal, either because it doesn't satisfy the new core checks or because it doesn't hold under physics. Another 30 or so need small task fixes, such as a start state that already satisfies every core check. 17 have no bundle, 15 keep crashing the GPU, and 11 hit tool limits.

24 scenes have no gradable core, so they are labelled NO_CORE. They are mostly lid and jar round trips, wipe/fold/seal/power-only tasks, and drill-press tasks.

The 84 negative-control hits were mostly false alarms. Level 2 (gripper doability) is still running, so READY is not final until it lands.

**Caveats:**
- I pulled the round-2 per-run data (`summary.jsonl`) from `gs://rss-frozen1000-sync/jobpool/out/v3s/`.
- Limitation kinds are keyword buckets over the `not_modelled` strings, so the "other" bucket may hide some groupable cases.
