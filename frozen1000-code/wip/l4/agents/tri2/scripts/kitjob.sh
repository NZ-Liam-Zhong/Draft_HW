#!/bin/bash
# kitjob.sh <stagedir> [paired_ok] : post kit v3 publish pool job (prio 2). inputs work/kit3/tw/<sid>, work/kit3/in/<dir>/goal
set -e
b=$1; POK=${2:-}; S=${b%__tri2}; D=~/rss/agents/tri2; G=gs://rss-frozen1000-sync/jobpool
K=$(echo $S | md5sum | cut -c1-6); J=kit3_$K
T=$(mktemp -d); mkdir -p $T/in/$S; cp -rL $D/work/kit3/tw/$S $T/in/$S/twin; cp -rL $D/work/kit3/in/$b/goal $T/in/$S/goal
tar czf $T/$J.tgz -C $T in; M=$(md5sum < $T/$J.tgz | cut -c1-32)
gsutil -q cp $T/$J.tgz $D/scripts/run_kit_tri2.sh $G/inputs/tri2/$J/
cat > $T/q.md <<EOQ
# 2_tri2_$J
Owner: tri2 (rss-fix-l4). Purpose: publish release-held fix $S via film kit v3 (coordinator 12:00Z: re-run held items with kit v3), base fixes_staged/$b. 1 Isaac slot, ~30-90 min.
Runner: bash
Result: self
Timeout: 180
## Setup
gsutil -q cp $G/inputs/tri2/$J/$J.tgz $G/inputs/tri2/$J/run_kit_tri2.sh .
echo "$M  $J.tgz" | md5sum -c
rm -rf in && tar -xzf $J.tgz && rm $J.tgz
## Run
bash run_kit_tri2.sh $S $J $b '$POK'
## Output
(Result: self) run_kit_tri2.sh uploads RESULT.md, kit.log, kit_job.diff to $G/out/tri2/$J/. Uses whatever graders are live (md5s recorded).
EOQ
gsutil -q cp $T/q.md $G/queue/2_tri2_$J.md
rm -rf $T; echo "$J $S kit3 $b" | tee -a $D/work/kit3/jobs.txt
