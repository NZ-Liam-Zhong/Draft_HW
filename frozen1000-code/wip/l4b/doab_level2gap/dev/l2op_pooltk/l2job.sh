#!/bin/bash
# L2 pool job: one Level 2 (graph-as-policy) run of one scene-group, or all queued groups of one scene, with a PINNED
# toolkit tarball. Re-runnable from scratch (Spot preemption): wipes its own work dir first.
# usage: l2job.sh <jobid> <sid> <k|all> <toolkit_md5> [publish(1|0)] [graph_gs_dir (default level2gap/graphs/<sid>; dev graphs: never publish)] [film_gs_dir (staged film -> --film DIR; never publish)]
# out:   gs://rss-frozen1000-sync/jobpool/out/l2op/<jobid>/ {RESULT.md, <sid>__g<k>.result.json, logs.tgz, video}
set -u
JOB=$1; SID=$2; KS=$3; TKM=$4; PUB=${5:-1}
B=gs://rss-frozen1000-sync; GS=${6:-$B/level2gap/graphs/$SID}; [ -n "${6:-}" ] && PUB=0; FG=${7:-}; [ -n "$FG" ] && PUB=0; T=$B/jobpool/inputs/l2op/toolkit; O=$B/jobpool/out/l2op/$JOB
RH=$HOME; W=$RH/rss/pool/$JOB/work; TKD=$W/tk   # pool rule: only ~/rss/pool/<jobid>/
T0=$(date +%s); rm -rf "$W"; mkdir -p "$W"; LOG=$W/job.log; exec > >(tee -a "$LOG") 2>&1
fail() { echo "FAILED: $*"; printf "# %s FAILED\nhost %s  %s\nreason: %s\n" "$JOB" "$(hostname)" "$(date -u +%FT%TZ)" "$*" > $W/RESULT.md
         gsutil -q cp $W/RESULT.md $LOG $O/; exit 2; }
echo "start $(date -u +%FT%TZ) host $(hostname) load $(cut -d' ' -f1 /proc/loadavg) job $JOB sid $SID k $KS tk $TKM"
# 0. runtime the toolkit does not carry (VM image): Isaac, robosimstudio venv, exporter, gcloud
for p in rss/isaac/bin/python rss/isaac/bin/python.real rss/robosimstudio/.venv/bin/python rss/rss_real2sim_pipeline/rss_isaac_export; do
  [ -e $RH/$p ] || fail "runtime missing on this VM: ~/$p"; done
# 1. toolkit (cached per md5)
if [ ! -f $TKD/OK ]; then
  mkdir -p $TKD; ok=0
  for i in 1 2 3; do gsutil -q cp $T/l2tk_$TKM.tgz $TKD/ && { ok=1; break; }; echo "toolkit fetch try $i failed rc=$?"; rm -f $TKD/l2tk_$TKM.tgz; sleep $((20*i)); done
  if [ $ok = 0 ]; then gsutil -q ls $T/l2tk_$TKM.tgz >/dev/null 2>&1 && fail "toolkit l2tk_$TKM.tgz download failed 3x (object exists; runner gsutil problem)" || fail "toolkit l2tk_$TKM.tgz not in $T"; fi
  [ "$(md5sum < $TKD/l2tk_$TKM.tgz | cut -c1-32)" = "$TKM" ] || fail "toolkit md5 mismatch"
  tar xzf $TKD/l2tk_$TKM.tgz -C $TKD && rm $TKD/l2tk_$TKM.tgz && touch $TKD/OK
