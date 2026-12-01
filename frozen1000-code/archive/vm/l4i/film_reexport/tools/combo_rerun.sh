#!/bin/bash
# combo_rerun.sh <sid> <prio>: one extra fallback (flat rest + shipped caps) for a scene whose chain ended unresolved
S=$1; P=$2; R=~/rss/film_reexport; B=gs://rss-frozen1000-sync/film_reexport
PREV=$(python3 -c "import json;print(' '.join(json.load(open('$R/out/$S/status.json')).get('per_scene_attempts',[])))" 2>/dev/null)
env RSS_FR_REST_BEND=flat RSS_SOFT_UNCAP=off bash $R/tools/fr_one.sh $S $P > /dev/null 2>&1
[ -f $R/logs/$S/INFRA ] && { echo INFRA; exit 3; }
python3 - "$R/out/$S/status.json" $PREV <<'P'
import json, sys
f = sys.argv[1]; r = json.load(open(f)); acc = bool(r.get("accepted"))
r["per_scene_attempts"] = sys.argv[2:] + ["RSS_FR_REST_BEND=flat RSS_SOFT_UNCAP=off:%d" % (0 if acc else 1)]
r["per_scene_override"] = "RSS_FR_REST_BEND=flat RSS_SOFT_UNCAP=off" if acc else None
r["per_scene_unresolved"] = not acc
json.dump(r, open(f, "w"), indent=1); print(acc, json.dumps(r.get("regression"))[:400])
P
gsutil -q cp $R/out/$S/status.json $B/out/$S/status.json
