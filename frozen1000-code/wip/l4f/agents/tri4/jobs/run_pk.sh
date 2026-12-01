#!/bin/bash
# run_pk.sh <jobid> (tri4): a1 packed-bag goal for ONE scene, draped in Isaac with isaac_pack (fixer1c tool, md5 in md5s.txt),
# on the LIVE film-out bundle, live graders carried in tk_live/ (level1 91b54a6f, doab_eval f4912395), then standalone Level 1 x2
# on the packed goal. Optional: goal_prev/ (an earlier goal) gets one standalone L1 on the same bundle.
J=$(cd "$(dirname "$0")" && pwd); cd "$J"; JOB=$1; OUTGS=gs://rss-frozen1000-sync/jobpool/out/tri4/$JOB; T0=$(date +%s)
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600 TMPDIR=$J/tmp
mkdir -p tmp res; PY=~/rss/isaac/bin/python; S=$(cat sid.txt)
md5sum tk_live/level1.py tk_live/doab_eval.py isaac_pack.py scene/isaac/scene.usda scene/twin/scene.py goal0/goal.json > md5s.txt
CFG=""; [ -f cfg.json ] && CFG="--cfg $J/cfg.json"
l1() { timeout 2700 $PY $J/tk_live/level1.py --bundle $J/scene/isaac --twin $J/scene/twin --goal $1 --out $2 > $2.log 2>&1; echo "rc=$?" >> $2.log; }
summ() { python3 - "$1" "$2" <<'PY'
import json,sys
try:
    r=json.load(open(sys.argv[2])); f=[c for c in r['checks'] if not c.get('pass')]
    print('%s|%s|stable=%s|%d/%d|dgo=%s|unmeas=%d|err=%s|fail=%s'%(sys.argv[1],'PASS' if r.get('pass') else 'FAIL',r.get('stable'),len(r['checks'])-len(f),len(r['checks']),r.get('deformable_goal_ok'),len(r.get('unmeasurable') or []),(r.get('goal_errors') or [])[:2],[(c['check'].get('measure'),c['check'].get('args'),c.get('value')) for c in f][:8]))
except Exception as e: print('%s|ERROR|%s'%(sys.argv[1],e))
PY
}
if [ -f goal_prev/goal.json ]; then l1 $J/goal_prev/goal.json $J/res/prev_r1 & fi
timeout 5400 $PY $J/isaac_pack.py --bundle $J/scene/isaac --twin $J/scene/twin --goal $J/goal0/goal.json --out $J/res/pack --doab $J/tk_live $CFG > $J/res/pack.log 2>&1; echo "rc=$?" >> $J/res/pack.log
if [ -f res/pack/goal.json ]; then l1 $J/res/pack/goal.json $J/res/s1 & sleep 60; l1 $J/res/pack/goal.json $J/res/s2 & fi
wait
{ grep -h "ISAAC_PACK" res/pack.log | cut -c1-1500; [ -f res/pack/level1/level1_result.json ] && summ pack_insession res/pack/level1/level1_result.json
  for r in prev_r1 s1 s2; do [ -d res/$r ] && summ $r res/$r/level1_result.json; done; } > summary.txt
(cd res/pack 2>/dev/null && md5sum goal*.json *.npy > ../pack_files_md5.txt 2>/dev/null)
tar czf out.tgz md5s.txt summary.txt cfg.json $(ls res/*.log) res/pack_files_md5.txt $(find res -name "*.json" -o -name "*.npy" | grep -v "/tmp/") 2>/dev/null
NP=$(grep -c "|PASS|" summary.txt); NE=$(grep -c "|ERROR|" summary.txt)
{ echo "# $JOB $([ -f res/pack/level1/level1_result.json ] || [ -f res/pack/goal_GATE_FAILED.json ] || [ -f res/pack/pack_result.json ] && echo DONE || echo FAILED)"
  echo "scene $S host $(hostname) runtime $(( $(date +%s)-T0 ))s pass_runs $NP error_runs $NE"; cat md5s.txt; cut -c1-1200 summary.txt; } > RESULT.md
gsutil -q cp out.tgz summary.txt "$OUTGS/" ; gsutil -q cp RESULT.md "$OUTGS/RESULT.md"; exit 0
