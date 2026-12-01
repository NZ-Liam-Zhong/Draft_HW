## Round 2 report

I re-ran 90 scenes, all 1000 are merged, and 47 scenes still fail with an error. 15 of those are GPU crashes that happened again. 760 scenes are now READY-candidate, up from 655 after round 1.

**Staging fixes.** Round 1 skipped `*.png`, `*.jpg` and `*.mp4` when copying the twin folder. That caused the missing textures and the `twin_info` failures. The new job script copies the full twin, including assets, `ref` and `run`.
- **Restaged from the NAS:** 38 scenes, read-only. These covered the md5 mismatches, `twin_info`, `scene.py`, `run/`, the "pass=false" scenes and the 2 failed controls. I checked every `scene.usda` md5 against `release_scene_md5.tsv`.
- **Staged from the bucket:** the remaining scenes still come from `to_gcp/doability`. The bucket's `inputs/v3s/` prefix also holds the NAS copies.
- **Second fix-up:** `GX011106` had no `scene.usda` in the bucket, and the released goal for `raw_198e54086200` was 0 bytes. I restaged the first and took the second goal from `from_gcp/doability_level1`.

**Run.** The jobs are `4_v3s_s00` to `s10`, with owner tag v3s, about 10 scenes each, and a smoke job first. `s03` died in host setup, so I re-posted it as `s09`. `s10` is the 2-scene fix-up. Each job recorded its toolkit md5s.

**Counts by cause, all 1000** (the "after round 1" column is TRIAGE plus RERUN1):

| cause | now | after round 1 | change |
|---|---|---|---|
| READY-candidate | 760 | 655 | +105 |
| neg-control hit | 84 | 33 | +51 |
| core not reached | 74 | 73 | +1 |
| unmeasurable/error | 47 | 208 | −161 |
| no core | 24 | 22 | +2 |
| physics unstable | 11 | 9 | +2 |

The latest column includes the 137 eval-package scenes from `EVALRUN.tsv`, which "after round 1" leaves at their triage cause. So the big error drop and the neg-control rise are partly the eval helper's results, not only this round.

**Of the 90 re-run scenes:**
- 49 changed cause.
  - 19 unmeasurable/error and 17 neg-control hit became READY-candidate.
  - 13 core not reached became READY-candidate.
  - 8 unmeasurable/error became neg-control hit.
- 24 are unchanged.

**Core not reached (74):** GOAL_WRONG_FOR_CORE 49, PHYSICS 13, TASK 12.

**Still erroring (47):**
- **GPU crashes:** 15 scenes hit `eDeviceLost` or a Kit crash again, so this is not staging. They need a separate look.
- **Tool and task errors:** I left these as they were: the grain-points scenes, the articulated-asset aliases, `GX011317` and `b80fb5cc`.
- **No bundle:** 11 scenes (8 from EVALRUN, 3 from triage) are still not runnable.

I made no NAS writes, no releases, no live-code edits and no git operations. I did not touch the robot.

**Files** (in `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/`):
- `STATUS_v3.tsv`: the merged table, columns sid, cause, source_round, core x/y, failing core values, core fail class, core fail detail and errors.
- `RERUN2.md`
