#!/bin/bash
# regress.sh <gpu> <scene>... : run each (already copied) twin with the dev exporter, summarise, delete the USD
D=/autodl-fs/data/rss/hosts/C/dev/exportfix; gpu=$1; shift
for s in "$@"; do
  echo "=== $s"
  $D/run_one.sh $D/scenes/$s $D/out/$s $gpu
  /usr/bin/python3 $D/summ.py $D/out/$s | grep -v "^  soft"
  grep -o '"articulation_link_break_limits_scaled": [0-9]*' $D/out/$s/manifest.json || echo "no break limits scaled"
  cp $D/out/$s/isaac_check.json $D/out/$s.isaac_check.json 2>/dev/null
  rm -rf $D/out/$s
done
echo REGRESS_DONE
