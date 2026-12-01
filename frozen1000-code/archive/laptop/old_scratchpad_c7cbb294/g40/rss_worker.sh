#!/bin/bash
# rss_worker.sh <list> <k> <n>: pull each RSS twin from the bucket, ctl up + compare (clip camera, path tracer), upload the beside image.
L=$1; K=$2; NW=$3; P=$((8870+K)); TW=~/rss/robosimstudio/examples/live/twins; LOG=~/g40/logs/rss_w$K.log; mkdir -p ~/g40/logs ~/g40/out
export OMNI_KIT_ACCEPT_EULA=YES PYTHONFAULTHANDLER=1 PYTHON=$HOME/rss/robosimstudio/.venv/bin/python
i=0
while read s; do
  i=$((i+1)); [ $(( (i-1) % NW )) -eq $K ] || continue
  T=$TW/${s}__gallery
  [ -f $T/.rendered ] && continue
  mkdir -p $T; gsutil -q -m rsync -r ${SRC:-gs://rss-frozen1000-sync/gallery_src}/$s/twin $T/ || { echo "$(date -u +%FT%TZ) FAIL $s pull" >> $LOG; continue; }
  chmod +x $T/ctl; cd $T; t0=$(date +%s)
  for a in 1 2 3 4 5; do
    rm -rf run; timeout 1500 ./ctl up --port $P --timeout 1200 > run_up.log 2>&1; u=$?
    [ $u -eq 0 ] && break; timeout 60 ./ctl quit >/dev/null 2>&1; pkill -f "[s]erve --port $P " 2>/dev/null; sleep 5
  done
  timeout 600 ./ctl status --wait >> run_up.log 2>&1
  timeout 900 ./ctl compare > run_compare.log 2>&1; c=$?
  # the first path-traced picture in a process compiles the renderer (can outlast the 600 s reply limit): wait it out
  for w in $(seq 1 60); do ls run/cmp_*_beside.png >/dev/null 2>&1 && break; timeout 120 ./ctl status --wait >> run_compare.log 2>&1; sleep 20; done
  timeout 120 ./ctl quit >> run_up.log 2>&1
  pkill -f "[s]erve --port $P " 2>/dev/null
  img=$(ls -t run/cmp_*_beside.png 2>/dev/null | head -1)
  if [ -n "$img" ]; then cp $img ~/g40/out/$s.png; gsutil -q cp ~/g40/out/$s.png gs://rss-frozen1000-sync/gallery_out/rss/$s.png; touch $T/.rendered; st=ok; else st=FAIL; fi
  echo "$(date -u +%FT%TZ) $st $s up=$u compare=$c $(( $(date +%s)-t0 ))s" >> $LOG
done < $L
echo "$(date -u +%FT%TZ) WORKER_DONE $K" >> $LOG
