#!/bin/bash
# fixer 7e: fixer 1s staged 8b05e381 twin (rigid cards, the 30.04 mm end-card slide) and the shipped 8b05 twin:
# old (live exporter b55b3531) vs new (band pre-strain on b55b3531) re-export + measure_start (+ L1 with the shipped goal)
cd ~/rss/fixes; B=gs://rss-frozen1000-sync; SID=egoinfinity__8b05e381eb0b419486478931465e9359
for case in s1s shipped; do
  C=f7e/band/cmp_$case/$SID; mkdir -p $C
  if [ $case = shipped ] && [ ! -d $C/src ]; then
    mkdir -p $C/src; gsutil -q -m cp -r $B/to_gcp/doability/$SID/isaac $B/to_gcp/doability/$SID/twin $C/src/ > $C/pull.log 2>&1
    gsutil -q cp $B/from_gcp/doability_level1/$SID/doability/goal.json $C/goal.json >> $C/pull.log 2>&1
  fi
  for v in old new; do
    [ -f $C/$v.done ] && continue
    mkdir -p $C/$v/shipped $C/$v/staged
    if [ $case = s1s ]; then T=f7e/band/band/s1s/twin; else T=$C/src/twin; fi
    cp -a $T $C/$v/shipped/twin; cp -a $T $C/$v/staged/twin
    [ -d $C/src/isaac ] && cp -a $C/src/isaac $C/$v/shipped/isaac || cp -a $C/$v/shipped/twin /dev/null 2>/dev/null
    if [ $v = new ]; then export FIX_PYPATH=$HOME/rss/fixes/f7e/band/bandproto; else unset FIX_PYPATH; fi
    G=""; [ -f $C/goal.json ] && G="--goal $PWD/$C/goal.json"
    nice -n 5 python3 f7e/band/fixv.py run $C/$v after --reexport $G > $C/$v.out 2>&1
    touch $C/$v.done
  done
done
echo BANDDONE
