#!/bin/bash
# runs pe_tests.sh on every soft scene (order: priority.txt) once both its exports are checked; worker k of n
k=$1; n=$2; E=~/rss/filmtest/patch_eval; cd $E
done_export() { for v in base patched; do [ -f logs/$v/$1/isaac_check.log ] || return 1; done
  pgrep -f "rss_isaac_export.*/$1( |$)|isaac_check.py .*/$1( |$)" >/dev/null && return 1; return 0; }
i=0
for s in $(cat priority.txt); do
  i=$((i+1)); [ $(( i % n )) -eq $k ] || continue
  grep -q "^$s tests done" tests_summary.txt 2>/dev/null && continue
  pgrep -f "pe_tests.sh $s" >/dev/null && continue
  until done_export $s; do sleep 30; done
  ./pe_tests.sh $s >> tests_summary.txt 2>&1
done
echo "WORKER $k DONE" >> tests_summary.txt
