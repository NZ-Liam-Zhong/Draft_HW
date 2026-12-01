# Lessons digest -- last 24 h (to 2026-11-06 03:16)

112 scene(s) delivered or updated; 2 still failing a gate; 24 failed an attempt and were repaired by the retry ladder; 86 passed first time.

## Failure categories

| category | still failing | repaired | covered by lint | examples |
|---|---:|---:|---|---|
| unattributed: the verdict counted no failing body or deformable (a mechanism, a soft piece moving < the drop bar, or the grain check); the attempt's export is gone | 0 | 11 | **no** | ego:043d8f038e09404986999e99d6b45312, ego:GX011169_93bf5a591ca8, ego:Video_045c047f50ce |
| rigid_drift: rigid bodies drifted past the rest bar (30 mm .. 1 m) | 0 | 10 | tip_edge, floating, rigid_overlap, roll_on_soft, rigid_in_soft | ego:2f9dfa7f797c4b9693235500961307e6, ego:GX011418_8c1a94c4f948, ego:GX011526_d795481fa76b |
| soft_moved: soft pieces thrown / fell / moved > 100 mm at rest in Isaac | 0 | 5 | soft_gap, soft_contact_small, soft_contact_large, soft_mesh | ego:GX011112_7a6367ded0f4, ego:Video_206a839b8614, ego:Video_421cc614a5a2 |
| mechanism: a mechanism moved apart / broke at rest, or failed its static check | 2 | 0 | screw_seat | ego:043d8f038e09404986999e99d6b45312, ego:Video_ef57466fad6c |
| empty_scene: no scene was built (the agent did not run) | 0 | 1 | **no** | ego:Video_9b93f77b0d80 |
| rigid_flung: a body moved >= 1 m or was thrown out in RoboSimStudio's settle | 1 | 0 | rigid_overlap, floating | ego:Video_ef57466fad6c |
| runner: the attempt could not run (page did not come up, timeout) | 0 | 1 | **no** | ego:043d8f038e09404986999e99d6b45312 |
| export_failed: the export itself failed (exception in the exporter) | 0 | 1 | scene_load | ego:Video_pitchshift_7ffde585c14e |

## Not covered by the linter: suggested rules / prompt lessons

- **unattributed** (11): run the digest with --attempts-host rss-d-u while D still keeps the attempts, or have the runner keep the failing category in the verdict
- **empty_scene** (1): runner issue (quota/page), not a lint matter
- **runner** (1): runner issue, not a lint matter

## Hand-fix notes in the window

By lesson: (none): 9; 1 soft spacing / contact distance: 51; 2 soft mesh quality: 12; 4 stacks / overlap / balance / floating: 9; 5 screw seats: 11; 6 soft kinds routed next to joins: 1; 7 mechanism checks: 2; 8 liquids / grains: 2

