#!/bin/bash
# calibrate.sh <toolkit dir> <out root> [parallel=3]: measure_start on every twins/*__isaac + *__level1 pair (copies)
TK=$1; OUT=$2; PAR=${3:-3}
W=~/rss/robosimstudio/examples/live/twins
export OMNI_KIT_ACCEPT_EULA=YES
mkdir -p $OUT
ls -d $W/*__isaac | sed 's|.*/||; s|__isaac$||' | while read s; do
  [ -d $W/${s}__level1 ] || continue
  echo $s
done > $OUT/scenes.txt
run_one() {
  s=$1; d=$OUT/$s; rm -rf $d; mkdir -p $d
  cp -r $W/${s}__level1 $d/twin; rm -f $d/twin/twin_info.json; rm -rf $d/twin/doability
  timeout 900 ~/rss/isaac/bin/python $TK/measure_start.py --bundle $W/${s}__isaac --twin $d/twin --out $d/doab > $d/ms.log 2>&1
  echo "$s $?" >> $OUT/finished.txt
}
export -f run_one; export OUT TK W
xargs -P $PAR -I{} bash -c 'run_one {}' < $OUT/scenes.txt
echo ALLDONE >> $OUT/finished.txt
