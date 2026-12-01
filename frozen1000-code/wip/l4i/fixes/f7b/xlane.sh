#!/bin/bash
# xlane.sh LIST PROTO OUTDIR: old (deployed) and new (FIX_PYPATH=PROTO) re-export + measure_start + L1 per scene.
exec 9>/tmp/isaac_slot_${4:-5}; flock 9; export DOAB_SLOT_HELD=1  # hold one slot outside the suite reserve (0-3)
cd ~/rss/fixes; B=gs://rss-frozen1000-sync
while read sid; do
  [ -z "$sid" ] && continue
  C=$3/$sid; mkdir -p $3; mkdir $C 2>/dev/null || continue
  gcloud storage cp -r $B/to_gcp/doability/$sid/isaac $B/to_gcp/doability/$sid/twin $C/ > $C/pull.log 2>&1
  gcloud storage cp $B/from_gcp/doability_level1/$sid/doability/goal.json $C/goal.json >> $C/pull.log 2>&1
  for v in old new; do
    mkdir -p $C/$v/shipped $C/$v/staged; cp -a $C/isaac $C/twin $C/$v/shipped/; cp -a $C/twin $C/$v/staged/
    if [ $v = new ]; then export FIX_PYPATH=$2; else unset FIX_PYPATH; fi
    nice -n 5 taskset -c $((${4:-5}*4))-$((${4:-5}*4+3)) python3 f7b/fixv.py run $C/$v after --reexport --goal $PWD/$C/goal.json > $C/$v.out 2>&1
    rm -rf $C/$v/shipped
  done
  touch $C/done; echo "DONE $sid"
done < "$1"
echo LISTDONE
