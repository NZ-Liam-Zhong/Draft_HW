#!/bin/bash
# run_pkv.sh <jobid> (tri4): isaac_pack variants cfgs/<v>.json (sorted) on ONE scene (live film-out bundle), 2 packs in parallel; each gated pack
# runs Level 1 in-session; then standalone Level 1 x2 on the goal of the first variant (sorted order) whose in-session L1 PASSED.
J=$(cd "$(dirname "$0")" && pwd); cd "$J"; JOB=$1; OUTGS=gs://rss-frozen1000-sync/jobpool/out/tri4/$JOB; T0=$(date +%s)
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600 TMPDIR=$J/tmp
mkdir -p tmp res; PY=~/rss/isaac/bin/python; S=$(cat sid.txt)
md5sum tk_live/level1.py tk_live/doab_eval.py isaac_pack.py scene/isaac/scene.usda scene/twin/scene.py cfgs/*.json $(ls goal*/*.json goal*/*.npy scene/twin*/task.json) > md5s.txt
pk() { v=$1; TW=$(cat $J/cfgs/$v.twin 2>/dev/null || echo twin); G0=$(cat $J/cfgs/$v.goal 2>/dev/null || echo goal0/goal.json); timeout 3600 $PY $J/isaac_pack.py --bundle $J/scene/isaac --twin $J/scene/$TW --goal $J/$G0 --out $J/res/pack_$v --doab $J/tk_live --cfg $J/cfgs/$v.json --l1-even-if-gate-fails > $J/res/pack_$v.log 2>&1; echo "rc=$?" >> $J/res/pack_$v.log; }
l1() { timeout 2700 $PY $J/tk_live/level1.py --bundle $J/scene/isaac --twin $J/scene/$3 --goal $1 --out $2 > $2.log 2>&1; echo "rc=$?" >> $2.log; }
summ() { python3 - "$1" "$2" <<'PY'
import json,sys
try:
    r=json.load(open(sys.argv[2])); f=[c for c in r['checks'] if not c.get('pass')]
    print('%s|%s|stable=%s|%d/%d|dgo=%s|breaks=%d|err=%s|fail=%s'%(sys.argv[1],'PASS' if r.get('pass') else 'FAIL',r.get('stable'),len(r['checks'])-len(f),len(r['checks']),r.get('deformable_goal_ok'),len(r.get('joint_breaks') or []),(r.get('goal_errors') or [])[:2],[(c['check'].get('measure'),c['check'].get('args'),c.get('value')) for c in f][:8]))
except Exception as e: print('%s|ERROR|%s'%(sys.argv[1],e))
PY
}
export -f pk; export J PY
ls cfgs/*.json | xargs -n1 basename | sed 's/\.json$//' | xargs -P 2 -L 1 bash -c 'pk $0'
BEST=""; for v in $(ls cfgs/*.json | xargs -n1 basename | sed 's/\.json$//'); do f=res/pack_$v/level1/level1_result.json
  [ -z "$BEST" ] && [ -f $f ] && python3 -c "import json,sys;sys.exit(0 if json.load(open('$f')).get('pass') else 1)" && BEST=$v; done
if [ -n "$BEST" ]; then BTW=$(cat cfgs/$BEST.twin 2>/dev/null || echo twin); l1 $J/res/pack_$BEST/goal.json $J/res/${BEST}_s1 $BTW & sleep 60; l1 $J/res/pack_$BEST/goal.json $J/res/${BEST}_s2 $BTW & wait; fi
{ for v in $(ls cfgs/*.json | xargs -n1 basename | sed 's/\.json$//'); do echo "$v $(grep -h ISAAC_PACK res/pack_$v.log | cut -c1-600)"; [ -f res/pack_$v/level1/level1_result.json ] && summ ${v}_insession res/pack_$v/level1/level1_result.json; done
  echo "BEST=$BEST"; for r in s1 s2; do [ -d res/${BEST}_$r ] && summ ${BEST}_$r res/${BEST}_$r/level1_result.json; done; } > summary.txt
[ -n "$BEST" ] && (cd res/pack_$BEST && md5sum goal.json *.npy > ../best_files_md5.txt)
tar czf out.tgz md5s.txt summary.txt cfgs $(ls res/*.log) $(ls res/best_files_md5.txt 2>/dev/null) $(find res \( -name "*.json" -o -name "*.npy" \) | grep -v "/tmp/")
{ echo "# $JOB DONE"; echo "scene $S host $(hostname) runtime $(( $(date +%s)-T0 ))s best=$BEST"; cat md5s.txt; cut -c1-1000 summary.txt; } > RESULT.md
gsutil -q cp out.tgz summary.txt "$OUTGS/"; gsutil -q cp RESULT.md "$OUTGS/RESULT.md"; exit 0
