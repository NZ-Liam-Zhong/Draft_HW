#!/bin/bash
# run_cmp.sh LIST SLOT : for each "group sid" line not yet done: fetch bundle+goal, extract crease values, run L1 old then on.
# Uses Isaac slot $2 (6 or 7 on l4i: outside the suite's reserved slots), cores pinned to that slot.
LIST=$1; SLOT=$2; F=~/rss/fixes/f7b; B=gs://rss-frozen1000-sync
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y DOAB_NO_WARM=1 OMP_NUM_THREADS=4
PY=~/rss/isaac/bin/python.real
exec 9>/tmp/isaac_slot_$SLOT; flock 9; export DOAB_SLOT_HELD=1
TS="taskset -c $((SLOT*4))-$((SLOT*4+3))"
while read grp sid; do
  D=$F/cmp/$sid; mkdir -p $D
  [ -f $D/done ] && continue
  ( mkdir $D/.claim ) 2>/dev/null || continue
  if [ ! -f $D/isaac/manifest.json ]; then
    gcloud storage cp -r $B/to_gcp/doability/$sid/isaac $B/to_gcp/doability/$sid/twin $D/ > $D/dl.log 2>&1
    gcloud storage cp $B/from_gcp/doability_level1/$sid/doability/goal.json $D/goal.json >> $D/dl.log 2>&1
  fi
  timeout 600 $TS $PY $F/extract_crease.py $D/twin $D/isaac/manifest.json $D/crease.json > $D/extract.log 2>&1
  [ -f $D/crease.json ] || echo '{"sheets":{},"unmatched":["EXTRACT_FAILED"]}' > $D/crease.json
  cd $D
  timeout 1500 $TS $PY ~/rss/isaac_doab/level1.py --bundle isaac --twin twin --goal goal.json --out old > old.log 2>&1
  timeout 1500 $TS $PY $F/l1_on.py crease.json --bundle isaac --twin twin --goal goal.json --out on > on.log 2>&1
  echo "$grp" > $D/done; echo "DONE $grp $sid"
done < $LIST
echo LISTDONE
