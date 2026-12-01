#!/bin/bash
# run_rh.sh <jobid> (tri4): fcf71 drooping-lid check. Same arms as rp_fcf71 (R one bag/one case x2, F full x1), level1 run
# through hingewrap.py: end-state hinge angle vs USD lower limit for each case. Diagnostic only.
J=$(cd "$(dirname "$0")" && pwd); cd "$J"; JOB=$1; OUTGS=gs://rss-frozen1000-sync/jobpool/out/tri4/$JOB; T0=$(date +%s)
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600 TMPDIR=$J/tmp
mkdir -p tmp res
for m in R; do mkdir -p scene_$m; cp -r scene/isaac scene_$m/; ~/rss/isaac/bin/python reduce.py scene/isaac/scene.usda scene_$m/isaac/scene.usda $m > res/reduce_$m.log 2>&1; done
md5sum tk_live/level1.py tk_live/doab_eval.py hingewrap.py scene/isaac/scene.usda scene_R/isaac/scene.usda goals/*/goal.json > md5s.txt
one() { a=$1; k=$2; case $a in F) S=scene; T=scene/twin;; R) S=scene_R; T=scene/twin_R;; esac
  O=$J/res/${a}_r$k; mkdir -p $O
  timeout 2700 ~/rss/isaac/bin/python $J/hingewrap.py $O/hinge.json $J/tk_live --bundle $J/$S/isaac --twin $J/$T --goal $J/goals/$a/goal.json --out $O > $O/run.log 2>&1; echo "rc=$?" >> $O/run.log
  python3 - "${a}_r$k" "$O" <<'PY'
import json,sys
n,o=sys.argv[1:]
try:
    r=json.load(open(o+'/level1_result.json')); h=json.load(open(o+'/hinge.json'))
    c0=[c for c in r['checks'] if c['check']['args'].get('a')=='plastic_box_0']; d=c0[0].get('detail',{}) if c0 else {}
    hs=' '.join('%s=%.3fdeg(lo=%s,start=%s)'%(k.split('/')[-2],v.get('angle_deg',float('nan')),v.get('physics:lowerLimit'),v.get('state:angular:physics:position')) for k,v in h.items() if isinstance(v,dict))
    print('%s|%s|box0_film_inside=%s|%s'%(n,'PASS' if r.get('pass') else 'FAIL',d.get('film_points_inside_item'),hs))
except Exception as e: print('%s|ERROR|%s'%(n,e))
PY
}
export -f one; export J
printf "R 1\nR 2\nF 1\n" | xargs -P 3 -L 1 bash -c 'one $0 $1' | tee summary.txt
tar czf out.tgz summary.txt md5s.txt $(find res -name '*.json') $(find res -name run.log)
E=$(grep -c '|ERROR' summary.txt)
{ echo "# $JOB $([ $E -lt 3 ] && echo DONE || echo FAILED)"; echo "scene $(cat sid.txt) host $(hostname) runtime $(( $(date +%s)-T0 ))s errors $E"; cat md5s.txt; cut -c1-1500 summary.txt; } > RESULT.md
gsutil -q cp out.tgz summary.txt "$OUTGS/"; gsutil -q cp RESULT.md "$OUTGS/RESULT.md"; exit 0
