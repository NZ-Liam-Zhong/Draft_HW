#!/bin/bash
# E side (as rss): take a staged source into ~/rss/sources/<id>/ and queue it.   e_take.sh <xfer dir> <id> <queue> <origin host>
X=$1; s=$2; Q=$3; O=$4; S=~/rss/sources/$s
[ -d $X/$s ] || { echo "missing"; exit 1; }
[ -e ~/rss/results/${s}__claude ] && { echo "already started here"; rm -rf $X/$s; exit 1; }
mkdir -p $S.tmp && cp $X/$s/* $S.tmp/ && echo $O > $S.tmp/origin_host || { echo "copy failed"; exit 1; }
[ -s $S.tmp/job.json ] || { echo "no job"; exit 1; }
rm -rf $S && mv $S.tmp $S && rm -rf $X/$s
mat=$(python3 -c "import json;print(json.load(open('$S/job.json')).get('material') or 'flexible')")
grep -q "^$s," $Q || echo "$s,$mat" >> $Q
echo taken
