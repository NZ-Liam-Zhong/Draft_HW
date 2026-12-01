#!/bin/bash
# mktk.sh <overlay_dir> : base toolkit (~/rss/l2dev/l2c/base, l2op 340c8a78) + overlay files -> l2c toolkit tarball, upload
set -e
OV=$(realpath $1); D=~/rss/l2dev/l2c; S=$(mktemp -d)
cp -a $D/base/. $S/; (cd $OV && find rss -type f) | while read f; do cp $OV/$f $S/$f; done
(cd $OV && find rss -type f) | while read f; do m=$(md5sum < $S/$f | cut -c1-32); grep -q "  $f$" $S/MANIFEST.txt || { echo "not in manifest: $f"; exit 1; }; sed -i "s#^[0-9a-f]\{32\}  $f\$#$m  $f#" $S/MANIFEST.txt; done
(cd $S && md5sum -c --quiet MANIFEST.txt)
(cd $S && tar czf $D/tkout.tgz MANIFEST.txt rss)
M=$(md5sum < $D/tkout.tgz | cut -c1-32); mv $D/tkout.tgz $D/tkbuilds/l2tk_$M.tgz; rm -rf $S
gsutil -q cp $D/tkbuilds/l2tk_$M.tgz gs://rss-frozen1000-sync/jobpool/inputs/l2c/toolkit/
echo $M
