#!/bin/bash
# post_pack.sh <sid> <tag> <bundle_dir with isaac/ twin/ goal/> [packer extra args]: pool job: isaac_pack (b03982aa) drape + L1 in-session, then measure_start
set -e
S=$1; TAG=$2; BD=$3; shift 3; XA="$*"
J=tri3_${TAG}_$(echo -n "$S$(date +%s%N)" | md5sum | cut -c1-6)
B=gs://rss-frozen1000-sync/jobpool; T=/tmp/tri3_jobs/$J; mkdir -p $T/$J
cp -r $BD/isaac $BD/twin $BD/goal $T/$J/; cp /home/test/rss/agents/tri3/tools/isaac_pack_b03982aa.py $T/$J/isaac_pack.py
[ -f $BD/cfg.json ] && cp $BD/cfg.json $T/$J/ && XA="$XA --cfg cfg.json"
echo "$S" > $T/$J/SID; ( cd $T && tar czf $J.tgz $J ); M=$(md5sum $T/$J.tgz | cut -d' ' -f1)
gsutil -q cp $T/$J.tgz $B/inputs/tri3/$J/$J.tgz
D=~/rss/pool/tri3_$J
cat > $T/job.md <<EOF
# Job $J (owner tri3, $(hostname))
Purpose: $S: packed-bag goal drape with isaac_pack (b03982aa) + Level 1 in the same Isaac session (live toolkit), then measure_start.
Est.: 1 Isaac slot, 20-90 min.
Runner: bash
Result: self
Timeout: ${JOB_TO:-150}
## Setup
mkdir -p $D && cd $D && rm -rf $J && gsutil -q cp $B/inputs/tri3/$J/$J.tgz . && echo "$M  $J.tgz" | md5sum -c && tar xzf $J.tgz && rm $J.tgz
## Run
cd $D/$J && export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y DOAB_POSE_MAP_TIMEOUT_S=${PM_TO:-2400} DOAB_POSE_MAP_RETRY_TIMEOUT_S=${PM_TO:-2400} && (timeout ${L1_TO:-5400} ~/rss/isaac/bin/python isaac_pack.py --bundle isaac --twin twin --goal goal/goal.json --out pack --doab ~/rss/isaac_doab $XA > pack.log 2>&1; echo "pack rc=\$?" > rc.txt; timeout ${START_TO:-1800} ~/rss/isaac/bin/python ~/rss/isaac_doab/measure_start.py --bundle isaac --twin twin --out start > start.log 2>&1; echo "start rc=\$?" >> rc.txt; md5sum ~/rss/isaac_doab/*.py > toolkit_md5.txt; md5sum isaac/scene.usda twin/task.json goal/* pack/goal.json pack/*.npy > input_md5.txt 2>/dev/null; tail -c 20000 pack.log > pack_tail.log; tar czf out.tgz pack start rc.txt toolkit_md5.txt input_md5.txt pack_tail.log; gsutil -q cp out.tgz $B/out/tri3/$J/out.tgz; if [ -f pack/level1/level1_result.json ]; then st=DONE; else st=FAILED; fi; (echo "\$st $J host=\$(hostname)"; cat rc.txt; grep -E 'level1.py|doab_eval.py' toolkit_md5.txt) > RESULT.md; gsutil -q cp RESULT.md $B/out/tri3/$J/RESULT.md)
## Output
self (out.tgz + RESULT.md uploaded by the Run command)
EOF
gsutil -q cp $T/job.md $B/queue/4_tri3_$J.md
echo "$(date -u +%FT%TZ) $S $TAG $J $M" >> /home/test/rss/agents/tri3/work/jobs.log
echo $J
