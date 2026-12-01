#!/bin/bash
# pooljob.sh <sid> <goal rel> <outname> [twin_dir] [bundle_dir] [prio]: post a bash-runner L1(+start) job on the live toolkit.
# Inputs tarred from runs/<sid>/. Result: jobpool/out/tri2/<jobid>/{RESULT.md,out.tgz}; fetch with poolget.sh.
set -e
S=$1; GOAL=$2; OUT=$3; TW=${4:-twin}; BU=${5:-isaac}; PR=${6:-4}
R=~/rss/agents/tri2/runs/$S; G=gs://rss-frozen1000-sync/jobpool
K=$(echo $S | md5sum | cut -c1-6); J=tri2_${OUT}_$K
T=$(mktemp -d); mkdir -p $T/$J
cp -rL $R/$BU $T/$J/isaac; cp -rL $R/$TW $T/$J/twin; cp $R/$GOAL $T/$J/goal.json
gd=$(dirname $R/$GOAL); for n in $(grep -o '"[^"]*\.npy"' $R/$GOAL | tr -d '"' | sort -u); do cp $gd/$n $T/$J/ 2>/dev/null || true; done
tar czf $T/$J.tgz -C $T $J; M=$(md5sum $T/$J.tgz | cut -c1-32)
gsutil -q cp $T/$J.tgz $G/inputs/tri2/$J/$J.tgz
cat > $T/q.md <<EOF
# Job $J (owner tri2, rss-fix-l4)
Purpose: Level 1 + measure_start of $S ($OUT) on the LIVE toolkit (md5s recorded, never refused).
Est.: 1 Isaac slot, 5-40 min.
Runner: bash
Result: self
Timeout: 90
## Setup
mkdir -p ~/rss/pool/tri2_$J && cd ~/rss/pool/tri2_$J && rm -rf $J && gsutil -q cp $G/inputs/tri2/$J/$J.tgz . && echo "$M  $J.tgz" | md5sum -c && tar xzf $J.tgz && rm $J.tgz
## Run
cd ~/rss/pool/tri2_$J/$J && export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y DOAB_POSE_MAP_TIMEOUT_S=2400 DOAB_POSE_MAP_RETRY_TIMEOUT_S=2400 && (timeout 3000 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle isaac --twin twin --goal goal.json --out level1 > l1.log 2>&1; echo "l1 rc=\$?" > rc.txt; timeout 900 ~/rss/isaac/bin/python ~/rss/isaac_doab/measure_start.py --bundle isaac --twin twin --out start > start.log 2>&1; echo "start rc=\$?" >> rc.txt; md5sum ~/rss/isaac_doab/*.py > toolkit_md5.txt; tail -c 20000 l1.log > l1_tail.log; tar czf out.tgz level1 start rc.txt toolkit_md5.txt l1_tail.log; gsutil -q cp out.tgz $G/out/tri2/$J/out.tgz; if [ -f level1/level1_result.json ]; then st=DONE; else st=FAILED; fi; (echo "\$st $J host=\$(hostname)"; cat rc.txt; grep -E 'level1.py|doab_eval.py' toolkit_md5.txt) > RESULT.md; gsutil -q cp RESULT.md $G/out/tri2/$J/RESULT.md)
## Output
self (out.tgz + RESULT.md uploaded by the Run command)
EOF
gsutil -q cp $T/q.md $G/queue/${PR}_tri2_$J.md
rm -rf $T; echo "$J $S $OUT" | tee -a ~/rss/agents/tri2/work/pool_jobs.txt
