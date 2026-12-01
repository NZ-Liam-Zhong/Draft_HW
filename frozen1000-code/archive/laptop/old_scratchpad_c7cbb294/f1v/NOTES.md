fixer1v notes (interim)
- claims: 28 rows fixer1t->fixer1v (claim1v.py). Film agent told (it reported 019fd5ca re-export rerunning on l4f, a369526d = failed try; 019ff5e2 fallback chain running).
- Harvest: 61ffc4dc x1 FAIL (gate F, hair_tie_card containment 0); 019ff0a1 z1 FAIL (gate F, unstable); 81aae g1 FAIL (gate F, unstable, charms 0);
  019fe1f5 c3 gate F / L1 pass; 6dd5c6df i1 FAIL tent -0.83, f2 FAIL tent -0.19 (need 2.20); 5c4a r4 FAIL stretch 1.37x, r4n FAIL tent 2.55<2.88.
- 019fe1f5: packets = single-layer SURFACE deformable sheets (22 pts/36 tris, 0.35 mm), bend 7.8-19.5 mm z-extent. Repack v1d (isaac_pack_f1vdbg.py dump, gate 9/1/3):
  vs live sheet triangles: packet_03 nearest film 2.78 mm (pure bbox FP); packet_01/02 nearest 0.18-0.23 mm, one side = rest-offset contact (0.1+0.1). -> HOLD for Release L.
- Hinged family diagnosis (f36866f8 i1): evaluator correct (live link poses, exact cube colliders, 6-ray hollow test in base frame; offline replica = 9/9/8 exactly with
  dumped live poses, isaac_doab_f1v test copy + /tmp/f1v_pen_end2.py on l4h). Cause: SCENE. Packer h0 = flat start film ~0.7755, case held at 0.7765; film sinks ~6 mm onto
  stock_bag (top .7688) during drape; L1 releases -> cases drop 2-6 mm, tilt 22.7/9.0/19.4 deg; film caught at hinge seam (x 15-21 mm, z 11-15 under lid cap).
  Fix try v1: cfg1v bags z .0105->.005 (layout tweak, recorded). c03acad4 n1: gate T, L1 only case_1 13 pts. bec580c8 / 8c34603b: not yet diagnosed.
