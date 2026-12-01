#!/bin/bash
# L2h: deploy GX011216 remap (run on l4b from ~/rss/doab_level2gap/dev/l2h_gx1216/dep). Requires done/__g13 to exist.
set -e
S=egoinfinity__GX011216_3750233d3b71; Q=gs://rss-frozen1000-sync/level2gap; B=$Q/backup/gx1216_remap_l2h; cd $(dirname $0)
gcloud storage ls $Q/done/${S}__g13 >/dev/null
# 1 graphs: backup + upload
gcloud storage cp $Q/graphs/$S/workflow.json $B/graphs/workflow.json
gcloud storage cp $Q/graphs/$S/facts.json $B/graphs/facts.json
gcloud storage cp facts.json $Q/graphs/$S/facts.json
gcloud storage cp workflow.json $Q/graphs/$S/workflow.json
# 2 done/ + claims/ of renumbered/obsolete K: backup done, then remove done + claims
for k in 5 8 9 10 11 12 13 14 15 16 17 18 19 20 22 23 25 26; do
  if gcloud storage ls $Q/done/${S}__g$k >/dev/null 2>&1; then gcloud storage cp $Q/done/${S}__g$k $B/done/${S}__g$k; gcloud storage rm $Q/done/${S}__g$k; fi
  gcloud storage rm $Q/claims/${S}__g$k >/dev/null 2>&1 || true
done
# 3 queue: drop K 20 25 26, add 8 22 23 after the K 5 line; generation-matched
for t in 1 2 3 4 5; do
  gen=$(gcloud storage objects describe $Q/queue.tsv --format="value(generation)")
  gcloud storage cat $Q/queue.tsv > q.old
  python3 - "$S" <<'PY'
import sys
s=sys.argv[1]; L=open('q.old').read().splitlines(); out=[]
for l in L:
    p=l.split('\t')
    if p[0]==s and p[1] in ('20','25','26'): continue
    if p[0]==s and p[1] in ('8','22','23'): continue
    out.append(l)
    if p[0]==s and p[1]=='5': out += [f"{s}\t8", f"{s}\t22", f"{s}\t23"]
open('q.new','w').write('\n'.join(out)+'\n')
PY
  if gcloud storage cp --if-generation-match=$gen q.new $Q/queue.tsv; then echo QUEUE_OK; break; fi; sleep 5
done
echo DEPLOYED
