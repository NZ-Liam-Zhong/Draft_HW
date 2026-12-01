# FIX reka__1b4829c7-7652-42fd-b929-6e70ccf6f41a__t0635 (fixer3 -> fixer3c -> fixer3d, 2026-11-13)
Task: fit flange covers over the studs of pumps 2-4, hand-start and tighten two nuts per cover (nut_01..06_screw seated).
Failure (after fixer3's round): all six nut welds (seated) broke during settle, so the nuts read loose and drifted 64-68 mm.
Cause 1: fixer3 set the nut mated z .00175 -> .00225 meaning "+0.5 mm out". But stud +z = world -y, which points INTO the pump, so each seated nut overlapped its 5 mm cover by 0.5 mm.
Cause 2: each cover's disc collider hulls (cover_c00/c05/c06/c11, outer radius 44 mm) ran across the ear holes at +-43 mm, so in the goal pose every cover overlapped its static studs by 2.71 mm (convex-hull overlap check, overlap.py).
Fix (scene geometry only; the screw mechanism, its params, the task and the checks are unchanged):
1. scene.py: nut_NN_screw mated z = .00125. This gives 0.5 mm clearance between the seated nut and the cover plate.
2. Collision proxies of the cover asset: cover_c00/c05/c06/c11 clipped at |x| <= 38.1 mm, the ear pieces' inner hole edge. A wedge piece (cover_c00/c05/c06/c11_wedge.obj, added to assets/geometry.json "cover") keeps the disc outline outside the 4.9 mm ear-hole radius. That leaves 1.0 mm clearance to the 3.9 mm stud. The ear holes are now open, as REPORT.md says ("covers and nuts have open compound collision holes"). Tool: fixes/f3d/reka_cover_clip.py.
3. Goal (goal_used.json): nut poses moved to the new mated pose (y -0.6865 -> -0.6855). Covers are unchanged from fixer3's goal.
Result: re-export through the runner (export ok, validation ok, isaac_check ok, grain ok; roundtrip timed out as in every earlier export of this scene). Goal overlap check: 0 pairs > 0.5 mm. Level 1: 15/15 PASS, stable, no joint breaks. Start stable.
Changed twin files: scene.py, assets/geometry.json, assets/cover_c00.obj, cover_c05.obj, cover_c06.obj, cover_c11.obj, and new assets/cover_c00_wedge.obj, cover_c05_wedge.obj, cover_c06_wedge.obj, cover_c11_wedge.obj.
