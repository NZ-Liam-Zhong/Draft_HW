#!/bin/bash
# revoke.sh <sid>: L1 npy-bug affected bundle -> out/<sid>/ACCEPTED.revoked + VERIFY l1_evidence INVALID (backup in bak/<sid>/)
B=gs://rss-frozen1000-sync/film_reexport; S=$1; D=~/rss/film_reexport/audit_l1bug/bak/$S; mkdir -p $D
if ! gsutil -q stat $B/out/$S/VERIFY.json; then   # out/ emptied by the killed goalfix run -> restore the previous bundle first
  gsutil -q -m cp -r "$B/out_prev/$S/*" $B/out/$S/ && echo "$S restored out/ from out_prev"; fi
gsutil -q cp $B/out/$S/VERIFY.json $D/VERIFY.json || { echo "$S NO VERIFY"; exit 1; }
gsutil -q cp $B/out/$S/ACCEPTED $D/ACCEPTED 2>/dev/null
python3 - $D/VERIFY.json $D/VERIFY.new.json <<'P'
import json,sys
v=json.load(open(sys.argv[1]))
v["l1_evidence"]="INVALID (npy bug)"
v["l1bug"]={"note":"L1 ran without the goal's deformable_points .npy files (film fr_one goal fetch bug, fixed 2026-11-15T00:46:51Z l4j / toolkit 8cb673f3): shapes not applied, L1 verdicts void; ACCEPTED revoked 2026-11-15 per coordinator 01:14Z",
  "revoked_utc":__import__("time").strftime("%Y-%m-%dT%H:%M:%SZ",__import__("time").gmtime()),"list":"gs://rss-frozen1000-sync/film_reexport/diag/l1bug_affected.tsv"}
v["accepted"]=False
json.dump(v,open(sys.argv[2],"w"),indent=1)
P
gsutil -q cp $D/VERIFY.new.json $B/out/$S/VERIFY.json
if gsutil -q stat $B/out/$S/ACCEPTED; then gsutil -q mv $B/out/$S/ACCEPTED $B/out/$S/ACCEPTED.revoked; fi
echo "$S revoked $(gsutil -q stat $B/out/$S/ACCEPTED && echo STILL_ACCEPTED || echo ok)"
