egoinfinity__raw_df2bca5499d8: twin-file fix, a prebuilt pose map (staged_twin/twin_info.json) (fixer6 -> fixer6b, 2026-11-14). task.json, scene.py and scene.usda are unchanged.

Problem: L1 NOT SHOWN / "NOT VERIFIED: name map degraded". Building the twin pose map takes about 2300 s, past the evaluator's 600 s limit, so the name map fell back to a degraded match.
Fix: twin_info.json, built once cold with DOAB_POSE_MAP_TIMEOUT_S=5400 and DOAB_NO_WARM=1. It took 2294 s; 204 pose-map entries, no pose_map_error. It ships in the twin so the evaluator loads it instead of rebuilding.
On that real map, Release M/K resolved the clips' co-located upper/lower links ambiguously, and 2 clips failed. The evaluator fixed this in Release N (doab_eval 7bc4ab57): an ambiguous tie within one articulation now resolves to the articulation parent, so each clip moves as a whole.
Level 1 (Release N: doab_eval 7bc4ab57 / level1 9df9422c / measure_start 85838bd0 / twin_info 8b7a634c; shipped bundle; the L1 agent's goal unchanged; cold):
- n1 and n2 PASS 6/6, stable. Clip distances 0.001 / 0.039 / 0.032 / 0.042.
- Start: stable, all 6 agree.
- Remaining name_map_issues cover only clip_bin and completed_bin (no checks use them).
