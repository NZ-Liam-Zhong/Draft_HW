#!/bin/bash
# run.sh <list> <gpu>: for each scene in ~/rss/dev/rodsurvey/<scene>/twin, build as built and after the settle.
L=$1; G=$2; D=/home/rss/rss/dev/rodsurvey; cd ~/rss/robosimstudio
while read -r s; do [ -n "$s" ] || continue
  for k in 0 1; do
    r=$(CUDA_VISIBLE_DEVICES=$G PYTHONPATH=$PWD timeout 900 .venv/bin/python $D/one.py $D/$s/twin $k 2>$D/$s.err$k | grep '^@@ROD@@' | sed 's/^@@ROD@@//')
    echo "{\"scene\":\"$s\",\"settle\":$k,\"rods\":${r:-null}}" >> $D/results.jsonl
  done
done < $L
echo DONE >> $D/results.jsonl
