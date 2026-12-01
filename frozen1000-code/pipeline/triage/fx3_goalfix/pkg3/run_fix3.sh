#!/bin/bash
# run_fix3.sh <jobid> <sid>...  grader-v3 LIVE (owner v3f): NEG control + goal-settle + L1 x1 on the settled goal, v3 task from
# scratch/rewrite_v3/v3/<sid>/task.json. Goal = goals/<sid>/ of this tarball if present (repaired), else the released/mapped goal.
# avoid.txt "sid<TAB>host": skip that scene (row host_avoided) when this runner is that host (re-run on a different host).
J=$(cd "$(dirname "$0")" && pwd); cd "$J"; export OMNI_KIT_ACCEPT_EULA=YES; export TMPDIR=$J/tmp; mkdir -p tmp res scenes
for v in $(env | grep -oE '^(DOAB_[A-Z0-9_]*|OMP_NUM_THREADS|MKL_NUM_THREADS|OPENBLAS_NUM_THREADS)='); do unset ${v%=}; done
export DOAB_NO_WARM=1
ID=$1; shift; OUTGS=gs://rss-frozen1000-sync/jobpool/out/v3f/$ID; T0=$(date +%s); PY=~/rss/isaac/bin/python; HN=$(hostname)
GS=gs://rss-frozen1000-sync; TK=~/rss/isaac_doab; : > summary.jsonl
md5sum $TK/{level1,doab_eval,goal_settle,negative_control}.py > md5s.txt
gsutil -q cp $GS/scratch/coordinator/release_scene_md5.tsv rel.tsv
runb() { tag=$1; S=$2; shift 2; O=$J/res/$(basename $S)/$tag; mkdir -p $O
  timeout 900 $PY "$@" --bundle $S/isaac --twin $S/twin --out $O > $O/run.log 2>&1; echo "rc=$?" >> $O/run.log; }
rune() { tag=$1; S=$2; shift 2; O=$J/res/$(basename $S)/$tag; mkdir -p $O
  timeout 900 $PY "$@" --bundle $S --task $S/doab/task_rss.json --info $S/doab/doab_info.json --out $O > $O/run.log 2>&1; echo "rc=$?" >> $O/run.log; }
