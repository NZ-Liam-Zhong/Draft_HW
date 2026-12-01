# 019fe1eb seg_1 t0076 fix (fixer1ah, 2026-11-14)
Row: "The final run passes all five checks and is stable, but the settled goal is not a valid loaded pouch." (blue_file containment 0.)
Cause: the task pouch's film was meshed at (12,8) cells = 13.3 x 10.6 mm between particles, wider than the 12 mm, 3 mm thick nail files,
so the film settled between particles around the files (L1, Release M: both files ended ABOVE all pouch film; 0 film pts above / 12 below
the blue_file centre).
Twin change (coordinator-approved 2026-11-14, resolution increase only, not a simplification): blue_pouch cells (12,8) -> (24,16)
(6.7 x 5.3 mm). Size, material FILM, lip, seal, settle and all other pouches unchanged; task.json unchanged (no vertex indices).
Film re-export (film agent) from that twin with the ACCEPTED export's settings (RSS_SOFT_CAP 0.5, flat bag-family rest bend):
out/<sid>/isaac scene.usda 5cbed67a, VERIFY PASS (rest ok, 0 rigid over tol, max drift 16.6 mm; saved-goal L1 5/5).
Goal (recorded layout tweaks): fixer1ae's g1 layout (the two 3 mm files stacked in one cell, the soft sachet flat beside them along the
pouch; drape 4 s) + tent clearance clear_m 0.005 (run Af5, packer 71a8cdae). The packer gate flags blue_file as not yet pocketed in the
tented pre-settle state (no film inside it, film supports it); after the settle it is contained in every L1 run.
L1 (standalone level1.py on the ACCEPTED bundle 5cbed67a, twin = staged twin, Release N: level1 9df9422c, doab_eval 7bc4ab57):
PASS 5/5, stable, finite, in 3 of 3 repeats (Af5_s1..s3); the clear_m 0.004 variant also 3/3. deformable_goal_ok (no film in items).
