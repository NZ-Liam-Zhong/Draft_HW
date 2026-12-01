# 39fc7ea2 twin change (fixer1ag, 2026-11-14) -- coordinator ruling 1 APPROVED: target pouch material/geometry defect
Change (scene.py only): pouch_1..5 now use entity="stock_pouch" (pouch_geometry.py: the authored expanded bottom + flat bottom
bearing patch the stock pouches have) and material STOCK_FILM (shell_young 1e7, areal_density .3, particle_radius .0035; the
STOCK_FILM line moved above the target loop, value unchanged). Size, cells (14,10), lip, seal (open), damping, colours, yaw unchanged.
Start: still open and EMPTY, flat-face-down stack at the same x/y; z pitch .0066 -> .034 (the expanded shell is 2*(.013+.0035) = 33 mm
thick; the old pitch would interpenetrate). Stack top ~.17 m; the parked fingers are at bench z ~.17 but x/y outside the stack footprint.
task.json has no vertex-index references -> unchanged.
Why: source t000/t045/t089 (f1ae/src/39_*.jpg): targets and stock are the same printed laminate stand-up pouch (same print, hang slot);
the stock already stands in the bin leaning shingled. Twin gave targets a 1 MPa/0.18 film -> filled targets buckle and fall in L1 (l7:
upright .22-.83, drift 3-9 cm). Modelling defect, not a task change.
Pipeline: film agent re-export (flat rest, full VERIFY) -> lean layout per source (goal_lean7 style) -> pack -> L1 (upright thresholds unchanged) -> stage.
