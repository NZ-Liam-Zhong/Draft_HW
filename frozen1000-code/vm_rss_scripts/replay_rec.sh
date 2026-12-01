#!/bin/bash
# Fill idle Isaac slots (2026-11-12): replay, WITH VIDEO and under the relaxed palm rule (results record both rules),
# the best run of every Level 2 / 2a / single-operation twin on THIS VM that passed at least one check.
# No agent, no API cost. Output: <twin>/doability/replay_rec/{take.mp4,level2_result.json}; video uploaded to
# gs://rss-frozen1000-sync/from_gcp/videos/<twin>.mp4. Skips twins already done or busy. Usage: replay_rec.sh [PAR]
export OMNI_KIT_ACCEPT_EULA=YES
PAR=${1:-2}
T=~/rss/robosimstudio/examples/live/twins; V=gs://rss-frozen1000-sync/from_gcp/videos
cd ~/rss
one() {
  tw=$1; d=$T/$tw/doability; sid=${tw%__level2*}
  [ -f $d/replay_rec/take.mp4 ] && return
  pgrep -f "dq.py $sid " >/dev/null && return
  [ -d $T/${sid}__isaac ] || return
  # one VM per twin (cloned VMs hold copies): claim it in the bucket first
  gcloud storage ls $V/claims/$tw >/dev/null 2>&1 && return
  echo "$(hostname) $(date +%s)" | gcloud storage cp -q - $V/claims/$tw 2>/dev/null
  pick=$(python3 - "$d" <<'P'
import json,sys,glob,os
best=None
for r in glob.glob(sys.argv[1]+"/**/level2_result.json", recursive=True):
    if "/replay_rec/" in r: continue
    try: j=json.load(open(r))
    except Exception: continue
    n=sum(1 for c in j.get("checks",[]) if c.get("pass"))
    if n==0 or j.get("finite") is False: continue
    v=1 if (j.get("valid_relaxed") or j.get("valid_strict") or j.get("valid")) else 0
    if best is None or (v,n)>best[0]: best=((v,n),r)
if best:
    lg=os.path.join(os.path.dirname(best[1]),"level2_log.json")
    try: L=json.load(open(lg)); print(L.get("routine",""), L.get("grippers",1))
    except Exception: print("", 1)
P
)
  [ -z "$pick" ] && return
  read rt ng <<< "$pick"; [ -f "$rt" ] || rt=$d/routine.py; [ -f "$rt" ] || return
  ss=""; [ -f $d/start_goal.json ] && ss="--start-state $d/start_goal.json"
  mkdir -p $d/replay_rec
  timeout 2400 ~/rss/isaac/bin/python ~/rss/isaac_doab/level2/level2.py --bundle $T/${sid}__isaac --twin $T/$tw \
      --routine $rt --grippers ${ng:-1} $ss --out $d/replay_rec --max-seconds 900 --record --palm-rule relaxed \
      > $d/replay_rec/replay.log 2>&1
  if [ -f $d/replay_rec/take.mp4 ]; then
    gcloud storage cp -q $d/replay_rec/take.mp4 $V/$tw.mp4 2>/dev/null
    gcloud storage cp -q $d/replay_rec/level2_result.json $V/$tw.level2_result.json 2>/dev/null
    echo "$(date +%H:%M:%S) recorded $tw"
  else
    echo "$(date +%H:%M:%S) FAILED $tw (see $d/replay_rec/replay.log)"
  fi
}
export -f one; export T V
ls -d $T/*__level2 $T/*__level2a $T/*__level2op_g* 2>/dev/null | grep -v "\.old" | xargs -n1 basename | \
  xargs -P $PAR -I{} bash -c 'one {}'
echo "replay_rec done"
