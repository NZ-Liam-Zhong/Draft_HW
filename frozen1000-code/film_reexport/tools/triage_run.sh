#!/bin/bash
# triage_run.sh "<sid> <prio> [ENV=VAL...]" ...: re-run listed scenes through fr_scene.sh on THIS VM, one lane, holding
# fresh claims (so no fleet worker takes them over) -- coordinator triage 2026-11-13
R=~/rss/film_reexport; B=gs://rss-frozen1000-sync/film_reexport; H=$(hostname)
for spec in "$@"; do
  set -- $spec; S=$1; P=$2; shift 2
  gsutil -q rm $B/claims/$S 2>/dev/null; echo "$H triage $(date -u +%FT%TZ)" | gsutil -q cp - $B/claims/$S
  grep -vxF $S $R/tools/wait.txt > $R/tools/wait.txt.n; mv $R/tools/wait.txt.n $R/tools/wait.txt
  env "$@" bash $R/tools/fr_scene.sh $S $P | tail -1 | cut -c1-600 >> $R/${TRIAGE_OUT:-triage.out}
done
echo LANEDONE >> $R/${TRIAGE_OUT:-triage.out}
