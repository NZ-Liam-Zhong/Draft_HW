#!/bin/bash
# plan-only sweep (CPU): pack.py --stages plan for every sid in the file; uses the live HOME (no Isaac started)
D=$HOME/packdbg; PD=${2:-plans}; mkdir -p $D/$PD
for sid in $(cat $1); do
  [ -s $D/$PD/$sid/out/verdict.txt ] && continue
  $HOME/rss/robosimstudio/.venv/bin/python $D/dev/pack.py $sid --work $D/$PD/$sid --stages plan --release-index gs://rss-frozen1000-sync/scratch/coordinator/release_scene_md5.tsv > $D/$PD/$sid.log 2>&1
  echo "$sid $(cut -f2 $D/$PD/$sid/out/verdict.txt 2>/dev/null)"
  rm -rf $D/$PD/$sid/src $D/$PD/$sid/twin
done
