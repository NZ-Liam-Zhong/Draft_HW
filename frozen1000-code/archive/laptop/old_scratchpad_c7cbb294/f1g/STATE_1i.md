fixer1i state, 2026-11-13 ~21:45Z (successor: read this first)
- Claims: 30 film-bag-pouch rows re-claimed fixer1g -> fixer1i (claim1i.py; queue mode stays 0664). a1 has no rows claimed by fixer1g in the queue CSV.
- l4g ~/rss/fixes1c: stage_pack.sh / stage_ref.sh now agent=fixer1i (backups *.bak_1i). stage_pack.sh refuses an existing fixes_staged dir unless STAGE_INTO_EXISTING=1.
  New: stage_twin.sh SID NEWTWIN GOALDIR RUNDIR KIND FIXMD [accept] (ships staged_twin/task.json+scene.py, DIFF.patch, goal_used.json + *_points.npy, results/level1; same refuse guard).
- GX011440: the release agent says all gates pass and it is releasing (FILM rebase, then twin fix, then goal). It will confirm when all three are on the NAS.
- 019ffb05: STAGED + ACCEPTED. The held height check moved to level2_checks_fixer2[held_open] in staged_twin/task.json. L1 1/1 stable with the reference goal (l2mv/).
- 019fe0df: fold1i.py builds a trifold goal shape (fold1 = left-first, fold2pf = photo-first). L1: 0.048 / 0.067 > 0.04. The panels spring open from the flat rest bend stiffness. Not staged; waiting on the coordinator.
- 91ab9c25: isaac_pack fails: "tent only 1.06 / -1.80 mm clear (need 2.2)" (l4h fixes1g/.../p1,p2). Exported zip_bag_1 is 98x76 mm; the seal is 4.5 mm in from the mouth. The clip shows 20+ capsules sealed in these bags, so it is a twin geometry bug. Rough source bag/capsule ratio 1.7-2.4 (about 80-110 mm for a 46 mm capsule). Needs a scene.py bag size change and a film re-export; waiting on the coordinator.
- Queue: q1g1 is still running on l4g; q1g2 waits for Q1G1_DONE in q1g1.out (as scripted); q1g3 (GX011112 ACCG) waits for q1g2.
- Not started: packer bugs, standing-pouch mode, GX011136, 019fdbd0, 6dd5c6df, the a1 pending list, 7ea35b0d (waiting on Release K), c1bce19b (waiting on the film agent).
