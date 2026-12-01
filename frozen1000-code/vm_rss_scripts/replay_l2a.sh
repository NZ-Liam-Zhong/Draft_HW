#!/bin/bash
# Replay the best saved Level 2a routine of each listed scene on THIS VM with the current runtime/evaluator (screw
# controller, fixed seated check), then auto-score: identical operations grouped, any one instance shown per group.
# No agent. Writes <twin>/doability/l2a_autoscore.json and uploads it. Usage: replay_l2a.sh SCENE...
export OMNI_KIT_ACCEPT_EULA=YES
T=~/rss/robosimstudio/examples/live/twins; B=gs://rss-frozen1000-sync/from_gcp/doability_level2a
for s in "$@"; do
  d=$T/${s}__level2a/doability; [ -d $d ] || continue
  pgrep -f "dq.py $s " >/dev/null && { echo "$s busy"; continue; }
  best=$(python3 - "$d" <<'P'
import json,sys,glob,os
best=None
for r in glob.glob(sys.argv[1]+"/level2a*/level2_result.json"):
    try: j=json.load(open(r))
    except Exception: continue
    n=sum(1 for c in j.get("checks",[]) if c.get("pass")); v=1 if j.get("valid") else 0
    if best is None or (v,n)>best[0]: best=((v,n),r)
if best:
    lg=os.path.join(os.path.dirname(best[1]),"level2_log.json")
    try: L=json.load(open(lg)); print(L.get("routine",""), L.get("grippers",1))
    except Exception: print("", 1)
P
)
  read rt ng <<< "$best"; [ -f "$rt" ] || rt=$d/routine.py
  out=$d/level2a_replay_screw
  timeout 2400 ~/rss/isaac/bin/python ~/rss/isaac_doab/level2/level2.py --bundle $T/${s}__isaac --twin $T/${s}__level2a \
      --routine $rt --grippers ${ng:-1} --out $out --max-seconds 900 > $d/replay_screw.log 2>&1
  ~/rss/robosimstudio/.venv/bin/python ~/rss/group_ops.py autoscore $T/${s}__level2a $T/${s}__isaac $d/level2a*/level2_result.json > $d/l2a_autoscore.json 2>>$d/replay_screw.log
  python3 -c "import json;r=json.load(open('$d/l2a_autoscore.json'));b=r.get('best_valid_run') or {};print('$s', 'ops', b.get('operations_shown'),'/',b.get('of'), 'L2a', r['L2a_all_operations_demonstrated'], 'L2b', r['L2b_full_task'])" 2>/dev/null || echo "$s autoscore failed"
  gcloud storage cp -q $d/l2a_autoscore.json $B/$s/l2a_autoscore.json 2>/dev/null
done
