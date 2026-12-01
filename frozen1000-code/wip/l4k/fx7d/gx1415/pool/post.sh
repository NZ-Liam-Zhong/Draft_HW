#!/bin/bash
# post.sh JOBID "sid:bundle sid:bundle ..." : packs inputs, uploads, writes queue file (prio 5).
J=$1; shift; G=~/rss/fx7d/gx1415; W=$G/pool/$J; rm -rf $W; mkdir -p $W/scenes
cp $G/pool/run_l1.sh $G/pool/finish.sh $W/; : > $W/jobs.txt
for x in $1; do sid=${x%%:*}; b=${x#*:}; mkdir -p $W/scenes/$sid
  cp -rL $G/cmp/$sid/twin $G/cmp/$sid/goal.json $G/cmp/$sid/$b $W/scenes/$sid/ 2>/dev/null || { [ -d $W/scenes/$sid/twin ] || cp -rL $G/cmp/$sid/twin $W/scenes/$sid/; cp -rL $G/cmp/$sid/$b $W/scenes/$sid/; cp $G/cmp/$sid/goal.json $W/scenes/$sid/; }
  echo "$sid $b" >> $W/jobs.txt; done
cd $W/..; tar czf $J.tgz $J; M=$(md5sum $J.tgz | cut -c1-32); N=$(wc -l < $J/jobs.txt)
gsutil -q cp $J.tgz gs://rss-frozen1000-sync/jobpool/inputs/f7d/$J/$J.tgz
cat > $J.md <<MD
# Job $J (owner: fixer f7d, rss-fix-l4k)
Runner: bash
Result: self
Purpose: wheel-friction exporter comparison: level1 on $N pre-exported bundle(s). Est.: 1 Isaac slot, $N x 5-60 min, 2-3 cores.
Toolkit: accepts whatever ~/rss/isaac_doab/level1.py is live and records md5s in toolkit_md5.txt (base and dev use the same file) and ~/rss/isaac/bin/python. Writes only under ~/rss/pool/$J/.
## Setup
mkdir -p ~/rss/pool && cd ~/rss/pool && rm -rf $J $J.tgz && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7d/$J/$J.tgz . && echo "$M  $J.tgz" | md5sum -c && tar xzf $J.tgz && rm $J.tgz && echo $M > $J/in.md5 && date +%s > $J/t0 && chmod +x $J/run_l1.sh $J/finish.sh
## Run
cd ~/rss/pool/$J && ./run_l1.sh > run.out 2>&1; bash ~/rss/pool/$J/finish.sh $J f7d
## Output
finish.sh uploads out.tgz and RESULT.md (first line '# $J DONE' or FAILED) to gs://rss-frozen1000-sync/jobpool/out/f7d/$J/
MD
gsutil -q cp $J.md gs://rss-frozen1000-sync/jobpool/queue/5_f7d_$J.md && echo "posted $J md5 $M n=$N"
