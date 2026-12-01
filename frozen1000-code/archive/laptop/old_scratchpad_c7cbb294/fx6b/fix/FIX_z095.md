holoassist__z095-july-11-22-marius_assemble (MARIUS stool assembly): screws modelled, re-exported with the deployed screw exporter (fixer6b, 2026-11-14; parked from STATE_6, assigned by the coordinator). Base: NAS /mnt/nas/Finished_Scenes/rss/<sid> (outside Usable: "screw retrofit withdrawn, screw not modelled").

Twin (staged_twin = fixer2's staged twin, fixes_staged/<sid>/staged_twin, unchanged by me):
- Fixer1's screw retrofit: the 4 seat screws, the central bolt and the central nut are rss.screw mechanisms. task.json gains 6 checks mechanism_state(<screw>_thread) == seated; the instruction and the 16 original checks are unchanged.
- Fixer2's fixes (coordinator-approved): a half-lap crossing of the two leg frames (frame_lap_{a,b}_NN collision pieces with a centre bolt bore and end-mount screw bores / head pockets); seat screws, bolt and nut colliding as components; spacers as 4-box rings with the true bore. See fixer2's FIX.md (fixes_staged/<sid>/FIX.md).
Why it failed before: Level 1 reached 21/22. level1.apply_goal left the screw carriers at their build pose when their hosts moved, and the nut-on-bolt carrier drifted 31 mm, breaking the bolt's seated weld.
Now: the deployed screw exporter (usd_export 01271686: split weld + thread frames; roundtrip 3f7e7c80) plus Release N place the carriers with their hosts. The goal is fixer2's goal_fixer2.json WITHOUT its hand-placed carrier poses (goal_used.json). Fixer2's goal with the carriers also passes 22/22 (results/level1_f2goal).
Re-export (default settle) of the twin -> staged_isaac (scene.usda 385e2fa8; NAS 26e58e0a):
- export ok; roundtrip ok; Isaac check STRICT x3 (rest drift 1.8 mm, mechanisms ok, 0 joint breaks); grain ok.
Verification (Release N: doab_eval 7bc4ab57 / level1 9df9422c / measure_start 85838bd0):
- Level 1 x2: PASS 22/22, stable, finite, 0 joint breaks. All six screws/bolt/nut seated; every containment, distance and upright check passes.
- Start: stable; 22/22 agree with holds_at_start.
Changed files: twin/scene.py, task.json, assets (48 new collision meshes + manifest.json), FIDELITY.md, REPORT.md; isaac/ replaced (new export). NAS-only agent dotfiles in twin/ (.agents/.aws/.codex/.git) and lint.json are not touched.
