#!/bin/bash
# f7e: 898c69ae support friction, 15-scene comparison (v6 pinned toolkits; release of goal-moved bonds). Per scene: re-export + measure_start + level1 (shipped goal)
#  old  = live exporter + live evaluator (isaac_doab)
#  new  = dev exporter (dev/rss_isaac_export: soft_friction support bonds, momentum load) + dev evaluator
#         (doab_dev: Scene.on_step runs the friction sticks with dev/mech_runtime.py)
#  old2 = old repeated (run-to-run noise)
# Usage (from anywhere): nohup ./run_c15.sh LIST > LIST.out 2>&1 &     results: work/<sid>/<v>/after/level1/level1_result.json
D=$(cd $(dirname $0); pwd); B=gs://rss-frozen1000-sync; LV=$HOME/rss/rss_real2sim_pipeline/rss_isaac_export
# v8 = v7 + FIXV_EXPORT_TMO (export timeout, default 7200 s) for FIX_PYPATH arms.
# v9 = v8 rebased: old = live usd_export 629ca18c / doab_eval f4912395 / level1 91b54a6f / mech_runtime 43871c51;
#      new = deploy_fric/rebase_629ca18c (usd_export 7516d5a0, soft_friction 62f6df02, doab_eval 2f2475bf, level1 cead9f9e, mech_runtime c5f3f5df incl. per-row stick prims).
# v7 = v6 + FIXV_STEP_TMO + VARS env. v6 (POOL toolkit pinning): BOTH arms carry their toolkit in the job dir; never refuses on live md5s.
#  old = base/rss_isaac_export (live ec82a535 copy) + base_doab (live isaac_doab copy: doab_eval 6cb7a08e, level1 a4b32b18, mech_runtime 10991b7b)
#  new = dev/rss_isaac_export (= base + soft_friction hook) + doab_dev (doab_eval 9f5d593d, level1 61e3ecd4) + dev/mech_runtime.py 5bfc687c
echo "PINNED $(cd $D; md5sum base/rss_isaac_export/usd_export.py base_doab/doab_eval.py base_doab/level1.py base_doab/level2/mech_runtime.py dev/rss_isaac_export/usd_export.py dev/rss_isaac_export/soft_friction.py doab_dev/doab_eval.py doab_dev/level1.py dev/mech_runtime.py | cut -c1-8 | tr '\n' ' ')"
echo "LIVE(info only) $(md5sum $LV/usd_export.py $HOME/rss/isaac_doab/doab_eval.py $HOME/rss/isaac_doab/level1.py $HOME/rss/isaac_doab/level2/mech_runtime.py $HOME/rss/rss_real2sim_pipeline/runner/runner.py 2>&1 | cut -c1-8 | tr '\n' ' ')"
LIST=$D/$1; mkdir -p $D/work; export FIX_FX=$D; cd $D; W=work   # pool rule: everything under the job dir
export OMNI_KIT_ACCEPT_EULA=YES ROBOSIMSTUDIO_ASSETS=$HOME/rss/robosimstudio/assets
export FIXV_STEP_TMO=${FIXV_STEP_TMO:-4800}   # v7: per-step (measure_start, level1) timeout; v6 had 1500 s (b0d62d1d old/new timed out on a slow runner)
for v in ${VARS:-old new old2}; do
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
    export FIX_PYPATH=$D/base FIX_DOAB=$D/base_doab FIX_MECH_DIR=$D/base_doab/level2 RSS_SOFT_FRICTION=0
  fi
  G=""; [ -f $C/goal.json ] && G="--goal $PWD/$C/goal.json"
  nice -n 5 timeout ${TMO:-10800} python3 $D/fixv.py run $C/$v after --reexport $G > $C/$v.out 2>&1
  echo "$SID $v rc=$? $(date -u +%H:%MZ)"; touch $C/$v.done
 done < $LIST
done
python3 $D/c15_table.py $D/work > $D/table_$1.txt 2>&1
echo C15DONE
