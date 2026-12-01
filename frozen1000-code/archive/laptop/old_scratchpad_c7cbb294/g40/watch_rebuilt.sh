#!/bin/bash
# watch_rebuilt.sh: every 30 min look for gs://rss-frozen1000-sync/rebuilt_missing/<frozen_id>/ (twin/ + isaac/); once a
# folder's object count is stable for 2 min, render it with ctl up + compare (as rss_worker.sh), at most 3 at a time.
# Output ~/g40/out/rss/<benchmark sid>.png + gs://rss-frozen1000-sync/gallery_out/rss/. Writes logs/watch.log; ALL_DONE when every id in map34.tsv is rendered.
B=gs://rss-frozen1000-sync/rebuilt_missing; M=~/g40/map34.tsv; LOG=~/g40/logs/watch.log; TW=~/rss/robosimstudio/examples/live/twins
mkdir -p ~/g40/logs ~/g40/out/rss ~/g40/rb; export OMNI_KIT_ACCEPT_EULA=YES PYTHON=$HOME/rss/robosimstudio/.venv/bin/python
render() {  # <folder name in bucket> <benchmark sid> <slot>
  f=$1; s=$2; P=$((8880+$3)); T=$TW/${s}__rebuilt; rm -rf $T; mkdir -p $T
  gsutil -q -m rsync -r $B/$f/twin $T/ || { echo "$(date -u +%FT%TZ) FAIL $s pull" >> $LOG; return; }
  chmod +x $T/ctl; cd $T; t0=$(date +%s)
  for a in 1 2 3 4 5; do rm -rf run; timeout 1500 ./ctl up --port $P --timeout 1200 > run_up.log 2>&1; u=$?; [ $u -eq 0 ] && break
    timeout 60 ./ctl quit >/dev/null 2>&1; pkill -f "[s]erve --port $P " 2>/dev/null; sleep 5; done
  timeout 600 ./ctl status --wait >> run_up.log 2>&1
  timeout 900 ./ctl compare > run_compare.log 2>&1; c=$?
  for w in $(seq 1 60); do ls run/cmp_*_beside.png >/dev/null 2>&1 && break; timeout 120 ./ctl status --wait >> run_compare.log 2>&1; sleep 20; done
  timeout 120 ./ctl quit >> run_up.log 2>&1; pkill -f "[s]erve --port $P " 2>/dev/null
  img=$(ls -t run/cmp_*_beside.png 2>/dev/null | head -1)
  if [ -n "$img" ]; then cp $img ~/g40/out/rss/$s.png; gsutil -q cp $img gs://rss-frozen1000-sync/gallery_out/rss/$s.png; touch ~/g40/rb/$s.done; st=ok; else st=FAIL; echo x >> ~/g40/rb/$s.fail; fi
  echo "$(date -u +%FT%TZ) $st $s from $f up=$u compare=$c $(( $(date +%s)-t0 ))s" >> $LOG
}
echo "$(date -u +%FT%TZ) watcher start" >> $LOG
while true; do
  # snapshot all objects twice, 2 min apart: a folder is ready when it has twin/scene.py + isaac/ and did not change
  gsutil ls "$B/**" 2>/dev/null | sed 's#.*/rebuilt_missing/##' | sort > ~/g40/rb/snap1.txt; sleep 120
  gsutil ls "$B/**" 2>/dev/null | sed 's#.*/rebuilt_missing/##' | sort > ~/g40/rb/snap2.txt
  todo=()
  while IFS=$'\t' read s bare; do
    [ -f ~/g40/rb/$s.done ] && continue
    [ -f ~/g40/rb/$s.fail ] && [ $(wc -l < ~/g40/rb/$s.fail) -ge 2 ] && continue
    for f in "$bare" "$s"; do
      grep -qx "$f/twin/scene.py" ~/g40/rb/snap2.txt && grep -q "^$f/isaac/" ~/g40/rb/snap2.txt || continue
      [ "$(grep "^$f/" ~/g40/rb/snap1.txt)" = "$(grep "^$f/" ~/g40/rb/snap2.txt)" ] || continue
      todo+=("$f $s"); break
    done
  done < $M
  if [ ${#todo[@]} -gt 0 ]; then
    echo "$(date -u +%FT%TZ) landed: ${#todo[@]}: ${todo[*]}" >> $LOG
    k=0; for x in "${todo[@]}"; do set -- $x; ( render $1 $2 $((k%3)) ) & k=$((k+1)); [ $((k%3)) -eq 0 ] && wait; done; wait
  fi
  ndone=$(ls ~/g40/rb/eval_*.done 2>/dev/null | wc -l); nall=$(grep -c ^eval_ $M)
  echo "$(date -u +%FT%TZ) poll: $ndone/$nall eval rebuilds rendered; 347354e9 rebuilt: $([ -f ~/g40/rb/egoinfinity__347354e9644a4dc1b9c3da23c5a4ba88.done ] && echo yes || echo no)" >> $LOG
  [ $ndone -ge $nall ] && { echo "$(date -u +%FT%TZ) ALL_DONE" >> $LOG; break; }
  sleep 1680
done
