#!/bin/bash
# collect_loop.sh: run collect_vm.sh every 15 min (l4j). Stop: kill the PID in collect_loop.pid
cd ~/rss/film_reexport/collect; echo $$ > collect_loop.pid
while true; do timeout 3000 nice -n 19 bash collect_vm.sh > collect_last.tmp 2>&1; mv collect_last.tmp collect_last.out; sleep 900; done
