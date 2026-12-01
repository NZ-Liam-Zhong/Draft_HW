#!/bin/bash
# fix4a (owner v3h) L1 evidence batch: robust part only, one objchk rgoal_job.sh run per scene, sequential.
# usage: fx4_wrap.sh <name> <toolkit md5> <sid>[@avoid_host] ...   (@host: CRASH retry; skipped if this runner is that host)
set -u
NAME=$1; TKM=$2; shift 2
B=gs://rss-frozen1000-sync; C=$B/jobpool/inputs/l2op/objchk; O=$B/jobpool/out/v3h/$NAME
D=$HOME/rss/pool/v3h_$NAME; mkdir -p $D; H=$(hostname); T0=$(date +%s); : > $D/lines.txt
for t in 1 2 3; do gsutil -q cp $C/rgoal_job.sh $D/rgoal_job.sh && break; sleep $((15*t)); done
[ -s $D/rgoal_job.sh ] || { printf "# %s FAILED\nhost %s\nreason: rgoal_job.sh fetch failed\n" "$NAME" "$H" > $D/RESULT.md; gsutil -q cp $D/RESULT.md $O/RESULT.md; exit 2; }
for a in "$@"; do
  sid=${a%%@*}; av=""; [ "$a" != "$sid" ] && av=${a#*@}
  if [ -n "$av" ] && [ "$H" = "$av" ]; then echo -e "$sid\tSKIPPED_SAMEHOST\t$H" >> $D/lines.txt; continue; fi
  s12=$(sed 's/^[a-z0-9_]*__//; s/raw_//; s/[^A-Za-z0-9]//g' <<< "$sid" | cut -c1-12)
  jid=rob_v3h_4_${s12}
  t1=$(date +%s); bash $D/rgoal_job.sh $jid $sid $TKM > $D/$jid.log 2>&1
  v=$(gsutil cat $B/jobpool/out/l2op/$jid/RESULT.md 2>/dev/null | grep -m1 -E 'L1 (PASS|FAIL)|NOT_RUN|FAILED' | tr '\t' ' ' | cut -c1-400)
  echo -e "$sid\t$jid\t$H\t$(( $(date +%s)-t1 ))s\t${v:-NO_RESULT}" >> $D/lines.txt
  gsutil -q cp $D/lines.txt $O/lines.txt
done
{ echo "# $NAME DONE"; echo "host $H  $(date -u +%FT%TZ)  wall $(( $(date +%s)-T0 )) s  toolkit $TKM  rgoal $(md5sum < $D/rgoal_job.sh | cut -c1-8)"; echo; cat $D/lines.txt; } > $D/RESULT.md
for t in 1 2 3; do gsutil -q cp $D/RESULT.md $D/lines.txt $O/ && break; sleep 10; done
