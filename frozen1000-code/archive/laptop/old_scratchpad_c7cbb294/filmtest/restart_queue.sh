#!/bin/bash
E=~/rss/filmtest/patch_eval; cd $E
for p in $(pgrep -f "pe_tests_all.sh"); do kill $p; done
: > export_jobs2.txt
for s in $(cat priority.txt); do for v in base patched; do
  [ -f logs/$v/$s/isaac_check.log ] && continue
  pgrep -f "pe_export.sh $v $s\$" >/dev/null && continue
  echo "$v $s" >> export_jobs2.txt; done; done
wc -l < export_jobs2.txt; head -3 export_jobs2.txt
nohup bash -c "cat export_jobs2.txt | xargs -P 3 -L 1 ./pe_export.sh >> export_summary.txt 2>&1; echo ALLDONE >> export_summary.txt" > /dev/null 2>&1 &
nohup ./pe_tests_all.sh 0 2 > /dev/null 2>&1 &
nohup ./pe_tests_all.sh 1 2 > /dev/null 2>&1 &
