#!/bin/bash
# f7e: 898c69ae support friction, 15-scene comparison (v5: live ec82a535/6cb7a08e/a4b32b18/10991b7b; release of goal-moved bonds). Per scene: re-export + measure_start + level1 (shipped goal)
#  old  = live exporter + live evaluator (isaac_doab)
#  new  = dev exporter (dev/rss_isaac_export: soft_friction support bonds, momentum load) + dev evaluator
#         (doab_dev: Scene.on_step runs the friction sticks with dev/mech_runtime.py)
#  old2 = old repeated (run-to-run noise)
# Usage (from anywhere): nohup ./run_c15.sh LIST > LIST.out 2>&1 &     results: work/<sid>/<v>/after/level1/level1_result.json
D=$(cd $(dirname $0); pwd); B=gs://rss-frozen1000-sync; LV=$HOME/rss/rss_real2sim_pipeline/rss_isaac_export
ck() { m=$(md5sum $1 2>/dev/null | cut -c1-8); [ "$m" = $2 ] || { echo "STOP: live $1 is $m, not $2 (report to f7e)"; exit 3; }; }
ck $LV/usd_export.py ec82a535; ck $HOME/rss/isaac_doab/doab_eval.py 6cb7a08e; ck $HOME/rss/isaac_doab/level1.py a4b32b18; ck $HOME/rss/isaac_doab/level2/mech_runtime.py 10991b7b
LIST=$D/$1; mkdir -p $D/work; export FIX_FX=$D; cd $D; W=work   # pool rule: everything under the job dir
export OMNI_KIT_ACCEPT_EULA=YES ROBOSIMSTUDIO_ASSETS=$HOME/rss/robosimstudio/assets
for v in old new old2; do
 while read SID; do
  [ -z "$SID" ] && continue
  C=$W/$SID; mkdir -p $C
  if [ ! -d $C/src/twin ]; then
    mkdir -p $C/src; gsutil -q -m cp -r $B/to_gcp/doability/$SID/isaac $B/to_gcp/doability/$SID/twin $C/src/ > $C/pull.log 2>&1
    gsutil -q cp $B/from_gcp/doability_level1/$SID/doability/goal.json $C/goal.json >> $C/pull.log 2>&1
    mkdir -p $C/src/twin/run
  fi
  [ -f $C/$v.done ] && continue
  rm -rf $C/$v; mkdir -p $C/$v/shipped $C/$v/staged
  cp -a $C/src/twin $C/$v/shipped/twin; cp -a $C/src/twin $C/$v/staged/twin; cp -a $C/src/isaac $C/$v/shipped/isaac
  if [ $v = new ]; then
    export FIX_PYPATH=$D/dev FIX_DOAB=$D/doab_dev FIX_MECH_DIR=$D/dev RSS_SOFT_FRICTION=support
  else
    unset FIX_PYPATH FIX_DOAB FIX_MECH_DIR; export RSS_SOFT_FRICTION=0
  fi
  G=""; [ -f $C/goal.json ] && G="--goal $PWD/$C/goal.json"
  nice -n 5 timeout ${TMO:-10800} python3 $D/fixv.py run $C/$v after --reexport $G > $C/$v.out 2>&1
  echo "$SID $v rc=$? $(date -u +%H:%MZ)"; touch $C/$v.done
 done < $LIST
done
python3 $D/c15_table.py $D/work > $D/table_$1.txt 2>&1
echo C15DONE
