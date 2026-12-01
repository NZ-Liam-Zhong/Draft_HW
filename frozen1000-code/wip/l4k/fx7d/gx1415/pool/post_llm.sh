#!/bin/bash
# post.sh JOBID "sid:bundle sid:bundle ..." : packs inputs, uploads, writes queue file (prio 5).
J=$1; shift; G=~/rss/fx7d/gx1415; W=$G/pool/$J; rm -rf $W; mkdir -p $W/scenes
cp $G/pool/run_l1.sh $W/; : > $W/jobs.txt
for x in $1; do sid=${x%%:*}; b=${x#*:}; mkdir -p $W/scenes/$sid
  cp -rL $G/cmp/$sid/twin $G/cmp/$sid/goal.json $G/cmp/$sid/$b $W/scenes/$sid/ 2>/dev/null || { [ -d $W/scenes/$sid/twin ] || cp -rL $G/cmp/$sid/twin $W/scenes/$sid/; cp -rL $G/cmp/$sid/$b $W/scenes/$sid/; cp $G/cmp/$sid/goal.json $W/scenes/$sid/; }
  echo "$sid $b" >> $W/jobs.txt; done
cd $W/..; tar czf $J.tgz $J; M=$(md5sum $J.tgz | cut -c1-32); N=$(wc -l < $J/jobs.txt)
gsutil -q cp $J.tgz gs://rss-frozen1000-sync/jobpool/inputs/f7d/$J/$J.tgz
cat > $J.md <<MD
# Job $J (owner: fixer f7d, rss-fix-l4k)
Purpose: GX011415 wheel-friction exporter comparison: level1 on $N pre-exported bundle(s) (no export step).
Est.: 1 Isaac slot, $N run(s) x 5-20 min. Load ~2-3 cores.
## Setup (writes only under ~/rss/pool/$J/)
mkdir -p ~/rss/pool && cd ~/rss/pool && gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/f7d/$J/$J.tgz . && md5sum $J.tgz   # expect $M
tar xzf $J.tgz && rm $J.tgz && chmod +x $J/run_l1.sh
## Expected live toolkit
~/rss/isaac_doab/level1.py md5 38e81019... (run_l1.sh checks and prints "STOP: ..." otherwise: put that line in RESULT.md, FAILED_ prefix; do not patch). ~/rss/isaac/bin/python present. Reads, never modifies, the live toolkit.
## Run
cd ~/rss/pool/$J && nohup ./run_l1.sh > run.out 2>&1 &
Sequential. Done when run.out ends with L1DONE.
## Output -> gs://rss-frozen1000-sync/jobpool/out/f7d/$J/
cd ~/rss/pool/$J && tar czf out.tgz run.out out && gsutil cp out.tgz gs://rss-frozen1000-sync/jobpool/out/f7d/$J/out.tgz
RESULT.md: run.out lines, runtime, host, input md5. Success marker: RESULT.md.
MD
gsutil -q cp $J.md gs://rss-frozen1000-sync/jobpool/queue/5_f7d_$J.md && echo "posted $J md5 $M n=$N"
