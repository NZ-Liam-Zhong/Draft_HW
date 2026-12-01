#!/bin/bash
# pre_lane.sh LIST SLOT: fetch + extract crease values for each scene, then precheck.py over the list (one Isaac app).
LIST=$1; SLOT=$2; F=~/rss/fixes/f7b; B=gs://rss-frozen1000-sync
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y DOAB_NO_WARM=1 OMP_NUM_THREADS=4
PY=~/rss/isaac/bin/python.real
exec 9>/tmp/isaac_slot_$SLOT; flock 9; export DOAB_SLOT_HELD=1
TS="taskset -c $((SLOT*4))-$((SLOT*4+3))"
while read grp sid; do
  D=$F/cmp/$sid; mkdir -p $D
  if [ ! -f $D/isaac/manifest.json ]; then
    gcloud storage cp -r $B/to_gcp/doability/$sid/isaac $B/to_gcp/doability/$sid/twin $D/ > $D/dl.log 2>&1
    gcloud storage cp $B/from_gcp/doability_level1/$sid/doability/goal.json $D/goal.json >> $D/dl.log 2>&1
  fi
  [ -f $D/crease.json ] || timeout 600 $TS $PY $F/extract_crease.py $D/twin $D/isaac/manifest.json $D/crease.json > $D/extract.log 2>&1
  [ -f $D/crease.json ] || echo '{"sheets":{},"unmatched":["EXTRACT_FAILED"]}' > $D/crease.json
done < $LIST
timeout 7200 $TS $PY $F/precheck.py $LIST $F/precheck_$(basename $LIST .txt).jsonl > $F/precheck_$(basename $LIST .txt).log 2>&1
echo PREDONE
