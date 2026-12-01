#!/bin/bash
# warm_start.sh [N=2]: start N warm Isaac workers (each holds one Isaac slot while alive; restarted when it exits).
# warm_start.sh stop: stop them (they finish their current job). Logs: /tmp/doab_warm/logs/
N=${1:-2}; Q=${DOAB_WARM_DIR:-/tmp/doab_warm}; HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p $Q/logs
if [ "$1" = stop ]; then touch $Q/stop; echo "stop requested"; exit 0; fi
rm -f $Q/stop
for i in $(seq 1 $N); do
  nohup bash -c "while [ ! -f $Q/stop ]; do OMNI_KIT_ACCEPT_EULA=YES ~/rss/isaac/bin/python $HERE/warm_worker.py >> $Q/logs/worker_$i.log 2>&1; sleep 2; done" >/dev/null 2>&1 &
done
echo "started $N warm workers"
