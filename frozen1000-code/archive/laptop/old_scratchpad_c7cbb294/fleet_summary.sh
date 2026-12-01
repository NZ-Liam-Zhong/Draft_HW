#!/bin/bash
# sync done/ results (small JSONs) and summarise labels, errors and passes
D=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/fleet_done; mkdir -p $D
CLOUDSDK_STORAGE_PROCESS_COUNT=1 nice -n 19 gcloud storage rsync -q gs://rss-frozen1000-sync/level2gap/done $D >/dev/null 2>&1
nice -n 19 python3 - "$D" <<'P'
import json,sys,glob,os,collections
rows=[]
for f in glob.glob(sys.argv[1]+"/*"):
    try: rows.append(json.load(open(f)))
    except Exception: pass
n=len(rows); ps=sum(bool(r.get("pass_strict")) for r in rows); pr=sum(bool(r.get("pass_relaxed")) for r in rows)
lab=collections.Counter((r.get("failure_label") or "PASS") for r in rows if not r.get("pass_strict"))
err=collections.Counter()
for r in rows:
    d=str(r.get("detail") or "")
    if any(k in d for k in ("Error","Traceback","runner error","graph_check","extract:")): err[d[:110]]+=1
print(f"done={n} pass_strict={ps} pass_relaxed={pr} labels={dict(lab.most_common())}")
for k,v in err.most_common(6): print(f"  ERR x{v}: {k}")
P
