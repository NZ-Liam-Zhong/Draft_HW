#!/bin/bash
# Collect planner batch results from the VMs (result.json of every group dir) -> TSV on stdout
for v in rss-fix-l4:asia-southeast1-a rss-fix-l4b:asia-southeast1-a rss-fix-l4d:asia-southeast1-c rss-fix-l4e:asia-southeast1-c rss-fix-l4f:asia-southeast1-c; do
  n=${v%%:*}; z=${v##*:}
  (timeout 150 gcloud compute ssh $n --zone $z --command 'cd ~/rss/doab_level2plan 2>/dev/null || exit 0; python3 - <<PY
import json,glob,socket,os
h=socket.gethostname()
run=set(os.listdir("_batch/running")) if os.path.isdir("_batch/running") else set()
for f in sorted(glob.glob("*__g*/result.json")):
    try: r=json.load(open(f))
    except Exception: continue
    d=str(r.get("detail") or "").replace("\t"," ").replace("\n"," ")[:110]
    print("\t".join(map(str,[h,r.get("scene"),r.get("group"),r.get("operation","")[:70],r.get("pass_strict"),r.get("pass_relaxed"),r.get("failure_reason"),d])))
for x in sorted(run): print(h+"\t"+x+"\tRUNNING")
PY
q=$(wc -l < _batch/q.txt 2>/dev/null); echo "$(hostname)	QUEUE	$q	$(tail -1 _batch/loop.log)"' 2>/dev/null) &
done; wait
