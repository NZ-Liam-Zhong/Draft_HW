# Fixer 7c state: exporter dev, film fidelity + soft/rigid contact. Hand-back 2026-11-14 ~08:10Z, for a fresh VM agent on l4g.
Parallel to fixer 1zb (a8ad70a3162e5dbd5), which owns deploys. NOTHING was deployed by 7c. Coordinator = "main".
All work is on rss-fix-l4g and rss-fix-l4k under ~/rss/fixes/f7c/ (at most 2 jobs each). Do not use l4i (gates).
Copies of the laptop-only files are on l4g ~/rss/fixes/f7c/laptop/ (pkg/, tools/, eval/, ablist.txt, abq0-3, cmp_list2.txt).
The tools are also in ~/rss/fixes/f7c/tools/ on both VMs.
Kill rule: kill by PID only (ps, then filter to ~/rss/fixes/f7c). Never `kill $(pgrep -f ...)` over ssh: it matches its own
shell (that happened once, and killed only my own calibration). `grep -v grep` hides waiters whose command contains "grep".

## 1. Root cause of the film fidelity item (puff / flatten / slump / launch)
- For SuperDex-hosted bags and sheets, usd_export `_surface_deformable` builds the PhysX material from the ClothMaterialSpec VBD
  fields (tri_ke, tri_ka, edge_ke). SuperDex never reads those fields, and on the film twins they are library defaults
  (1e4 N/m, 0.1 N m/rad). The twin's real shell (shell_young, shell_poisson, thickness) is ignored.
  - Examples: 45867f5c writes E 2.22e8 = 2*1e4*(4/3)/0.12 mm, while the twin says 5 MPa. bec580c8: Isaac E h is 18x RSS.
    0ebed0ea: 2.7x. Mailers (E 2e8, 1 mm): Isaac bending is ~10-100x too soft.
- SuperDex is a Koiter shell: membrane E h, and bending alpha+beta = D = E h^3/12(1-nu^2). I verified this with
  superdex.physics.experimental.shell_material_params_from3d_isotropic. Its rest curvature is the as-built shape.
- PhysX bending depends on solver iterations.
  - Cantilever, 1 mm E 1e7 strip, 4 mm mesh, same surfaceBendStiffness: 12% / 47% / 100% / 143% of target D at
    16 (default) / 32 / 64 / 128 iterations.
  - The defaults sleepThreshold 0.05 and settlingDamping 10 also freeze cantilevers; the calibration switches them off.
- Calibration at 64 iterations (l4k ~/rss/fixes/f7c/cal/cant4.json; tools/cant_physx.py, cases tools/cant_cases4.json):
  B = c * Sb * h^3. Values of c on strips with >= 10 elements:
  - canvas 1 mm (4 mm mesh): 0.56
  - canvas 0.6 mm (4 mm): 0.55
  - stock 1 mm E 1e7 (4 / 8 / 12 mm): 0.44 / 0.59 / 0.49
  - mailer 1 mm E 2e8 (8 / 12 mm): 0.35 / 0.50; on a 4 mm mesh still solver-limited, 0.05
  - film 0.15 mm (4 mm): 0.22
  - film 0.05 mm (4 mm): 0.32
  - Constant used: 0.42. D lands within ~0.5-1.4x of SuperDex except stiff + fine meshes; the old mapping was off 3-1000x.

## 2. The candidate package (NOT handed to 1zb: the comparison is not clean)
- l4g ~/rss/fixes/f7c/laptop/pkg/usd_export.live_fx7c.py (md5 4ad30449), base = live 01271686.
- .../pkg/usd_export.pipe_fx7c.py (md5 982bc553), base = film pipe 6927dc60 (what the film scenes are exported with).
- Built by tools/make_patch.py IN OUT, with identical hunks for both bases.
- The private pipe copies used for testing are ~/rss/fixes/f7c/pipe_old (6927dc60) and pipe_new (982bc553), on both VMs.
- What it does:
  - `_host_shell(spec)` reads the SuperDex island host_recipe actor (kind bag / shell), with the bridge's fallbacks
    (bag._BAG_SHELL, then the island shell_young / shell_poisson, 1e5 / 0.3).
  - For those sheets it writes youngsModulus E, poissonsRatio nu, surfaceThickness h, density areal/h,
    surfaceBendStiffness D/(0.42 h^3), and physxDeformableBody:solverPositionIterationCount 64.
  - The rest bend is unchanged unless RSS_SUPERDEX_SHELL_REST=1 (restShapeDefault).
  - manifest cloth[..].superdex_shell records the inputs; new counts cloth_superdex_*.
  - RSS_SUPERDEX_SHELL_MAP=0 restores the old mapping.
  - Non-SuperDex stages are unchanged: tools/nonfilm.sh + tools/usd_cmp.py on 5 f7b twins show only RSS-build float noise.
