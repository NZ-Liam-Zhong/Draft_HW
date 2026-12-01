#!/bin/bash
# usage: lanes.sh <jobfile> <gpu>  ; jobfile lines: "<scene> <outname> [export args...]" ; a lane takes lines atomically
JOBS=$1; GPU=$2; D=/opt/rss/rodfix
while true; do
  line=$(flock $D/jobs.lock bash -c "head -1 $JOBS; sed -i 1d $JOBS")
  [ -z "$line" ] && break
  set -- $line; S=$1; N=$2; shift 2
  echo "[$(date +%T)] start $S $N $*"
  EXPORT_ARGS="$*" $D/run.sh $S $GPU $N
  echo "[$(date +%T)] done $S $N"
done
