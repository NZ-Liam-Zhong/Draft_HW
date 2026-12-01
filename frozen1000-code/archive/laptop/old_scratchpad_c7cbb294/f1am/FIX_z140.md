holoassist z140 (fixer1am, 2026-11-14). Goal-only fix; fix-queue row 195 (fixer 1z finding). Scene unchanged.

Base: the released NAS scene Usable_Scenes_1278/<sid> (B+MOVE 2026-11-13T06:05Z): isaac/scene.usda md5 789591c7, twin/scene.py md5 5c084348.
Defect: the L1 agent goal (from_gcp/doability_level1/<sid>/doability/goal.json) set "mechanisms": {} while moving screw_top /
screw_bottom 0.2 m off their holes into the tray. The seated welds stayed enabled, so both welds broke in every exporter.
The task checks require mechanism_state(screw_*_joint) == loose, so the goal must SET that state.
Fix: goal_used.json = the L1 agent goal with "mechanisms": {"screw_top_joint": "loose", "screw_bottom_joint": "loose"}
(= fixer 1z goal_loose.json, l4g ~/rss/fixes/f1z/z140/goal_loose.json). Poses, joints and checks unchanged; nothing dropped.
Result (Release N, doab_eval 7bc4ab57 / level1 9df9422c): standalone level1.py x3 on the released bundle: 13/13 pass, stable,
no joint breaks, nothing > 20 mm (worst rack_cable seg 24 mm, rope bar 50 mm). Identical numbers in all three runs.

Supersedes fixer2's 2026-11-13T07:11Z package (staged twin + isaac, held by the release agent as a regression). It was moved
to _superseded_fixer2_20261113T0711Z/ in this folder (the move flattened its sub-folders: results/level1|start, staged_isaac/textures,
staged_twin subdirs). This package does NOT change the twin or the export: release goal_used.json only (-> <sid>/level1/doability/goal.json).
