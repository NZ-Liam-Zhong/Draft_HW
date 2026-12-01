**Count: 7 frozen-1000 scenes use Newton MPM grains.** I've written `MPM_INVENTORY.md` and `mpm_sids.txt` in `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/`.

The NAS-wide grep of every twin's `scene.py` timed out, so the 7 come from the v3 `task.json` files for all 1000 scenes. I checked the five twins' `scene.py` and `grain_check.json` directly. A scene whose `task.json` never mentions grains could be missed, which I think is unlikely.

| sid | material | particles | Isaac L1 now |
|---|---|---|---|
| egoinfinity__01a8c42d | brown rice | 34,668 | unmeasurable |
| egoinfinity__08dbb2f2 | brown rice | 30,924 | unmeasurable |
| egoinfinity__11ce18cd | rice | 33,705 | unmeasurable |
| egoinfinity__14be2858 | rice | 28,125 | unmeasurable |
| egoinfinity__6e9caff2 | rice | 28,125 | unmeasurable |
| eval_4__07fba252 | brown rice | not recorded | unmeasurable, no twin on NAS |
| eval_3__GX011574 | metal pins | not recorded | NOT_VALID, MPM settle crash/OOM |

- **Isaac L1 result:** the five twins show fill = 0.0 in `STATUS_v3`, with "grain_points copied unchanged (Newton grains are not simulated by PhysX)". The older `frozen1000_L1_STATUS.csv` still lists them as VALID from 2026-11-14.
- **Which checks depend on the grains:** all of them use `fill_fraction`, mostly a "spill ≤ x" rest check. The scoop-and-pour Level 2 checks (`scooped_with_mug`, `scoop_pour_count`) also need grain positions.
- **Not counted:** other scenes that mention Newton for rest gates, rods, FEM or cloth. `b5a3875a` is explicitly "not an MPM heap".

**How RoboSimStudio runs them natively:**
- `~/robosimstudio/robosimstudio_materials/mpm/` holds the MPM presets, entity and measures.
- `scripts/bench_run.py` runs a policy over a task's episodes.
- `rss_isaac_export/grain_check.py` settles the exported grains in Isaac's bundled Newton 1.6.1.
- An archived Level 1 hook (`DOAB_NEWTON_GRAIN=1` plus `grain_points` in `goal.json`) was never deployed fleet-wide.
- I found no floating-gripper doability script for Newton.

**Plan:**
1. Build one Newton Level 1 runner for the five twins. It builds the scene, settles the grains for about 2 s, and checks stability (finite, under 1% fell, centroid drift under 2 cm).
2. The runner then places the rigid parts at their goal poses, re-settles the grains, and measures `fill_fraction` against the task threshold.
3. A floating-gripper doability test is feasible in Newton as a kinematic gripper carrying the mug through the scoop and pour. It would not model a physical grasp.

**Effort:**
- About 1.5–2 days for the runner.
- About 0.25 day per twin for tuning.
- 1–2 days for the doability test.
- About 4–6 days in total for the five twins.
- `07fba252` needs about 0.5 day to rebuild first.
- `GX011574` needs a fix for the MPM settle crash/OOM (HANDOVER estimates 1–2 days); I recommend excluding it.
- Everything would run on a GCP GPU, which needs your approval, because about 30k grains is too heavy for the laptop.
