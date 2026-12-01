#!/bin/bash
# usage: iprobe.sh <log> <probe args...>  (takes one of the 2 Isaac slots)
D=/opt/rss/rodfix; LOG=$1; shift
export OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1
while true; do for L in a b; do flock -n -E 99 $D/isaac.$L timeout 1500 /root/rss/isaac/bin/python $D/probe.py "$@" > $LOG 2>&1; rc=$?; [ $rc != 99 ] && exit $rc; done; sleep 10; done
