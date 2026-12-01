#!/bin/bash
# One-shot health check of the batch. Prints facts, then PROBLEM lines for anything that looks stalled.
R=~/rss; now=$(date +%s)
echo "time $(date -u +%FT%TZ)  load $(cut -d' ' -f1-3 /proc/loadavg)  disk_free_root $(df -h / | awk 'NR==2{print $4}')  mem_avail $(free -g | awk '/Mem/{print $7}')G"
q=$(pgrep -f "[r]unner.py --gpus [0-9,]* --per-gpu [0-9]* --agents codex"); r=$(pgrep -f "[r]etry-failed all"); f=$(pgrep -f "[f]eeder.py --round")
echo "queue_runner ${q:-DEAD}  retry_runner ${r:-none}  feeder ${f:-DEAD}"
[ -z "$q" ] && echo "PROBLEM queue runner is not running"
[ -z "$f" ] && echo "PROBLEM feeder is not running"
ready=$(ls $R/sources/*/job.json 2>/dev/null | wc -l); held=$(ls $R/sources/*/job.json.hold 2>/dev/null | wc -l)
inprog=0; for d in $R/results/*/; do [ -f $d/status.json ] && continue
  if [ -f $d/status.cut.json ] && [ ! -f $d/status.prev.json ] && [ ! -d $R/logs/$(basename $d) -o $(find $R/logs/$(basename $d) -mmin -120 | wc -l) -eq 0 ]; then
    echo "  queued again (was cut): $(basename $d)"; continue; fi
  inprog=$((inprog+1))
  if [ -f $d/status.prev.json ]; then b=$(stat -c %Z $d/status.prev.json); kind=retry; else b=$(stat -c %W $d); kind=build; fi
  st=$(( (now - b) / 60 ))
  echo "  in progress ($kind): $(basename $d) (started ${st} min ago)"
  [ $st -gt 200 ] && echo "PROBLEM $(basename $d) in progress for $st min"
done
echo "in_progress $inprog  sources_with_job $ready  held $held"
pages=$(pgrep -fc "real2sim_agent.serve"); echo "pages $pages"
for log in batch.out retry_old.out; do a=$(( (now - $(stat -c %Y $R/runner/$log)) / 60 )); echo "$log last write ${a} min ago"; done
a=$(( (now - $(stat -c %Y $R/runner/batch.out)) / 60 )); [ $a -gt 100 ] && echo "PROBLEM batch.out silent for $a min"
fin=$(find $R/results -maxdepth 2 -name status.json -mmin -60 | wc -l); echo "finished_last_hour $fin"
for p in $(pgrep -f "real2sim_agent.serve"); do e=$(ps -o etimes= -p $p | tr -d ' ');
  [ "$e" -gt 9000 ] && echo "PROBLEM page $p alive $((e/60)) min: $(ps -o args= -p $p | grep -o 'twins/[^/]*' )"; done
nvidia-smi --query-gpu=index,utilization.gpu,memory.used,memory.total --format=csv,noheader | sed 's/^/gpu /'
tail -3 $R/runner/batch.out | cut -c1-170
grep -ciE "traceback|error" $R/runner/batch.out | sed 's/^/batch.out error-ish lines total: /'
