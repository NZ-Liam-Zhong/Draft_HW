#!/bin/bash
# Install the deterministic Level 2 pick-and-place planner (no LLM) from gs://rss-frozen1000-sync/migrate/planner/.
# Files: ~/rss/isaac_doab/level2/{planner.py (CLI), planner_lib.py (routine body), planner_batch.sh (per-VM batch)};
# rescore_loose.py is patched to count planner runs (group K only), or installed if missing.
# Needs the level2op tooling first (install_level2op.sh). Atomic per file. Usage: bash install_planner.sh
set -e
B=gs://rss-frozen1000-sync/migrate/planner
T=$(mktemp -d)
gcloud storage cp -q $B/planner_pkg.tgz $T/pkg.tgz
tar xzf $T/pkg.tgz -C $T
cd $T/rss
for f in $(find . -type f ! -name '.rescore_loose.patched.py'); do
  d=~/rss/$(dirname $f); mkdir -p $d
  cp $f $d/.$(basename $f).tmp && mv -f $d/.$(basename $f).tmp ~/rss/$f
done
if [ -f ~/rss/rescore_loose.py ]; then
  cp ~/rss/rescore_loose.py ~/rss/.rescore_loose.py.tmp
  python3 ~/rss/patch_rescore_planner.py ~/rss/.rescore_loose.py.tmp && mv -f ~/rss/.rescore_loose.py.tmp ~/rss/rescore_loose.py
else
  cp .rescore_loose.patched.py ~/rss/.rescore_loose.py.tmp && mv -f ~/rss/.rescore_loose.py.tmp ~/rss/rescore_loose.py
fi
cd ~; rm -rf $T
for f in op_start.py l2op_common.py plan_level2op.py isaac_doab/level2/level2.py; do [ -f ~/rss/$f ] || echo "WARNING: ~/rss/$f missing (install level2op first)"; done
echo "$(hostname): planner installed; planner_lib $(md5sum ~/rss/isaac_doab/level2/planner_lib.py | cut -c1-8) rescore $(md5sum ~/rss/rescore_loose.py | cut -c1-8)"
