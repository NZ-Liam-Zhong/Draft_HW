#!/bin/bash
# finish.sh JOBID OWNER: pack outputs, write RESULT.md, upload to jobpool/out/<owner>/<jobid>/
J=$1; O=$2; cd ~/rss/pool/$J || exit 1
tar czf out.tgz run.out out toolkit_md5.txt
{ grep -q '^L1DONE' run.out && echo "# $J DONE" || echo "# $J FAILED (no L1DONE)"
  echo "host $(hostname) utc $(date -u +%FT%TZ) input_md5 $(cat in.md5 2>/dev/null) level1 $(md5sum ~/rss/isaac_doab/level1.py | cut -c1-8)"
  echo "runtime_s $(( $(date +%s) - $(cat t0 2>/dev/null || date +%s) ))"; cat run.out; } > RESULT.md
gsutil -q cp out.tgz gs://rss-frozen1000-sync/jobpool/out/$O/$J/out.tgz && gsutil -q cp RESULT.md gs://rss-frozen1000-sync/jobpool/out/$O/$J/RESULT.md && echo UPLOADED
