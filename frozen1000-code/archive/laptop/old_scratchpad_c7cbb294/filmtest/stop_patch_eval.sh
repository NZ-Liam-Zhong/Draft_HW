#!/bin/bash
# stop the leftover patch_eval jobs (superseded by the staged film re-export) and their Isaac children
for p in $(pgrep -f "final_sweep.sh|rejudge.sh|chain2.sh|cap_eval_near.sh|pe_tests_all.sh|pe_tests.sh"); do [ $p != $$ ] && pkill -TERM -P $p; [ $p != $$ ] && kill $p; done 2>/dev/null
for p in $(pgrep -f "filmtest/patch_eval/exp/|--bundle exp/"); do [ $p != $$ ] && kill $p; done 2>/dev/null
sleep 2; pgrep -fa "patch_eval" | grep -v stop_patch_eval | cut -c1-100
