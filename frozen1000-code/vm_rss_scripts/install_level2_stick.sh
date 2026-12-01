#!/bin/bash
# Install the level-2 mech_runtime with the per-bond stick rule (round 3, 2026-11-13) from
# gs://rss-frozen1000-sync/migrate/level2_stick/. Atomic per file (write-then-mv); backs up mech_runtime.py once.
set -e
B=gs://rss-frozen1000-sync/migrate/level2_stick
T=$(mktemp -d)
gcloud storage cp -q $B/level2_stick_pkg.tgz $T/pkg.tgz
tar xzf $T/pkg.tgz -C $T
F=~/rss/isaac_doab/level2/mech_runtime.py
[ -f $F ] && [ ! -f $F.bak_stick1113 ] && cp -p $F $F.bak_stick1113
cd $T/rss
for f in $(find . -type f); do
  d=~/rss/$(dirname $f); mkdir -p $d
  cp $f $d/.$(basename $f).tmp && mv -f $d/.$(basename $f).tmp ~/rss/$f
done
cd ~; rm -rf $T
~/rss/isaac/bin/python -m py_compile $F && echo "$(hostname): installed; mech_runtime md5 $(md5sum $F | cut -c1-8)"
