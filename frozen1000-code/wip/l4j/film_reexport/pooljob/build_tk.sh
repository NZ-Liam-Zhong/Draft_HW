#!/bin/bash
# build_tk.sh [--upload]: film pool toolkit = ~/rss/film_reexport/{pipe,tools} (live film pipe + runners, no queues/backups/pycache).
# Name filmtk_<md5>.tgz; MANIFEST_<md5>.txt = expected shared usd_export/isaac_check md5 + md5 of every file; LATEST = "<name> <md5>".
set -e; R=~/rss/film_reexport; D=$R/pooljob/build; I=gs://rss-frozen1000-sync/jobpool/inputs/film/toolkit
rm -rf $D; mkdir -p $D
tar -C ~/rss -czf $D/tk.tgz --exclude=__pycache__ --exclude='*.bak*' --exclude='q_*.txt' --exclude='*.pyc' --sort=name --mtime='2026-01-01' --owner=0 --group=0 \
  film_reexport/pipe film_reexport/tools
M=$(md5sum $D/tk.tgz | cut -d' ' -f1); mv $D/tk.tgz $D/filmtk_$M.tgz
{ echo "shared_usd_export $(md5sum ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py | cut -d' ' -f1)"
  echo "shared_isaac_check $(md5sum ~/rss/rss_real2sim_pipeline/rss_isaac_export/isaac_check.py | cut -d' ' -f1)"
  echo "pipe_usd_export $(md5sum $R/pipe/rss_isaac_export/usd_export.py | cut -d' ' -f1)"
  echo "built $(date -u +%FT%TZ) $(hostname)"
  (cd ~/rss && find film_reexport/pipe film_reexport/tools -type f ! -path '*__pycache__*' ! -name '*.bak*' ! -name 'q_*.txt' ! -name '*.pyc' | sort | xargs md5sum); } > $D/MANIFEST_$M.txt
echo "filmtk_$M.tgz $M" > $D/LATEST; echo $M
if [ "${1:-}" = --upload ]; then gsutil -q cp $D/filmtk_$M.tgz $D/MANIFEST_$M.txt $I/; gsutil -q cp $D/LATEST $I/LATEST
  gsutil -q cp $R/pooljob/filmjob.sh $R/pooljob/film_queue.sh $R/pooljob/build_tk.sh $I/
  gsutil -q cp $R/pooljob/filmjob.sh $I/filmjob_$(md5sum $R/pooljob/filmjob.sh | cut -d" " -f1).sh; fi
