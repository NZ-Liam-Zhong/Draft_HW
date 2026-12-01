#!/bin/bash
# run_var.sh <sid> <cfg>: export with private cfg toolkit (or cfg=shipped: the NAS bundle as is) + isaac_check + saved-goal L1
S=$1; N=$2; R=~/rss/film_reexport; SR=$R/src; [ -d $SR/$S ] || SR=~/drift_inv/src
C=~/drift_inv/cfg/$N; D=~/drift_inv/runs/$S/$N; rm -rf $D; mkdir -p $D
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600
TW=$SR/$S/twin; [ -d $SR/$S/fixed_twin ] && TW=$SR/$S/fixed_twin
[ -f $C/ENV ] && set -a && . $C/ENV && set +a
t0=$(date +%s)
if [ "$N" = shipped ]; then
  cp -r ~/drift_inv/shipped/$S/isaac $D/isaac; echo shipped_nas > $D/VERSIONS
else
  cd $C/rs
  PYTHONPATH=$C/pp:$R/tools/hooks:$C/rs timeout 1500 $HOME/rss/robosimstudio/.venv/bin/python -m rss_isaac_export $TW --out $D/isaac --settle 100 > $D/export.log 2>&1
  echo "export_exit=$? s=$(( $(date +%s)-t0 ))" > $D/times; cp $C/VERSIONS $D/
fi
timeout 1200 ~/rss/isaac/bin/python $HOME/rss/rss_real2sim_pipeline/rss_isaac_export/isaac_check.py $D/isaac --gpu 0 > $D/check.log 2>&1
timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $D/isaac --twin $TW --goal $SR/$S/goal.json --out $D/l1 > $D/l1.log 2>&1
echo "total_s=$(( $(date +%s)-t0 ))" >> $D/times
python3 $R/tools/l1_summary.py $D/l1/level1_result.json $D/isaac/isaac_check.json "$N" > $D/summary.txt 2>&1 || echo "$N summary failed; export: $(tail -1 $D/export.log 2>/dev/null)" > $D/summary.txt
echo "$S $(tail -1 $D/summary.txt)" >> ~/drift_inv/results.txt