- Rest shape (the opt-in follow-up the coordinator wants):
  - It fixes the bec580c8 puff (rest peak 39-43 mm -> 2.4 mm; PhysX flat rest angles pry the sewn seams open).
  - It destabilises some packed goals: bec580c8 saved goal, same new material, flat 20/20 stable vs rest case_4 thrown
    3-16 cm (cmp/<bec>/var/new_rep, new_flat). Suspected cause: PhysX dihedral wrap at seam creases near 180 deg.
  - The OmniPhysics schema has per-pair `omniphysics:restAdjTriPairs` + `omniphysics:restBendAngles`. One option: give only
    the seam pairs explicit rest angles away from +-180.
  - Counter-evidence: on 77a9ce61 rest shape is BETTER. Packs on l4k ws/var2/<77a9>/: exp_old 8/12 and 8/12, each with
    7 seal joint breaks; exp_new (rest) 11/12 and 10/12 with 0 breaks; exp_new_flat 7/12 with 5 breaks. So the seals hold
    with rest shape.

## 3. Item 1: soft-vs-rigid penetration
- 0ebed0ea is an evaluator artefact, not physics.
  - The packed film has 0 points inside the TRUE ring convex hull; it stays 0.13-0.50 mm outside.
  - Every flagged point is in a corner of the evaluator's collider box.
  - Hull diff: l4g ~/rss/fixes/f7c/laptop/eval/doab_eval_hull.diff (+ doab_eval.fx7c_hull.py); private evaluator
    ~/rss/fixes/f7c/doab_hull.
  - Evaluator 2 (a7f35667289a6af98) accepted it. It ships as Release Q (doab_eval 9aaf819a), gating on l4i from 07:51Z.
    On a pass they deploy it and inject 0ebed0ea. They asked for any other scene whose verdict depends on hull film counts.
  - Packs on l4g ws/var/ (pack_var.sh, 1ad packer, cfg f2):
    - base, box measure: gate fails 10/2/3/2/1/2; L1 14/21.
    - base_hull: gate OK except ring_4; L1 16/21.
    - fix_hull / fixflat_hull (new material + 64 iterations, rest or flat): gate PASS; L1 19/21, stable.
    - Left: ring_3 and ring_4 have 1-4 real hull points in the L1 window.
  - Solver knobs with no effect: ring offsets / CCD, collisionPairUpdateFrequency, collisionIterationMultiplier, speculative
    CCD, sleep off. ro 0.5 mm was worse; 64-255 iterations give partial gains.