fi
# 2. private HOME: everything symlinked to the real one except the pinned toolkit files (hard-linked copies)
H=$W/home; mkdir -p $H/rss/isaac_doab
for e in $RH/.[!.]* ; do case $(basename $e) in .claude*|.codex*|.gemini|.ssh|.bash_history) ;; *) ln -s $e $H/ ;; esac; done
for e in $RH/rss/*; do b=$(basename $e); case $b in isaac_doab|pool|gap_src) ;; *) [ -e $TKD/rss/$b ] || ln -s $e $H/rss/$b ;; esac; done
for e in $RH/rss/isaac_doab/*; do b=$(basename $e); case $b in level2|level2gap) ;; *) [ -e $TKD/rss/isaac_doab/$b ] || ln -s $e $H/rss/isaac_doab/$b ;; esac; done
cp -al $TKD/rss/. $H/rss/
( cd $TKD && md5sum -c --quiet MANIFEST.txt ) || fail "toolkit files changed after extract"
cd $H && md5sum -c --quiet $TKD/MANIFEST.txt || fail "private tree does not match the toolkit manifest"
# 3. groups
if [ "$KS" = all ]; then
  KS=$(gsutil cat $B/level2gap/queue.tsv | awk -v s=$SID '$1==s{print $2}' | sort -n | uniq | tr '\n' ' ')
  [ -n "$KS" ] || fail "no groups for $SID in level2gap/queue.tsv"
fi
gsutil -q ls $GS/workflow.json >/dev/null 2>&1 || fail "no authored graph $GS (author first)"
mkdir -p $W/graph $W/root $W/live
gfetch() { for t in 1 2 3; do gsutil -q cp "$GS/*.json" $W/graph/ </dev/null && [ -s $W/graph/workflow.json ] && return 0; echo "graph fetch try $t failed"; sleep 5; done; return 1; }
gfetch || fail "graph fetch"
FILMARG=""; if [ -n "$FG" ]; then mkdir -p $W/film; ok=0; for t in 1 2 3; do gsutil -q cp -r "$FG/*" $W/film/ </dev/null && [ -s $W/film/scene.usda ] && { ok=1; break; }; echo "film fetch try $t failed"; sleep 10; done; [ $ok = 1 ] || fail "film fetch $FG"; FILMARG="--film $W/film"; fi
[ "${L2JOB_DRY:-0}" = 1 ] && { echo "DRY ok groups: $KS"; HOME=$H $RH/rss/robosimstudio/.venv/bin/python -c "import sys; sys.path[:0]=[\"$H/rss/isaac_doab/level2\",\"$H/rss\",\"$H/rss/isaac_doab/level2gap\"]; import mech_prims, l2op_common, op_start, gap_connector; print(mech_prims.__file__, op_start.__file__)"; exit 0; }
# 4. run (same flags as the fleet worker batch_gap run --record --repeats 2)
PY=$RH/rss/robosimstudio/.venv/bin/python; RG=$H/rss/isaac_doab/level2gap/run_gap.py
summary=""
for k in $KS; do
  echo "== g$k $(date -u +%T)"
  HOME=$H LEVEL2GAP_ROOT=$W/root LEVEL2GAP_LIVE=$W/live nice -n 5 $PY $RG $SID $k --graph $W/graph $FILMARG --repeats 2 --record > $W/g$k.log 2>&1
  rc=$?; R=$W/root/${SID}__g$k/result.json
  if [ ! -f $R ]; then summary+="g$k rc=$rc NO result.json ($(tail -1 $W/g$k.log | cut -c1-200))\n"; continue; fi
  gsutil -q cp $R $O/${SID}__g$k.result.json
  line=$($PY -c "import json,sys; r=json.load(open(sys.argv[1])); print('strict' if r.get('pass_strict') else 'relaxed' if r.get('pass_relaxed') else 'fail', r.get('failure_label'), str(r.get('detail') or '')[:160].replace(chr(10),' '))" $R)
  summary+="g$k rc=$rc $line\n"
  tw=$W/live/${SID}__level2gap_g$k
  vid=$(ls $tw/doability/level2gap_run*/take.mp4 2>/dev/null | sort -V | tail -1)
  [ -n "$vid" ] && gsutil -q cp $vid $O/${SID}__g$k.mp4
  # publish like the fleet worker (done/ + from_gcp), but never replace a strict result with a non-strict one
  if [ "$PUB" = 1 ]; then
    old=$(gsutil cat $B/level2gap/done/${SID}__g$k 2>/dev/null | $PY -c "import json,sys; print(json.load(sys.stdin).get('pass_strict'))" 2>/dev/null)
    new=$($PY -c "import json,sys; print(json.load(open(sys.argv[1])).get('pass_strict'))" $R)
    if [ "$old" = True ] && [ "$new" != True ]; then summary+="   not published (done/ already strict)\n"
    else
      D=$B/from_gcp/doability_level2gap/${SID}__g$k
      gsutil -q cp $R $D/result.json && gsutil -q rsync -r -x '.*\.mp4$|.*gap_trace/.*' $tw/doability $D/doability </dev/null
      [ -n "$vid" ] && gsutil -q cp $vid $B/from_gcp/videos/${SID}__level2gap_g$k.mp4
      gsutil -q cp $R $B/level2gap/done/${SID}__g$k && summary+="   published done/ + from_gcp\n"
    fi
  fi
done
# 5. outputs
( cd $W && tar czf logs.tgz --exclude='*.mp4' --exclude='*.usd*' --exclude='gap_trace' job.log g*.log root live/*__level2gap_g*/doability 2>/dev/null )
{ echo "# $JOB DONE"; echo "host $(hostname)  end $(date -u +%FT%TZ)  runtime $(( $(date +%s) - T0 )) s  sid $SID"
  echo "toolkit l2tk_$TKM.tgz; key md5s:"; grep -E 'level2/(level2|mech_runtime|planner_lib)\.py|level2gap/(mech_prims|gap_connector|run_gap)\.py|isaac_doab/doab_eval\.py' $TKD/MANIFEST.txt | cut -c1-8,33-
  echo "graph workflow.json $(md5sum < $W/graph/workflow.json | cut -c1-8)"; echo "results:"; printf "$summary"; } > $W/RESULT.md
cat $W/RESULT.md
up() { for t in 1 2 3; do gsutil -q cp "$@" </dev/null && return 0; echo "upload try $t failed ($*)"; sleep $((10*t)); done; return 1; }
up $W/logs.tgz $LOG $O/; up $W/RESULT.md $O/RESULT.md || echo "RESULT.md upload failed 3x"
[ "${L2JOB_KEEP:-0}" = 1 ] || rm -rf $W/live $W/home $W/tk
