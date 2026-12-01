openaoe__raw_019fe1f5...t0152: packed holographic_bag goal (fixer1af 2026-11-14; earlier work fixer1n/1w).

Problem: the isaac_pack gate failed on a bounding-box false positive (film "inside" packet_01..03 = resting contact only: nearest film
0.18-0.23 mm one-sided = rest offsets) while Level 1 passed; held for the Release L film-inside fix (shipped in Release M).
Change: goal only. Scene = the ACCEPTED film export (film_reexport/out, scene.usda 95a3f961), unchanged; twin unchanged; no check,
threshold or task change. Layout tweak (fixer1n, recorded in cfg1n_c3): the three 2.5 mm packets + nail file stacked centred in the
bag (side by side they filled 189 of 192 mm and sat 0.9 mm from the seams).
Packer: isaac_pack_new.py 73a3fc43 (shared packer after the release_settle fix; this scene does not use release_settle).
Gate under Release M (doab_eval 9187b244): PASS. Same-session L1: PASS stable.
Standalone level1.py 242f62f7 (Release M) on the bucket bundle with twin: PASS 6/6 checks, stable, 3/3 runs (m1_l1s1..3).
