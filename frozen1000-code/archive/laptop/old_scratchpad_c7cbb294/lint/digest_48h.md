# Lessons digest -- last 48 h (to 2026-11-06 03:07)

142 scene(s) delivered or updated; 3 still failing a gate; 30 failed an attempt and were repaired by the retry ladder; 109 passed first time.

## Failure categories

| category | still failing | repaired | covered by lint | examples |
|---|---:|---:|---|---|
| rigid_drift: rigid bodies drifted past the rest bar (30 mm .. 1 m) | 0 | 15 | tip_edge, floating, rigid_overlap, roll_on_soft, rigid_in_soft | ego:208a8617c2a24e71a62d87d4aa6b127f, ego:2f9dfa7f797c4b9693235500961307e6, ego:2fa776cb6aae470aad750294fc7915d8 |
| unattributed: the verdict counted no failing body or deformable (a mechanism, a soft piece moving < the drop bar, or the grain check); the attempt's export is gone | 0 | 13 | **no** | ego:043d8f038e09404986999e99d6b45312, ego:96d097fa0fb94922b8287f894bbd18c7, ego:GX011169_93bf5a591ca8 |
| soft_moved: soft pieces thrown / fell / moved > 100 mm at rest in Isaac | 0 | 6 | soft_gap, soft_contact_small, soft_contact_large, soft_mesh | ego:GX011112_7a6367ded0f4, ego:Video_206a839b8614, ego:Video_421cc614a5a2 |
| export_failed: the export itself failed (exception in the exporter) | 1 | 2 | scene_load | ego:0ed70c2352604334af7acb7ca5c6e4e5, ego:Video_pitchshift_7ffde585c14e, ego:c1026f6a5784477bac6d6815ca2d7899 |
| mechanism: a mechanism moved apart / broke at rest, or failed its static check | 2 | 0 | screw_seat | ego:043d8f038e09404986999e99d6b45312, ego:Video_ef57466fad6c |
| empty_scene: no scene was built (the agent did not run) | 0 | 1 | **no** | ego:Video_9b93f77b0d80 |
| runner: the attempt could not run (page did not come up, timeout) | 0 | 1 | **no** | ego:043d8f038e09404986999e99d6b45312 |
| rigid_flung: a body moved >= 1 m or was thrown out in RoboSimStudio's settle | 1 | 0 | rigid_overlap, floating | ego:Video_ef57466fad6c |

## Not covered by the linter: suggested rules / prompt lessons

- **unattributed** (13): run the digest with --attempts-host rss-d-u while D still keeps the attempts, or have the runner keep the failing category in the verdict
- **empty_scene** (1): runner issue (quota/page), not a lint matter
- **runner** (1): runner issue, not a lint matter

## Hand-fix notes in the window

By lesson: (none): 5; 1 soft spacing / contact distance: 60; 2 soft mesh quality: 2; 3 rigid on cloth rolls: 1; 4 stacks / overlap / balance / floating: 5; 5 screw seats: 4; 6 soft kinds routed next to joins: 1; 7 mechanism checks: 4

- egoinfinity__54e41b59843d4b4f93b686b77d4dede2 (isaac/SOFTFIX.md): lessons **no lesson matched: candidate for a new rule**. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A minimal change to scene.py (6 lines; adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) 
- egoinfinity__GX011509_8c187fbb1f62 (isaac/SOFTFIX.md): lessons **no lesson matched: candidate for a new rule**. The soft-object fix (Isaac now uses the cloth/foam/paper's real material) made this scene fail Isaac. A minimal change to scene.py makes it pass (Isaac strict); the change is adjust.diff and the agent's account is the '#
- egoinfinity__GX021034_c0c0821e7fe6 (isaac/SOFTFIX.md): lessons **no lesson matched: candidate for a new rule**. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A minimal change to scene.py (20 lines; adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md)
- egoinfinity__ea83fcee31924b9f9243ecc0caecd256 (isaac/SOFTFIX.md): lessons **no lesson matched: candidate for a new rule**. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A minimal change to scene.py (2 lines; adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) 
- openaoe__raw_019feaf4-bd3d-4019-94d4-2227bee837df_seg_1__t0150 (HANDFIX.md): lessons **no lesson matched: candidate for a new rule**. What was wrong: finished_stack (the front-facing completed case with its snapped liner) stood alone on its 10 mm bottom edge 5.5 cm right of the receiving row; its centre of mass was ~2.5 mm from the back edge (about 1.7
- caryx__EM1-0806 (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (35 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) m
- caryx__EM1-1300 (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (2 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) ma
- caryx__EM1-1338 (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (12 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) m
- egoinfinity__0c35d268dcbc46cf9ee5d81e10c6cf56 (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (19 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) m
- egoinfinity__2fa776cb6aae470aad750294fc7915d8 (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (9 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) ma
- egoinfinity__36c262a51c5c4457a00484b3f96603c2 (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (8 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) ma
- egoinfinity__4ab7e2dabcc84d09bcf1faf08adfc877 (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (18 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) m
- egoinfinity__93f66181c93549319faa84a602ae937b (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (32 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) m
- egoinfinity__96d097fa0fb94922b8287f894bbd18c7 (HANDFIX.md): lessons 7 mechanism checks. Added the missing task check `cover_latch == snapped` (the task opens the toner cover and closes it again; it starts latched, so the check also holds at the start; the toner-swap checks force the opening). Previous task:
- egoinfinity__GX011106_0b935a23c7fc (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (15 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) m
- egoinfinity__GX011238_b45a38532176 (HANDFIX.md): lessons 2 soft mesh quality. What was wrong: the cot fabric mesh (assets/cot_fabric.obj) had 10 zero-area triangles and 0.06-0.34 mm edges where the clipped corners met the grid; with the real 30 kN/m polyester stiffness PhysX's cloth went non-finit
- egoinfinity__GX011418_8c1a94c4f948 (HANDFIX.md): lessons 5 screw seats. This D-created twin has `cover_snap` (protective_cover_1 onto exercise_roller_1/chassis) and two loose screws, `cover_screw_1`/`cover_screw_2` (screw_1/screw_2 into protective_cover_1, seats (0, -/+.112, -.0479) flipped 
- egoinfinity__GX011529_aaca5d68211a (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (4 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) ma
- egoinfinity__GX020818_c92c43b82d44 (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (6 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) ma
- egoinfinity__GX094850_0dc72d6ca2eb (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (4 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) ma
- egoinfinity__Video_08923159b4a5 (HANDFIX.md): lessons 7 mechanism checks. Added the missing task check `cover_latch == snapped` (the task opens the toner cover and closes it again; it starts latched, so the check also holds at the start; the toner-swap checks force the opening). Previous task:
- egoinfinity__Video_766a08c9787c (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (4 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) ma
- egoinfinity__c1026f6a5784477bac6d6815ca2d7899 (HANDFIX.md): lessons 1 soft spacing / contact distance. The six cabinet papers fell 230-300 mm in Isaac: the builder's settle packed them to 0.2-0.5 mm apart and pushed the lowest sheet into the cabinet top, because the paper's soft-contact distance was 0.5 mm (Isaac needs ab
- egoinfinity__dfe62ddb3a914749af7bb587e2a7e1b0 (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (2 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) ma
- egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (4 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) ma

73 note(s); 68 match a lesson the linter encodes, 5 match none.

(31 s)
