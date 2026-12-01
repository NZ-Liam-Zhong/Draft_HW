openaoe 019fd6c0 seg_1 t0249 (fixer1am, 2026-11-14). No scene change; goal = the L1 agent's final goal (unchanged). Fix-queue row 174.
Scene: the shipped NAS bundle Usable_Scenes_1278/<sid>/isaac, scene.usda md5 ddd5a432 (the human-review decision keeps the shipped bundle;
the film re-export is not used). twin/scene.py md5 fcb854fd.
History: the L1 agent's run 1 failed stability (pile_clip_104 slid 25 mm). Its final goal (run 2) also moves clip_104 into empty_tub, and run 2 was GOAL VALID.
The 2026-11-12 correction re-score read NOT_VALID because a loose pile clip slid > 20 mm (PhysX variance near the bar).
Result (Release N, doab_eval 7bc4ab57 / level1 9df9422c): standalone level1.py x3 on the shipped bundle with this goal: 6/6 pass, stable,
no joint breaks, nothing > 20 mm in all 3 runs. The worst body is pile_clip_058 (untouched central pile) at 15.4-15.9 mm, so the margin
to the 20 mm bar is about 4 mm. Recorded here: a future re-score could still flake on that clip. If one does, the next step is to
settle clip_058 at its rest pose in the goal (a minor goal-pose tweak).
NAS has no level1/doability/goal.json for this scene. Release goal_used.json there.
