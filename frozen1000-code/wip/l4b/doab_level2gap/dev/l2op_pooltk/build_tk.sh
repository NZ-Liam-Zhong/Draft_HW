#!/bin/bash
# Build the L2 pool toolkit tarball from THIS VM's live fleet code (l4b) and upload it.
# usage: build_tk.sh [--upload] [OVERLAY=relpath:file ...]  -> /tmp/l2op_tk/l2tk_<md5>.tgz + MANIFEST
#   dev toolkits: OVERLAY rss/isaac_doab/level2/planner_lib.py:/path/new.py (does NOT update LATEST)
set -e
R=$HOME/rss; S=/tmp/l2op_tk/stage; rm -rf $S; mkdir -p $S/rss/isaac_doab/level2 $S/rss/isaac_doab/level2gap $S/rss/gap_src
cp -p $R/{op_start,l2op_common,group_ops,rescore_loose}.py $S/rss/
cp -p $R/isaac_doab/*.py $S/rss/isaac_doab/
cp -p $R/isaac_doab/level2/*.py $S/rss/isaac_doab/level2/
cp -p $R/isaac_doab/level2gap/*.py $S/rss/isaac_doab/level2gap/
cp -a $R/isaac_doab/level2gap/_pylib $S/rss/isaac_doab/level2gap/
rsync -a --exclude .git --exclude __pycache__ $R/gap_src/graph-as-policy $S/rss/gap_src/
UP=0; DEV=0; for a in "$@"; do case $a in --upload) UP=1;; *:*) cp -p "${a#*:}" "$S/${a%%:*}"; DEV=1; echo "overlay ${a%%:*} $(md5sum < ${a#*:} | cut -c1-8)";; esac; done
find $S -name __pycache__ -prune -exec rm -rf {} +
( cd $S && find rss -type f \( -name '*.py' -o -name '*.json' -o -name '*.md' \) ! -path '*/_pylib/*' | sort | xargs md5sum ) > $S/MANIFEST.txt
echo "built $(date -u +%FT%TZ) on $(hostname) from live fleet code; gap_src git $(git -C $R/gap_src/graph-as-policy log -1 --format=%h)" > $S/BUILD.txt
cd $S && tar cf - --sort=name --owner=0 --group=0 --mtime='2026-11-14' rss MANIFEST.txt | gzip -n > /tmp/l2op_tk/l2tk.tgz
M=$(md5sum < /tmp/l2op_tk/l2tk.tgz | cut -c1-32); mv /tmp/l2op_tk/l2tk.tgz /tmp/l2op_tk/l2tk_$M.tgz
cp $S/MANIFEST.txt /tmp/l2op_tk/MANIFEST_$M.txt
[ $DEV = 1 ] || echo "l2tk_$M.tgz $M" > /tmp/l2op_tk/LATEST
ls -la /tmp/l2op_tk/l2tk_$M.tgz; cat /tmp/l2op_tk/LATEST
grep -E 'level2/(level2|mech_runtime|planner_lib|gripper)\.py|level2gap/(mech_prims|gap_connector|run_gap|ext_patches)\.py|isaac_doab/(doab_eval|level1)\.py' $S/MANIFEST.txt | cut -c1-8,33-
if [ $UP = 1 ]; then
  T=gs://rss-frozen1000-sync/jobpool/inputs/l2op/toolkit
  gsutil -q cp /tmp/l2op_tk/l2tk_$M.tgz /tmp/l2op_tk/MANIFEST_$M.txt $T/; [ $DEV = 1 ] || gsutil -q cp /tmp/l2op_tk/LATEST $T/
fi
