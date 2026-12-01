#!/bin/bash
# l2b dev toolkit = tkb (live b1022806) + overlays: mktk2.sh <relpath>=<file> ...; prints md5
set -e
D=$(mktemp -d); cp -a ${TKB:-~/rss/l2dev/l2b/tkb}/. $D/
for a in "$@"; do cp "${a#*=}" "$D/${a%%=*}"; done
( cd $D && find rss -type f \( -name '*.py' -o -name '*.json' -o -name '*.md' \) ! -path '*/_pylib/*' | sort | xargs md5sum ) > $D/MANIFEST.txt
( cd $D && tar cf - --sort=name --owner=0 --group=0 --mtime='2026-11-14' rss MANIFEST.txt | gzip -n ) > ~/rss/l2dev/l2b/l2tk_dev.tgz
M=$(md5sum < ~/rss/l2dev/l2b/l2tk_dev.tgz | cut -c1-32); mv ~/rss/l2dev/l2b/l2tk_dev.tgz ~/rss/l2dev/l2b/l2tk_$M.tgz
rm -rf $D; echo $M
