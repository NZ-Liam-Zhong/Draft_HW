openaoe 019ff39f seg_1: rest failure after the retrofit (fixer2, 2026-11-13). Base: current NAS copy (Finished_Scenes/rss/, LIBFIX 11-07).

1) Mechanism retrofit, kept unchanged from fixer 1's 2026-11-12 run (results/<sid>__claude/retrofit.diff):
   - service_screw_01..06 are rss.screw joins into amplifier_chassis (M3, pitch 0.5 mm, thread 5 mm, crack 0.4 N m).
   - The four internal leads are MuJoCo ball-joint capsule chains welded to the chassis (attach=).
   - The physics is MUJOCO_500HZ, with only the cloth curtain on VBD.
   - Six mechanism_state checks were added (01/02 loose, 03-06 seated); none were removed.
2) Why its verification failed (Isaac check FAIL), and the fixes:
   a) green_curtain (background cloth, top hem pinned) moved 152 mm at rest, against 100 strict / 150 relaxed. Under the retrofit's physics the export settle pulls the hung sheet out of shape. Several variants were tried:
      - hem lifted off the floor: 156 mm;
      - cloth at 2 VBD substeps: 173 mm;
      - Isaac-settled rest shape: 160 mm;
      - 35 mm narrower (1.705 m, right edge unchanged): 123 mm. This is the variant used.
      The narrowing is an empirical tweak to a background decor sheet, not an explained fix. The curtain passes the RELAXED band, the same band the shipped NAS copy passes (63 mm there under the old all-VBD physics). The film re-export (prio 3) should re-check it under the film settings.
   b) The 15 distractor loose_screws (never operated) rocked and rolled up to 23 mm at rest: a screw lying on its round head/shank has no rolling resistance in PhysX or MuJoCo, and L1 stable was false. They now collide as their box (collider='aabb'), at the same scatter (same rng). The 6 task service screws keep their mesh colliders and mechanisms.
New goal (goal_fixer2.json): service_screw_01/02 loose and lying in the collection region (0.38 m from the chassis); 03-06 seated.
Verified with the deployed evaluator:
- Export gates: validation and grain pass; Isaac check passes RELAXED (curtain 123 mm; rigid drift max ~0); roundtrip fails, as on the shipped copy.
- measure_start agrees on all 9 checks and is stable.
- Level 1: 9/9, stable, no joint breaks.
