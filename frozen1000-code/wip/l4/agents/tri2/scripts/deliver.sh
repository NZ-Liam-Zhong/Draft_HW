#!/bin/bash
# deliver.sh <sid> <goal rel> <out1> [out2 ...]: upload fix files + L1 evidence to gs://rss-frozen1000-sync/scratch/tri2/<sid>/
S=$1; G=$2; shift 2; D=~/rss/agents/tri2/runs/$S; U=gs://rss-frozen1000-sync/scratch/tri2/$S
cd $D || exit 1
st=staged_twin_tmp; rm -rf $st; mkdir -p $st
for f in task.json scene.py; do [ -f twin_fix/$f ] && [ ! -L twin_fix/$f ] && ! cmp -s twin_fix/$f twin/$f && cp twin_fix/$f $st/; done
diff -u twin/task.json twin_fix/task.json > $st.DIFF.patch; [ -f twin_fix/scene.py ] && [ ! -L twin_fix/scene.py ] && diff -u twin/scene.py twin_fix/scene.py >> $st.DIFF.patch
gsutil -q -m cp -r $st/* $U/staged_twin/
gsutil -q cp $st.DIFF.patch $U/DIFF.patch
[ -f ops.json ] && gsutil -q cp ops.json $U/check_ops.json
gsutil -q cp $G $U/goal_used.json
for o in "$@"; do for f in level1/level1_result.json start/measure_start.json; do [ -f $o/$f ] && gsutil -q cp $o/$f $U/results/$o/$f; done; done
[ -f FIX.md ] && gsutil -q cp FIX.md $U/FIX.md
gsutil ls -r $U | grep -c json