- egoinfinity__GX011238_b45a38532176 (hand_fix.txt): lessons **no lesson matched: candidate for a new rule**. cloth v2 passed only by making the 'high tension' cot fabric 60x softer (tri_ke 30000->500, edge_ke->0); REPORT still says 30000; not delivered
- reka__51d4c8c0-063c-4606-9c56-da7df79f0b72 (hand_fix.txt): lessons **no lesson matched: candidate for a new rule**. cloth: export no longer crashes with the current exporter, but fails Isaac and the cross-check
- egoinfinity__c1026f6a5784477bac6d6815ca2d7899 (hand_fix.txt): lessons **no lesson matched: candidate for a new rule**. EXPORTER: 4 toner snaps to printer/chassis (articulation link, printer_v2.usda) each move exactly 23.81 mm at rest in Isaac (systematic joint-frame offset?), and cabinet papers fall 250-280 mm through the articulated cab
- egoinfinity__raw_1c0747c41ba5 (hand_fix.txt): lessons **no lesson matched: candidate for a new rule**. cloth: soft fine with the cap; silver pins drift 30-37 mm at rest (rigid), roundtrip timed out
- openaoe__raw_019ff276-7c5a-43d4-82be-f79a29a8f44e_seg_1__t0054 (hand_fix.txt): lessons **no lesson matched: candidate for a new rule**. LIBRARY: cloth: soft piece goes non-finite (NaN) in Isaac at 0.5 mm; at 0.25 mm the check 'passed' with 121 km motion (checker flaw) [agent3 2026-11-06: towel goes NaN inside RSS's XPBD solver during the export settle (n
- openaoe__raw_019feaf4-bd3d-4019-94d4-2227bee837df_seg_1__t0150 (hand_fix.txt): lessons **no lesson matched: candidate for a new rule**. cloth: rigid finished_stack + liner drift ~115 mm at rest (pre-cap attempt); bags only ~56 mm
- openaoe__raw_019ff5f1-d648-4483-9a7b-a55c48c034e2_seg_2 (hand_fix.txt): lessons **no lesson matched: candidate for a new rule**. cloth: fails Isaac with the 0.5 mm cap (cross-check also failed); report not kept, re-run isaac_try to see why
- openaoe__raw_019fd66d-a926-4201-84a7-89495df0466b_seg_1__t0248 (hand_fix.txt): lessons **no lesson matched: candidate for a new rule**. retrofit v2 failed again
- openaoe__raw_150782_seg_7 (hand_fix.txt): lessons **no lesson matched: candidate for a new rule**. retrofit v2 never ran: the scene page did not come up (known slow page); rerun with a longer start-up allowance [PARKED 2026-11-06 by user decision: the page is too slow to start; not retried]
- caryx__EM1-0806 (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance, 2 soft mesh quality. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (35 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) m
- caryx__EM1-1300 (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (2 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) ma
- caryx__EM1-1338 (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (12 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) m
- egoinfinity__0c35d268dcbc46cf9ee5d81e10c6cf56 (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (19 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) m
- egoinfinity__2fa776cb6aae470aad750294fc7915d8 (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (9 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) ma
- egoinfinity__36c262a51c5c4457a00484b3f96603c2 (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (8 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) ma
- egoinfinity__4ab7e2dabcc84d09bcf1faf08adfc877 (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (18 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) m
- egoinfinity__93f66181c93549319faa84a602ae937b (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance, 2 soft mesh quality. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (32 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) m
- egoinfinity__96d097fa0fb94922b8287f894bbd18c7 (HANDFIX.md): lessons 7 mechanism checks. Added the missing task check `cover_latch == snapped` (the task opens the toner cover and closes it again; it starts latched, so the check also holds at the start; the toner-swap checks force the opening). Previous task:
- egoinfinity__GX011106_0b935a23c7fc (isaac/SOFTFIX.md): lessons 2 soft mesh quality. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (15 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) m
- egoinfinity__GX011238_b45a38532176 (HANDFIX.md): lessons 2 soft mesh quality. What was wrong: the cot fabric mesh (assets/cot_fabric.obj) had 10 zero-area triangles and 0.06-0.34 mm edges where the clipped corners met the grid; with the real 30 kN/m polyester stiffness PhysX's cloth went non-finit
- egoinfinity__GX011418_8c1a94c4f948 (HANDFIX.md): lessons 5 screw seats. This D-created twin has `cover_snap` (protective_cover_1 onto exercise_roller_1/chassis) and two loose screws, `cover_screw_1`/`cover_screw_2` (screw_1/screw_2 into protective_cover_1, seats (0, -/+.112, -.0479) flipped 
- egoinfinity__GX011529_aaca5d68211a (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (4 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) ma
- egoinfinity__GX020818_c92c43b82d44 (isaac/SOFTFIX.md): lessons 1 soft spacing / contact distance. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (6 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) ma
- egoinfinity__GX094850_0dc72d6ca2eb (isaac/SOFTFIX.md): lessons 4 stacks / overlap / balance / floating. Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (4 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) ma
- egoinfinity__Video_08923159b4a5 (HANDFIX.md): lessons 7 mechanism checks. Added the missing task check `cover_latch == snapped` (the task opens the toner cover and closes it again; it starts latched, so the check also holds at the start; the toner-swap checks force the opening). Previous task:

86 note(s); 77 match a lesson the linter encodes, 9 match none.

(42 s)
