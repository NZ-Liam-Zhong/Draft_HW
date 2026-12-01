#!/bin/bash
# mkjob.sh <sid> <tag> <bundle_dir(local, has isaac/ twin/ goal/)>  -> posts prio-4 bash L1+start job
set -e
S=$1; TAG=$2; BD=$3
J=tri3_${TAG}_$(echo -n "$S$(date +%s)" | md5sum | cut -c1-6)
B=gs://rss-frozen1000-sync/jobpool
T=/tmp/tri3_jobs/$J; rm -rf $T; mkdir -p $T/$J
if [ -d $BD/pkg ]; then cp -r $BD/pkg $T/$J/; A="--bundle pkg --task pkg/doab/task_rss.json --info pkg/doab/doab_info.json"; MI="pkg/scene.usda pkg/doab/task_rss.json"; else cp -r $BD/isaac $BD/twin $T/$J/; A="--bundle isaac --twin twin"; MI="isaac/scene.usda twin/task.json"; fi
cp -r $BD/goal/. $T/$J/
echo "$S" > $T/$J/SID
( cd $T && tar czf $J.tgz $J )
M=$(md5sum $T/$J.tgz | cut -d' ' -f1)
gsutil -q cp $T/$J.tgz $B/inputs/tri3/$J/$J.tgz
cat > $T/job.md <<EOF
# Job $J (owner tri3, $(hostname))
Purpose: Level 1 + measure_start of $S ($TAG) on the LIVE toolkit (md5s recorded, never refused).
Est.: 1 Isaac slot, 5-40 min.
Runner: bash
Result: self
Timeout: ${JOB_TO:-90}
## Setup
mkdir -p ~/rss/pool/tri3_$J && cd ~/rss/pool/tri3_$J && rm -rf $J && gsutil -q cp $B/inputs/tri3/$J/$J.tgz . && echo "$M  $J.tgz" | md5sum -c && tar xzf $J.tgz && rm $J.tgz
## Run
cd ~/rss/pool/tri3_$J/$J && export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y DOAB_POSE_MAP_TIMEOUT_S=${PM_TO:-2400} DOAB_POSE_MAP_RETRY_TIMEOUT_S=${PM_TO:-2400} && (timeout ${L1_TO:-3000} ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py $A --goal goal.json --out level1 > l1.log 2>&1; echo "l1 rc=\$?" > rc.txt; timeout ${START_TO:-900} ~/rss/isaac/bin/python ~/rss/isaac_doab/measure_start.py $A --out start > start.log 2>&1; echo "start rc=\$?" >> rc.txt; md5sum ~/rss/isaac_doab/*.py > toolkit_md5.txt; md5sum $MI goal.json *.npy > input_md5.txt 2>/dev/null; tail -c 20000 l1.log > l1_tail.log; tar czf out.tgz level1 start rc.txt toolkit_md5.txt input_md5.txt l1_tail.log; gsutil -q cp out.tgz $B/out/tri3/$J/out.tgz; if [ -f level1/level1_result.json ]; then st=DONE; else st=FAILED; fi; (echo "\$st $J host=\$(hostname)"; cat rc.txt; grep -E 'level1.py|doab_eval.py' toolkit_md5.txt) > RESULT.md; gsutil -q cp RESULT.md $B/out/tri3/$J/RESULT.md)
## Output
self (out.tgz + RESULT.md uploaded by the Run command)
EOF
gsutil -q cp $T/job.md $B/queue/4_tri3_$J.md
echo "$(date -u +%FT%TZ) $S $TAG $J $M" >> /home/test/rss/agents/tri3/work/jobs.log
echo $J
