# 019fe1eb seg_1 t0076 twin change (fixer1ah, 2026-11-14) -- coordinator-approved resolution increase
Change (scene.py only): the task pouch blue_pouch is meshed at cells (24,16) instead of (12,8): 6.7 x 5.3 mm instead of 13.3 x 10.6 mm
between film particles. Size (0.16 x 0.085), material FILM, lip, seal, settle, colour and every other pouch (tray_pouch_*, spare_pouch_*)
unchanged. pouch() gained an optional cells argument (default (12,8)). task.json unchanged (no vertex-index references).
Why: at 12x8 the particle spacing exceeds the 12 mm width of the 3 mm nail files, so the film settles between particles around a file:
L1 on the current bundle (Release M) had both files ABOVE all pouch film (file_02 bottom .783 > film box top .7788; 0 film pts above /
12 below the blue_file centre).
Trial export (film pipe on l4f, flat rest bend, RSS_SOFT_CAP 0.5 as the ACCEPTED export) + production isaac_check: ok + STRICT,
0 rigid over tol, max rigid drift 14.0 mm (background files), soft peaks <= 95.6 mm (background cotton sachets).
Pack (cfg_g1) + L1 on that trial bundle: gate PASS (was FAIL); file_02 contained; blue_file now pocketed (film on both sides) but 1 film
point inside it -> clearance tweak in the goal (fixer side).
