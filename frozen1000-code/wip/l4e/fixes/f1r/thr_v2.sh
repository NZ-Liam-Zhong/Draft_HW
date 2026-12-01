#!/bin/bash
# thr_v2.sh: the 6 threaded L2 ops x3, mech_runtime b6e9b150 (fleet) vs v2 (fixer 1r: Coulomb thread friction, slide re-frame,
# crack re-frame), 2 at a time, no upload. v2 runs under a shadow HOME (f1r/h2) whose isaac_doab has the v2 runtime.
R=~/rss/fixes/f1r/thr; G=~/rss/doab_level2gap/dev/thr632/graphs; mkdir -p $R/logs
run1() {
  var=$1; rep=$2; sid=$3; k=$4
  out=$R/root_${var}_r$rep; mkdir -p $out/live
  [ -f $out/${sid}__g$k/result.json ] && return
  if [ $var = v2 ]; then HH=/home/test/rss/fixes/f1r/h2; else HH=/home/test; fi
  HOME=$HH LEVEL2GAP_ROOT=$out LEVEL2GAP_LIVE=$out/live nice -n 5 $HH/rss/robosimstudio/.venv/bin/python $HH/rss/isaac_doab/level2gap/run_gap.py $sid $k --graph $G/$sid --repeats 1 > $R/logs/${var}_r${rep}_${sid}__g$k.log 2>&1
  echo "THR $var r$rep ${sid}__g$k $(python3 -c "import json;r=json.load(open('$out/${sid}__g$k/result.json'));x=r['runs'][-1];print('strict',x.get('valid_strict'),'relaxed',x.get('valid_relaxed'),'op',x.get('op_check_passes'))" 2>&1 | tail -1)"
}
export -f run1; export R G
for rep in 1 2 3; do while read sid k; do echo "v2 $rep $sid $k"; echo "b6 $rep $sid $k"; done < ~/rss/doab_level2gap/dev/thr632/set.txt; done | xargs -P 2 -L 1 bash -c 'run1 $0 $1 $2 $3'
echo THRDONE
