#!/bin/bash
# one.sh <sid>: sid accepted_utc accepted_line npy_goal goal_src fnf_base fnf_patched revoked
B=gs://rss-frozen1000-sync/film_reexport; S=$1; T=$(mktemp -d)
L=out; gsutil -q stat $B/out/$S/ACCEPTED 2>/dev/null || { gsutil -q stat $B/out_prev/$S/ACCEPTED 2>/dev/null && L=out_prev; }
A=$(gsutil cat $B/$L/$S/ACCEPTED 2>/dev/null | head -1 | tr '\t' ' ' | cut -c1-120)
AT=$(gsutil ls -l $B/$L/$S/ACCEPTED 2>/dev/null | awk 'NR==1{print $2}')
RV=$(gsutil -q stat $B/out/$S/ACCEPTED.revoked 2>/dev/null && echo y || echo n)
G=$(gsutil cat $B/$L/$S/status.json 2>/dev/null | python3 -c "import json,sys
try: d=json.load(sys.stdin)
except Exception: d={}
e=d.get('exporter_env') or {}; print(e.get('FR_L1_GOAL',''))" 2>/dev/null)
[ -z "$G" ] && G=gs://rss-frozen1000-sync/from_gcp/doability_level1/$S/doability/goal.json
N=$(gsutil cat "$G" 2>/dev/null | python3 -c "import json,sys
try: g=json.load(sys.stdin)
except Exception: print('nogoal'); sys.exit()
dp=g.get('deformable_points') or {}
print('y' if any(isinstance(v,dict) and v.get('file') for v in dp.values()) else 'n')")
F=""; for v in base patched; do F="$F	$(gsutil cat $B/$L/$S/l1_$v/level1_result.json 2>/dev/null | grep -c 'deformable_points [^"]*: FileNotFoundError')"; done
printf '%s\t%s\t%s\t%s\t%s\t%s%s\t%s\n' "$S" "$L" "${AT:--}" "${A:--}" "$N" "$G" "$F" "$RV"
rm -rf $T
