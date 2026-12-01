#!/bin/bash
# run_l1.sh <jobid> (tri4): standalone Level 1 of each goals/<g>/goal.json on scene/isaac + scene/twin, REPS runs each (reps.txt),
# up to 3 in parallel; live graders carried in tk_live/ (md5s in md5s.txt).
J=$(cd "$(dirname "$0")" && pwd); cd "$J"; JOB=$1; OUTGS=gs://rss-frozen1000-sync/jobpool/out/tri4/$JOB; T0=$(date +%s)
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600 TMPDIR=$J/tmp
mkdir -p tmp res; REPS=$(cat reps.txt 2>/dev/null || echo 2)
md5sum tk_live/level1.py tk_live/doab_eval.py scene/isaac/scene.usda scene/twin/scene.py goals/*/goal.json > md5s.txt
one() { g=$1; k=$2; O=$J/res/${g}_r$k; mkdir -p $O
  timeout 2700 ~/rss/isaac/bin/python $J/tk_live/level1.py --bundle $J/scene/isaac --twin $J/scene/twin --goal $J/goals/$g/goal.json --out $O --seconds $(cat $J/seconds.txt 2>/dev/null || echo 2.0) > $O/run.log 2>&1; echo "rc=$?" >> $O/run.log
  python3 - "${g}_r$k" "$O/level1_result.json" <<'PY'
import json,sys
try:
    r=json.load(open(sys.argv[2])); f=[c for c in r['checks'] if not c.get('pass')]
    print('%s|%s|stable=%s|%d/%d|dgo=%s|breaks=%s|err=%s|fail=%s'%(sys.argv[1],'PASS' if r.get('pass') else 'FAIL',r.get('stable'),len(r['checks'])-len(f),len(r['checks']),r.get('deformable_goal_ok'),[b.get('jointPath','?').split('/')[-2:] for b in (r.get('joint_breaks') or [])][:6],(r.get('goal_errors') or [])[:2],[(c['check'].get('measure'),c['check'].get('args'),c.get('value')) for c in f][:8]))
except Exception as e: print('%s|ERROR|%s'%(sys.argv[1],e))
PY
}
export -f one; export J
for g in $(ls goals); do for k in $(seq 1 $REPS); do echo "$g $k"; done; done | xargs -P 3 -L 1 bash -c 'one $0 $1' | tee summary.txt
tar czf out.tgz summary.txt md5s.txt $(find res -name level1_result.json) $(find res -name run.log)
N=$(( REPS * $(ls goals | wc -l) )); E=$(grep -c '|ERROR' summary.txt)
{ echo "# $JOB $([ $E -eq 0 ] && [ $(wc -l < summary.txt) -eq $N ] && echo DONE || echo FAILED)"; echo "scene $(cat sid.txt) host $(hostname) runtime $(( $(date +%s)-T0 ))s runs $N errors $E"; cat md5s.txt; cut -c1-1000 summary.txt; } > RESULT.md
gsutil -q cp out.tgz summary.txt "$OUTGS/"; gsutil -q cp RESULT.md "$OUTGS/RESULT.md"; exit 0
