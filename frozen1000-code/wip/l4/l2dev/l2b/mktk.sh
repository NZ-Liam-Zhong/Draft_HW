#!/bin/bash
# build an l2b dev toolkit = live tk (340c8a78) + overlay ext_patches.py; prints md5
set -e
D=$(mktemp -d); cp -a ~/rss/l2dev/l2b/tk/. $D/
cp ~/rss/l2dev/l2b/work/ext_patches.py $D/rss/isaac_doab/level2gap/ext_patches.py
( cd $D && find rss -type f \( -name '*.py' -o -name '*.json' -o -name '*.md' \) ! -path '*/_pylib/*' | sort | xargs md5sum ) > $D/MANIFEST.txt
( cd $D && tar cf - --sort=name --owner=0 --group=0 --mtime='2026-11-14' rss MANIFEST.txt | gzip -n ) > ~/rss/l2dev/l2b/l2tk_dev.tgz
M=$(md5sum < ~/rss/l2dev/l2b/l2tk_dev.tgz | cut -c1-32); mv ~/rss/l2dev/l2b/l2tk_dev.tgz ~/rss/l2dev/l2b/l2tk_$M.tgz
rm -rf $D; echo $M
