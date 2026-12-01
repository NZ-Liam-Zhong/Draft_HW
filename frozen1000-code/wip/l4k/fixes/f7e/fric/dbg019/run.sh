#!/bin/bash
# debug 019febea new-only export + L1 trace
D=$HOME/rss/fixes/f7e/fric/c15job; X=$HOME/rss/fixes/f7e/fric/dbg019; SID=openaoe__raw_019febea-0bcf-4eaf-843b-cf4ce3d08b1a_seg_3__t0249
B=gs://rss-frozen1000-sync; cd $HOME/rss/fixes; C=f7e/fric/dbg019/w/$SID; mkdir -p $C/src
gsutil -q -m cp -r $B/to_gcp/doability/$SID/isaac $B/to_gcp/doability/$SID/twin $C/src/; gsutil -q cp $B/from_gcp/doability_level1/$SID/doability/goal.json $C/goal.json; mkdir -p $C/src/twin/run
v=new; rm -rf $C/$v; mkdir -p $C/$v/shipped $C/$v/staged
cp -a $C/src/twin $C/$v/shipped/twin; cp -a $C/src/twin $C/$v/staged/twin; cp -a $C/src/isaac $C/$v/shipped/isaac
export OMNI_KIT_ACCEPT_EULA=YES ROBOSIMSTUDIO_ASSETS=$HOME/rss/robosimstudio/assets FIX_PYPATH=$D/dev FIX_DOAB=$X/doab_dbg FIX_MECH_DIR=$D/dev RSS_SOFT_FRICTION=support F7E_TRACE=$X/trace_new.jsonl
rm -f $X/trace_new.jsonl
nice -n 5 timeout 10800 python3 $X/fixv.py run $C/$v after --reexport --goal $PWD/$C/goal.json > $X/new.out 2>&1
echo "rc=$? $(date -u +%H:%MZ)"; echo DBGDONE
