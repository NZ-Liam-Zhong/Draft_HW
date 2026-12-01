# FIX egoinfinity__Video_d76ec4df9960 (fixer3d, 2026-11-13)
Failure: CHECK DEFECT. containment(support_ring, white_tray) >= 0.95 measured the RIGID ring by its body ORIGIN, and that origin is the leg-frame base, 0.494 m from the ring along its axis. In the real goal (ring flat in the tray, every ring collision point inside, vertex_fraction 1.0) it read 0.0. No physical pose of the ring can put its origin in the tray box.
Fix (minor check tweak, intent kept): add "mode": "full_object" to this one check, so it measures the share of the ring's collision points inside the tray box. The threshold (0.95), the objects and every other check are unchanged.
Task instruction: "put its support ring, six screws and Allen key inside the tray". final_state: "Support ring, six loose screws and Allen key are inside the tray."
Precedent: containment geometry collision_vertices (= mode full_object) in other staged fixes.
Changed files: twin/task.json only. The scene and the Isaac bundle are unchanged (staged/isaac = shipped/isaac).
