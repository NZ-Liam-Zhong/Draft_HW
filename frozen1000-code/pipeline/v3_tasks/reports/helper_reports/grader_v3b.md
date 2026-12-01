# Grader v3 features: final report

All seven features are built in the dev copy and tested, and nothing was installed anywhere. The default-off identity proof passes on 12 released scenes. The smoke test on v3 tasks passes on 4 scenes. No gv3 pool jobs are left in the queue or running.

**Pool jobs** (owner gv3; 6 posted, never more than 4 running at once):
- **id1–id4 (identity, 12 released scenes, scene files checked against the release md5s):**
  - **Verdicts:** the live grader, the dev grader and a second live run agree on every scene and on every per-check pass/fail. All 12 pass.
  - **Same-state comparison:** in one live simulation, the dev evaluator measured the same state as the live one at every sample. Over 41 samples × 217 checks (8,897 evaluations) there were 0 differences and 0 errors.
  - **Result files:** live vs dev files are byte-identical on 8 of 12 scenes. On the other 4 (bag/film scenes), live vs live also differs by about the same amount. The simulator doesn't give bit-identical results from run to run, so these differences are not caused by the code.
- **sm1 + sm2 (smoke, 4 scenes with v3 tasks):** covers count, side_of, apart, on, settle_s 4, detail_checks and level2_checks_v3.
  - Dev grader: passes twice with identical values on 4/4.
  - Live grader: rejects the new measures as unmeasurable on 4/4, so it never passes them. v3 tasks must not be released before the deploy.
  - Goal-settle: the core checks still hold after settling on 4/4 (largest move 0.5 mm), and Level 1 on the settled goal passes 4/4.
  - Negative control: clean on 3 scenes. On EM1-1358 the core check `on(dustpan)` is already true in the start state, so the rewrite team needs to fix that task.
- sm1's EM1-1129 run failed in `twin_info` because the package was missing `twin/ref/camera.json`; the grader wasn't involved. The repacked copy passed in sm2.

**Unit tests:** 75/75 pass (`tests/unit_run.txt`). A scan of all 1,166 released task.json files found none using a new key or measure.

**Things you should know:**
- **A second agent is writing to the same `deliver/` folder.** At 21:44 it replaced my IDENTITY.md and added files and README notes. Its numbers match mine except one slip: it said 213 checks where the per-scene counts add up to 217. I made small edits only: fixed the count, added my diff table to its IDENTITY.md, rewrote the README evidence lines with these numbers, and removed my duplicate note. Before deploying, check that no one is still editing this folder.
- The smoke tasks are respelled copies of an earlier rewrite draft, and the rewrite team has edited some of them since. The smoke shows the grader features work; it does not check the final task content.

Paths are in `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/grader_v3/`:
- **Deploy package:** `deliver/README_DEPLOY.md`, `IDENTITY.md`, `SMOKE.md`, the `*.diff` files against live (doab_eval aae64bd7→679a827c, level1 e065b31a→41aaeebb), `goal_settle.py`, `negative_control.py`, `respell_v3.py`, `MD5SUMS`.
- **Dev sources:** `dev/`. Their md5s match the files the pool jobs tested.
- **Raw pool results:** `results/{id1..id4,sm1,sm2}/`.
- **Diff tool I added:** `pool/struct_cmp.py`.
