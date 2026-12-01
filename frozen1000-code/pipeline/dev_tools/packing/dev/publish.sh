#!/bin/bash
# publish the pack tool to its own job-input prefix (never l2op's dirs)
cd "$(dirname "$0")"
F="pack_job.sh pack_queue.sh pack.py pack_spec.py pack_pins.py pack_routine.py mouth.py mact_source.py v3task.py robust.py robust_routine.py level2_6776e3335e78074d5844147694c35e86.py"
md5sum $F > MD5SUMS
gcloud storage cp -q $F MD5SUMS gs://rss-frozen1000-sync/jobpool/inputs/pack/ && gcloud storage ls -l gs://rss-frozen1000-sync/jobpool/inputs/pack/ | tail -15
