#!/bin/bash
# f7c2 shell contact-sampling (stageS) regression (bash runner). Usage: bash dmjob.sh <jobid> <sid> <pkg_md5> [ENV=VAL ...]
# A/B on ONE twin. Both arms CARRIED in the pkg: old = live robosimstudio snapshot (bridge 03aa66e3, mirror 06d7e575, feedback 31a28edf),
# new = staged robosimstudio (live + f7c2 shell contact sampling, bridge 64d8c82a). Per arm: dmprobe (RSS-native 300 steps), export (live exporter, settle 100)
# -> isaac_check -> level1 (when a goal exists). Writes ONLY under ~/rss/pool/<jobid>/. Reads live ~/rss/isaac, ~/rss/robosimstudio (venv,
# materials), ~/rss/rss_real2sim_pipeline, ~/rss/isaac_doab (never modifies).
JOB=$1; SID=$2; MD5=$3; shift 3; B=gs://rss-frozen1000-sync; O=$B/jobpool/out/f7c2/$JOB
J=$HOME/rss/pool/$JOB; mkdir -p $J; find $J -mindepth 1 -maxdepth 1 ! -name dmjob.sh -exec rm -rf {} +; cd $J || exit 0; T0=$(date +%s); exec > $J/job.log 2>&1
fin() { st=$1; shift; { echo "# $JOB $st"; echo "host $(hostname) sid $SID pkg $MD5 runtime $(( ($(date +%s)-T0)/60 )) min"; echo "$@"; cat toolkit_md5.txt 2>/dev/null; [ -f summary.txt ] && cat summary.txt; } > RESULT.md
  tar czf out.tgz job.log summary.txt summary.json toolkit_md5.txt */probe.json */rss_path.txt */*.log */isaac/manifest.json */isaac/isaac_check.json */l1/level1_result.json 2>/dev/null
  gsutil -q cp out.tgz $O/out.tgz; gsutil -q cp RESULT.md $O/RESULT.md; exit 0; }
gsutil -q cp $B/jobpool/inputs/f7c2/sspkg.tgz pkg.tgz || fin FAILED "fetch pkg failed"
[ "$(md5sum pkg.tgz | cut -d' ' -f1)" = "$MD5" ] || fin FAILED "pkg md5 mismatch"
tar xzf pkg.tgz && rm pkg.tgz || fin FAILED "untar failed"
R=$HOME/rss/robosimstudio; X=$HOME/rss/rss_real2sim_pipeline
for p in $HOME/rss/isaac/bin/python $R/.venv/bin/python $X/rss_isaac_export/usd_export.py $HOME/rss/isaac_doab/level1.py; do [ -e $p ] || fin FAILED "missing runtime $p"; done
ln -sfn $R/assets $J/base/assets; ln -sfn $R/assets $J/stage/assets
md5sum base/robosimstudio/engines/superdex/bridge.py base/robosimstudio/engines/superdex/mirror.py stage/robosimstudio/engines/superdex/bridge.py \
  stage/robosimstudio/engines/superdex/mirror.py stage/robosimstudio/engines/feedback.py $X/rss_isaac_export/usd_export.py $HOME/rss/isaac_doab/level1.py > toolkit_md5.txt
TU=""; for kv in "$@"; do case $kv in FR_TWIN_URL=*) TU=${kv#*=};; esac; done
mkdir -p src; if [ -n "$TU" ]; then gsutil -q -m cp -r $TU src/; TS=$TU; elif gsutil -q stat $B/film_reexport/src/$SID/UPLOADED; then gsutil -q -m cp -r $B/film_reexport/src/$SID/twin src/; TS=film_src; else gsutil -q -m cp -r $B/to_gcp/doability/$SID/twin src/; TS=to_gcp; fi
gsutil -q cp $B/from_gcp/doability_level1/$SID/doability/goal.json src/goal.json
[ -f src/twin/scene.py ] || fin FAILED "twin fetch failed ($TS)"
for kv in "$@"; do case $kv in FR_TWIN_URL=*) ;; *) export "$kv";; esac; done
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600
PY=$HOME/rss/isaac/bin/python
for v in old new; do
  SP=$J/base; [ $v = new ] && SP=$J/stage
  mkdir -p $v; cp -r src/twin tw_$v
  (cd $R && PYTHONPATH=$SP:$X:$R .venv/bin/python -P -c 'import robosimstudio;print(robosimstudio.__file__)' > $J/$v/rss_path.txt 2>&1)
  grep -q "^$SP/" $v/rss_path.txt || fin FAILED "$v arm does not import its carried robosimstudio: $(cat $v/rss_path.txt)"
  (cd $R && PYTHONPATH=$SP:$R timeout 3600 .venv/bin/python -P $J/dmprobe.py $J/tw_$v $J/$v/probe.json 300 20 > $J/$v/probe.log 2>&1); echo "$v probe rc=$?"
  # -P: python -m would put cwd (=live robosimstudio) first on sys.path and shadow the carried copy
  (cd $R && PYTHONPATH=$SP:$X:$R timeout 2400 .venv/bin/python -P -m rss_isaac_export $J/src/twin --out $J/$v/isaac --settle 100 > $J/$v/export.log 2>&1); echo "$v export rc=$?"
  [ -f $v/isaac/scene.usda ] || continue
  timeout 1500 $PY $X/rss_isaac_export/isaac_check.py $J/$v/isaac --gpu 0 > $J/$v/check.log 2>&1; echo "$v check rc=$?"
  [ -f src/goal.json ] && { timeout 2400 $PY $HOME/rss/isaac_doab/level1.py --bundle $J/$v/isaac --twin $J/src/twin --goal $J/src/goal.json --out $J/$v/l1 > $J/$v/l1.log 2>&1; echo "$v l1 rc=$?"; }
done
DYN=$(for v in old new; do echo -n "$v:$(cat $v/probe.log $v/export.log 2>/dev/null | grep -c 'contact samples')/$(cat $v/probe.log $v/export.log 2>/dev/null | grep -c 'Refine its cells') "; done)
$R/.venv/bin/python dmsum.py $J $SID $TS "$DYN" > summary.txt 2>&1
fin DONE "DMDONE"
