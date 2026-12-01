#!/bin/bash
# prep.sh <sid>: staged_twin_tmp/task.json (+ DIFF) from twin_fix/task.json (task-only fixes)
cd ~/rss/agents/tri2/runs/$1 || exit 1
rm -rf staged_twin_tmp; mkdir staged_twin_tmp; cp twin_fix/task.json staged_twin_tmp/task.json
diff -u twin/task.json staged_twin_tmp/task.json > staged_twin_tmp.DIFF.patch; [ $? -eq 1 ] && echo "diff ok $(grep -c '^[-+]' staged_twin_tmp.DIFF.patch) lines"