for sid in "$@"; do S=$J/scenes/$sid; mkdir -p $S res/$sid
  if grep -q "^$sid	$HN\$" avoid.txt 2>/dev/null; then echo "{\"sid\":\"$sid\",\"host_avoided\":\"$HN\"}" >> summary.jsonl; rm -rf $S; continue; fi
  want=$(awk -F'\t' -v s=$sid '$1==s{w=$2}END{print w}' rel.tsv)
  case $sid in
  eval_*) R=rune; src=
    for p in to_gcp/doability to_gcp/e_triage; do rm -rf $S/pkg; mkdir -p $S/pkg
      gsutil -q cp $GS/$p/$sid/scene.usda $S/pkg/scene.usda 2>/dev/null || continue
      [ "$(md5sum $S/pkg/scene.usda | cut -d' ' -f1)" = "$want" ] && { src=$p; break; }; done
    rm -rf $S/pkg
    [ -n "$src" ] && gsutil -q -m rsync -r -x '.*\.(png|jpg|mp4)$' $GS/$src/$sid $S >/dev/null 2>&1
    RS=$GS/scratch/v3e_restage/$sid
    if gsutil -q stat $RS/scene.usda 2>/dev/null; then
      gsutil -q -m rsync -r -x '.*\.(png|jpg|mp4)$' $GS/to_gcp/doability/$sid $S >/dev/null 2>&1; mkdir -p $S/doab
      gsutil -q cp $RS/scene.usda $S/scene.usda; gsutil -q cp $RS/doab_info.json $S/doab/doab_info.json 2>/dev/null; fi
    mkdir -p $S/doab; for f in doab_info.json task_rss.json; do [ -f $S/doab/$f ] || gsutil -q cp $GS/from_gcp/doability_level1/$sid/doab/$f $S/doab/$f 2>/dev/null; done
    gsutil -q cp $GS/scratch/rewrite_v3/v3/$sid/task.json $S/doab/task_rss.json 2>/dev/null
    have=$(md5sum $S/scene.usda 2>/dev/null | cut -d' ' -f1); TASKF=$S/doab/task_rss.json
    mkdir -p $S/goal
    if [ ! -d goals/$sid ]; then gsrc=$(awk -F'\t' -v s=$sid '$1==s{print $2}' goal_map_v3.tsv | head -1)
      case $gsrc in *.json) gsutil -q cp $GS/$gsrc $S/goal/goal.json 2>/dev/null; gsutil -q cp "$(dirname $GS/$gsrc)/*.npy" $S/goal/ 2>/dev/null;;
        NONE|NO_BUNDLE|"") ;; *) gsutil -q -m rsync -r $GS/$gsrc $S/goal >/dev/null 2>&1;; esac; fi;;
  *) R=runb; mkdir -p $S/isaac $S/twin $S/goal
    if grep -qx "$sid" nas_restaged.txt; then SRC=$GS/jobpool/inputs/v3s/nas/$sid; else SRC=$GS/to_gcp/doability/$sid; fi
    gsutil -q -m rsync -r $SRC/isaac $S/isaac >/dev/null 2>&1
    gsutil -q -m rsync -r $SRC/twin $S/twin >/dev/null 2>&1
    mkdir -p $S/twin/run $S/twin/assets
    gsutil -q cp $GS/scratch/rewrite_v3/v3/$sid/task.json $S/twin/task.json 2>/dev/null
    have=$(md5sum $S/isaac/scene.usda 2>/dev/null | cut -d' ' -f1); TASKF=$S/twin/task.json
    if [ ! -d goals/$sid ]; then gsutil -q -m rsync -r $GS/to_gcp/doability/$sid/level1/doability $S/goal >/dev/null 2>&1
      [ -f $S/goal/goal.json ] || gsutil -q cp $GS/from_gcp/doability_level1/$sid/doability/goal.json $S/goal/goal.json >/dev/null 2>&1; fi;;
  esac
  [ -d goals/$sid ] && { rm -rf $S/goal; mkdir -p $S/goal; cp -r goals/$sid/. $S/goal/; }
  if { [ -n "$want" ] && [ "$have" != "$want" ]; } || [ -z "$have" ] || [ ! -f $S/goal/goal.json ] || [ ! -f $TASKF ]; then
    echo "{\"sid\":\"$sid\",\"fetch_error\":\"md5/files: have=$have want=$want goal=$([ -f $S/goal/goal.json ] && echo y || echo n) task=$([ -f $TASKF ] && echo y || echo n)\"}" >> summary.jsonl; rm -rf $S; continue; fi
  $R NEG $S $TK/negative_control.py
  $R SETTLE $S $TK/goal_settle.py --goal $S/goal/goal.json --settle-out $J/res/$sid/settled_goal
  [ -f res/$sid/settled_goal/goal.json ] && $R L1 $S $TK/level1.py --goal $J/res/$sid/settled_goal/goal.json
  python3 triage_summary.py res/$sid >> summary.jsonl 2>&1 || echo "{\"sid\":\"$sid\",\"summary_error\":1}" >> summary.jsonl
  rm -rf $S
done
tar czf out.tgz summary.jsonl md5s.txt $(find res -name '*.json' -o -name '*.npy' -o -name run.log) 2>/dev/null
N=$#; G=$(wc -l < summary.jsonl)
{ echo "# $ID $([ $G -eq $N ] && echo DONE || echo FAILED)"; echo "host $HN runtime $(( $(date +%s)-T0 ))s scenes $N rows $G"; cut -c1-300 summary.jsonl; } > RESULT.md
gsutil -q cp out.tgz summary.jsonl RESULT.md "$OUTGS/"; exit 0
