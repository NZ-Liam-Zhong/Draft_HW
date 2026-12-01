# fixer2m state (2026-11-13 ~22:40Z). Claims: e77b8baf + 112768bd claimed_by fixer2m (queue csv). c5a5 resolved (ruling 1).
Tools: scratchpad f2m/ (copies in l4h:~/rss/fixes2/f2k): settle_pile.py, pile.py, settle_goal.py (+level1_diag.py from l4m fx4b_tools,
md5 49f8b5a0 = level1 ab0530a5 + pose dump), e77b_goal3.py (leaning row), hullpose.py, facedist.py, e77b_ybounds2.py, disc_view.py,
comp_overlap.py (MARG env), g1127.py, ontop_1127.py, l1b.sh BUNDLE GOAL OUT, rd.py. NOTE: f2k/e77b_rd.py was edited in place (takes
the result dir relative to the package now).
## e77b: DONE except row checks (Release K not live: doab_eval f2e5e8bc on all VMs at 22:1xZ). Draft: package f2m/FIX_e77b_draft.md.
 pile settled (geometry fix), flat C4 disc kept (source t~2 s shows it), y bounds -0.0452/+0.0459, upright 0.6756 (42.5 deg),
 goal f2m/goal_g3_15_settled.json: L1 x4 identical pass/stable, max lean 0.560; probes OK; start OK.
 NEXT: when ced9ece5 deploys: add row checks (upright horizontal_project true), L1 x3 + probes, overlap audit (pile moved), stage
 (VERIFY sha256 by hand), status/triage/queue rows, tell release agent a9a5d16.
## 1127 (package l4h E/eval_1__1127..., backup doab/task_rss.json.pre_f2m)
 Applied in staged: ordinal checks (map f2k/map_1127_m.json: bin_1 comp 5 along +y, bin_2 comp 1 along -y); bin_1 corner shrinks
 2 mm (boxes 1,2,4,5; comp_overlap MARG=0.004); OnTop region x +-0.1537, z 0.0536..0.0596 (ontop_fixer2m).
 Goal f2m/goal_a.json (g1127.py). L1: no mass -> all flung; mass patch only (mtest copy) -> part_4 through bin_2 floor, bin_1 flung
 -> colfix needed. Testing colfix (parts max16, bins hullonly) on mtest: f2m/l1_a_mcf.
 NEXT: if OK -> colfix on staged, probes (wrong compartment incl. corner probe), mass patch LAST, start, rest, L1 x3, stage.
## UPDATE ~23:05Z
1127: colfix applied to staged (backup scene.usda.pre_f2m_colfix), then f5_mass LAST (backup .pre_f2m_mass). L1 x3 (f2m/l1_fin1..3) 6/6 stable identical,
 start stable; probes (mtest copy, same physics) l1_neg_c4 / l1_neg_c2 / l1_neg_stack each fail the intended check.
 stg.sh launched 23:0xZ (SC=1, NASMD5 1daad11a06a2b027aad323a858a0d8c0, goal f2m/goal_a.json), output E/<1127>/f2m/stg.out. NOT YET CHECKED.
 TODO after stg: VERIFY.json base_twin_scene_sha256 by hand (= sha256 shipped/scene.usda), FIX.md, status/triage/queue rows (flock), tell release agent a9a5d16.
 mtest/ dir in the package is a scratch copy: delete before/after staging if estage packs the dir.
