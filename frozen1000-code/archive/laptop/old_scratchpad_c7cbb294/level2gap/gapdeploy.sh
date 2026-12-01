#!/bin/bash
# deploy level2gap/<files> through the shared deploy tool (owner rule 2026-11-13). base = the md5 last deployed
# (kept in stage/files/level2gap); usage: gapdeploy.sh file.py ...
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
cd $S/level2gap
for f in "$@"; do
  base=$(md5sum stage/files/level2gap/$f 2>/dev/null | cut -c1-8)
  python3 $S/deploy/shared_deploy.py deploy --file isaac_doab/level2gap/$f --src $S/level2gap/$f --base ${base:-none} \
    --owner ae1c6188a1d9be848 --vms l4,l4b,l4d,l4e,l4f,l4i,l4j 2>&1 | tail -3
  cp $f stage/files/level2gap/$f
done
