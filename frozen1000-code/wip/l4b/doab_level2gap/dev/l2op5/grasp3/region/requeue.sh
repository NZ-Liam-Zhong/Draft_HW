#!/bin/bash
# requeue.sh IDS_FILE: remove done/ + claims/ for each <sid>__g<k>, move them to the queue front (backup queue.prev.tsv)
Q=gs://rss-frozen1000-sync/level2gap; F=$1; W=$(mktemp -d)
gcloud storage cat $Q/queue.tsv > $W/q.tsv; cp $W/q.tsv $(dirname $F)/queue.prev.$(date +%H%M).tsv
python3 - $F $W/q.tsv $W/new.tsv <<'P'
import sys
ids=[l.strip() for l in open(sys.argv[1]) if l.strip()]
front=[]
for i in ids:
    s,k=i.rsplit("__g",1); front.append(f"{s}\t{k}")
fs=set(front)
rest=[l.rstrip("\n") for l in open(sys.argv[2]) if l.strip() and "\t".join(l.rstrip("\n").split("\t")[:2]) not in fs]
open(sys.argv[3],"w").write("\n".join(front+rest)+"\n")
print("front",len(front),"rest",len(rest))
P
for i in $(cat $F); do gcloud storage rm -q $Q/done/$i $Q/claims/$i >/dev/null 2>&1; done
gcloud storage cp -q $W/new.tsv $Q/queue.tsv && echo QOK
