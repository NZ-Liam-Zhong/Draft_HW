#!/bin/bash
# install_ext.sh NAME BAKTAG REL_PATH BASE_MD5 NEW_MD5 : atomic (write-then-mv) install of one staged library/exporter file
# from gs://rss-frozen1000-sync/fixes_staged/_exporter/deploy/NAME/<basename>; backs up the old file to <file>.BAKTAG
set -e
N=$1; TAG=$2; REL=$3; BASE=$4; NEW=$5
F=~/rss/$REL; D=$(dirname $F); B=$(basename $F)
cur=$(md5sum $F | cut -d" " -f1)
if [ "$cur" = "$NEW" ]; then echo "$(hostname) $N: already installed"; exit 0; fi
if [ "$cur" != "$BASE" ]; then echo "$(hostname) $N: REFUSED, base md5 $cur != $BASE"; exit 2; fi
gcloud storage cp -q gs://rss-frozen1000-sync/fixes_staged/_exporter/deploy/$N/$B $D/.$B.new
[ "$(md5sum $D/.$B.new | cut -d' ' -f1)" = "$NEW" ] || { echo "$(hostname) $N: download md5 mismatch"; rm -f $D/.$B.new; exit 3; }
[ -f $F$TAG ] || cp -p $F $F$TAG
mv -f $D/.$B.new $F
echo "$(hostname) $N: installed $REL $(md5sum $F | cut -c1-8) (backup $B$TAG)"
