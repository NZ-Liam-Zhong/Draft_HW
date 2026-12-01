#!/bin/bash
# post_sc.sh <variant> <export_timeout_s> <job_timeout_min>: fc14daef stack-collapse export-only pool job (cwd = work/<sid>/sc)
set -e
V=$1; ETO=$2; JTO=$3
B=gs://rss-frozen1000-sync/jobpool; KN=filmtk_6355aa7e81c46131a93b92c022b21c9a.tgz; KM=6355aa7e81c46131a93b92c022b21c9a
J=tri3_sc${V}_$(echo -n "fc14$V$(date +%s%N)" | md5sum | cut -c1-6); T=/tmp/tri3_jobs/$J; mkdir -p $T/$J
cp -r $V/twin $T/$J/twin; cp zstat.py scan.py $T/$J/; ( cd $T && tar czf $J.tgz $J ); M=$(md5sum $T/$J.tgz | cut -d' ' -f1)
gsutil -q cp $T/$J.tgz $B/inputs/tri3/$J/$J.tgz
D=~/rss/pool/tri3_$J
cat > $T/job.md <<EOF
# Job $J (owner tri3, $(hostname))
Purpose: fc14daef stack-collapse experiment, variant $V ($(grep -o 'particle_radius=[0-9.]*' $V/twin/scene.py), $(grep -o 'cells=([0-9,]*)' $V/twin/scene.py)): film-pipe EXPORT ONLY (kit $KN, FR_EXPORT_MOD=fr_pocketsets, --settle 100, rest-bend flat), then per-pocket z stats + diag scan.py. No Isaac sim, no L1.
Est.: 1 CPU export (RSS SuperDex settle, 4 threads), 10-$((ETO/60)) min.
Runner: bash
Result: self
Timeout: $JTO
## Setup
mkdir -p $D && cd $D && rm -rf $J kit && gsutil -q cp $B/inputs/tri3/$J/$J.tgz . && echo "$M  $J.tgz" | md5sum -c && tar xzf $J.tgz && rm $J.tgz && gsutil -q cp gs://rss-frozen1000-sync/film_reexport/kit/$KN . && echo "$KM  $KN" | md5sum -c && mkdir kit && tar -C kit -xzf $KN && rm $KN && (grep -rl '/rss/film_reexport' kit/film_reexport/tools kit/film_reexport/pipe | xargs -r sed -i "s#/rss/film_reexport#/rss/pool/tri3_$J/kit/film_reexport#g")
## Run
cd $D/$J && R=$D/kit/film_reexport && t0=\$(date +%s) && (cd ~/rss/robosimstudio && RSS_FR_REST_BEND=flat PYTHONPATH=\$R/pipe:\$R/tools/hooks:\$HOME/rss/robosimstudio timeout $ETO .venv/bin/python -m fr_pocketsets $D/$J/twin --out $D/$J/isaac --settle 100 --cloth-rest-bend flat > $D/$J/export.log 2>&1; echo "export rc=\$?" > $D/$J/rc.txt); echo "export_s=\$((\$(date +%s)-t0))" >> rc.txt; (~/rss/robosimstudio/.venv/bin/python zstat.py isaac/scene.usda isaac/manifest.json > zstat.txt 2>&1; ~/rss/isaac/bin/python scan.py isaac/scene.usda $V > scan.txt 2>&1; md5sum isaac/scene.usda twin/scene.py > md5.txt; tail -c 8000 export.log > export_tail.log; tar czf out.tgz rc.txt zstat.txt zstat.json scan.txt md5.txt export_tail.log isaac/scene.usda isaac/manifest.json isaac/validation.json 2>/dev/null; gsutil -q cp out.tgz $B/out/tri3/$J/out.tgz; if [ -f isaac/scene.usda ]; then st=DONE; else st=FAILED; fi; (echo "\$st $J host=\$(hostname)"; cat rc.txt; tail -1 zstat.txt) > RESULT.md; gsutil -q cp RESULT.md $B/out/tri3/$J/RESULT.md)
## Output
self (out.tgz + RESULT.md uploaded by the Run command)
EOF
gsutil -q cp $T/job.md $B/queue/4_tri3_$J.md
echo "$(date -u +%FT%TZ) fc14daef sc$V $J $M" >> /home/test/rss/agents/tri3/work/jobs.log
echo $V $J
