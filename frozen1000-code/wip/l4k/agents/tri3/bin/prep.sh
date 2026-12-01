#!/bin/bash
# prep.sh <sid> <name>: make work/<sid>/<name>/{isaac,twin,goal} from film out isaac (if exists) else src isaac, src twin
S=$1; N=$2; B=gs://rss-frozen1000-sync; D=/home/test/rss/agents/tri3/work/$S/$N
mkdir -p $D/goal; cd $D
if gsutil -q stat $B/film_reexport/out/$S/isaac/scene.usda; then gsutil -q -m cp -r $B/film_reexport/out/$S/isaac .; echo "isaac=film_out"; else gsutil -q -m cp -r $B/film_reexport/src/$S/isaac .; echo "isaac=src"; fi
gsutil -q -m cp -r $B/film_reexport/src/$S/twin .
md5sum isaac/scene.usda twin/task.json
