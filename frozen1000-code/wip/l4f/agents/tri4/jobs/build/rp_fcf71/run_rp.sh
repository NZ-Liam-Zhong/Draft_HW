#!/bin/bash
# run_rp.sh <jobid> (tri4): fcf71 film-through-closed-case repro. Arms: F full scene x2, R one bag/one case x3, R2 bag_0 only (all rigid kept) x2.
J=$(cd "$(dirname "$0")" && pwd); cd "$J"; JOB=$1; OUTGS=gs://rss-frozen1000-sync/jobpool/out/tri4/$JOB; T0=$(date +%s)
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600 TMPDIR=$J/tmp
mkdir -p tmp res
for m in R R2; do mkdir -p scene_$m; cp -r scene/isaac scene_$m/; ~/rss/isaac/bin/python reduce.py scene/isaac/scene.usda scene_$m/isaac/scene.usda $m > res/reduce_$m.log 2>&1; done
md5sum tk_live/level1.py tk_live/doab_eval.py scene/isaac/scene.usda scene_R/isaac/scene.usda scene_R2/isaac/scene.usda scene/twin/task.json scene/twin_R/task.json goals/*/goal.json goals/*/plastic_bag_0_points.npy > md5s.txt
one() { a=$1; k=$2; case $a in F) S=scene; T=scene/twin;; R) S=scene_R; T=scene/twin_R;; R2) S=scene_R2; T=scene/twin_R;; esac
  O=$J/res/${a}_r$k; mkdir -p $O
  timeout 2700 ~/rss/isaac/bin/python $J/tk_live/level1.py --bundle $J/$S/isaac --twin $J/$T --goal $J/goals/$a/goal.json --out $O > $O/run.log 2>&1; echo "rc=$?" >> $O/run.log
  python3 - "${a}_r$k" "$O/level1_result.json" <<'PY'
import json,sys
try:
    r=json.load(open(sys.argv[2])); f=[c for c in r['checks'] if not c.get('pass')]
    pen=r.get('deformable_goal_interpenetration'); c0=[c for c in r['checks'] if c['check']['args'].get('a')=='plastic_box_0']
    d=c0[0].get('detail',{}) if c0 else {}
    print('%s|%s|stable=%s|%d/%d|dgo=%s|pen=%s|box0=%s inside=%s|breaks=%d|unmeas=%s|fail=%s'%(sys.argv[1],'PASS' if r.get('pass') else 'FAIL',r.get('stable'),len(r['checks'])-len(f),len(r['checks']),r.get('deformable_goal_ok'),pen,c0[0].get('value') if c0 else None,d.get('film_points_inside_item'),len(r.get('joint_breaks') or []),str(r.get('unmeasurable'))[:200],[(c['check'].get('measure'),c['check'].get('args'),c.get('value')) for c in f][:8]))
except Exception as e: print('%s|ERROR|%s'%(sys.argv[1],e))
PY
}
export -f one; export J
printf "R 1\nR 2\nR 3\nR2 1\nF 1\nR2 2\nF 2\n" | xargs -P 3 -L 1 bash -c 'one $0 $1' | tee summary.txt
tar czf out.tgz summary.txt md5s.txt res/reduce_*.log $(find res -name level1_result.json) $(find res -name run.log)
E=$(grep -c '|ERROR' summary.txt)
{ echo "# $JOB $([ $E -lt 7 ] && echo DONE || echo FAILED)"; echo "scene $(cat sid.txt) host $(hostname) runtime $(( $(date +%s)-T0 ))s errors $E"; cat md5s.txt; cat res/reduce_*.log | tail -6; cut -c1-1200 summary.txt; } > RESULT.md
gsutil -q cp out.tgz summary.txt "$OUTGS/"; gsutil -q cp RESULT.md "$OUTGS/RESULT.md"; exit 0
