# 39fc7ea2 twin change (fixer1ah, 2026-11-14): rest-gate fix on top of fixer1ag twin_sf (ruling 1 unchanged)
Failed export (film agent, out of twin_sf): rest FAIL, the 5 target pouches in one flat stack (pitch .034) sink in Isaac by
19/38/58/77 mm (pouch_2..5 lowest-point drop; strict limit 50 mm). Cause: the expanded stock_pouch shell (33 mm, authored gusset bulge)
holds its shape in RoboSimStudio (the export start is already at rest there: a 600-frame RSS settle exports the same state and fails
the same way) but flattens under load in Isaac; each pouch above adds ~19 mm.
Change (scene.py only): the five empty targets lie in TWO short flat stacks side by side in the same central patch instead of one
5-high stack: pouch_1..3 at y -0.07, pouch_4..5 at y +0.07 (x -0.025 + k*0.002, z 0.017 + k*0.034 as before), yaw 0 (was 20 deg) so
both stacks fit between the bins (y -0.135..+0.135; right-bin wall -0.16, left bin +0.19). Entity stock_pouch, STOCK_FILM, size, cells,
lip, seal (open), damping, colours unchanged. task.json unchanged (no vertex-index references).
Trial export (film pipe on l4f, flat rest bend, settle 100) + production isaac_check: rest ok, STRICT ok, 0 rigid over tol; worst soft
drop 42 mm (pouch_3), peak 49 mm.
Why minor: start layout only (empty pouches stacked flat in the centre, as the source); goal, checks and thresholds unchanged.
