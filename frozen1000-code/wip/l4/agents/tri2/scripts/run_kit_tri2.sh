#!/bin/bash
# tri2 kit v3 publish as a pool job (after tri1 run_kit.sh). Args: <sid> <jobid> <fixes_staged dir> [paired_ok text].
# Runs film kit publish_fix.sh (md5 must be 74a5553d) unchanged except its local work dir ~/rss/fixkit/<sid>_<UTC> is moved into
# this job dir (pool path rule): exactly 2 path substitutions. Inputs: in/<sid>/twin (full fixed twin), in/<sid>/goal/goal_used.json (+npys).
S=$1; J=$2; BASE=$3; POK=${4:-}; JD=$PWD; REL=${JD#$HOME}
case "$JD" in $HOME/rss/pool/*) ;; *) echo "not in ~/rss/pool: $JD"; exit 4;; esac
O=gs://rss-frozen1000-sync/jobpool/out/tri2/$J
gsutil -q cp gs://rss-frozen1000-sync/film_reexport/kit/publish_fix.sh kit_orig.sh
M=$(md5sum < kit_orig.sh | cut -c1-32)
if [ "$M" != 74a5553d9d0986e10fb334a5078b5573 ]; then echo "FAILED: live publish_fix.sh md5 $M != 74a5553d (kit changed; owner re-checks)" | gsutil -q cp - $O/RESULT.md; exit 1; fi
sed -e 's#P=\$HOME/rss/fixkit/\${S}_\$RUN#P=$HOME'$REL'/fixkit/${S}_$RUN#' \
    -e 's#/rss/fixkit/\${S}_\$RUN/work/film_reexport#'$REL'/fixkit/${S}_$RUN/work/film_reexport#' kit_orig.sh > kit_job.sh
diff kit_orig.sh kit_job.sh > kit_job.diff; [ $(grep -c '^<' kit_job.diff) = 2 ] || { echo "FAILED: relocation sed did not change exactly 2 lines" | gsutil -q cp - $O/RESULT.md; exit 1; }
T0=$(date -u +%FT%TZ)
if [ -n "$POK" ]; then export PUBLISH_PAIRED_OK="$POK"; fi
bash kit_job.sh $S in/$S/twin in/$S/goal/goal_used.json $BASE > kit.log 2>&1; RC=$?
T1=$(date -u +%FT%TZ)
gsutil -q cp kit.log kit_job.diff $O/
R=$(grep '^RESULT' kit.log | tail -1)
{ if [ $RC = 0 ]; then echo "DONE rc=0 $S $R"; else echo "FAILED rc=$RC $S $R"; fi
  echo "start $T0 end $T1 host $(hostname); kit publish_fix.sh 74a5553d (work dir relocated, see kit_job.diff); base $BASE; paired_ok '${POK}'"
  echo "live md5s: level1 $(md5sum < ~/rss/isaac_doab/level1.py|cut -c1-8) doab_eval $(md5sum < ~/rss/isaac_doab/doab_eval.py|cut -c1-8) usd_export $(md5sum < ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py|cut -c1-8)"
  echo "inputs: twin scene.py $(md5sum < in/$S/twin/scene.py|cut -c1-8) task.json $(md5sum < in/$S/twin/task.json|cut -c1-8) goal $(md5sum < in/$S/goal/goal_used.json|cut -c1-8)"
  tail -15 kit.log; } > RESULT.md
gsutil -q cp RESULT.md $O/RESULT.md
rm -rf fixkit
exit $RC
