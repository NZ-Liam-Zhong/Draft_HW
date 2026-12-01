#!/bin/bash
# run.sh "SID:ARM ..." : RSS-native fbprobe 300 steps; ARM live|C|A1c
R=$HOME/rss/robosimstudio; D=$HOME/rss/fixes/f7c/a1cen
for x in $1; do IFS=: read S A <<< "$x"
  case $A in live) SP="";; C) SP=$HOME/rss/fixes/f7c2/stageC:;; A1c) SP=$HOME/rss/fixes/f7c/rssfb/stage:;; esac
  rm -rf $D/$S/tw_$A; cp -r $D/$S/twin $D/$S/tw_$A
  (cd $R && PYTHONPATH=$SP$R timeout 2400 .venv/bin/python $HOME/rss/fixes/f7c/fbreg/pool/pk/fbprobe.py $D/$S/tw_$A $D/$S/$A.json 300 20 > $D/$S/$A.log 2>&1); echo "$S $A rc=$?"
done
