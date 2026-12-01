#!/bin/bash
# L2g_ops: ONE Isaac e2e run_gap on moved group 4 of caryx__EM1-0770 (dev copy; no --upload)
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
while :; do l=$(cut -d" " -f1 /proc/loadavg); awk -v l=$l "BEGIN{exit !(l<38.4)}" && break; sleep 30; done
echo "start $(date +%T) load $(cut -d" " -f1 /proc/loadavg)"
cd /home/test/rss/doab_level2gap/dev/l2g_ops/pipe && LEVEL2GAP_ROOT=/home/test/rss/doab_level2gap/dev/l2g_ops/root LEVEL2GAP_LIVE=/home/test/rss/doab_level2gap/dev/l2g_ops/live nice -n 5 ~/rss/robosimstudio/.venv/bin/python /home/test/rss/doab_level2gap/dev/l2g_ops/pipe/run_gap.py caryx__EM1-0770 4 --graph /home/test/rss/doab_level2gap/dev/l2g_ops/graph4 --film none --repeats 1 --record --max-seconds 300 --timeout 2400
echo "E2EDONE rc=$? $(date +%T)"
