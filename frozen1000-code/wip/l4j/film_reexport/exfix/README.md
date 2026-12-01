# Coiled spring-cord rod export fix (film agent, 2026-11-15)
fleet_coilonly.py = fleet usd_export 629ca18c + coil fix (fleet_coil_629ca18c.diff). pipe_coilonly.py = film pipe 05fb206e + same change (pipe_coil_05fb206e.diff).
NO attachment-filter change (84d6 filter fix dropped per coordinator 20:57Z).
_rod_coil(): coil detected from rod centreline (curvature SVD axis, Kasa circle fit, >=1 turn, pitch>=1.8 r); per-capsule helical spring
bending/torsion/extension stiffness from wire d, coil D, pitch, E, G (standard close-coiled spring formulas), collider radius D/2+r,
mass by wire length, helical inertia, axial spring drive. 019ff5d7 spring_cord: D 6.6 mm, pitch 4.27 mm.
Evidence: graft/ = tri6 bundle 9f710fff with the candidate's spring_cord physics (scene.usda fe075c9a): isaac_check STRICT OK (rigid 0.03 mm
= shipped; rope drift 32.6 mm vs 17.6 mm shipped = softer coil sags). Pack (no goal) gate fails same as tri6 t6pk_d5d7a baseline (red_device containment).
rodreg/ = 4 straight-rod scenes (1873b5fd 22c56e99 GX011518 019fec67), candidate vs live, --settle 0: no stiffness/mass/drive/joint-param diffs;
only point/pose noise; live-vs-live control on 1873b5fd shows the same magnitude (3 cm poses) = RSS settle nondeterminism.
