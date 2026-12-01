#!/bin/bash
# f7c tape-film iterations pool job (bash runner). Usage: bash tfjob.sh <jobid> <sid> <pkg_md5> [ENV=VAL ...]
# A/B on ONE scene: old = live usd_export b91c4766 (copy in pkg), new = b91c4766 + stick/tape film iteration law (copy in pkg).
# Same twin, same env both arms: export (settle 100) -> isaac_check -> level1 (timed) [+ level1 with tape sticks 'peeled'].
# Every stick in each arm's bundle: rig stick_test.py (pkg) with the gate candidate mech_runtime fe9961e8 (pkg):
# peel12 (12 mm grip), far (up/back 10 cm), tshear (pull 5 mm away). Writes ONLY under ~/rss/pool/<jobid>/.
# Reads live ~/rss/isaac, ~/rss/robosimstudio, ~/rss/isaac_doab (never modifies; md5s recorded).
JOB=$1; SID=$2; MD5=$3; shift 3; B=gs://rss-frozen1000-sync; O=$B/jobpool/out/f7c/$JOB
J=$HOME/rss/pool/$JOB; mkdir -p $J; find $J -mindepth 1 -maxdepth 1 ! -name tfjob.sh -exec rm -rf {} +; cd $J || exit 0; T0=$(date +%s); exec > $J/job.log 2>&1
fin() { st=$1; shift; { echo "# $JOB $st"; echo "host $(hostname) sid $SID pkg $MD5 runtime $(( ($(date +%s)-T0)/60 )) min"; echo "$@"; cat toolkit_md5.txt 2>/dev/null; [ -f summary.txt ] && cat summary.txt; } > RESULT.md
  tar czf out.tgz job.log summary.txt summary.json times.txt */*.log */isaac/manifest.json */isaac/isaac_check.json */l1/level1_result.json */l1p/level1_result.json src/goal_peeled.json */rig/*.json 2>/dev/null
  gsutil -q cp out.tgz $O/out.tgz; gsutil -q cp RESULT.md $O/RESULT.md; exit 0; }
gsutil -q cp $B/jobpool/inputs/f7c/tfpkg.tgz pkg.tgz || fin FAILED "fetch pkg failed"
[ "$(md5sum pkg.tgz | cut -d' ' -f1)" = "$MD5" ] || fin FAILED "pkg md5 mismatch"
tar xzf pkg.tgz && rm pkg.tgz || fin FAILED "untar failed"
for p in $HOME/rss/isaac/bin/python $HOME/rss/robosimstudio/.venv/bin/python $HOME/rss/isaac_doab/level1.py; do [ -e $p ] || fin FAILED "missing runtime $p"; done
md5sum $HOME/rss/isaac_doab/level1.py pipe_*/rss_isaac_export/usd_export.py rt/mech_runtime.py stick_test.py > toolkit_md5.txt
TU=""; for kv in "$@"; do case $kv in FR_TWIN_URL=*) TU=${kv#*=};; esac; done
mkdir -p src; if [ -n "$TU" ]; then gsutil -q -m cp -r $TU src/; TS=$TU; elif gsutil -q stat $B/film_reexport/src/$SID/UPLOADED; then gsutil -q -m cp -r $B/film_reexport/src/$SID/twin src/; TS=film_src; else gsutil -q -m cp -r $B/to_gcp/doability/$SID/twin src/; TS=to_gcp; fi
gsutil -q cp $B/from_gcp/doability_level1/$SID/doability/goal.json src/goal.json
[ -f src/twin/scene.py ] && [ -f src/goal.json ] || fin FAILED "twin/goal fetch failed ($TS)"
BEND=""; MOD=rss_isaac_export; for kv in "$@"; do case $kv in RSS_FR_REST_BEND=*) BEND="--cloth-rest-bend ${kv#*=}";; FR_EXPORT_MOD=*) MOD=${kv#*=};; FR_TWIN_URL=*) ;; *) export "$kv";; esac; done
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600
PY=$HOME/rss/isaac/bin/python
for v in old new; do P=$J/pipe_$v; mkdir -p $J/$v
  (cd $HOME/rss/robosimstudio && PYTHONPATH=$P:$J/hooks:$HOME/rss/robosimstudio timeout 2400 .venv/bin/python -m $MOD $J/src/twin --out $J/$v/isaac --settle 100 $BEND > $J/$v/export.log 2>&1); echo "$v export rc=$?"
  [ -f $v/isaac/scene.usda ] || continue
  timeout 1500 $PY $P/rss_isaac_export/isaac_check.py $J/$v/isaac --gpu 0 > $J/$v/check.log 2>&1; echo "$v check rc=$?"
  t=$(date +%s); timeout 3600 $PY $HOME/rss/isaac_doab/level1.py --bundle $J/$v/isaac --twin $J/src/twin --goal $J/src/goal.json --out $J/$v/l1 > $J/$v/l1.log 2>&1; echo "$v l1 rc=$?"
  echo "$v l1_wall_s $(( $(date +%s)-t ))" >> times.txt
done
python3 -c "
import json;g=json.load(open('src/goal.json'));m=json.load(open('new/isaac/manifest.json'))
n=[d['name'] for d in m.get('mechanisms',[]) if d.get('source')=='rss.tape']
g.setdefault('mechanisms',{}).update({k:'peeled' for k in n}); json.dump(g,open('src/goal_peeled.json','w'),indent=1); print(len(n))" > npeel.txt 2>&1
if [ "$(cat npeel.txt)" != "0" ] && [ -f src/goal_peeled.json ]; then for v in old new; do [ -f $v/isaac/scene.usda ] || continue
  t=$(date +%s); timeout 3600 $PY $HOME/rss/isaac_doab/level1.py --bundle $J/$v/isaac --twin $J/src/twin --goal $J/src/goal_peeled.json --out $J/$v/l1p > $J/$v/l1p.log 2>&1; echo "$v l1p rc=$?"
  echo "$v l1p_wall_s $(( $(date +%s)-t ))" >> times.txt; done; fi
for v in old new; do [ -f $v/isaac/manifest.json ] || continue; mkdir -p $v/rig
  names=$(python3 -c "
import json;m=json.load(open('$v/isaac/manifest.json'));print(' '.join(d['name'] for d in m.get('mechanisms',[]) if d.get('type')=='stick'][:2]))" 2>/dev/null)
  for n in $names; do
    run() { t=$1; shift; timeout 1500 $PY $J/stick_test.py --rt $J/rt --bundle $J/$v/isaac --stick $n --hold-body "$@" --out $J/$v/rig/${t}_$n.json > $J/$v/rig/${t}_$n.log 2>&1; echo "$v $n $t rc=$?"; }
    run peel12 --edge-mm 12; run far --edge-mm 12 --peel-up 0.1 --peel-back 0.1; run tshear --peel-up 0 --peel-back=-0.005
  done; done
python3 sumtf.py $J $SID $TS "$*" > summary.txt 2>&1
fin DONE "TFDONE"
