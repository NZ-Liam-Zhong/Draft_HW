# RERUN2 (grader v3 LIVE, round 2; staging fixed)

Merged table: rewrite/STATUS_v3.tsv (1000 scenes, latest result per scene: TRIAGE -> RERUN1 -> RERUN2 -> EVALRUN). Source rounds: {'TRIAGE': 430, 'RERUN1': 343, 'RERUN2': 90, 'EVALRUN': 137}.

Round 2 re-ran 90 scenes (jobs 4_v3s_s00-s02, s04-s09, 10 scenes each; s03 died in host setup and was re-posted as s09; s10 = 2-scene fix-up for GX011106 (scene.usda missing in the bucket copy, restaged from NAS) and raw_198e54086200 (released goal.json was 0 bytes, goal taken from from_gcp/doability_level1)). Staging fix: full twin folder (assets/textures, ref, run text) - round 1 dropped *.png/*.jpg; 37 scenes (15 md5/files, 7 twin_info, 4 scene.py, 1 run/, 1 bad JSON, 9 pass=false, 2 controls, permission) restaged from the NAS release copies (scene.usda md5 verified against release_scene_md5.tsv; missing goals taken from from_gcp/doability_level1); the rest from to_gcp/doability.

## Counts by cause, all 1000 (latest)

| cause | n | after round 1 (TRIAGE+RERUN1) | change |
|---|---|---|---|
| READY-candidate | 760 | 655 | +105 |
| neg-control hit | 84 | 33 | +51 |
| core not reached | 74 | 73 | +1 |
| unmeasurable/error | 47 | 208 | -161 |
| no core | 24 | 22 | +2 |
| physics unstable | 11 | 9 | +2 |

(The EVALRUN 137 eval-package scenes are included in the 'latest' column; 'after round 1' still has them at their TRIAGE cause.)

## Round-2 scenes: change vs previous state

- 24 unchanged
- 19 unmeasurable/error -> READY-candidate
- 17 neg-control hit -> READY-candidate
- 13 core not reached -> READY-candidate
- 8 unmeasurable/error -> neg-control hit
- 3 unmeasurable/error -> core not reached
- 3 neg-control hit -> core not reached
- 1 unmeasurable/error -> no core
- 1 unmeasurable/error -> physics unstable
- 1 neg-control hit -> physics unstable

## core not reached by class (all 1000)

- GOAL_WRONG_FOR_CORE: 49
- PHYSICS: 13
- TASK: 12

## Remaining unmeasurable/error by source round and kind

- EVALRUN / no bundle/md5 (eval pkgs etc): 8
- RERUN1 / other: 7
- RERUN1 / unmeasurable name/measure: 1
- RERUN2 / GPU eDeviceLost/carb crash: 15
- RERUN2 / other: 3
- RERUN2 / unmeasurable name/measure: 4
- TRIAGE / no bundle/md5 (eval pkgs etc): 3
- TRIAGE / other: 6

Notes: the 15 re-crashed GPU scenes show eDeviceLost / Kit crash again on re-run (not a staging problem; likely scene-specific or host GPU, needs a separate look). Task/tool errors left unchanged by design: 5 grain_points (Newton grains), 3 articulated-asset aliases (blue_box_1, small_box_1, drawer_slide), GX011317 scene.py KeyError on count checks, b80fb5cc deformable_points writes under /root. No NAS writes, no releases, no robot contact; staging copies live under gs://rss-frozen1000-sync/jobpool/inputs/v3s/ (nas/<sid> = 38 NAS release copies).
