#!/bin/bash
# run_eval.sh <jobid> <sid>...  grader-v3 on LIVE toolkit (~/rss/isaac_doab, md5s recorded), EVAL-PACKAGE scenes:
# NEG, goal-settle, L1 x1 (v3 task) on the settled goal. Flat package: scene.usda + doab/{task_rss,doab_info}.json, no twin.
J=$(cd "$(dirname "$0")" && pwd); cd "$J"; export OMNI_KIT_ACCEPT_EULA=YES; export TMPDIR=$J/tmp; mkdir -p tmp res scenes
for v in $(env | grep -oE '^(DOAB_[A-Z0-9_]*|OMP_NUM_THREADS|MKL_NUM_THREADS|OPENBLAS_NUM_THREADS)='); do unset ${v%=}; done
export DOAB_NO_WARM=1
ID=$1; shift; OUTGS=gs://rss-frozen1000-sync/jobpool/out/v3e/$ID; T0=$(date +%s); PY=~/rss/isaac/bin/python
GS=gs://rss-frozen1000-sync; : > summary.jsonl
TK=~/rss/isaac_doab   # LIVE toolkit of the host
md5sum $TK/level1.py $TK/doab_eval.py $TK/goal_settle.py $TK/negative_control.py $TK/twin_info.py > md5s.txt
gsutil -q cp $GS/scratch/coordinator/release_scene_md5.tsv rel.tsv
run() { tag=$1; S=$2; shift 2; O=$J/res/$(basename $S)/$tag; mkdir -p $O
  timeout 900 $PY "$@" --bundle $S --task $S/doab/task_rss.json --info $S/doab/doab_info.json --out $O > $O/run.log 2>&1; echo "rc=$?" >> $O/run.log; }
for sid in "$@"; do S=$J/scenes/$sid; mkdir -p $S/doab $S/goal
  want=$(awk -F'\t' -v s=$sid '$1==s{w=$2}END{print w}' rel.tsv); have=; src=
  for p in to_gcp/doability to_gcp/e_triage; do
    rm -rf $S/pkg; mkdir -p $S/pkg
    gsutil -q cp $GS/$p/$sid/scene.usda $S/pkg/scene.usda 2>/dev/null || continue
    h=$(md5sum $S/pkg/scene.usda | cut -d' ' -f1); have="$have|$p:$h"
    if [ "$h" = "$want" ]; then src=$p; break; fi
  done
  rm -rf $S/pkg
  if [ -n "$src" ]; then
    gsutil -q -m rsync -r -x '.*\.(png|jpg|mp4)$' $GS/$src/$sid $S >/dev/null 2>&1
    for f in doab_info.json task_rss.json; do [ -f $S/doab/$f ] || gsutil -q cp $GS/from_gcp/doability_level1/$sid/doab/$f $S/doab/$f 2>/dev/null; done
  fi
  RS=$GS/scratch/v3e_restage/$sid
  if gsutil -q stat $RS/scene.usda 2>/dev/null; then   # eval2 restage: NAS release scene.usda (+doab_info) over the pool copy
    gsutil -q -m rsync -r -x '.*\.(png|jpg|mp4)$' $GS/to_gcp/doability/$sid $S >/dev/null 2>&1; mkdir -p $S/doab
    gsutil -q cp $RS/scene.usda $S/scene.usda; gsutil -q cp $RS/doab_info.json $S/doab/doab_info.json 2>/dev/null; src=restage
    echo "restage $sid scene_md5=$(md5sum $S/scene.usda | cut -d' ' -f1)" >> restage.log
  fi
  gsrc=$(awk -F'\t' -v s=$sid '$1==s{print $2}' goal_map.tsv | head -1); gmd5=$(awk -F'\t' -v s=$sid '$1==s{print $3}' goal_map.tsv | head -1)
  [ -n "$gsrc" ] && [ "$gsrc" != NONE ] && [ "$gsrc" != NO_BUNDLE ] && gsutil -q cp $GS/$gsrc $S/goal/goal.json 2>/dev/null
  if gsutil -q stat $RS/goal.json 2>/dev/null; then gsutil -q cp $RS/goal.json $S/goal/goal.json; gmd5=$(md5sum $S/goal/goal.json | cut -d' ' -f1); echo "goal override $sid" >> restage.log; fi
  gh=$(md5sum $S/goal/goal.json 2>/dev/null | cut -d' ' -f1)
  [ -f $S/doab/task_rss.json ] && cp $S/doab/task_rss.json $S/doab/task_rss.pre_v3.json
  gsutil -q cp $GS/scratch/rewrite_v3/v3/$sid/task.json $S/doab/task_rss.json 2>/dev/null
  have_s=$(md5sum $S/scene.usda 2>/dev/null | cut -d' ' -f1)
  if [ -z "$want" ] || [ "$have_s" != "$want" ] || [ ! -f $S/goal/goal.json ] || [ "$gh" != "$gmd5" ] || [ ! -f $S/doab/task_rss.json ] || [ ! -f $S/doab/doab_info.json ] || ! grep -q '"success"' $S/doab/task_rss.json; then
    echo "{\"sid\":\"$sid\",\"fetch_error\":\"md5/files: src=$src scene_have=$have_s want=$want seen=$have goal=$([ -f $S/goal/goal.json ] && echo y || echo n) goal_md5_ok=$([ "$gh" = "$gmd5" ] && echo y || echo n) task=$([ -f $S/doab/task_rss.json ] && echo y || echo n) info=$([ -f $S/doab/doab_info.json ] && echo y || echo n)\"}" >> summary.jsonl; rm -rf $S; continue; fi
  G=$S/goal/goal.json
  run NEG $S $TK/negative_control.py
  run SETTLE $S $TK/goal_settle.py --goal $G --settle-out $J/res/$sid/settled_goal
  if [ -f res/$sid/settled_goal/goal.json ]; then run L1 $S $TK/level1.py --goal $J/res/$sid/settled_goal/goal.json; fi
  python3 triage_summary.py res/$sid >> summary.jsonl 2>&1 || echo "{\"sid\":\"$sid\",\"summary_error\":1}" >> summary.jsonl
  rm -rf $S
done
tar czf out.tgz summary.jsonl md5s.txt $(find res -name '*.json' -o -name '*.npy' -o -name run.log) 2>/dev/null
N=$#; G=$(wc -l < summary.jsonl)
{ echo "# $ID $([ $G -eq $N ] && echo DONE || echo FAILED)"; echo "host $(hostname) runtime $(( $(date +%s)-T0 ))s scenes $N rows $G"; cat md5s.txt | cut -c1-8,33-; cut -c1-300 summary.jsonl; } > RESULT.md
gsutil -q cp out.tgz summary.jsonl RESULT.md "$OUTGS/"; exit 0
