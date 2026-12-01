openaoe__raw_019fe1e1-dfd2-432c-a17a-8f0ce8e25bf0_seg_1__t0131 -- goal-only fix (fixer1aj, 2026-11-14; continues fixer1y / fixer1ad)
Scene: the ACCEPTED film export (bundle 77095cc4, gs://rss-frozen1000-sync/film_reexport/out/<sid>/isaac), unchanged.
Goal: a1 packed-bag goal built in Isaac by the SHARED packer isaac_pack_new.py 73a3fc43 (fixer1ac release_settle with
other deformables re-attached at their live shape), cfg {"release_settle": {"min_s": 1.0, "max_s": 4.0}} (run n2):
the bag film is draped over the held items, the items are then released inside the draped film and the settled state
(items, all deformables, seal strips) is written as the goal. No check dropped, no proxy, no rigid stand-in: every
pouch/sachet stays an FEM deformable and blue_pouch_seal stays a modelled seal mechanism.
Evaluator: Release M (doab_eval 9187b244, level1 242f62f7).
Results:
- pack gate PASS (no film point of any bag inside any item; film on both sides of each contained item); release settled in 2.0 s.
- standalone Level 1 on the accepted bundle with goal_used.json, 3 runs: 4/4 checks (blue_pouch, sachet_14, sachet_18
  contained 1.0; blue_pouch_seal closed), stable, no joint breaks, no deformable interpenetration, nothing moved > 20 mm.
History: under Release K with fixer1ad's packer copies, release_settle broke blue_pouch_seal (3 joints) in every run, and
without release_settle the sachets failed. On 73a3fc43 + Release M the seal holds in every run (n1, n2, 3x standalone).
Run n1 (same cfg) did not settle by max_s 4 s and its gate refused it (not staged); n2 is the staged goal.
