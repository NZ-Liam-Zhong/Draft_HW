#!/bin/bash
# evaluator2 L2 suite: collect pool outputs for JOB (NPARTS parts) and compare.  Run on a VM: collect.sh JOB NPARTS
JOB=$1; NP=$2; W=/tmp/ev2_l2suite/$JOB/collect; B=gs://rss-frozen1000-sync/jobpool/out/evaluator2
rm -rf "$W"; mkdir -p "$W"; cd "$W"; got=0
for p in $(seq 0 $((NP-1))); do id=${JOB}_p$p
  if gcloud storage cp -q "$B/$id/${id}_out.tgz" . 2>/dev/null; then tar xzf "${id}_out.tgz" jobs && got=$((got+1)); fi
  gcloud storage cat "$B/$id/RESULT.md" 2>/dev/null | head -5 | sed "s/^/[$id] /"
done
echo "parts collected $got/$NP"
GT=/tmp/ev2_l2suite/$JOB/pkg/groups.tsv; [ -f $GT ] || GT=~/rss/ev2_l2suite/groups.tsv
python3 ~/rss/ev2_l2suite/compare.py jobs $GT | tee compare.md | tail -4
