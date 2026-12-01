egoinfinity__26d5f0149cbb4564b69b189133dd4c96: packed work_bag goal with the hinged ring_box released inside the draped film (fixer1af 2026-11-14).

Problem: the saved doability goal puts ring_box in work_bag without a draped film: containment(ring_box, work_bag) 0.0 (L1 4/5).
A default isaac_pack goal (d1) held the box world-fixed through the drape; 5 film points ended inside the box (gate F).
Change: goal only. Scene = ACCEPTED film export (film_reexport/out, scene.usda 8202ec3e = NAS), unchanged; twin unchanged
(task.json fe5f5557 = NAS); no check, threshold or task change.
Goal e1: shared packer isaac_pack_new.py 73a3fc43 + cfg1af_e1: carried {ring: ring_box} (the ring rides inside its closed latched box;
precedent fixer1n cases) + release_settle {min 1 s, max 4 s} (precedent c03acad4/f36866f8): the box is released inside the draped film
and settles with it (1.0 s, drift 5.3 mm, tilt 4.3 deg); the goal takes the settled poses and draped film. No film through the floor:
work_bag film z min .7661 (table top ~.757; L1 containment(work_bag, left_bin) passes).
Gate under Release M (doab_eval 9187b244): PASS, no film inside any item. Same-session L1: PASS stable.
Standalone level1.py 242f62f7 (Release M) on the bucket bundle with twin: PASS 5/5 checks, stable, 3/3 runs (e1_l1m1..3).
Also gate T with clear_m 3.5 mm + release_settle (e3); clear_m alone (e2) 4 film pts (gate F).
