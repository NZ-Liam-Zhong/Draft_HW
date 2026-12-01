#!/bin/bash
# f7e helper: band pre-strain, live exporter (old) vs band prototype (new, usd_export c1de380f) re-export
# + measure_start + level1 (shipped goal), per scene in band_list.txt. Run: nohup ./run_band.sh > run_band.out 2>&1 &
D=$(cd $(dirname $0); pwd); B=gs://rss-frozen1000-sync; LV=$HOME/rss/rss_real2sim_pipeline/rss_isaac_export
# the prototype = live package + this usd_export.py; it was built on live usd_export e967b220
L=$(md5sum $LV/usd_export.py | cut -c1-8); [ "$L" = e967b220 ] || { echo "STOP: live usd_export is $L, not e967b220 (report to f7e)"; exit 3; }
rm -rf $D/bandproto; mkdir -p $D/bandproto; cp -r $LV $D/bandproto/; cp $D/usd_export.py $D/bandproto/rss_isaac_export/usd_export.py
mkdir -p $HOME/rss/fixes/f7eh; cd $HOME/rss/fixes
while read SID; do
  [ -z "$SID" ] && continue
  C=f7eh/$SID; mkdir -p $C
  if [ ! -d $C/src/twin ]; then
    mkdir -p $C/src; gsutil -q -m cp -r $B/to_gcp/doability/$SID/isaac $B/to_gcp/doability/$SID/twin $C/src/ > $C/pull.log 2>&1
    gsutil -q cp $B/from_gcp/doability_level1/$SID/doability/goal.json $C/goal.json >> $C/pull.log 2>&1
  fi
  for v in old new; do
    [ -f $C/$v.done ] && continue
    rm -rf $C/$v; mkdir -p $C/$v/shipped $C/$v/staged
    cp -a $C/src/twin $C/$v/shipped/twin; cp -a $C/src/twin $C/$v/staged/twin; cp -a $C/src/isaac $C/$v/shipped/isaac
    if [ $v = new ]; then export FIX_PYPATH=$D/bandproto; else unset FIX_PYPATH; fi
    G=""; [ -f $C/goal.json ] && G="--goal $PWD/$C/goal.json"
    OMNI_KIT_ACCEPT_EULA=YES nice -n 5 python3 $D/fixv.py run $C/$v after --reexport $G > $C/$v.out 2>&1
    echo "$SID $v rc=$?"; touch $C/$v.done
  done
done < $D/band_list.txt
cd $HOME/rss/fixes && tar czf $D/band_out.tgz --exclude='*/twin' --exclude='*/isaac/textures' --exclude='*/assets' f7eh $D/run_band.out
gsutil cp $D/band_out.tgz $B/scratch/f7e/helper_out/band_out.tgz && echo BANDDONE
