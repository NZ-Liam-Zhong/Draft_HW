#!/bin/bash
# fetch f7cfc RESULTs and print old vs new table
cd ~/rss/fixes/f7c/fc/res
for u in $(gsutil ls 'gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfc*/RESULT.md' 2>/dev/null); do n=$(basename $(dirname $u)); [ -s $n.md ] || gsutil -q cp $u $n.md; done
for f in f7cfc*.md; do sid=$(grep -o 'sid [^ ]*' $f | head -1 | cut -c5-34)
  o=$(grep '^old:' $f | sed -E 's/.*check ok=([A-Za-z]*).*\| L1 ([^|]*)\|.*/chk=\1 L1 \2/'); n=$(grep '^new:' $f | sed -E 's/.*check ok=([A-Za-z]*).*\| L1 ([^|]*)\|.*/chk=\1 L1 \2/')
  echo "${f%.md} $sid | old $o | new $n"; done
