cd ~/rss/fixes; python3 fx4b_tools/mkfix_rope.py
N="fixer4c goal-only: cable at its Isaac-settled shape (relax), scene unchanged"
for F in 568fcaea7541465e97eda800fa8e8967 4638b554a98d447786f9e44b00ccb09b; do bash fx4b_tools/stage_goalonly.sh eval_1__$F $F eval_1__$F/fx4c/goal_fin.json eval_1__$F/fx4c/vf "$N" 2>&1 | grep -E "PASS|FAIL|ACCEPT"; done
F=842483a2751448829f6538342f8ae238; bash fx4b_tools/stage_goalonly.sh eval_1__$F ${F}__rope_fx4c eval_1__$F/fx4c/goal_fin.json eval_1__$F/fx4c/vf "$N" 2>&1 | grep -E "PASS|FAIL|ACCEPT"
