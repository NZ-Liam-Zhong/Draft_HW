#!/bin/bash
# post_sc.sh <variant> <export_timeout_s> <job_timeout_min>: fc14daef stack-collapse export-only pool job (cwd = work/<sid>/sc)
set -e
V=$1; ETO=$2; JTO=$3; PK=/home/test/rss/agents/tri3/work/stageS_pkg
B=gs://rss-frozen1000-sync/jobpool; KN=filmtk_6355aa7e81c46131a93b92c022b21c9a.tgz; KM=6355aa7e81c46131a93b92c022b21c9a
J=tri3_sS${V}_$(echo -n "fc14$V$(date +%s%N)" | md5sum | cut -c1-6); T=/tmp/tri3_jobs/$J; mkdir -p $T/$J
cp -r $V/twin $T/$J/twin; cp zstat.py scan.py bins.py $T/$J/; mkdir $T/$J/stageS; cp $PK/MD5SUMS $PK/bridge.py $PK/run_export.sh $PK/README.md $PK/stageS_robosimstudio.tgz $T/$J/stageS/; ( cd $T && tar czf $J.tgz $J ); M=$(md5sum $T/$J.tgz | cut -d' ' -f1)
gsutil -q cp $T/$J.tgz $B/inputs/tri3/$J/$J.tgz
D=~/rss/pool/tri3_$J
cat > $T/job.md <<EOF
# Job $J (owner tri3, $(hostname))
Purpose: fc14daef stack-collapse test WITH f7c2 stageS engine package (bridge 64d8c82a, not deployed; unpacked to job dir, python -P), variant $V ($(grep -o 'particle_radius=[0-9.]*' $V/twin/scene.py), $(grep -o 'cells=([0-9,]*)' $V/twin/scene.py)): film-pipe EXPORT ONLY (kit $KN, FR_EXPORT_MOD=fr_pocketsets, --settle 100, rest-bend flat), then per-pocket z stats + diag scan.py. No Isaac sim, no L1.
Est.: 1 CPU export (RSS SuperDex settle, 4 threads), 10-$((ETO/60)) min.
Runner: bash
Result: self
Timeout: $JTO
## Setup
mkdir -p $D && cd $D && rm -rf $J kit && gsutil -q cp $B/inputs/tri3/$J/$J.tgz . && echo "$M  $J.tgz" | md5sum -c && tar xzf $J.tgz && rm $J.tgz && gsutil -q cp gs://rss-frozen1000-sync/film_reexport/kit/$KN . && echo "$KM  $KN" | md5sum -c && mkdir kit && tar -C kit -xzf $KN && rm $KN && (grep -rl '/rss/film_reexport' kit/film_reexport/tools kit/film_reexport/pipe | xargs -r sed -i "s#/rss/film_reexport#/rss/pool/tri3_$J/kit/film_reexport#g")
## Run
cd $D/$J && R=$D/kit/film_reexport && P=$D/$J/stageS/pkg && PP=$D/$J/stageS/pkg:$D/kit/film_reexport/pipe:$D/kit/film_reexport/tools/hooks:\$HOME/rss/rss_real2sim_pipeline:\$HOME/rss/robosimstudio && (cd stageS && md5sum -c MD5SUMS && mkdir -p pkg && tar xzf stageS_robosimstudio.tgz -C pkg && ln -sfn \$HOME/rss/robosimstudio/assets pkg/assets && md5sum pkg/robosimstudio/engines/superdex/bridge.py) > stageS.log 2>&1; grep -q '^64d8c82a09dcad41bae3693ca58d3748 ' stageS.log && echo "bridge ok" >> stageS.log; F=\$(cd ~/rss/robosimstudio && PYTHONPATH=\$PP .venv/bin/python -P -c 'import robosimstudio;print(robosimstudio.__file__)'); echo "robosimstudio=\$F" >> stageS.log; case \$F in \$P/*) echo "using staged \$F" >> stageS.log;; *) echo "WRONG robosimstudio \$F" >> stageS.log;; esac; t0=\$(date +%s) && (cd ~/rss/robosimstudio && grep -q '^using staged' $D/$J/stageS.log && grep -q '^bridge ok' $D/$J/stageS.log && RSS_FR_REST_BEND=flat PYTHONPATH=\$PP timeout $ETO .venv/bin/python -P -m fr_pocketsets $D/$J/twin --out $D/$J/isaac --settle 100 --cloth-rest-bend flat > $D/$J/export.log 2>&1; echo "export rc=\$?" > $D/$J/rc.txt); echo "export_s=\$((\$(date +%s)-t0))" >> rc.txt; grep -E 'contact samples|Refine its cells' export.log | head -20 >> stageS.log; (~/rss/robosimstudio/.venv/bin/python zstat.py isaac/scene.usda isaac/manifest.json > zstat.txt 2>&1; ~/rss/isaac/bin/python scan.py isaac/scene.usda $V > scan.txt 2>&1; md5sum isaac/scene.usda twin/scene.py > md5.txt; tail -c 8000 export.log > export_tail.log; ~/rss/robosimstudio/.venv/bin/python bins.py isaac/scene.usda isaac/manifest.json > bins.txt 2>&1; tar czf out.tgz stageS.log bins.txt rc.txt zstat.txt zstat.json scan.txt md5.txt export_tail.log isaac/scene.usda isaac/manifest.json isaac/validation.json 2>/dev/null; gsutil -q cp out.tgz $B/out/tri3/$J/out.tgz; if [ -f isaac/scene.usda ]; then st=DONE; else st=FAILED; fi; (echo "\$st $J host=\$(hostname)"; cat rc.txt; grep -E 'using staged|WRONG|bridge ok' stageS.log; grep -c 'contact samples' stageS.log; grep -c 'Refine its cells' stageS.log; tail -1 zstat.txt; tail -3 scan.txt) > RESULT.md; gsutil -q cp RESULT.md $B/out/tri3/$J/RESULT.md)
## Output
self (out.tgz + RESULT.md uploaded by the Run command)
EOF
gsutil -q cp $T/job.md $B/queue/4_tri3_$J.md
echo "$(date -u +%FT%TZ) fc14daef sc$V $J $M" >> /home/test/rss/agents/tri3/work/jobs.log
echo $V $J
