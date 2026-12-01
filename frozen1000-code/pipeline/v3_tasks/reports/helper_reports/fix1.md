The fixes are done locally, but the upload to GCS failed and I did not create `rewrite/FIX1_DONE`. Both `gsutil` and `gcloud` now fail with `ReauthUnattendedError`, which needs an interactive login. After you re-auth, run `rewrite/FIX1_upload.sh`. It uploads the 251 changed files listed in `FIX1_changed_sids.txt`, 3 in parallel with process_count 1. Then create `FIX1_DONE`.

I changed 251 `v3/<sid>/task.json` files in place. The originals are in `rewrite/v3_pre_fix1/`. Nothing was run in the grader; I only checked that each file loads and that CORE arg keys match `MEASURE_ARGS`.

**1. NEG-CONTROL HIT (195 scenes)**
- **Clean (184):** these scenes no longer have any CORE check that passes at the start. It was 183 after my edits plus egoinfinity `GX011164`, whose triage list was stale (the task had since changed); it needed no edit and its one CORE containment check fails at the start.
- **Moves:** checks already true at the start went to DETAIL (class i, 127 log rows) or to PROCESS as round trips (class iii, 145 rows). Both moves only happened where another CORE check still fails at the start.
- **Tightened (class ii, 1):** the small circuit board in openaoe `019fe069…t0101` now needs distance ≥ 0.1353 instead of ≥ 0.05 (start 0.068, goal 0.203). Almost every other already-true check had the same value at the goal, so there was nothing to tighten between.
- **NO_DISCRIMINATING_CORE (11):** every CORE check passes at both start and goal, so I left them unchanged. The scenes are:
  - `caryx__EM1-0405`
  - `egoinfinity__GX011145`, `egoinfinity__GX020815`, `egoinfinity__Video_09d957aefeb4`
  - openaoe `019fd64d…seg_4`, `019fe07a…seg_4`, `019fe9be…t0054`, `019febf0…`, `019ff5b7…`, `019ffb05…`, `raw_165056_seg_3`

**2. UNMEASURABLE CORE (61 scenes with an unmeasurable error)**
- **Fixed:** all 61 were fixed (31 + 30) by two helper agents, using real names confirmed on the NAS. Side-of `b` args, refused `note` keys, count names and NEEDS_MEASURE leftovers were all handled.
- **Flagged (NEEDS_NAME):**
  - openaoe `019ff440` is still NEEDS_NAME in CORE.
  - openaoe `019fd608`, `019ff06f` and `reka__71471c9a` were flagged for a human.
- **Possible neg-control hit:** egoinfinity `94b357…` may have its side-of check pass at the start. The scene still has other CORE checks that fail at the start.

**3. NO CORE (23 scenes)**
- **Reverted:** the helper first gave 9 of these a CORE check built on history or sequence measures. I reverted them to PROCESS because the rubric treats order and history as Level 2. They are `EM1-0306`, `0334`, `0770`, `0778`, `0785`, `0796`, `GX011187`, openaoe `019fd53a`, and `019feeb8`.
- **Result:** all 23 stay NO_CORE. Most are wipe, fold, seal or power-only tasks, or lid, screw and keycap round trips.
- **Count:** `019ff3d6` already had zero CORE checks before any fix, which is why this is 23 rather than the 22 in the triage.

Files are in `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/`:
- FIX1.md
- FIX1.tsv
- FIX1_changed_sids.txt
- FIX1_upload.sh