- d678405: the cases are boxes, so the penetration is real. The scene is chaotic: the same bundle and packer gave 8/15 and
  13/15. Seals break with both exporters (l4k ws/var2/<d678>/*). Unsolved.
- 84d6a129: `_soft_join` adds no collision filter between the soft patch and its rigid body (seals do, usd_export ~1654).
  Already passed to 1zb by the coordinator.
- Other scenes for this item: 6899141a, 45867f5c, 00be8c5b (fixer 3e a63b9edc62014ff0c; data on l4g ~/rss/fixes3d/<sid>/),
  cb12f671, b0d62d1d, GX011507_26a25 (fixer 1am), 91ab9c25 (film agent ae01b5308bd9551b6), 019ff5d7 (fixer 1ao
  af957990ebf64d0e9), raw_88898040 (via the film agent).
  - 3e, 1ao and the film agent want a re-run after the deploy.

## 4. Comparison
### First pass, superseded (baseline was the shipped bundle). Report: tools/cmp_report.py
- Shipped bundles used different env per scene (e.g. 91ab9c25 RSS_SOFT_UNCAP=off, 8c34603b uncap=off) and sometimes a fixed
  twin. So these numbers are NOT a fair A/B.
- 21 scenes: 2 BETTER (6489ab82, 85eb8669: rest soft peak 25->4 and 56->0 mm), 8 same, 11 WORSE. The WORSE scenes:
  - Rest ok -> fail: 84d6a129 (peak 321 mm, inner_shell 0.24 m), 8c34603b (ring 31 mm; L1 12->17/17), 91ab9c25 (charms
    up to 0.10 m, an uncap-env mismatch).
  - L1 down: 39fc7ea2 76->63/115 (old unstable, new stable, 4 breaks); 6899141a 19->12/22; 63eb4b3d 10->9/10 (2 breaks);
    bad9780a 9->7/11; de811901 6->4/11; GX011507 2->1/4; b9f27076 12->11/18.
- L1 sim_wall_s (lane-loaded, approximate): shell scenes old -> new about 1.3-3x, e.g. bec 17->47, 6489 42->71, c03a 40->80,
  de81 58->113. Shell-free scenes went 122->211 and 38->100, so part of this is VM load. CLEAN TIMING IS STILL OWED.
### Running now: the fair same-twin, same-env A/B. tools/cmp_ab.sh; report `python3 ~/rss/fixes/f7c/tools/cmp_ab_report.py`
- Per scene, from the same src twin, with the env of the shipped VERIFY.json (RSS_SOFT_*, RSS_FR_REST_BEND, FR_SETTLE):
  export old_px (pipe_old) and newx (pipe_new); production isaac_check on both; level1 on the saved goal on both.
- Output: cmp/<sid>/{old_px,newx}/{isaac,l1}; env in env_used.txt; finished scenes are marked ABDONE.
- Lists: 36 scenes in ablist.txt, round-robin into abq0..abq3. The named / WORSE scenes come first.
  - l4g: abq0 (lane PIDs 2572126 / 2573378), abq1 (2572127 / 2636447 / 2636449). Logs ~/rss/fixes/f7c/ab0.out, ab1.out.
  - l4k: abq2 (3221712 / 3221966), abq3 (3221713 / 3231064 / 3236299). Logs ab2.out, ab3.out.
  - l4k q77 runs (q77.out) are finished.
- About 15-25 min per scene per lane, so expect ~2-2.5 h from 07:55Z.
- No laptop waiters remain; poll ABDONE counts on the VMs.

## 5. Next steps (for the VM agent)
1. When the A/B lanes finish, run cmp_ab_report.py on both VMs.
2. For every WORSE scene, run tools/ab.sh SID (old_px vs new, L1 x3 each); many scenes are chaotic. Rule: no regression
   that survives repeats.
3. Clean timing: L1 sim_wall_s and isaac_check wall, old_px vs newx, measured on an otherwise idle VM, on 3 heavy film scenes
   (e.g. dde3410a, 39fc7ea2, bec580c8). The coordinator needs this for re-score capacity.
4. If rest-check failures (84d6a129, 8c34603b) or L1 drops persist under a fair A/B, isolate them with
   tools/chk_var.sh / tools/l1_var.sh on the newx bundle: iterations 16 vs 64, old vs new material, Sb x0.5 / x2. Fix, or
   narrow the scope.
5. Only when it is clean: send 1zb the diff of pkg/usd_export.live_fx7c.py vs 01271686 and of pipe_fx7c vs 6927dc60 (the
   film agent ae01b5308bd9551b6 owns the pipe), with the A/B table, the cantilever calibration and the nonfilm identity
   check. Then send the coordinator a one-paragraph user summary with the number of scenes changed.
6. Follow-up item: rest shape / seam dihedral wrap (section 2).
7. Release Q deployed: re-check 0ebed0ea with the new export plus Q, and tell evaluator 2 about other round-collider scenes.

## Tools (in ~/rss/fixes/f7c/tools on both VMs)
- vary.py: bundle USD variant editor.
- pack_var.sh: 0ebed0ea pack.
- pack_var2.sh: generic pack.
- chk_var.sh: variant + isaac_check.
- l1_var.sh: variant + L1.
- hullcheck.py: film vs true hull vs box.
- cant_physx.py / cantsum.py: cantilever calibration.
- drape_ring.py: synthetic drape test (no penetration reproduced).
- cmp_lane2.sh / cmp_report.py: first pass.
- cmp_ab.sh / cmp_ab_report.py: fair A/B.
- ab.sh: repeat A/B.
- exp_pair.sh: paired export.
- nonfilm.sh / usd_cmp.py: identity check.
- l1sum.py: L1 summary.
- make_patch.py: builds the pkg.
- introspect.py: host-recipe probe.

## Update 08:50Z (after hand-back)
- Evaluator 2 deployed Release Q at 08:45Z on 10 VMs (doab_eval 9aaf819a; l4m unreachable): hull measure is live.
- A 0ebed0ea re-score was injected, but the scene is "eval (removed from NAS)". A meaningful verdict needs a re-release with
  the exporter film fix.
- I sent evaluator 2 candidate scenes for the hull counts: cb12f671, GX011507_26a25, 91ab9c25 (charms). Box-case scenes
  should not change.
