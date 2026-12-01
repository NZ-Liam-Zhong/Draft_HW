#!/bin/bash
# audit_cmp.sh: pull current done results for the 23 audit keys (via l4d) and print held / flipped / pending per op.
cd "$(dirname "$0")"
H=rss-fix-l4d.asia-southeast1-c.domino-514406
mkdir -p audit_new
ssh -n -o BatchMode=yes $H 'mkdir -p /tmp/aud; for k in $(cat /tmp/audit_rerun.txt); do gcloud storage cp -q gs://rss-frozen1000-sync/level2gap/done/$k /tmp/aud/$k >/dev/null 2>&1; done; tar -C /tmp/aud -cf - .' | tar -C audit_new -xf -
python3 - <<'PY'
import json,os
rows=[]
for k in open("audit_rerun.txt").read().split():
    o=json.load(open(f"audit_old/{k}"))
    a=next((json.loads(l) for l in open("audit_all.jsonl") if json.loads(l)["key"]==k),{})
    if not os.path.exists(f"audit_new/{k}"):
        rows.append((k,"PENDING","","")); continue
    n=json.load(open(f"audit_new/{k}"))
    os_,ns_=bool(o.get("pass_strict")),bool(n.get("pass_strict"))
    v="held" if ns_ else ("FLIPPED" if os_ else "still-fail")
    rows.append((k,v,f"old strict={os_} relaxed={bool(o.get('pass_relaxed'))}",f"new strict={ns_} relaxed={bool(n.get('pass_relaxed'))} {n.get('failure_label') or ''} {(n.get('detail') or '')[:90]}"))
for r in rows: print(" | ".join(r))
import collections; print(collections.Counter(r[1] for r in rows))
PY
