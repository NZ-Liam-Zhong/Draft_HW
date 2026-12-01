#!/bin/bash
# runner_reload.sh VM ZONE: sync pool_runner.sh + config, then restart ONLY the pool_runner loop (by its flock-holder PID).
# Running jobs keep running: they are background children; the new loop's requeue_own skips claims whose pid is alive.
VM=$1; Z=$2; H=$VM.$Z.domino-514406; T=~/rss_coordinator/tools
bash $T/vm_sync.sh $VM < /dev/null 2>&1 | grep -E 'SYNC  (pool_runner|config)|rc=' | tail -3
timeout 60 ssh -n -o BatchMode=yes $H '
R=~/rss/pool_runner; before=$(ls $R/run/*.pid 2>/dev/null | wc -l)
for p in $(fuser $R/runner2.flock 2>/dev/null); do [ "$(ps -o comm= -p $p)" = bash ] && grep -q "pool_runner.sh" /proc/$p/cmdline 2>/dev/null && kill $p; done
sleep 2; cd $R && (setsid nohup bash $R/pool_runner.sh loop >/dev/null 2>&1 < /dev/null &); sleep 15
echo "$(hostname) jobs_before=$before jobs_now=$(ls $R/run/*.pid 2>/dev/null | wc -l) $(grep "loop start" $R/runner.log | tail -1 | cut -c1-80)"'
