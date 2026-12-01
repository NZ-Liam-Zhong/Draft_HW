#!/bin/bash
# f7e dual lane, pool version: one build, live/new/live export (--settle 0); classify new vs old and old2 vs old.
# Usage (from the unpacked pkg dir = job dir): bash run_dual.sh <sid>. Writes only under $PWD. Last line DUALDONE.
S=$1; P=$PWD; B=gs://rss-frozen1000-sync/to_gcp/doability; R=$HOME/rss; T=$P/byte/$S/twin; D=$P/dual2/$S
mkdir -p $P/byte/$S; gsutil -q -m cp -r $B/$S/twin $P/byte/$S/ > $P/pull.log 2>&1; mkdir -p $T/run $D
(cd $R/robosimstudio && PYTHONPATH=$R/rss_real2sim_pipeline:$R/robosimstudio ROBOSIMSTUDIO_ASSETS=$R/robosimstudio/assets \
  timeout 2400 nice .venv/bin/python $P/dual_export2.py $T $D --settle 0) > $P/dual.log 2>&1
rc=$?
cls() { [ -f $D/$1/scene.usda ] && [ -f $D/old/scene.usda ] || { echo MISSING; return; }
  cmp -s $D/old/scene.usda $D/$1/scene.usda && { echo IDENTICAL; return; }
  diff $D/old/scene.usda $D/$1/scene.usda | grep '^[<>]' > $P/diff_$1.txt
  n=$(wc -l < $P/diff_$1.txt); p=$(grep -vc 'string mechanism =' $P/diff_$1.txt)
  [ "$p" = 0 ] && echo DESCRIPTOR_ONLY,changed=$n || echo PHYSICS,changed=$n,physics=$p; }
echo "$S rc=$rc $(grep -o 'DUAL .*\]\]' $P/dual.log | tr -d ' ') new_vs_old=$(cls new) old2_vs_old=$(cls old2)"
head -c 2000000 $P/diff_new.txt > $P/diff_new_head.txt 2>/dev/null
echo DUALDONE
