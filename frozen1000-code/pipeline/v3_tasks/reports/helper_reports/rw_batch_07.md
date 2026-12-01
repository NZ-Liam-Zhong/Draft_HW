All 72 task rewrites are written and pass lint. Nothing was simulated, and nothing touched the robot, the GCP VMs or git.

**Counts.** There are 172 CORE, 354 DETAIL and 16 PROCESS checks in total (PROCESS is stored under `level2_checks_v3`).

**Lint and name check.** Every output is valid JSON, and every check has a measure. No scene has empty CORE except the 2 NO_CORE scenes. No CORE check is a pure history or episode count. Rule (c) passed: every prim, joint, mechanism and region name in every check was found in that scene's `task.json`, `scene.py` or `isaac/manifest.json`.

**Top NEEDS_MEASURE uses** (these are the only five, 68 uses in all):
1. `count`: 56 uses, for items into a container or region, screws loose or seated, and snaps. Each carries an `interim_permutation_tolerant` copy of the original per-item checks.
2. `mated_pose`: 8 uses, added where a snap or seated state had no geometry check (rule e).
3. `on`: 3 uses, for the screwdriver on the desk (scene 49), the screwdriver on the table (scene 62) and the drill on the worktable (scene 70).
4. `near`: 1 use, for finished strips beside the parts pile (scene 16).

**Labels written as not modelled:**
- Seals and flap folds: scenes 9, 11, 13 and 14, plus the carton flaps in scene 10.
- Wipe: scenes 4, 6 and 60.
- Cloth fold and the coin-pocket flap: scene 0.
- Attach bond: scene 5.

**Needs human attention:**
- **NO_CORE (2):** nothing modelled gates in these, so they may be "not ready".
  - `…16c-3198…_seg_1__t0128`: open the pen package. No package mechanism exists in the scene (NEEDS_NAME), and the inspect step is PROCESS.
  - `…71c-3f9c…_seg_2__t0270`: knob, test-fit, lift and inspect are all PROCESS.
- **Main outcome with no check:**
  - Scene 23 (`…5b7…_t0251`): "press the keyboard assembly together".
  - Scene 31 (`…630-6b8f…_seg_6`): "move the stack toward the bench edge".
  - Scene 36 (`…684…_t0000`): "screen frame beside the phone". Only the exact video slot exists, so it is DETAIL.
  - Scene 41 (`…6f9…_t0142`): "quarter turn of the device".
  - Scene 48 (`…9a6…_t0208`): "tighten the cover screw". There is no screw mechanism in the manifest (NEEDS_NAME), so a screw_1 distance stands in as the CORE check.
- **Judgement calls to confirm:**
  - Scene 0: film removal is kept as CORE, because the fold is not modelled.
  - Scene 10: carton flap joints are DETAIL only, because flap folding is treated as not modelled.
  - "On the left" or "beside the pile" is checked only by distance to a nearby object in scenes 1, 6 and 22.

**Caveats:**
- Original tolerances were kept, so rigid-in-container checks still test only the object origin.
- The only value I changed is upright in scene 68, relaxed from 0.98 to 0.9063 (25°).

**Paths:**
- `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/out/<sid>/task.json` (72 files)
- `…/rewrite/out/batch_07_changes.tsv`
- Build and lint scripts: `/tmp/b7/build.py` and `/tmp/b7/lint.py`
