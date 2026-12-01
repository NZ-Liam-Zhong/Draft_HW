The first two pool jobs (id1, sm1) are running on rss-pool-s13 and rss-pool-s10. I'll be notified when the first result lands, then collect it and post the remaining four.

The four remaining jobs (id2, id3, id4, sm2) are running; I'll collect and summarise them when the watcher reports back.

# Grader v3 features: done and tested (dev copy only, ready for a deploy window)

All seven features are built, and a task without the new keys is graded the same as today. Nothing was installed on any VM, nothing was written to the NAS, and nothing was committed.

**What's in it** (both files start from the psbug hardening diff):
- **doab_eval.py** (`aae64bd7` → `679a827c`):
  - `count` / `fraction`: a group of items as a list, a name prefix or a glob, with `exclude` and an `n_items` size check. The per-item sub-check can be containment, outside, side_of, apart, on, upright, height, distance, joint_position or mechanism_state.
  - `side_of`, `apart`, `outside`. `apart` never reports a gap larger than the real one; it uses an exact test between convex collider pieces, so crossed sticks count as touching.
  - `on`, added because the rewrites need it in CORE: a must rest on b, and the value is how much of a's footprint is over b.
  - containment `mode:"whole"`: the share of the object's volume inside, and 1.0 only when every corner or hull vertex is inside.
- **level1.py** (`e065b31a` → `41aaeebb`):
  - task keys `settle_s`, `detail_checks` (scored, never part of pass) and `level2_checks_v3` (reported as pending);
  - `--negative-control`, which checks against the rubric's clear-margin rule;
  - `--settle-out`, which writes a rested goal file in the same format, with npy files for deformables;
  - thin wrappers `goal_settle.py` and `negative_control.py`.
- **`respell_v3.py`**: converts the rewrites' `NEEDS_MEASURE:*` placeholders into the new measures.

**Test numbers**
- **Unit tests:** 75/75 pass on the laptop with a stub scene. They include a check that the live grader refuses every new measure.
- **Static scan:** none of the 1166 released task.json files uses a v3 key, a new measure name or `mode:"whole"`.
- **Same-result check** (pool jobs id1–id4, 12 released scenes, scene files match the release table): live, dev and live again on each scene, plus a "dual" run where live and dev measure the same simulation at every sample.
  - Dual runs: 0 mismatches on all 12 scenes (213 checks × 41 samples).
  - Pass/fail per check: identical between live and dev on 12/12.
  - Result files byte-identical: 8/12. The other four are bag/film scenes whose result files also differ between two live runs (physics noise, 4th decimal), so those differences aren't caused by the code.
- **Smoke on v3 tasks** (sm1/sm2, 4 scenes: 53b75 count, EM1-1129 side_of, 5f8a2eda apart, EM1-1358 count+on): dev Level 1 passes 2/2, the settled goal re-passes, and the live grader returns unmeasurable on the new measures instead of passing them. EM1-1129 first failed in every arm because my packaging dropped `twin/ref/camera.json`; I fixed that and the rerun is clean.

**Deploy cautions**
- Deploy doab_eval first or together with level1. Don't release v3 tasks before this deploy: the live grader ignores unknown containment modes and silently treats `"whole"` as its origin test, so a v3 task could pass a check it should fail.

**For the rewrite team**
- **EM1-1358:** the negative control shows `on(dustpan, marble_table)` already holds at the start. That's flag N unless someone accepts it as a qualifier.
- **EM1-1129:** the height check fails at the start by only 3.2 mm, which is not a clear margin.
- **Prefix groups can catch the container:** in 53b75, `pink_` also matches `pink_stock_bag`, so use `exclude`.
- **EM1-1358 sub-check is malformed:** its args contain `">": "0.8 vertices+centroid"`, which the guard refuses.
- **Two released checks are already mis-read:** they use the unknown modes `central_cross_section` and `mesh_volume_with_virtual_mouth_cap`, which the grader silently reads as the origin test. I left them unchanged so released scenes grade the same.

Everything is in `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/grader_v3/`:
- `deliver/README_DEPLOY.md` — start here
- `deliver/doab_eval_aae64bd7_to_v3.diff` (patching it onto the live file reproduces the dev md5)
- `deliver/level1_e065b31a_to_v3.diff`
- `deliver/IDENTITY.md`
- `deliver/SMOKE.md`
- `deliver/tests/`
- `deliver/MD5SUMS`
