#!/bin/bash
# mk_tk.sh BASE_TGZ OUTDIR relpath=localfile ...  -> OUTDIR/l2tk_<md5>.tgz with those files replaced and MANIFEST.txt updated
set -e; BASE=$(readlink -f $1); OUT=$(readlink -f $2); shift 2
T=$(mktemp -d); tar xzf $BASE -C $T
for a in "$@"; do rel=${a%%=*}; f=${a#*=}; [ -f $T/$rel ] || { echo "no $rel in base"; exit 1; }; cp $f $T/$rel
  m=$(md5sum < $T/$rel | cut -c1-32); sed -i "s#^[0-9a-f]\{32\}  $rel\$#$m  $rel#" $T/MANIFEST.txt; grep -q "^$m  $rel$" $T/MANIFEST.txt; done
( cd $T && md5sum -c --quiet MANIFEST.txt )
( cd $T && tar czf $OUT/new.tgz $(tar tzf $BASE | grep -v / ; echo rss) ) 2>/dev/null || ( cd $T && tar czf $OUT/new.tgz MANIFEST.txt rss )
m=$(md5sum < $OUT/new.tgz | cut -c1-32); mv $OUT/new.tgz $OUT/l2tk_$m.tgz; cp $T/MANIFEST.txt $OUT/MANIFEST_$m.txt; rm -rf $T; echo $m
