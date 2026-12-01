#!/bin/bash
# Install Level 2 harness + level2op tooling on this VM from gs://rss-frozen1000-sync/migrate/level2op/ (2026-11-13).
# Atomic per file (write-then-mv). Usage: bash install_level2op.sh
set -e
B=gs://rss-frozen1000-sync/migrate/level2op
T=$(mktemp -d)
gcloud storage cp -q $B/level2op_pkg.tgz $T/pkg.tgz
tar xzf $T/pkg.tgz -C $T
cd $T/rss
for f in $(find . -type f); do
  d=~/rss/$(dirname $f); mkdir -p $d
  cp $f $d/.$(basename $f).tmp && mv -f $d/.$(basename $f).tmp ~/rss/$f
done
cd ~; rm -rf $T
echo "$(hostname): installed; mech_runtime md5 $(md5sum ~/rss/isaac_doab/level2/mech_runtime.py | cut -c1-8)"
