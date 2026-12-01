#!/bin/bash
# run_triage.sh <jobid> <sid>...  grader-v3 LIVE triage round 2: NEG, goal-settle, L1 x1 on the settled goal. FULL twin staged.
J=$(cd "$(dirname "$0")" && pwd); cd "$J"; export OMNI_KIT_ACCEPT_EULA=YES; export TMPDIR=$J/tmp; mkdir -p tmp res scenes
for v in $(env | grep -oE '^(DOAB_[A-Z0-9_]*|OMP_NUM_THREADS|MKL_NUM_THREADS|OPENBLAS_NUM_THREADS)='); do unset ${v%=}; done
export DOAB_NO_WARM=1
ID=$1; shift; OUTGS=gs://rss-frozen1000-sync/jobpool/out/v3s/$ID; T0=$(date +%s); PY=~/rss/isaac/bin/python
GS=gs://rss-frozen1000-sync; : > summary.jsonl
md5sum ~/rss/isaac_doab/{level1,doab_eval,goal_settle,negative_control}.py > md5s.txt
gsutil -q cp $GS/scratch/coordinator/release_scene_md5.tsv rel.tsv
run() { tag=$1; S=$2; shift 2; O=$J/res/$(basename $S)/$tag; mkdir -p $O
  timeout 900 $PY "$@" --bundle $S/isaac --twin $S/twin --out $O > $O/run.log 2>&1; echo "rc=$?" >> $O/run.log; }
for sid in "$@"; do S=$J/scenes/$sid; mkdir -p $S/isaac $S/twin $S/goal
  want=$(grep "^$sid	" rel.tsv | tail -1 | cut -f2)
  if grep -qx "$sid" nas_restaged.txt; then SRC=$GS/jobpool/inputs/v3s/nas/$sid; else SRC=$GS/to_gcp/doability/$sid; fi
  gsutil -q -m rsync -r $SRC/isaac $S/isaac >/dev/null 2>&1
  gsutil -q -m rsync -r $SRC/twin $S/twin >/dev/null 2>&1      # FULL twin (assets, ref, run included)
  mkdir -p $S/twin/run $S/twin/assets
  gsutil -q -m rsync -r $GS/to_gcp/doability/$sid/level1/doability $S/goal >/dev/null 2>&1
  [ -f $S/goal/goal.json ] || gsutil -q cp $GS/from_gcp/doability_level1/$sid/doability/goal.json $S/goal/goal.json >/dev/null 2>&1
  [ -f goals/$sid/goal.json ] && rm -f $S/goal/*.json && cp -r goals/$sid/. $S/goal/
  gsutil -q cp $GS/scratch/rewrite_v3/v3/$sid/task.json $S/twin/task.json 2>/dev/null
  have=$(md5sum $S/isaac/scene.usda 2>/dev/null | cut -d' ' -f1)
  mkdir -p res/$sid; [ -z "$want" ] && echo "md5 not in release table (unverified)" > res/$sid/md5_note.txt
  echo "stage=$SRC twin_files=$(find $S/twin -type f | wc -l) scene_py=$([ -f $S/twin/scene.py ] && echo y || echo n)" > res/$sid/stage_note.txt
  if { [ -n "$want" ] && [ "$have" != "$want" ]; } || [ -z "$have" ] || [ ! -f $S/goal/goal.json ] || [ ! -f $S/twin/task.json ]; then
    echo "{\"sid\":\"$sid\",\"fetch_error\":\"md5/files: have=$have want=$want goal=$([ -f $S/goal/goal.json ] && echo y || echo n) task=$([ -f $S/twin/task.json ] && echo y || echo n)\"}" >> summary.jsonl; rm -rf $S; continue; fi
  G=$S/goal/goal.json
  run NEG $S $HOME/rss/isaac_doab/negative_control.py
  run SETTLE $S $HOME/rss/isaac_doab/goal_settle.py --goal $G --settle-out $J/res/$sid/settled_goal
  if [ -f res/$sid/settled_goal/goal.json ]; then run L1 $S $HOME/rss/isaac_doab/level1.py --goal $J/res/$sid/settled_goal/goal.json; fi
  python3 triage_summary.py res/$sid >> summary.jsonl 2>&1 || echo "{\"sid\":\"$sid\",\"summary_error\":1}" >> summary.jsonl
  rm -rf $S
done
tar czf out.tgz summary.jsonl md5s.txt $(find res -name '*.json' -o -name '*.npy' -o -name run.log -o -name stage_note.txt) 2>/dev/null
N=$#; G=$(wc -l < summary.jsonl)
{ echo "# $ID $([ $G -eq $N ] && echo DONE || echo FAILED)"; echo "host $(hostname) runtime $(( $(date +%s)-T0 ))s scenes $N rows $G"; cut -c1-300 summary.jsonl; } > RESULT.md
gsutil -q cp out.tgz summary.jsonl RESULT.md "$OUTGS/"; exit 0
