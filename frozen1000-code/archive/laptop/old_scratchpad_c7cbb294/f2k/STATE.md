# fixer2k state (claims: c5a5/e77b/1127 rows claimed_by fixer2k; helpers f2k/qset.py, f2k/sset.py)
Work on l4h ~/rss/fixes2/E/<pkg> (tools/stg.sh lives there); f2k scripts in l4h:~/rss/fixes2/f2k (l1k.sh, row_add.py, thin_scale.py, hullcmp.py, spool_geo.py)
- c5a5 DONE 21:22Z re-staged ACCEPTED; release agent told. VERIFY base_twin_scene_sha256 patched by hand (estage omits it -> = sha256 shipped/scene.usda).
- e77b: source clip NAS 00_READY/single_arm_workflows-2026-10-13/B_partial/sorting_binning/openaoe/raw_019fd4d7-..._seg_3/raw_video.mp4; frame t=118s: compartments hold 7 discs on edge -> geometry bug. Pile discs (asset_0009) PCA 17.3 mm, 16 mm pitch, 6/compartment; parts 19 mm PCA, thin axis 13-17 deg off body z -> thin_scale.py (mesh points) not disc_fix2.
- 1127: fixer5 patch f5_mass.py on l4g ~/rss/fixes/f5/f5_mass.py (run on final scene.usda last).
## e77b progress (2026-11-13 ~21:50Z), package l4h:~/rss/fixes2/E/eval_1__e77b8baf86e146188f6bf05daa75271f (NOT staged)
Applied in staged/:
 1. thin_scale.py: part_1..7 PCA thickness 18.9-22.4 -> 17.3 mm (= pile discs asset_0009, 6/compartment at 16 mm pitch; source t=118 s shows 7 on edge per compartment). Report staged/scene.usda.thin_scale_f2k.json; backup scene.usda.pre_f2k.
 2. colfix (f2e/colfix.py, --max 16 --co 0.002 --ro 0) on part_1..7, 66-85 pieces -> 16 hulls (f2k_colfix.json). Without it the parts exploded (1000 m). Backup scene.usda.pre_f2k_colfix.
 3. checks: f2k/comp_ord_prose.py (= the l4g version with --floor-tol; the l4h f2j copy LACKS --floor-tol) --map f2k/map_e77b_k.json (all 7 *_upright) --floor-tol 0.02 --view-right 1,0,0. Upright at comp_conv 15 deg for now. task_rss backup doab/task_rss.json.pre_f2k.
Goal: f2k/e77b_goal.py (C5 row packed from the -y wall at 17.6 mm pitch with the pile axis; C4 parts in the -y gap above the fallen pile disc) -> goal_f2k_a.json / _b.json.
L1 (ga2): stable, nothing moved; the row collapses downhill (the floor slopes 8 deg toward -y) and the parts nest and lean 7-40 deg (|thin.z| 0.115-0.642). The C4 parts lean 21-28 deg.
OPEN ISSUES:
 (a) Containment false negative: the downhill part rests on the -y wall with its origin at body y -0.0413, but the box lo is -0.0395. Cause: the bin is tilted 8 deg, so the inner -y wall at origin height (z -0.010) is at -0.0507, versus the floor-cell edge at about -0.046. Proposed minor tweak: per compartment, y bounds = the most-inward inner wall over origin heights z in [-0.012, 0.010], minus hmin. Slicing gives -y wall -0.0507 -> lo -0.0420; +y wall min about 0.0514 -> hi about 0.0427.
 (b) Lean: the c780 bar (40 deg, 0.6428) is barely met (max 0.642). It needs a coordinator decision, or a better goal. A row check is not yet added (leaning nested discs: the thin axis tilts in the row plane).
 posdiag.py / posread.py on l4h trilaterate final positions via distance checks (the snapshot is broken: warm_client UnboundLocalError).
