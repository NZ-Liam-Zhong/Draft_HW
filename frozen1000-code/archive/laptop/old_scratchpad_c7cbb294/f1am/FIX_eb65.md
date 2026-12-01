egoinfinity__eb65af8a (fixer1am, 2026-11-14). Goal-only fix. Scene unchanged: the released FILM (rebase ee429802) export,
NAS Usable_Scenes_1278/<sid>/isaac, scene.usda md5 9ac7fc9f (= film_reexport/out/<sid>/isaac, ACCEPTED by the film agent).

Before: L1 was VALID 2026-11-13T20:56Z on the pre-rebase film. After the FILM rebase, the 4-run re-score was NOT SHOWN. Every check
passed in some run, but in each run 1-2 of the 4 case-in-bag checks read 0.0 because 1-9 film points ended up inside a case
collider (the L1 agent's hand-built pillow goal; which case failed varied from run to run).
Fix: the a1 packed-bag goal draped in Isaac with the shared packer (fixes1y/isaac_pack_new.py md5 71a8cdae) on the released
bundle, starting from the L1 agent goal (cases/rings at the same tray positions, case_snap_1..4 snapped, timer silenced). The packer
holds each case on the bag's bottom film, tents the top film 3 mm clear and drapes it 1.5 s. Then, with cfg
{"release_settle": {"min_s": 1, "max_s": 4}} (precedent 019fe1e1 t0131), it releases the cases and settles them (1.25 s) before the gate.
The gate is the evaluator's own code: no film point inside any case, and each case pocketed. The goal is saved after the settle.
Spare bags 1-4 (not task bags) keep their settled shape (max 1.7 mm) and are written to the goal too.
Without release_settle (run p1, same packer) the gate passed, but in L1 one film point entered case_1 after the release (16/17).
Nothing was dropped, simplified or replaced: the bags are the film bags, the cases are the snapped articulated cases, and all 17 checks are unchanged.
Result (Release N, doab_eval 7bc4ab57 / level1 9df9422c): the pack-session L1 and 3 standalone level1.py runs on the released bundle
all read 17/17, stable, no joint breaks, deformable_goal_ok.
Files: goal_used.json (md5 75c5cb55) + bag_1..4_points.npy + spare_bag_1..4_points.npy (referenced by file name, world frame,
next to goal.json); results/pack/pack_result.json; results/level1{,_run2,_run3}.

Rebase onto shared packer 3d017466 (coordinator FYI 2026-11-14; adds an opt-in flat-hinge fold and is unchanged with the keys unset):
same cfg re-run as p2r (gate FAIL: 1 film pt in case_1), p2r2 (gate PASS, L1 17/17), and p2b on the old 71a8cdae (gate FAIL).
So the pack is run-to-run variable on both versions (not a 3d017466 regression). p2r2 (goal md5 e80da799) standalone L1 x3
on the released bundle: 17/17, stable, x3. Evidence: results/rebase_3d017466/. The RELEASED goal stays goal_used.json (75c5cb55):
a fixed goal file whose own L1 3/3 is what counts. No re-release needed.
